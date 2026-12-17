import uuid
import secrets
from datetime import UTC, date, datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.db.models import F, Q
from django.utils import timezone

from .legal_rules import IFSG_TYPES
from .private_files import PrivateEvidenceStorage, attachment_path, validate_attachment


SHIFT_TIME_FIELDS = ("start_at", "end_at", "break_start", "break_end")
DRAFT_SCHEDULE_FIELDS = (*SHIFT_TIME_FIELDS, "required_count")
EMPLOYEE_PROFILE_FIELDS = ("display_name", "home_branch", "started_on", "first_food_activity_on", "active")
EMPLOYEE_PROFILE_FIELDS += ("date_of_birth", "night_worker", "food_qualification_reference", "tariff_reference")
EMPLOYEE_PROFILE_FIELDS += ("minor_evening_from", "minor_evening_until", "minor_evening_reference")
EVIDENCE_DETAILS_FIELDS = (
    "evidence_type", "issued_on", "valid_from", "valid_until",
    "issuer_kind", "issuer_name", "participation_documented",
)


def assignment_code():
    return uuid.uuid4().hex


class Branch(models.Model):
    FEDERAL_STATES = [(code, name) for code, name in (
        ("BW", "Baden-Württemberg"), ("BY", "Bayern"), ("BE", "Berlin"), ("BB", "Brandenburg"),
        ("HB", "Bremen"), ("HH", "Hamburg"), ("HE", "Hessen"), ("MV", "Mecklenburg-Vorpommern"),
        ("NI", "Niedersachsen"), ("NW", "Nordrhein-Westfalen"), ("RP", "Rheinland-Pfalz"),
        ("SL", "Saarland"), ("SN", "Sachsen"), ("ST", "Sachsen-Anhalt"), ("SH", "Schleswig-Holstein"), ("TH", "Thüringen"),
    )]
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=150)
    federal_state = models.CharField(max_length=2, choices=FEDERAL_STATES, blank=True, default="")
    restaurant_rest_exception = models.BooleanField(default=False)
    bakery = models.BooleanField(default=False)
    local_corpus_christi = models.BooleanField(default=False)
    local_assumption = models.BooleanField(default=False)
    augsburg_peace = models.BooleanField(default=False)
    sunday_minimum = models.PositiveSmallIntegerField(default=15)
    tariff_reference = models.CharField(max_length=150, blank=True, default="")

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(sunday_minimum__in=[10, 15]), name="ck_branch_sunday_minimum"),
            models.CheckConstraint(condition=Q(sunday_minimum=15) | ~Q(tariff_reference=""), name="ck_branch_tariff_reference"),
        ]

    def clean(self):
        super().clean()
        if self.sunday_minimum not in (10, 15):
            raise ValidationError({"sunday_minimum": "Chỉ nhận quỹ chuẩn 15 hoặc quỹ có thỏa ước 10 Chủ nhật."})
        if self.sunday_minimum == 10 and not self.tariff_reference.strip():
            raise ValidationError({"tariff_reference": "Cần căn cứ thỏa ước tập thể cho quỹ 10 Chủ nhật."})
        if self.local_assumption and self.federal_state != "BY" or self.augsburg_peace and self.federal_state != "BY":
            raise ValidationError("Ngoại lệ Mariä Himmelfahrt/Augsburg chỉ áp dụng tại Bayern.")
        if self.local_corpus_christi and self.federal_state not in {"SN", "TH"}:
            raise ValidationError("Cờ Fronleichnam địa phương chỉ dùng cho Sachsen/Thüringen; các bang áp dụng toàn bang được tính tự động.")

    def __str__(self):
        return f"{self.code} · {self.name}"


class Position(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=150)

    def __str__(self):
        return f"{self.code} · {self.name}"


class StaffingFloor(models.Model):
    """Opt-in minimum planned workers on duty per branch and position."""

    branch = models.ForeignKey(Branch, on_delete=models.PROTECT)
    position = models.ForeignKey(Position, on_delete=models.PROTECT)
    minimum_on_duty = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["branch", "position"], name="uq_staffing_floor_branch_position"),
            models.CheckConstraint(condition=Q(minimum_on_duty__gt=0), name="ck_staffing_floor_positive"),
        ]


