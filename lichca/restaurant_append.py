"""Optional additive path for the pre-existing DT05 training roster only."""

from collections import defaultdict
from datetime import time, timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management.base import CommandError
from django.db import transaction

from . import services
from .availability_services import week_monday
from .compliance_rules import instant
from .legal_rules import calendar_months_after
from .models import (
    Employee, EmployeeAvailability, EmployeePosition, Evidence, EvidenceType,
    Position, PositionRequirement, Shift, StaffingFloor,
)


def append_catalog(branches):
    if ({branch.code for branch in branches} != {f"CN{i:02d}" for i in range(1, 6)}
            or set(Employee.objects.values_list("code", flat=True)) != {f"NV{i:02d}" for i in range(1, 11)}
            or StaffingFloor.objects.exists() or not Shift.objects.exists()):
        raise CommandError("Không phải bộ khung DT05 mẫu ban đầu hoặc đã có định biên riêng.")
    # Archived custom types and existing historical evidence remain in place.
    types = EvidenceType.objects.filter(active=True).in_bulk(field_name="code")
    keys = ("IFSG_DAU", "IFSG_NHAC", "LMHV_SCHULUNG")
    if (set(types) != set(keys)
            or any(row.branch_id or row.is_custom or row.expiry_required != (key == "IFSG_NHAC")
                   for key, row in types.items())):
        raise CommandError("Danh mục chứng từ khác chuẩn mẫu. Không sửa dữ liệu cũ.")
    stations = Position.objects.in_bulk(field_name="code")
    for code in ("PHUC_VU", "BEP", "PHA_CHE", "THU_NGAN", "KHO"):
        expected = set() if code == "THU_NGAN" else set(keys)
        required = PositionRequirement.objects.filter(position__code=code, evidence_type__active=True)
        if code not in stations or expected != set(required.values_list("evidence_type__code", flat=True)):
            raise CommandError(f"Yêu cầu chứng từ vị trí {code} đã thay đổi; không tự sửa.")
    return [types[key] for key in keys], [stations[k] for k in ("PHUC_VU", "BEP", "PHA_CHE", "THU_NGAN")]


def original_rosters():
    people = defaultdict(list)
    employees = Employee.objects.filter(active=True).select_related("user").order_by("code")
    for employee in employees:
        people[employee.home_branch_id].append(employee)
    # Reserve at least one whole local day after the last known shift, across
    # all branches. Never infer that a person is free from a single branch.
    from django.utils import timezone
    last_end = Shift.objects.order_by("-end_at").values_list("end_at", flat=True).first()
    return people, timezone.localdate(last_end) + timedelta(days=2)


def _original_shifts(employee, branch, manager, refresher, dates, day):
    positions = EmployeePosition.objects.filter(employee=employee).select_related("position").order_by("pk")
    position = positions[0].position if positions else Position.objects.get(code="BEP")
    requires_training = PositionRequirement.objects.filter(position=position, evidence_type=refresher).exists()
    if requires_training and not Evidence.objects.filter(
        employee=employee, evidence_type=refresher, valid_from__lte=day, valid_until__gte=dates[-1],
    ).exists():
        # New verifiable exercise, never edit/backdate a previously expired record.
        services.save_evidence(
            manager, employee.pk, evidence_type=refresher, issued_on=day, valid_from=day,
            valid_until=calendar_months_after(day, 24), reference=f"MO-PHONG-GIA-HAN-{employee.code}",
            issuer_name="Lớp hướng dẫn lại · mẫu", issuer_kind=Evidence.IssuerKind.EMPLOYER,
            participation_documented=True,
        )
    if employee.availabilities.exists():
        # Preserve every submitted week, including partial/busy declarations.
        for monday in sorted({week_monday(d) for d in dates}):
            if not employee.availabilities.filter(week_start=monday).exists():
                EmployeeAvailability.objects.bulk_create([
                    EmployeeAvailability(employee=employee, week_start=monday,
                                         work_date=monday + timedelta(days=i), slot=slot,
                                         available=slot != EmployeeAvailability.Slot.EVENING)
                    for i in range(7) for slot in EmployeeAvailability.Slot.values
                ])
    for d in dates:
        code = f"BO-SUNG-{employee.code}-{d:%Y%m%d}"
        services.create_shift(
            manager, code=code, branch=branch, position=position,
            start_at=instant(d, time(11)), end_at=instant(d, time(15)), required_count=1,
        )
        services.assign_employee(manager, code, employee.code)
        services.publish_shift(manager, code)


def add_upcoming(branch, people, managers, kinds, future, day, verify_original):
    """Skip an unsafe extension for one employee, never reduce eligibility rules."""
    skipped = []
    for i, employee in enumerate(people):
        dates = future[i % 3::3][:3]
        if not dates:
            skipped.append(f"{employee.code}: không còn khoảng trống sau lịch cũ.")
            continue
        try:
            with transaction.atomic():
                _original_shifts(employee, branch, managers[i % len(managers)], kinds[1], dates, day)
                if not verify_original():
                    raise CommandError("Làm đổi trạng thái một dòng cũ.")
        except services.AssignmentRejected as exc:
            skipped.append(f"{employee.code}: {', '.join(issue.code for issue in exc.evaluation.issues)}.")
        except (ValidationError, PermissionDenied, CommandError) as exc:
            skipped.append(f"{employee.code}: {exc}.")
    return skipped
