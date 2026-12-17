"""Explicit, one-shot scenario importer. Never called on startup, migrate or seed_demo."""

import hashlib
import json
from datetime import date

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.models import Q
from django.utils import timezone

from lichca.demo_safety import require_demo_database
from lichca.models import Branch, Employee, EmployeeBranch, ManagerBranch, ScheduleGate, Shift
from lichca.restaurant_scenarios import SCALES, generate
from lichca.schedule_lock import lock_schedule
from lichca.services import AssignmentRejected


RECEIPT_TABLE = "dt05_demo_scenarios"


def business_digest(original=None):
    """Detect changed actors, grants, assignments and event history, not login side effects."""
    result = hashlib.sha256()
    user = get_user_model()
    for model in [user, *apps.get_app_config("lichca").get_models()]:
        result.update(model._meta.label.encode("utf-8"))
        fields = ("pk", "username", "is_active", "is_superuser", "is_staff") if model == user else ()
        rows = model.objects.order_by("pk")
        if original is not None:
            rows = rows.filter(pk__in=original[model])
        for row in rows.values_list(*fields).iterator(chunk_size=1000):
            result.update(json.dumps(row, default=str, ensure_ascii=False).encode("utf-8"))
            result.update(b"\n")
    return result.hexdigest()


def already_loaded(scale, day, *, append=False):
    business = get_user_model().objects.filter(is_staff=False, is_superuser=False)
    grants = ManagerBranch.objects
    if (business.filter(Q(groups__isnull=False) | Q(user_permissions__isnull=False)).exists()
            or grants.filter(Q(user__is_staff=True) | Q(user__is_superuser=True) | Q(user__is_active=False)).exists()
            or grants.filter(role=ManagerBranch.Role.ADMIN, user_id__in=grants.filter(
                role=ManagerBranch.Role.MANAGER).values("user_id")).exists()
            or business.exclude(pk__in=Employee.objects.exclude(user=None).values("user_id")).exclude(
                pk__in=grants.values("user_id")).exists()
            or Employee.objects.filter(user_id__in=grants.values("user_id")).exists()):
        raise CommandError("Có tài khoản ngoài phạm vi mẫu, kiêm nhiệm hoặc được cấp quyền kỹ thuật.")
    # Receipt is created only in a dedicated synthetic DB, not in production migrations.
    if RECEIPT_TABLE in connection.introspection.table_names():
        with connection.cursor() as cursor:
            cursor.execute("SELECT scale, anchor_day, digest FROM dt05_demo_scenarios")
            rows = [tuple(row) for row in cursor.fetchall()]
        if rows != [(scale, day.isoformat(), business_digest())]:
            raise CommandError("Bộ mẫu khác ngày, quy mô hoặc đã sửa. Hãy dùng CSDL demo mới; không tự ghi đè.")
        return True
    if append:
        return False
    allowed = {Branch, ManagerBranch, Employee, EmployeeBranch, ScheduleGate}
    for model in apps.get_app_config("lichca").get_models():
        if model not in allowed and model.objects.exists():
            raise CommandError(f"{model.__name__} đã có dữ liệu. Chỉ nạp vào CSDL demo riêng, mới.")
    return False


def save_receipt(scale, day):
    digest = business_digest()
    with connection.cursor() as cursor:
        cursor.execute(
            "CREATE TABLE dt05_demo_scenarios ("
            "id int NOT NULL PRIMARY KEY CHECK (id = 1), scale varchar(12) NOT NULL, "
            "anchor_day varchar(10) NOT NULL, digest varchar(64) NOT NULL)"
        )
        cursor.execute(
            "INSERT INTO dt05_demo_scenarios (id, scale, anchor_day, digest) VALUES (1, %s, %s, %s)",
            [scale, day.isoformat(), digest],
        )


class Command(BaseCommand):
    help = "Lập kế hoạch hoặc nạp kịch bản giả lập trên CSDL demo riêng có tài khoản mẫu và chi nhánh."

    def add_arguments(self, parser):
        parser.add_argument("--scale", choices=SCALES, default="demo")
        parser.add_argument("--as-of", type=date.fromisoformat, help="Mốc YYYY-MM-DD, mặc định hôm nay ở Berlin.")
        parser.add_argument("--apply", action="store_true", help="Ghi một lần; mặc định chỉ xem kế hoạch.")
        parser.add_argument("--append", action="store_true", help="Bổ sung cho bộ mẫu DT05 cũ; không sửa dòng cũ.")

    def handle(self, *args, **options):
        scale = options["scale"]
        append = options["append"]
        if append and scale != "demo":
            raise CommandError("Không nạp dữ liệu tải lớn vào bộ mẫu có sẵn.")
        receipt_scale = "append" if append else scale
        today = timezone.localdate(timezone=timezone.get_default_timezone())
        day = options["as_of"] or today
        if isinstance(day, str):
            day = date.fromisoformat(day)
        seats, history_weeks = SCALES[scale]
        self.stdout.write(
            f"{receipt_scale} · {day.isoformat()} Europe/Berlin · ít nhất {seats} nhân viên hoạt động/chi nhánh, "
            f"{history_weeks} tuần lịch sử và 21 ngày tới."
        )
        if not options["apply"]:
            self.stdout.write("Xem trước, không ghi. Cần --apply trong CSDL demo đã đánh dấu.")
            return
        require_demo_database()
        try:
            with transaction.atomic():
                lock_schedule()
                require_demo_database()
                if already_loaded(receipt_scale, day, append=append):
                    self.stdout.write("Kịch bản đã nạp, dữ liệu khớp. Không ghi thêm.")
                    return
                if day != today:
                    raise CommandError("Kịch bản mới dùng ngày hiện tại ở Berlin để các luồng phê duyệt còn hiệu lực.")
                if append:
                    # Include existing employee links, historical decisions, events,
                    # notifications and imported availability, not only row counts.
                    original = {
                        model: list(model.objects.order_by("pk").values_list("pk", flat=True)[:1501])
                        for model in [get_user_model(), *apps.get_app_config("lichca").get_models()]
                    }
                    if any(len(keys) > 1500 for keys in original.values()):
                        raise CommandError("Dữ liệu không phù hợp bản mẫu nhỏ ban đầu.")
                    before = business_digest(original)
                skipped = generate(
                    scale, day, append=append,
                    verify_original=(lambda: before == business_digest(original)) if append else None,
                )
                if append and before != business_digest(original):
                    raise CommandError("Một dòng cũ đã thay đổi trong quá trình tạo mẫu. Đã hoàn tác toàn bộ.")
                save_receipt(receipt_scale, day)
                summary = f"{Branch.objects.count()} chi nhánh, {Employee.objects.count()} hồ sơ, {Shift.objects.count()} ca"
        except (ValidationError, AssignmentRejected, PermissionDenied) as exc:
            raise CommandError(f"Kịch bản không hợp lệ, đã hoàn tác: {exc}") from exc
        self.stdout.write(self.style.SUCCESS(f"Đã nạp: {summary}. Chưa đặt hay thay mật khẩu."))
        for reason in skipped:
            self.stderr.write(self.style.WARNING(f"Không thêm ca cho hồ sơ cũ {reason}"))