class ManagerBranch(models.Model):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Quản trị hệ thống"
        MANAGER = "MANAGER", "Quản lý chi nhánh"
        HR = "HR", "Nhân sự (tương thích cũ)"
        OPERATIONS = "OPERATIONS", "Điều phối (tương thích cũ)"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.MANAGER)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "branch"], name="uq_manager_branch"),
            models.CheckConstraint(condition=Q(role__in=["ADMIN", "MANAGER", "HR", "OPERATIONS"]), name="ck_manager_branch_role"),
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
    first_food_activity_on = models.DateField(null=True, blank=True)
    active = models.BooleanField(default=True)
    phone = models.CharField(max_length=30, blank=True, default="")
    contact_email = models.EmailField(blank=True, default="")
    date_of_birth = models.DateField(null=True, blank=True)
    night_worker = models.BooleanField(default=False)
    food_qualification_reference = models.CharField(max_length=150, blank=True, default="")
    tariff_reference = models.CharField(max_length=150, blank=True, default="")
    minor_evening_from = models.DateField(null=True, blank=True)
    minor_evening_until = models.DateField(null=True, blank=True)
    minor_evening_reference = models.CharField(max_length=150, blank=True, default="")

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

    def clean(self):
        super().clean()
        if isinstance(self.date_of_birth, date) and isinstance(self.started_on, date) and self.date_of_birth >= self.started_on:
            raise ValidationError({"date_of_birth": "Ngày sinh phải trước ngày bắt đầu làm việc."})
        if any((self.minor_evening_from, self.minor_evening_until, self.minor_evening_reference)):
            if not isinstance(self.minor_evening_from, date) or not isinstance(self.minor_evening_until, date) or not self.minor_evening_reference.strip():
                raise ValidationError("Cần đủ kỳ và căn cứ lịch học để cho người 16–17 tuổi làm nhà hàng tới 22 giờ.")
            if self.minor_evening_from > self.minor_evening_until:
                raise ValidationError({"minor_evening_until": "Kết thúc kỳ xác minh phải từ ngày bắt đầu trở đi."})


class EmployeeBranch(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT)
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["employee", "branch"], name="uq_employee_branch"),
        ]


class EmployeePosition(models.Model):
    """Vị trí công việc mà nhân viên được phép đảm nhận."""

    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="employee_positions")
    position = models.ForeignKey(Position, on_delete=models.PROTECT, related_name="position_employees")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["employee", "position"], name="uq_employee_position"),
        ]


class EmployeeAvailability(models.Model):
    """Lịch rảnh hàng tuần theo Ngày x Buổi do nhân viên đăng ký hoặc sao chép tuần trước."""

    class Slot(models.TextChoices):
        MORNING = "MORNING", "Sáng"
        AFTERNOON = "AFTERNOON", "Chiều"
        EVENING = "EVENING", "Tối"

    class Source(models.TextChoices):
        SELF = "SELF", "Tự đăng ký"
        COPIED = "COPIED", "Dùng lại tuần trước"

    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="availabilities")
    week_start = models.DateField()
    work_date = models.DateField()
    slot = models.CharField(max_length=10, choices=Slot.choices)
    available = models.BooleanField(default=True)
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.SELF)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["employee", "work_date", "slot"], name="uq_employee_availability_slot"),
        ]
        indexes = [
            models.Index(fields=["employee", "week_start"], name="ix_avail_emp_week"),
        ]


class EmployeeNotification(models.Model):
    """Nhắc báo bận hoặc thông báo thay đổi ca cho một nhân viên."""

    SHIFT_CHANGE = "SHIFT_CHANGE"

    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="notifications")
    kind = models.CharField(max_length=30, default="AVAILABILITY_REMINDER")
    week_start = models.DateField(null=True, blank=True)
    message = models.CharField(max_length=300)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    shift_event = models.ForeignKey("ShiftEvent", null=True, blank=True, on_delete=models.PROTECT)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "shift_event"], condition=Q(shift_event__isnull=False),
                name="uq_notice_emp_shift_event",
            ),
        ]


