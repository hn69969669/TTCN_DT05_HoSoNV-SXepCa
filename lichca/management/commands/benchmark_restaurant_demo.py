"""Đo GET tuần tự trong Django (không gồm mạng, trình duyệt hoặc đăng nhập)."""

import re
from collections import defaultdict
from contextlib import contextmanager
from math import ceil
from statistics import median
from time import perf_counter

from django.conf import settings
from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY, get_user_model
from django.contrib.sessions.backends.signed_cookies import SessionStore
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape

from lichca.demo_safety import require_demo_database
from lichca.models import Assignment, Branch, Employee, LeaveRequest, ManagerBranch, Shift


class ReadCounter:
    """Chặn thao tác ghi ngoài dự kiến ngay trước khi ORM gọi driver."""

    def __init__(self):
        self.count = 0

    def __call__(self, execute, sql, params, many, context):
        if (many or not sql.lstrip().upper().startswith("SELECT ")
                or ";" in sql.rstrip().rstrip(";") or re.search(r"\bINTO\b", sql, re.I)):
            raise CommandError("Dừng đo: trang GET yêu cầu lệnh ngoài SELECT đơn.")
        self.count += 1
        return execute(sql, params, many, context)


@contextmanager
def _warm_connection():
    # Django Client emits request lifecycle signals. A default CONN_MAX_AGE=0
    # would reopen ODBC on every GET and run non-SELECT connection setup.
    # Keep this connection only for the local sequential measurements.
    connection.ensure_connection()
    close_at = connection.close_at
    connection.close_at = None
    try:
        yield
    finally:
        connection.close_at = close_at


def _client(user):
    # force_login cập nhật last_login. Phiên ký tạm chỉ tồn tại trong tiến trình đo.
    session = SessionStore()
    session[SESSION_KEY] = str(user.pk)
    session[BACKEND_SESSION_KEY] = settings.AUTHENTICATION_BACKENDS[0]
    session[HASH_SESSION_KEY] = user.get_session_auth_hash()
    session.save()
    client = Client(HTTP_HOST="127.0.0.1", REMOTE_ADDR="127.0.0.1")
    client.cookies[settings.SESSION_COOKIE_NAME] = session.session_key
    return client


def _get(client, route, *args, expected=200, data=None):
    response = client.get(reverse(route, args=args), data=data)
    if response.status_code != expected or (expected == 200 and not response.content):
        raise CommandError(f"{route}: cần HTTP {expected}, nhận {response.status_code} ({len(response.content)} byte).")
    return response.content.decode(response.charset)


def _check_leaves(client, scope, pending):
    body = _get(client, "lichca:manage_leaves")
    for leave_id, branch_id in pending:
        action = reverse("lichca:leave_decide", args=[leave_id])
        if (f'action="{action}"' in body) != (branch_id in scope):
            raise CommandError("Nút duyệt nghỉ ca sai phạm vi chi nhánh.")


def _check_permissions(admin, managers, pending):
    branches = set(Branch.objects.values_list("pk", flat=True))
    if {branch for _, branch in pending} != branches:
        raise CommandError("Cần ít nhất một đơn nghỉ chờ duyệt cho từng chi nhánh.")
    _check_leaves(admin, branches, pending)
    _get(admin, "admin:index", expected=302)
    samples = {}
    for manager, scope in managers.items():
        client = _client(manager)
        _check_leaves(client, scope, pending)
        _get(client, "lichca:admin_accounts", expected=403)
        if len(scope) == 1:
            samples.setdefault(next(iter(scope)), client)
    if len(samples) < 2:
        raise CommandError("Cần hai quản lý riêng của hai chi nhánh khác nhau.")

    now = timezone.now()
    active = Assignment.objects.filter(
        state=Assignment.State.ACTIVE, removed_at=None, shift__status=Shift.Status.PUBLISHED,
        shift__start_at__gt=now,
    )
    if Employee.objects.filter(active=True).exclude(pk__in=active.values("employee_id")).exists():
        raise CommandError("Có nhân viên chưa có ca tương lai đã công bố. Kiểm tra ngày nạp mẫu.")
    if active.filter(employee__active=False).exists():
        raise CommandError("Nhân viên ngừng việc vẫn có ca làm tương lai.")
    cases = []
    for branch_id, manager in list(samples.items())[:2]:
        row = active.filter(
            shift__branch_id=branch_id, employee__home_branch_id=branch_id, employee__user__is_active=True,
            employee__user__is_staff=False, employee__user__is_superuser=False, employee__user__managerbranch=None,
        ).select_related("employee__user", "shift").order_by("shift__start_at", "pk").first()
        if not row:
            raise CommandError("Thiếu nhân viên thuần có lịch tại chi nhánh thử.")
        cases.append((manager, row))

    for index, (manager, row) in enumerate(cases):
        other = cases[1 - index][1]
        employee = row.employee
        staff = _client(employee.user)
        for actor in (manager, admin):
            body = _get(actor, "lichca:employee_detail", employee.pk)
            if escape(employee.code) not in body:
                raise CommandError("Hồ sơ trong chi nhánh bị thiếu.")
        _get(manager, "lichca:employee_detail", other.employee_id, expected=404)
        _get(manager, "lichca:shift_detail", other.shift_id, expected=404)
        _get(staff, "lichca:employee_detail", other.employee_id, expected=404)
        _get(staff, "lichca:manage_leaves", expected=403)
        _get(staff, "lichca:admin_accounts", expected=403)
        day = {"tuan": timezone.localdate(row.shift.start_at).isoformat()}
        spoof = {**day, "employee_id": other.employee_id}
        schedule = _get(staff, "lichca:personal_schedule", data=spoof)
        profile = _get(staff, "lichca:my_profile", data=spoof)
        if not (f"· {escape(employee.code)} ·" in profile and f"{escape(employee.code)} ·" in schedule
                and f">{escape(row.shift.code)}<" in schedule and f">{escape(other.shift.code)}<" not in schedule):
            raise CommandError("Lịch hoặc hồ sơ cá nhân không đúng người.")
        if escape(row.shift.code) not in _get(manager, "lichca:shift_list", data=day):
            raise CommandError("Sổ ca của quản lý không hiển thị ca đã công bố.")
        if index == 0:
            example = (manager, staff, day)
    return example


