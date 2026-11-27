import secrets
from datetime import UTC, date, datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


SHIFT_TIME_FIELDS = ("start_at", "end_at", "break_start", "break_end")
DRAFT_SCHEDULE_FIELDS = (*SHIFT_TIME_FIELDS, "required_count")
EMPLOYEE_PROFILE_FIELDS = ("display_name", "home_branch", "started_on", "active")
EVIDENCE_DETAILS_FIELDS = ("evidence_type", "issued_on", "valid_from", "valid_until")


def assignment_code():
    return secrets.token_hex(4).upper()


class Branch(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=150)

    def __str__(self):
        return f"{self.code} · {self.name}"


class Position(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=150)

    def __str__(self):
        return f"{self.code} · {self.name}"


class ManagerBranch(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "branch"], name="uq_manager_branch"),
        ]


class Employee(models.Model):
    code = models.CharField(max_length=20, unique=True)
    display_name = models.CharField(max_length=150)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="employee_profiles",
    )
    home_branch = models.ForeignKey(Branch, on_delete=models.PROTECT)
    started_on = models.DateField()
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=Q(user__isnull=False),
                name="uq_employee_user_present",
            ),
        ]

    def __str__(self):
        return f"{self.code} · {self.display_name}"


class EmployeeBranch(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT)
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["employee", "branch"], name="uq_employee_branch"),
        ]


class EvidenceType(models.Model):
    class Category(models.TextChoices):
        DOCUMENT = "DOCUMENT", "Giấy tờ"
        TRAINING = "TRAINING", "Đào tạo"

    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=150)
    category = models.CharField(max_length=10, choices=Category.choices)
    expiry_required = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(category__in=["DOCUMENT", "TRAINING"]),
                name="ck_evidence_category",
            ),
        ]

    def __str__(self):
        return f"{self.code} · {self.name}"


class PositionRequirement(models.Model):
    position = models.ForeignKey(Position, on_delete=models.PROTECT)
    evidence_type = models.ForeignKey(EvidenceType, on_delete=models.PROTECT)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["position", "evidence_type"], name="uq_position_evidence"
            ),
        ]


class Evidence(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT)
    evidence_type = models.ForeignKey(EvidenceType, on_delete=models.PROTECT)
    issued_on = models.DateField()
    valid_from = models.DateField()
    valid_until = models.DateField(null=True, blank=True)
    reference = models.CharField(max_length=100)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(valid_until__isnull=True) | Q(valid_until__gte=F("valid_from")),
                name="ck_evidence_dates",
            ),
        ]
        indexes = [
            models.Index(
                fields=["employee", "evidence_type", "valid_from"],
                name="ix_evidence_employee_type",
            ),
        ]

    def clean(self):
        super().clean()
        if self.valid_until is None:
            if EvidenceType.objects.filter(pk=self.evidence_type_id, expiry_required=True).exists():
                raise ValidationError({"valid_until": "Loại minh chứng này cần ngày hết hạn."})
        elif isinstance(self.valid_from, date) and isinstance(self.valid_until, date):
            if self.valid_until < self.valid_from:
                raise ValidationError({"valid_until": "Ngày hết hạn phải từ ngày bắt đầu hiệu lực trở đi."})


class SundayBaseline(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT)
    sunday_date = models.DateField()
    worked_elsewhere = models.BooleanField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "sunday_date"], name="uq_employee_sunday"
            ),
        ]

    def clean(self):
        super().clean()
        if isinstance(self.sunday_date, date) and self.sunday_date.weekday() != 6:
            raise ValidationError({"sunday_date": "Lịch nền chỉ nhận ngày Chủ nhật."})