class EvidenceType(models.Model):
    class Category(models.TextChoices):
        DOCUMENT = "DOCUMENT", "Giấy tờ"
        TRAINING = "TRAINING", "Đào tạo"

    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=150)
    category = models.CharField(max_length=10, choices=Category.choices)
    expiry_required = models.BooleanField(default=True)
    is_custom = models.BooleanField(default=False)
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.PROTECT)
    active = models.BooleanField(default=True)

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
    class IssuerKind(models.TextChoices):
        HEALTH_AUTHORITY = "HEALTH_AUTHORITY", "Gesundheitsamt"
        AUTHORIZED_DOCTOR = "AUTHORIZED_DOCTOR", "Bác sĩ được Gesundheitsamt ủy quyền"
        EMPLOYER = "EMPLOYER", "Người sử dụng lao động / đơn vị được giao thực hiện"
        OTHER = "OTHER", "Nguồn khác"

    employee = models.ForeignKey(Employee, on_delete=models.PROTECT)
    evidence_type = models.ForeignKey(EvidenceType, on_delete=models.PROTECT)
    issued_on = models.DateField()
    valid_from = models.DateField()
    valid_until = models.DateField(null=True, blank=True)
    reference = models.CharField(max_length=100)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    issuer_kind = models.CharField(max_length=20, choices=IssuerKind.choices, blank=True, default="")
    issuer_name = models.CharField(max_length=150, blank=True, default="")
    participation_documented = models.BooleanField(default=False)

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
        type_code = EvidenceType.objects.filter(pk=self.evidence_type_id).values_list("code", flat=True).first()
        if type_code in IFSG_TYPES and isinstance(self.issued_on, date) and isinstance(self.valid_from, date):
            if self.valid_from < self.issued_on:
                raise ValidationError({"valid_from": "Minh chứng IfSG không thể có hiệu lực trước ngày cấp / ngày hướng dẫn đã ghi nhận."})
        if self.valid_until is None:
            if EvidenceType.objects.filter(pk=self.evidence_type_id, expiry_required=True).exists():
                raise ValidationError({"valid_until": "Loại minh chứng này cần ngày hết hạn."})
        elif isinstance(self.valid_from, date) and isinstance(self.valid_until, date):
            if self.valid_until < self.valid_from:
                raise ValidationError({"valid_until": "Ngày hết hạn phải từ ngày bắt đầu hiệu lực trở đi."})


