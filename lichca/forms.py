from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from django import forms
from django.db.models import Q
from django.utils import timezone

from .access import employees_at, hr_branches, managed_branches
from .legal_rules import sundays_in_employment_year
from .models import (
    DRAFT_SCHEDULE_FIELDS, EMPLOYEE_PROFILE_FIELDS, EVIDENCE_DETAILS_FIELDS, SHIFT_TIME_FIELDS,
    Assignment, Branch, Employee, Evidence, Position, Shift,
)
from .state_tokens import employee_edit_token, evidence_edit_token, shift_create_token, shift_edit_token, sunday_edit_token


WEEK = timedelta(weeks=1)


def resolve_branch_time(day, clock, fold):
    naive = datetime.combine(day, clock)
    zone = timezone.get_default_timezone()
    candidates = [naive.replace(tzinfo=zone, fold=value) for value in (0, 1)]
    candidates = [value for value in candidates
                  if value.astimezone(UTC).astimezone(zone).replace(tzinfo=None) == naive]
    if not candidates:
        raise forms.ValidationError("Giờ này không tồn tại do đổi giờ tại Berlin. Hãy chọn giờ khác.")
    if len({value.utcoffset() for value in candidates}) > 1 and fold not in {"0", "1"}:
        raise forms.ValidationError("Giờ này xuất hiện hai lần. Hãy chọn lần đầu hoặc lần sau trong Tùy chọn ngày và đổi giờ.")
    return naive.replace(tzinfo=zone, fold=int(fold or 0)).astimezone(UTC)


def break_start_choices(shift, original=()):
    start, end = shift.start_at.astimezone(UTC), shift.end_at.astimezone(UTC)
    instants = {value[0].astimezone(UTC) for value in original}
    cursor = start + timedelta(minutes=15)
    # A dropdown stays bounded even for imported schedules spanning many days.
    while cursor < end and len(instants) < 1000:
        instants.add(cursor)
        cursor += timedelta(minutes=15)
    first_day = timezone.localtime(start).date()
    choices = [("", "Chọn giờ bắt đầu nghỉ")]
    for value in sorted(instants):
        local = timezone.localtime(value)
        label = local.strftime("%H:%M")
        if local.second or local.microsecond:
            label = local.time().isoformat()
        if local.date() != first_day:
            label += " · " + local.strftime("%d/%m")
        label += " UTC" + local.strftime("%z")[:3] + ":" + local.strftime("%z")[3:]
        choices.append((value.isoformat(), label))
    return choices


