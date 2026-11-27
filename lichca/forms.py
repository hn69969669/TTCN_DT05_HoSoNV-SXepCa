from datetime import date, timedelta

from django import forms
from django.utils import timezone

from .access import employees_at, managed_branches
from .models import (
    DRAFT_SCHEDULE_FIELDS, EMPLOYEE_PROFILE_FIELDS, EVIDENCE_DETAILS_FIELDS, SHIFT_TIME_FIELDS,
    Assignment, Branch, Employee, Evidence, Shift,
)
from .state_tokens import employee_edit_token, evidence_edit_token, shift_edit_token, sunday_edit_token


WEEK = timedelta(weeks=1)


class EmployeeForm(forms.ModelForm):
    expected_state = forms.CharField(
        label="Dữ liệu đối chiếu", widget=forms.HiddenInput,
        error_messages={"required": "Biểu mẫu thiếu thông tin đối chiếu. Hãy tải lại trước khi lưu."},
    )
    workplaces = forms.ModelMultipleChoiceField(
        label="Chi nhánh được nhận ca", queryset=Branch.objects.order_by("code"), required=False,
        widget=forms.CheckboxSelectMultiple, help_text="Chi nhánh chính luôn được thêm vào danh sách này.",
    )

    class Meta:
        model = Employee
        fields = ("code", *EMPLOYEE_PROFILE_FIELDS, "workplaces")
        labels = {
            "code": "Mã nhân viên", "display_name": "Họ tên", "home_branch": "Chi nhánh chính",
            "started_on": "Ngày vào làm", "active": "Đang hoạt động",
        }
        widgets = {"started_on": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})}
        error_messages = {"code": {"unique": "Mã nhân viên này đã được sử dụng."}}

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["home_branch"].queryset = managed_branches(actor).order_by("code")
        if self.instance.pk is not None:
            self.fields["code"].disabled = True
            self.initial["workplaces"] = list(self.instance.employeebranch_set.values_list("branch_id", flat=True))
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
        }
        widgets = {
            name: forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
            for name in ("issued_on", "valid_from", "valid_until")
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        type_field = self.fields["evidence_type"]
        type_field.queryset = type_field.queryset.order_by("category", "code")
        self.fields["reference"].disabled = self.instance.pk is not None
        if self.instance.pk is not None:
            self.initial["expected_state"] = evidence_edit_token(self.instance)
        else:
            self.fields.pop("expected_state")


class ShiftScheduleForm(forms.ModelForm):
    required_count = forms.IntegerField(label="Số người cần", min_value=1, max_value=32767)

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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            return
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


class ShiftCreateForm(ShiftScheduleForm):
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
        self.fields["branch"].queryset = managed_branches(actor).order_by("code")
        position_field = self.fields["position"]
        position_field.queryset = position_field.queryset.order_by("code")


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
        self.initial["expected_state"] = sunday_edit_token(employee.pk, year, records)
        baseline = {record.sunday_date: record.worked_elsewhere for record in records}
        first_day = date(year, 1, 1)
        first_sunday = first_day + timedelta(days=(6 - first_day.weekday()) % 7)
        self.day_fields = {}
        day = first_sunday
        while day.year == year:
            field = "day_" + day.strftime("%Y%m%d")
            self.day_fields[field] = day
            self.fields[field] = forms.ChoiceField(
                label=day.strftime("%d/%m/%Y"),
                choices=[("unknown", "Chưa có thông tin"), ("off", "Không làm ngoài ứng dụng"),
                         ("worked", "Có làm ngoài ứng dụng")],
                initial="worked" if baseline.get(day) else ("off" if day in baseline else "unknown"),
            )
            day += timedelta(days=7)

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