class EvidenceSubmission(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Chờ xác nhận"
        APPROVED = "APPROVED", "Đã xác nhận"
        RETURNED = "RETURNED", "Đã trả lại"

    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="evidence_submissions")
    evidence_type = models.ForeignKey(EvidenceType, on_delete=models.PROTECT)
    issued_on = models.DateField()
    valid_from = models.DateField()
    valid_until = models.DateField(null=True, blank=True)
    reference = models.CharField(max_length=100)
    issuer_name = models.CharField(max_length=150)
    renewal_of = models.ForeignKey(Evidence, null=True, blank=True, on_delete=models.PROTECT, related_name="renewal_submissions")
    previous_submission = models.OneToOneField("self", null=True, blank=True, on_delete=models.PROTECT, related_name="resubmission")
    attachment = models.FileField(upload_to=attachment_path, storage=PrivateEvidenceStorage(),
                                  validators=[validate_attachment], blank=True, max_length=200)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="evidence_submissions")
    submitted_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="evidence_decisions")
    decided_at = models.DateTimeField(null=True, blank=True)
    reason = models.CharField(max_length=500, blank=True, default="")
    approved_evidence = models.OneToOneField(Evidence, null=True, blank=True, on_delete=models.PROTECT, related_name="source_submission")

    class Meta:
        ordering = ["-submitted_at", "-pk"]
        indexes = [models.Index(fields=["status", "employee"], name="ix_submission_queue")]
        constraints = [
            models.CheckConstraint(condition=Q(valid_until__isnull=True) | Q(valid_until__gte=F("valid_from")), name="ck_submission_dates"),
            models.CheckConstraint(condition=(
                Q(status="PENDING", decided_by__isnull=True, decided_at__isnull=True, approved_evidence__isnull=True)
                | Q(status="APPROVED", decided_by__isnull=False, decided_at__isnull=False, approved_evidence__isnull=False)
                | Q(status="RETURNED", decided_by__isnull=False, decided_at__isnull=False, approved_evidence__isnull=True) & ~Q(reason="")
            ), name="ck_submission_decision"),
        ]

    def clean(self):
        super().clean()
        Evidence(evidence_type_id=self.evidence_type_id, issued_on=self.issued_on,
                 valid_from=self.valid_from, valid_until=self.valid_until).clean()
        if isinstance(self.issued_on, date) and self.issued_on > timezone.localdate():
            raise ValidationError({"issued_on": "Ngày cấp / hoàn thành không thể ở tương lai."})
        if self.renewal_of_id and (self.renewal_of.employee_id != self.employee_id or self.renewal_of.evidence_type_id != self.evidence_type_id):
            raise ValidationError("Giấy gia hạn phải cùng nhân viên và loại minh chứng.")

    def __str__(self):
        return f"{self.reference} · {self.get_status_display()}"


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
        OPEN = "OPEN", "Chờ công bố lại"
        CANCELLED = "CANCELLED", "Đã hủy"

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
                        status__in=["PUBLISHED", "OPEN", "CANCELLED"],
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

    @classmethod
    def from_db(cls, db, field_names, values):
        instance = super().from_db(db, field_names, values)
        instance._loaded_break_pair = (instance.__dict__.get("break_start"), instance.__dict__.get("break_end"))
        return instance

    @property
    def break_intervals(self):
        if hasattr(self, "_planned_breaks"):
            return self._planned_breaks
        pair = (self.break_start, self.break_end)
        # Legacy callers can still propose a single pause on an unsaved model.
        if pair != getattr(self, "_loaded_break_pair", pair) or self.pk is None:
            return [pair] if any(pair) else []
        records = list(self.breaks.all())
        if records:
            return [(row.start_at, row.end_at) for row in records]
        return [pair] if any(pair) else []

    def save(self, *args, **kwargs):
        fields = kwargs.get("update_fields")
        writes_breaks = fields is None or bool(set(fields) & {"break_start", "break_end"})
        pair = (self.break_start, self.break_end)
        legacy_changed = pair != getattr(self, "_loaded_break_pair", (None, None))
        planned = getattr(self, "_planned_breaks", None)
        with transaction.atomic(using=kwargs.get("using") or self._state.db):
            super().save(*args, **kwargs)
            if writes_breaks and (planned is not None or legacy_changed):
                intervals = planned if planned is not None else ([pair] if any(pair) else [])
                self.breaks.all().delete()
                ShiftBreak.objects.using(self._state.db).bulk_create([
                    ShiftBreak(shift=self, sequence=i, start_at=start, end_at=end)
                    for i, (start, end) in enumerate(intervals)
                ])
                self._prefetched_objects_cache = {}
        if writes_breaks:
            self._loaded_break_pair = pair

    def refresh_from_db(self, *args, **kwargs):
        super().refresh_from_db(*args, **kwargs)
        self.__dict__.pop("_planned_breaks", None)
        self._loaded_break_pair = (self.break_start, self.break_end)


class ShiftBreak(models.Model):
    shift = models.ForeignKey(Shift, on_delete=models.CASCADE, related_name="breaks")
    sequence = models.PositiveSmallIntegerField()
    start_at = models.DateTimeField()
    end_at = models.DateTimeField()

    class Meta:
        ordering = ["start_at", "sequence"]
        constraints = [
            models.UniqueConstraint(fields=["shift", "sequence"], name="uq_shift_break_sequence"),
            models.CheckConstraint(condition=Q(end_at__gt=F("start_at")), name="ck_shift_break_time"),
        ]


class Assignment(models.Model):
    class State(models.TextChoices):
        ACTIVE = "ACTIVE", "Đã xếp"
        ACTION_REQUIRED = "ACTION_REQUIRED", "Không hợp lệ"
        PENDING = "PENDING", "Chờ công bố lại"
        REMOVED = "REMOVED", "Đã gỡ"

    public_code = models.CharField(max_length=64, unique=True, default="")
    shift = models.ForeignKey(Shift, on_delete=models.PROTECT)
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT)
    state = models.CharField(max_length=16, choices=State.choices, default=State.ACTIVE)
    removed_at = models.DateTimeField(blank=True, null=True)
    swap_available = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["shift", "employee"], condition=Q(removed_at__isnull=True), name="uq_shift_employee_current",
            ),
            models.CheckConstraint(
                condition=Q(state__in=["ACTIVE", "ACTION_REQUIRED", "PENDING"], removed_at__isnull=True)
                | Q(state="REMOVED", removed_at__isnull=False),
                name="ck_assignment_state",
            ),
        ]
        indexes = [models.Index(fields=["employee", "shift"], name="ix_assignment_employee_shift")]


    def save(self, *args, **kwargs):
        if not self.public_code and self.shift_id and self.employee_id:
            base = f"{self.shift.code}-{self.employee.code}"
            code = base
            existing = type(self).objects.using(kwargs.get("using") or self._state.db or "default").exclude(pk=self.pk)
            while existing.filter(public_code=code).exists():
                code = f"{base}-{secrets.token_hex(4).upper()}"
            self.public_code = code
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = {*kwargs["update_fields"], "public_code"}
        super().save(*args, **kwargs)