def _measure(client, route, data, samples, counter):
    path = reverse(route)
    _get(client, route, data=data)  # làm nóng riêng từng trang, không tính vào mẫu
    times, queries = [], []
    for _ in range(samples):
        start_sql = counter.count
        start = perf_counter()
        response = client.get(path, data=data)
        times.append(1000 * (perf_counter() - start))
        queries.append(counter.count - start_sql)
        if response.status_code != 200 or not response.content or not queries[-1]:
            raise CommandError(f"{route}: mẫu không hợp lệ (HTTP {response.status_code}, SQL={queries[-1]}).")
    p95 = sorted(times)[ceil(0.95 * samples) - 1]
    return f"{path} p50={median(times):.1f}ms p95={p95:.1f}ms SELECT={min(queries)}..{max(queries)}"


def _benchmark(samples, output, counter):
    # UserSettingsHolder defaults SETTINGS_MODULE to None unless retained
    # explicitly. The real demo middleware still validates this exact profile.
    with override_settings(
        SETTINGS_MODULE=settings.SETTINGS_MODULE,
        SESSION_ENGINE="django.contrib.sessions.backends.signed_cookies",
    ):
        _run_samples(samples, output, counter)


def _run_samples(samples, output, counter):
    users = get_user_model().objects.filter(is_active=True)
    technical = users.filter(is_superuser=True, is_staff=True, employee_profiles=None, managerbranch=None).first()
    business = users.filter(is_superuser=False, is_staff=False, managerbranch__role=ManagerBranch.Role.ADMIN).first()
    if not business or not technical:
        raise CommandError("Cần cả Admin nghiệp vụ và tài khoản kỹ thuật riêng.")
    managers = defaultdict(set)
    for role in ManagerBranch.objects.filter(
        role=ManagerBranch.Role.MANAGER, user__is_active=True,
    ).select_related("user").order_by("branch_id", "user_id"):
        managers[role.user].add(role.branch_id)
    pending = list(LeaveRequest.objects.filter(status=LeaveRequest.Status.PENDING)
                   .values_list("pk", "assignment__shift__branch_id"))
    admin = _client(business)
    setup = _client(technical)
    output(f"{connection.vendor}: {users.count()} tài khoản hoạt động, {Employee.objects.count()} nhân viên, "
           f"{Shift.objects.count()} ca, {Assignment.objects.count()} phân công.")
    manager, staff, day = _check_permissions(admin, managers, pending)
    output(f"Đạt phạm vi: {len(managers)} quản lý / {len(pending)} đơn chờ, Admin, 2 hồ sơ cá nhân A/B.")
    output(f"Django Client, ODBC giữ kết nối, cookie ký, GET tuần tự, bỏ 1 lượt làm nóng/trang, n={samples}/trang.")
    for actor, route, params in (
        (setup, "admin:index", None),
        (setup, "admin:lichca_shift_changelist", None),
        (admin, "lichca:home", None),
        (admin, "lichca:admin_accounts", None),
        (manager, "lichca:shift_list", day),
        (staff, "lichca:personal_schedule", day),
    ):
        output(_measure(actor, route, params, samples, counter))


class Command(BaseCommand):
    help = "Kiểm tra phân quyền và đo sáu trang trên database mô phỏng mới nạp; chỉ đọc."
    requires_system_checks = []

    def add_arguments(self, parser):
        parser.add_argument("--samples", type=int, default=20)

    def handle(self, *args, **options):
        if not 20 <= options["samples"] <= 100:
            raise CommandError("Chọn từ 20 đến 100 mẫu mỗi trang.")
        require_demo_database()
        counter = ReadCounter()
        with _warm_connection(), connection.execute_wrapper(counter):
            _benchmark(options["samples"], self.stdout.write, counter)