class Shift(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Nháp"
        PUBLISHED = "PUBLISHED", "Đã công bố"

    code = models.CharField(max_length=30, unique=True)
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT)
    position = models.ForeignKey(Position, on_delete=models.PROTECT)
    start_at = models.DateTimeField()
    end_at = models.DateTimeField()
    break_start = models.DateTimeField(null=True, blank=True)
    break_end = models.DateTimeField(null=True, blank=True)
    required_count = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField(null=True, blank=True)
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True
    )

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(end_at__gt=F("start_at")), name="ck_shift_time"),
            models.CheckConstraint(condition=Q(required_count__gt=0), name="ck_shift_capacity"),
            models.CheckConstraint(
                condition=(
                    Q(break_start__isnull=True, break_end__isnull=True)
                    | Q(
                        break_start__isnull=False,
                        break_end__isnull=False,
                        break_start__gte=F("start_at"),
                        break_end__lte=F("end_at"),
                        break_end__gt=F("break_start"),
                    )
                ),
                name="ck_shift_break",
            ),
            models.CheckConstraint(
                condition=(
                    Q(break_start__isnull=True)
                    | Q(break_start__gt=F("start_at"))
                    | Q(break_end__lt=F("end_at"))
                ),
                name="ck_shift_work_positive",
            ),
            models.CheckConstraint(
                condition=(
                    Q(status="DRAFT", published_at__isnull=True, published_by__isnull=True)
                    | Q(
                        status="PUBLISHED",
                        published_at__isnull=False,
                        published_by__isnull=False,
                    )
                ),
                name="ck_shift_publication",
            ),
        ]
        indexes = [
            models.Index(fields=["branch", "start_at"], name="ix_shift_branch_start"),
        ]

    def clean(self):
        super().clean()
        errors = {}
        times = {}
        for field in SHIFT_TIME_FIELDS:
            value = getattr(self, field)
            if not isinstance(value, datetime):
                continue
            if timezone.is_naive(value):
                errors[field] = "Hãy chọn ngày giờ có múi giờ hợp lệ."
                continue
            try:
                times[field] = value.astimezone(UTC)
            except OverflowError:
                errors[field] = "Mốc giờ nằm ngoài phạm vi tính lịch."

        start, end = times.get("start_at"), times.get("end_at")
        if start is not None and end is not None and end <= start:
            errors["end_at"] = "Giờ kết thúc phải sau giờ bắt đầu."

        if self.break_start is None and self.break_end is not None:
            errors["break_start"] = "Hãy nhập giờ bắt đầu nghỉ."
        elif self.break_start is not None and self.break_end is None:
            errors["break_end"] = "Hãy nhập giờ kết thúc nghỉ."

        break_start, break_end = times.get("break_start"), times.get("break_end")
        if break_start is not None and break_end is not None:
            if start is not None and break_start < start:
                errors["break_start"] = "Giờ bắt đầu nghỉ phải nằm trong ca."
            if break_end <= break_start:
                errors["break_end"] = "Giờ kết thúc nghỉ phải sau giờ bắt đầu nghỉ."
            elif end is not None and break_end > end:
                errors["break_end"] = "Giờ kết thúc nghỉ phải nằm trong ca."
            elif start == break_start and end == break_end:
                errors["break_end"] = "Khoảng nghỉ phải ngắn hơn toàn bộ ca."

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.code


class Assignment(models.Model):
    public_code = models.CharField(max_length=64, unique=True, default="")
    shift = models.ForeignKey(Shift, on_delete=models.PROTECT)
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["shift", "employee"], name="uq_shift_employee"),
        ]
        indexes = [
            models.Index(fields=["employee", "shift"], name="ix_assignment_employee_shift"),
        ]

    def save(self, *args, **kwargs):
        if not self.public_code and self.shift_id and self.employee_id:
            self.public_code = f"{self.shift.code}-{self.employee.code}"
        super().save(*args, **kwargs)


class SwapRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Chờ duyệt"
        APPROVED = "APPROVED", "Đã duyệt"
        REJECTED = "REJECTED", "Từ chối"

    assignment_a = models.ForeignKey(
        Assignment, on_delete=models.PROTECT, related_name="swap_offers"
    )
    assignment_b = models.ForeignKey(
        Assignment, on_delete=models.PROTECT, related_name="swap_targets"
    )
    original_a_employee = models.ForeignKey(
        Employee, on_delete=models.PROTECT, related_name="original_swap_offers"
    )
    original_b_employee = models.ForeignKey(
        Employee, on_delete=models.PROTECT, related_name="original_swap_targets"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_swaps"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="decided_swaps",
        null=True,
        blank=True,
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    reason = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=~Q(assignment_a=F("assignment_b")), name="ck_swap_two_assignments"
            ),
            models.CheckConstraint(
                condition=~Q(original_a_employee=F("original_b_employee")),
                name="ck_swap_two_employees",
            ),
            models.CheckConstraint(
                condition=(
                    Q(status="PENDING", decided_at__isnull=True, decided_by__isnull=True)
                    | Q(
                        status__in=["APPROVED", "REJECTED"],
                        decided_at__isnull=False,
                        decided_by__isnull=False,
                    )
                ),
                name="ck_swap_decision",
            ),
            models.CheckConstraint(
                condition=~Q(status="REJECTED") | ~Q(reason=""),
                name="ck_swap_rejection_reason",
            ),
        ]
        indexes = [
            models.Index(fields=["status", "created_at"], name="ix_swap_status_created"),
        ]


class ScheduleGate(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(id=1), name="ck_schedule_gate_singleton"),
        ]