class ShiftEvent(models.Model):
    class Kind(models.TextChoices):
        PUBLISHED = "PUBLISHED", "Công bố lần đầu"
        BLOCKED = "BLOCKED", "Phân công mất điều kiện"
        RESTORED = "RESTORED", "Đã khôi phục điều kiện"
        REMOVED = "REMOVED", "Đã gỡ người không hợp lệ"
        ASSIGNED = "ASSIGNED", "Đã công bố người thay"
        REDUCED = "REDUCED", "Đã giảm định biên"
        REPUBLISHED = "REPUBLISHED", "Đã công bố cập nhật"
        CANCELLED = "CANCELLED", "Đã hủy ca"

    shift = models.ForeignKey(Shift, on_delete=models.PROTECT, related_name="events")
    assignment = models.ForeignKey(Assignment, null=True, blank=True, on_delete=models.PROTECT)
    kind = models.CharField(max_length=12, choices=Kind.choices)
    occurred_at = models.DateTimeField()
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT)
    reason = models.CharField(max_length=500, blank=True, default="")
    previous_count = models.PositiveSmallIntegerField(null=True, blank=True)
    new_count = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["shift", "-id"], name="ix_shift_event_history")]

    @property
    def automatic(self):
        return self.kind in {self.Kind.BLOCKED, self.Kind.RESTORED}


class SwapRequest(models.Model):
    class Status(models.TextChoices):
        WAITING_PARTNER = "WAITING_PARTNER", "Chờ đối tác"
        PENDING = "PENDING", "Chờ quản lý"
        APPROVED = "APPROVED", "Đã duyệt"
        REJECTED = "REJECTED", "Từ chối"
        DECLINED = "DECLINED", "Đối tác từ chối"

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
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.WAITING_PARTNER)
    partner_responded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="answered_swaps",
    )
    partner_responded_at = models.DateTimeField(null=True, blank=True)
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
                    Q(status__in=["WAITING_PARTNER", "PENDING", "DECLINED"], decided_at__isnull=True, decided_by__isnull=True)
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
            models.CheckConstraint(
                condition=(Q(partner_responded_by__isnull=True, partner_responded_at__isnull=True)
                           | Q(partner_responded_by__isnull=False, partner_responded_at__isnull=False))
                & (Q(status__in=["WAITING_PARTNER", "APPROVED", "REJECTED"])
                   | Q(partner_responded_at__isnull=False)),
                name="ck_swap_partner_response",
            ),
        ]
        indexes = [
            models.Index(fields=["status", "created_at"], name="ix_swap_status_created"),
        ]