class ShiftBreakForm(forms.Form):
    start = forms.ChoiceField(label="Bắt đầu nghỉ")
    duration = forms.ChoiceField(label="Thời gian nghỉ", choices=[
        ("15", "15 phút"), ("30", "30 phút"), ("45", "45 phút"), ("60", "60 phút"), ("custom", "Tùy chỉnh"),
    ])
    custom_minutes = forms.DecimalField(label="Số phút tùy chỉnh", required=False, min_value=Decimal("0.000001"),
                                       max_value=Decimal("5256000"), decimal_places=6)

    def __init__(self, *args, shift, original=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.original = original
        duration = self.data.get(self.add_prefix("duration")) if self.is_bound else self.initial.get("duration")
        if self.is_bound and duration != "custom":
            self.fields["custom_minutes"].disabled = True
        self.fields["start"].choices = break_start_choices(shift, [original] if original else [])
        value = self.data.get(self.add_prefix("start")) if self.is_bound else self.initial.get("start")
        if value and value not in dict(self.fields["start"].choices):
            try:
                instant = datetime.fromisoformat(value)
                if timezone.is_aware(instant):
                    self.fields["start"].choices = [*self.fields["start"].choices,
                                                    (value, timezone.localtime(instant).strftime("%H:%M · %d/%m/%Y"))]
            except (ValueError, OverflowError):
                pass
        if original:
            self.fields["duration"].choices = [*self.fields["duration"].choices, ("stored", "Giữ thời lượng đã lưu")]

    def clean(self):
        cleaned = super().clean()
        start, duration = cleaned.get("start"), cleaned.get("duration")
        if not start or not duration:
            return cleaned
        start = datetime.fromisoformat(start)
        if duration == "stored" and self.original:
            delta = self.original[1].astimezone(UTC) - self.original[0].astimezone(UTC)
        elif duration == "custom":
            if cleaned.get("custom_minutes") is None:
                self.add_error("custom_minutes", "Hãy nhập số phút nghỉ.")
                return cleaned
            delta = timedelta(microseconds=int(cleaned["custom_minutes"] * 60_000_000))
        else:
            delta = timedelta(minutes=int(duration))
        try:
            cleaned["interval"] = (start, start + delta)
        except OverflowError:
            self.add_error("custom_minutes", "Khoảng nghỉ nằm ngoài phạm vi lịch.")
        return cleaned


class BaseShiftBreakFormSet(forms.BaseFormSet):
    def __init__(self, *args, shift, original=(), **kwargs):
        self.shift, self.original = shift, original
        super().__init__(*args, **kwargs)

    def get_form_kwargs(self, index):
        return {"shift": self.shift, "original": self.original[index] if index is not None and index < len(self.original) else ()}

    def clean(self):
        super().clean()
        if any(self.errors):
            return
        intervals = []
        for row in self.forms:
            if row.cleaned_data.get("DELETE") or not row.cleaned_data.get("interval"):
                continue
            start, end = row.cleaned_data["interval"]
            if not self.shift.start_at.astimezone(UTC) <= start < end <= self.shift.end_at.astimezone(UTC):
                row.add_error("start", "Khoảng nghỉ phải nằm trong ca.")
            intervals.append((start, end, row))
        intervals.sort(key=lambda item: item[0])
        for before, after in zip(intervals, intervals[1:]):
            if after[0] < before[1]:
                after[2].add_error("start", "Khoảng nghỉ này chồng lên lần nghỉ trước.")
        total = sum((end - start for start, end, _ in intervals), timedelta())
        if total >= self.shift.end_at.astimezone(UTC) - self.shift.start_at.astimezone(UTC):
            raise forms.ValidationError("Ca phải có thời gian làm việc.")

    @property
    def intervals(self):
        return [row.cleaned_data["interval"] for row in self.forms
                if row.cleaned_data.get("interval") and not row.cleaned_data.get("DELETE")]


ShiftBreakFormSet = forms.formset_factory(ShiftBreakForm, formset=BaseShiftBreakFormSet, extra=0, can_delete=True)


class EmployeeForm(forms.ModelForm):
    expected_state = forms.CharField(
        label="Dữ liệu đối chiếu", widget=forms.HiddenInput,
        error_messages={"required": "Biểu mẫu thiếu thông tin đối chiếu. Hãy tải lại trước khi lưu."},
    )
    workplaces = forms.ModelMultipleChoiceField(
        label="Chi nhánh được nhận ca", queryset=Branch.objects.order_by("code"), required=False,
        widget=forms.CheckboxSelectMultiple, help_text="Chi nhánh chính luôn được thêm vào danh sách này.",
    )
    positions = forms.ModelMultipleChoiceField(
        label="Vị trí công việc đảm nhận", queryset=Position.objects.order_by("code"), required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text="Ca phải thuộc vị trí đã chọn và đủ chứng từ. Nếu đã chọn, hãy giữ ít nhất một vị trí hoặc chọn vị trí thay thế.",
    )

    class Meta:
        model = Employee
        fields = ("code", *EMPLOYEE_PROFILE_FIELDS, "workplaces", "positions")
        labels = {
            "code": "Mã nhân viên", "display_name": "Họ tên", "home_branch": "Chi nhánh chính",
            "started_on": "Ngày vào làm", "active": "Đang hoạt động",
            "first_food_activity_on": "Ngày lần đầu làm công việc thực phẩm theo IfSG §43",
            "date_of_birth": "Ngày sinh đã xác minh", "night_worker": "Lao động đêm / luân phiên ca đêm",
            "food_qualification_reference": "Căn cứ bằng nghề tương đương LMHV §4(2)",
            "tariff_reference": "Căn cứ hợp đồng áp dụng thỏa ước quỹ Chủ nhật",
            "minor_evening_from": "Kỳ đã kiểm lịch học, từ ngày", "minor_evening_until": "Đến hết ngày",
            "minor_evening_reference": "Căn cứ không có học nghề trước 09:00 hôm sau (cho 16–17 tuổi làm tới 22:00)",
        }
        widgets = {name: forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
                   for name in ("started_on", "first_food_activity_on", "date_of_birth", "minor_evening_from", "minor_evening_until")}
        help_texts = {"first_food_activity_on": "Có thể ở nơi làm việc trước. Chỉ nhập khi đã xác minh; để trống nếu chưa biết, không tự lấy ngày vào làm hiện tại."}
        error_messages = {"code": {"unique": "Mã nhân viên này đã được sử dụng."}}

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["date_of_birth"].required = True
        self.fields["home_branch"].queryset = hr_branches(actor).order_by("code")
        if self.instance.pk is not None:
            self.fields["code"].disabled = True
            self.initial["workplaces"] = list(self.instance.employeebranch_set.values_list("branch_id", flat=True))
            self.initial["positions"] = list(self.instance.employee_positions.values_list("position_id", flat=True))
            self.initial["expected_state"] = employee_edit_token(self.instance, self.initial["workplaces"])
        else:
            self.fields.pop("expected_state")


class EvidenceForm(forms.ModelForm):
    expected_state = forms.CharField(
        label="Dữ liệu đối chiếu", widget=forms.HiddenInput,
        error_messages={"required": "Biểu mẫu thiếu thông tin đối chiếu. Hãy tải lại trước khi lưu."},
    )

    class Meta:
        model = Evidence
        fields = (*EVIDENCE_DETAILS_FIELDS, "reference")
        labels = {
            "evidence_type": "Loại minh chứng", "issued_on": "Ngày cấp", "valid_from": "Hiệu lực từ",
            "valid_until": "Hết hạn", "reference": "Mã chứng từ",
            "issuer_kind": "Loại đơn vị cấp / tổ chức hướng dẫn", "issuer_name": "Tên đơn vị cấp / tổ chức hướng dẫn",
            "participation_documented": "Có hồ sơ ghi nhận tham gia hướng dẫn lại IfSG",
        }
        help_texts = {
            "issued_on": "Với IfSG: ngày cấp chứng nhận ban đầu hoặc ngày thực hiện hướng dẫn lại. Không dùng ngày nhập dữ liệu.",
            "valid_until": "IFSG_NHAC được kiểm tối đa 24 tháng từ ngày hướng dẫn, kể cả khi nhập hạn xa hơn.",
            "issuer_name": "Ghi theo minh chứng đã kiểm. Phần mềm không tự xác thực đơn vị cấp.",
            "participation_documented": "Đã kiểm hồ sơ ghi nhận tham gia và lưu tại cơ sở. Không đánh dấu khi chưa có căn cứ.",
        }
        widgets = {
            name: forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
            for name in ("issued_on", "valid_from", "valid_until")
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        type_field = self.fields["evidence_type"]
        type_field.queryset = type_field.queryset.filter(Q(active=True) | Q(pk=self.instance.evidence_type_id)).order_by("category", "code")
        self.fields["reference"].disabled = self.instance.pk is not None
        if self.instance.pk is not None:
            self.initial["expected_state"] = evidence_edit_token(self.instance)
        else:
            self.fields.pop("expected_state")
        self.type_metadata = {str(row.pk): {"code": row.code, "expiry_required": row.expiry_required}
                              for row in type_field.queryset}


class ShiftScheduleForm(forms.ModelForm):
    required_count = forms.IntegerField(label="Số người cần", min_value=1, max_value=32767, initial=1)
    day = forms.DateField(label="Ngày làm", required=False, widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    start_time = forms.TimeField(label="Giờ vào", required=False, widget=forms.TimeInput(attrs={"type": "time", "step": "any"}))
    end_time = forms.TimeField(label="Giờ ra", required=False, widget=forms.TimeInput(attrs={"type": "time", "step": "any"}))
    end_day = forms.DateField(label="Ngày kết thúc riêng", required=False, widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    start_fold = forms.ChoiceField(label="Lần xuất hiện của giờ vào", required=False,
                                  choices=[("", "Tự xác định"), ("0", "Lần đầu"), ("1", "Lần sau")])
    end_fold = forms.ChoiceField(label="Lần xuất hiện của giờ ra", required=False,
                                choices=[("", "Tự xác định"), ("0", "Lần đầu"), ("1", "Lần sau")])

    class Meta:
        model = Shift
        fields = DRAFT_SCHEDULE_FIELDS
        labels = {
            "start_at": "Bắt đầu ca",
            "end_at": "Kết thúc ca",
            "break_start": "Bắt đầu nghỉ",
            "break_end": "Kết thúc nghỉ",
        }
        widgets = {
            field: forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"})
            for field in SHIFT_TIME_FIELDS
        }
        error_messages = {
            field: {
                "ambiguous_timezone": "Giờ này bị lặp hoặc không tồn tại tại Europe/Berlin. Hãy chọn giờ khác.",
            }
            for field in SHIFT_TIME_FIELDS
        }
        help_texts = {
            "break_start": "Có thể bố trí nhiều lần nghỉ, mỗi lần ít nhất 15 phút; trên 6 giờ làm cần tổng nghỉ 30 phút, trên 9 giờ cần 45 phút.",
            "break_end": "Mỗi đoạn làm liên tục tối đa 6 giờ. Khi phân công và công bố, hệ thống kiểm tổng giờ, kỳ bình quân và nghỉ giữa ca theo từng nhân viên.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.compact = not self.is_bound or "day" in self.data
        if self.compact:
            for field in SHIFT_TIME_FIELDS:
                self.fields[field].required = False
        self.initial.setdefault("day", timezone.localdate())
        if not self.instance.pk:
            for name in ("start_time", "end_time"):
                clock = self.initial.get(name)
                if clock is not None and getattr(clock, "microsecond", 0):
                    self.fields[name].widget = forms.TextInput()
                    self.initial[name] = clock.isoformat()
            return
        start, end = timezone.localtime(self.instance.start_at), timezone.localtime(self.instance.end_at)
        self.initial.update(day=start.date(), start_time=start.time(), end_time=end.time(),
                            start_fold=str(start.fold), end_fold=str(end.fold))
        for name, instant in (("start_time", start), ("end_time", end)):
            if instant.microsecond:
                self.fields[name].widget = forms.TextInput()
                self.initial[name] = instant.time().isoformat()
        if end.date() != start.date() + timedelta(days=end.time() <= start.time()):
            self.initial["end_day"] = end.date()
        for field in SHIFT_TIME_FIELDS:
            value = self.initial.get(field)
            if value is None:
                continue
            local = timezone.localtime(value)
            other_fold = local.replace(fold=1 - local.fold)
            has_two_offsets = local.utcoffset() != other_fold.utcoffset()
            form_field = self.fields[field]
            if has_two_offsets or local.microsecond:
                form_field.widget = forms.TextInput()
            elif local.second:
                form_field.widget.attrs["step"] = "1"
            if has_two_offsets:
                form_field.help_text = "Giờ này bị lặp. Hãy giữ độ lệch UTC hoặc chọn giờ khác."
                self.initial[field] = local.isoformat()
            elif local.second or local.microsecond:
                self.initial[field] = local.replace(tzinfo=None).isoformat()

    def clean(self):
        cleaned = super().clean()
        if not self.compact:
            for name in ("day", "start_time", "end_time", "end_day", "start_fold", "end_fold"):
                cleaned.pop(name, None)
            return cleaned
        cleaned["break_start"] = cleaned["break_end"] = None
        for name in ("day", "start_time", "end_time"):
            if not cleaned.get(name) and name not in self.errors:
                self.add_error(name, "Hãy nhập thông tin này.")
        if all(cleaned.get(name) is not None for name in ("day", "start_time", "end_time")):
            day, start, end = cleaned["day"], cleaned["start_time"], cleaned["end_time"]
            try:
                end_day = cleaned.get("end_day") or (day + timedelta(days=end <= start))
                for field, clock, on_day in (("start", start, day), ("end", end, end_day)):
                    try:
                        cleaned[field + "_at"] = resolve_branch_time(on_day, clock, cleaned.get(field + "_fold"))
                    except forms.ValidationError as error:
                        self.add_error(field + "_time", error)
                if cleaned.get("start_at") and cleaned.get("end_at") and cleaned["end_at"] <= cleaned["start_at"]:
                    self.add_error("end_time", "Giờ ra phải sau giờ vào. Hãy kiểm tra ngày kết thúc.")
            except OverflowError:
                self.add_error("day", "Ngày kết thúc nằm ngoài phạm vi lịch.")
        for name in ("day", "start_time", "end_time", "end_day", "start_fold", "end_fold"):
            cleaned.pop(name, None)
        return cleaned


class ShiftCreateForm(ShiftScheduleForm):
    creation_key = forms.CharField(required=False, widget=forms.HiddenInput)
    class Meta(ShiftScheduleForm.Meta):
        fields = ("code", "branch", "position", *DRAFT_SCHEDULE_FIELDS)
        labels = ShiftScheduleForm.Meta.labels | {
            "code": "Mã ca",
            "branch": "Chi nhánh",
            "position": "Vị trí",
        }
        error_messages = ShiftScheduleForm.Meta.error_messages | {"code": {"unique": "Mã ca này đã được sử dụng."}}

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial.setdefault("creation_key", shift_create_token(actor))
        self.fields["branch"].queryset = managed_branches(actor).order_by("code")
        position_field = self.fields["position"]
        position_field.queryset = position_field.queryset.order_by("code")
        self.fields["code"].required = False
        self.fields["code"].help_text = "Để trống để ứng dụng tạo mã."
        for name in ("branch", "position"):
            choices = self.fields[name].queryset
            if choices.count() == 1:
                self.initial.setdefault(name, choices.first().pk)


class ShiftEditForm(ShiftScheduleForm):
    expected_state = forms.CharField(
        widget=forms.HiddenInput,
        error_messages={"required": "Biểu mẫu thiếu thông tin đối chiếu. Hãy tải lại trước khi lưu."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial["expected_state"] = shift_edit_token(self.instance)


class SundayYearForm(forms.Form):
    year = forms.IntegerField(label="Năm", min_value=1900, max_value=9998)


class SundayBaselineForm(forms.Form):
    year = forms.IntegerField(min_value=1900, max_value=9998, widget=forms.HiddenInput)
    expected_state = forms.CharField(widget=forms.HiddenInput)

    def __init__(self, *args, employee, year, records, **kwargs):
        super().__init__(*args, **kwargs)
        records = list(records)
        self.initial["year"] = year
        self.initial["expected_state"] = sunday_edit_token(employee, year, records)
        baseline = {record.sunday_date: record.worked_elsewhere for record in records}
        days, self.required_sundays_off = sundays_in_employment_year(employee.started_on, year)
        self.known_count = sum(day in baseline for day in days)
        self.day_fields = {}
        for day in days:
            field = "day_" + day.strftime("%Y%m%d")
            self.day_fields[field] = day
            self.fields[field] = forms.ChoiceField(
                label=day.strftime("%d/%m/%Y"),
                choices=[("unknown", "Chưa có thông tin"), ("off", "Không làm ngoài ứng dụng"),
                         ("worked", "Có làm ngoài ứng dụng")],
                initial="worked" if baseline.get(day) else ("off" if day in baseline else "unknown"),
            )

    @property
    def months(self):
        groups = {}
        for name, day in self.day_fields.items():
            groups.setdefault(day.month, []).append(self[name])
        return groups.items()

    def clean(self):
        cleaned = super().clean()
        days = {}
        for field, day in self.day_fields.items():
            value = cleaned.pop(field, "unknown")
            days[day] = {"unknown": None, "off": False, "worked": True}.get(value)
        cleaned["days"] = days
        return cleaned


class AssignmentForm(forms.Form):
    employee = forms.CharField(
        label="Nhân viên",
        max_length=Employee._meta.get_field("code").max_length,
        widget=forms.Select,
        error_messages={"required": "Hãy chọn nhân viên cần phân công."},
    )

    def __init__(self, *args, branch_id, **kwargs):
        super().__init__(*args, **kwargs)
        candidates = employees_at(branch_id).filter(active=True).order_by("code")
        # The service checks the submitted code against current eligibility under the lock.
        self.fields["employee"].widget.choices = [
            ("", "Chọn nhân viên"),
            *((employee.code, str(employee)) for employee in candidates),
        ]


class RemoveAssignmentForm(forms.Form):
    assignment = forms.IntegerField(
        min_value=1, max_value=2**63 - 1, widget=forms.HiddenInput,
        error_messages={"required": "Hãy chọn phân công cần bỏ.", "invalid": "Mã phân công không hợp lệ."},
    )


class ShiftAdjustmentForm(forms.Form):
    action = forms.ChoiceField(choices=[("remove", "Gỡ"), ("reduce", "Giảm định biên"), ("cancel", "Hủy ca")])
    expected_state = forms.CharField()
    assignment = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    required_count = forms.IntegerField(label="Số người cần mới", min_value=1, max_value=32767, required=False)
    reason = forms.CharField(label="Lý do", max_length=500, required=False)


class ScheduleWeekForm(forms.Form):
    tuan = forms.DateField(
        label="Ngày trong tuần",
        required=False,
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        error_messages={"invalid": "Hãy chọn ngày hợp lệ theo định dạng YYYY-MM-DD."},
    )

    def clean_tuan(self):
        day = self.cleaned_data["tuan"]
        if day is None:
            return None
        monday = day - timedelta(days=day.weekday())
        if monday == date.min or monday > date.max - WEEK:
            raise forms.ValidationError("Tuần này nằm ngoài phạm vi ngày của lịch.")
        return monday


class BranchScheduleForm(ScheduleWeekForm):
    chi_nhanh = forms.ModelChoiceField(
        label="Chi nhánh", queryset=Branch.objects.none(), to_field_name="code", required=False,
        empty_label="Tất cả chi nhánh được giao",
        error_messages={"invalid_choice": "Hãy chọn một chi nhánh được giao."},
    )
    field_order = ("chi_nhanh", "tuan")

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["chi_nhanh"].queryset = managed_branches(actor).order_by("code")


class SwapRequestForm(forms.Form):
    assignment_a = forms.ModelChoiceField(
        label="Ca của bạn muốn đổi",
        queryset=Assignment.objects.none(),
        to_field_name="public_code",
        empty_label="Chọn phân công đã công bố",
        error_messages={
            "required": "Hãy chọn ca của bạn muốn đổi.",
            "invalid_choice": "Phân công này không hợp lệ hoặc chưa sẵn sàng để đổi.",
        },
    )
    assignment_b_code = forms.CharField(
        label="Mã phân công đối tác",
        max_length=Assignment._meta.get_field("public_code").max_length,
        widget=forms.TextInput(attrs={"placeholder": "VD: CA03-NV04"}),
        help_text="Công thức mã: MÃ_CA-MÃ_NV (ví dụ: CA03-NV04).",
        error_messages={"required": "Hãy nhập mã phân công của đồng nghiệp."},
    )

    def __init__(self, *args, employee, **kwargs):
        super().__init__(*args, **kwargs)
        now = timezone.now()
        self.fields["assignment_a"].queryset = Assignment.objects.filter(
            employee=employee,
            state=Assignment.State.ACTIVE, removed_at__isnull=True,
            shift__status=Shift.Status.PUBLISHED,
            shift__start_at__gt=now,
        ).select_related("shift", "shift__branch", "shift__position").order_by("shift__start_at", "shift__code")
        self.fields["assignment_a"].label_from_instance = (
            lambda obj: f"{obj.shift.code} · {timezone.localtime(obj.shift.start_at):%d/%m/%Y %H:%M}"
        )

    def clean_assignment_b_code(self):
        return self.cleaned_data["assignment_b_code"].strip()


class SwapRejectForm(forms.Form):
    reason = forms.CharField(
        label="Lý do từ chối",
        max_length=500,
        error_messages={"required": "Vui lòng nhập lý do từ chối."},
    )

    def clean_reason(self):
        reason = self.cleaned_data["reason"].strip()
        if not reason:
            raise forms.ValidationError("Vui lòng nhập lý do từ chối.")
        return reason