class AveragingPeriod(models.Model):
    class Kind(models.TextChoices):
        NORMAL_24W = "NORMAL_24W", "24 tuần"
        NORMAL_6M = "NORMAL_6M", "6 tháng lịch"
        NIGHT_4W = "NIGHT_4W", "4 tuần cho lao động đêm"
        NIGHT_1M = "NIGHT_1M", "1 tháng lịch cho lao động đêm"

    employee = models.ForeignKey(Employee, on_delete=models.PROTECT)
    kind = models.CharField(max_length=12, choices=Kind.choices)
    start_on = models.DateField()
    end_on = models.DateField()
    external_data_complete = models.BooleanField(default=False)
    reference = models.CharField(max_length=150)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(end_on__gte=F("start_on")), name="ck_average_dates"),
            models.UniqueConstraint(fields=["employee", "kind", "start_on"], name="uq_average_period"),
        ]

    def clean(self):
        from datetime import timedelta
        from .legal_rules import calendar_months_after
        super().clean()
        if isinstance(self.start_on, date) and isinstance(self.end_on, date):
            if not 1900 <= self.start_on.year <= 9998:
                raise ValidationError({"start_on": "Ngày bắt đầu nằm ngoài phạm vi tính kỳ bình quân."})
            months = {self.Kind.NORMAL_6M: 6, self.Kind.NIGHT_1M: 1}
            if self.kind in months and self.start_on.day != 1:
                raise ValidationError({"start_on": "Kỳ theo tháng lịch phải bắt đầu ngày 1; dùng kỳ theo tuần nếu cần mốc khác."})
            expected = (calendar_months_after(self.start_on, months[self.kind]) - timedelta(days=1)
                        if self.kind in months else self.start_on + timedelta(days=167 if self.kind == self.Kind.NORMAL_24W else 27))
            if self.end_on != expected:
                raise ValidationError({"end_on": "Ngày kết thúc phải khớp đúng độ dài kỳ đã chọn, tính cả ngày đầu."})


class ExternalWork(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT)
    start_at = models.DateTimeField()
    end_at = models.DateTimeField()
    break_start = models.DateTimeField(null=True, blank=True)
    break_end = models.DateTimeField(null=True, blank=True)
    federal_state = models.CharField(max_length=2, choices=Branch.FEDERAL_STATES)
    restaurant_rest_exception = models.BooleanField(default=False)
    reference = models.CharField(max_length=150)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(end_at__gt=F("start_at")), name="ck_external_time"),
            models.CheckConstraint(condition=Q(break_start__isnull=True, break_end__isnull=True)
                | Q(break_start__isnull=False, break_end__isnull=False, break_start__gt=F("start_at"), break_end__lt=F("end_at"), break_end__gt=F("break_start")), name="ck_external_break"),
        ]
        indexes = [models.Index(fields=["employee", "start_at"], name="ix_external_employee_start")]

    @property
    def break_intervals(self):
        return [(self.break_start, self.break_end)] if self.break_start and self.break_end else []

    def clean(self):
        super().clean()
        Shift(start_at=self.start_at, end_at=self.end_at, break_start=self.break_start, break_end=self.break_end).clean()


class ProtectedRest(models.Model):
    class Kind(models.TextChoices):
        SUNDAY = "SUNDAY", "Nghỉ bù Chủ nhật"
        HOLIDAY = "HOLIDAY", "Nghỉ bù ngày lễ"
        REST12 = "REST12", "Bù nghỉ ít nhất 12 giờ"

    employee = models.ForeignKey(Employee, on_delete=models.PROTECT)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    source_day = models.DateField()
    rest_on = models.DateField()
    start_at = models.DateTimeField()
    end_at = models.DateTimeField()
    reference = models.CharField(max_length=150)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(end_at__gt=F("start_at")), name="ck_protected_rest_time"),
            models.UniqueConstraint(fields=["employee", "kind", "source_day"], name="uq_protected_rest_source"),
        ]

    def clean(self):
        from datetime import timedelta
        from .services import local_midnight_utc
        super().clean()
        if (self.kind not in self.Kind.values or not isinstance(self.start_at, datetime)
                or not isinstance(self.end_at, datetime) or not isinstance(self.source_day, date)
                or not isinstance(self.rest_on, date)):
            return
        if any(not 1900 <= value.year <= 9998 for value in (self.start_at, self.end_at, self.source_day, self.rest_on)):
            raise ValidationError("Mốc nghỉ bù nằm ngoài phạm vi tính lịch.")
        if timezone.is_naive(self.start_at) or timezone.is_naive(self.end_at):
            raise ValidationError("Khoảng nghỉ cần có múi giờ.")
        duration = self.end_at.astimezone(UTC) - self.start_at.astimezone(UTC)
        minimum = 12 if self.kind == self.Kind.REST12 else 35
        if duration < timedelta(hours=minimum):
            raise ValidationError({"end_at": f"Khoảng nghỉ cần ít nhất {minimum} giờ thực tế liên tục."})
        if self.kind != self.Kind.REST12:
            zone = timezone.get_default_timezone()
            if not (self.start_at.astimezone(UTC) <= local_midnight_utc(self.rest_on, zone)
                    and self.end_at.astimezone(UTC) >= local_midnight_utc(self.rest_on + timedelta(days=1), zone)):
                raise ValidationError("Nghỉ bù phải chứa trọn ngày lịch đã chọn và nối liền nghỉ giữa ca.")
        deadline = self.source_day + timedelta(days={self.Kind.SUNDAY: 14, self.Kind.HOLIDAY: 56, self.Kind.REST12: 28}[self.kind])
        if not self.source_day < self.rest_on < deadline:
            raise ValidationError({"rest_on": "Ngày bù phải sau ngày nguồn và nằm trong hạn bù (kể cả ngày nguồn)."})
        if self.kind == self.Kind.SUNDAY and self.source_day.weekday() != 6:
            raise ValidationError({"source_day": "Nguồn nghỉ bù Chủ nhật phải là Chủ nhật."})


class CompensationDebt(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT)
    kind = models.CharField(max_length=10, choices=ProtectedRest.Kind.choices)
    source_key = models.CharField(max_length=100)
    source_day = models.DateField()
    due_at = models.DateTimeField()
    rest = models.ForeignKey(ProtectedRest, null=True, blank=True, on_delete=models.PROTECT)
    status = models.CharField(max_length=10, choices=[("OPEN", "Chờ bù"), ("FULFILLED", "Đã bố trí bù"), ("OVERDUE", "Quá hạn"), ("VOID", "Nguồn làm đã bỏ")])

    class Meta:
        constraints = [models.UniqueConstraint(fields=["employee", "kind", "source_key"], name="uq_compensation_source")]

    def get_status_display(self):
        status = "OVERDUE" if self.status == "OPEN" and self.due_at <= timezone.now() else self.status
        return {"OPEN": "Chờ bù", "FULFILLED": "Đã bố trí bù", "OVERDUE": "Quá hạn", "VOID": "Nguồn làm đã bỏ"}[status]


class OpenShiftClaim(models.Model):
    shift = models.ForeignKey(Shift, on_delete=models.PROTECT)
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, default="PENDING", choices=[("PENDING", "Chờ quản lý"), ("APPROVED", "Đã nhận"), ("REJECTED", "Đã từ chối")])
    reason = models.CharField(max_length=500, blank=True, default="")
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["shift", "employee"], condition=Q(status="PENDING"), name="uq_open_claim_pending"),
            models.CheckConstraint(condition=Q(status="PENDING", decided_at__isnull=True, decided_by__isnull=True)
                                   | Q(status__in=["APPROVED", "REJECTED"], decided_at__isnull=False, decided_by__isnull=False), name="ck_open_claim_decision"),
            models.CheckConstraint(condition=~Q(status="REJECTED") | ~Q(reason=""), name="ck_open_claim_reason"),
        ]


class LeaveRequest(models.Model):
    """Đơn xin nghỉ ca của nhân viên, cần quản lý chi nhánh duyệt."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Chờ quản lý duyệt"
        APPROVED = "APPROVED", "Đã duyệt"
        REJECTED = "REJECTED", "Đã từ chối"
        CANCELLED = "CANCELLED", "Đã hủy"

    assignment = models.ForeignKey(Assignment, on_delete=models.PROTECT, related_name="leave_requests")
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="leave_requests")
    reason = models.CharField(max_length=500)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="decided_leave_requests",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_reason = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["assignment"], condition=Q(status="PENDING"), name="uq_leave_request_pending"),
            models.CheckConstraint(
                condition=Q(status="PENDING", decided_at__isnull=True, decided_by__isnull=True)
                | Q(status__in=["APPROVED", "REJECTED", "CANCELLED"], decided_at__isnull=False, decided_by__isnull=False),
                name="ck_leave_request_decision",
            ),
            models.CheckConstraint(condition=~Q(status="REJECTED") | ~Q(decision_reason=""), name="ck_leave_request_reject_reason"),
        ]


class ShiftBatchReceipt(models.Model):
    """Biên nhận giữ nguyên ngay cả khi các ca nháp đã được sửa hoặc xóa."""

    nonce = models.CharField(max_length=32, primary_key=True, serialize=False)
    request_digest = models.CharField(max_length=64)
    shift_codes = models.TextField()


class ScheduleGate(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(id=1), name="ck_schedule_gate_singleton"),
        ]
