from django import forms
from django.db.models import Q

from .models import Employee, Evidence, EvidenceSubmission, EvidenceType
from .profile_services import contact_token, review_token, submission_token


class ContactForm(forms.ModelForm):
    expected_state = forms.CharField(widget=forms.HiddenInput)

    class Meta:
        model = Employee
        fields = ("phone", "contact_email")
        labels = {"phone": "Số điện thoại", "contact_email": "Email liên hệ"}
        widgets = {"phone": forms.TextInput(attrs={"type": "tel", "autocomplete": "tel"}),
                   "contact_email": forms.EmailInput(attrs={"autocomplete": "email"})}
        help_texts = {"contact_email": "Email này dùng để liên hệ và tách riêng với tài khoản đăng nhập."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial["expected_state"] = contact_token(self.instance)


class EvidenceSubmissionForm(forms.ModelForm):
    expected_state = forms.CharField(widget=forms.HiddenInput)

    class Meta:
        model = EvidenceSubmission
        fields = ("evidence_type", "reference", "issued_on", "valid_from", "valid_until", "issuer_name", "attachment")
        labels = {"evidence_type": "Loại giấy tờ / khóa đào tạo", "reference": "Mã tham chiếu",
                  "issued_on": "Ngày cấp / hoàn thành hoặc hướng dẫn", "valid_from": "Hiệu lực từ",
                  "valid_until": "Hết hạn (nếu loại yêu cầu)", "issuer_name": "Đơn vị cấp / tổ chức đào tạo",
                  "attachment": "Ảnh hoặc PDF (tùy chọn)"}
        widgets = {name: forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
                   for name in ("issued_on", "valid_from", "valid_until")}
        help_texts = {"attachment": "JPG, PNG hoặc PDF, tối đa 5 MB. Có thể gửi chỉ bằng dữ liệu đã gõ; người duyệt đối chiếu bản giấy tại chi nhánh.",
                      "reference": "Gia hạn dùng mã mới để giữ nguyên hồ sơ cũ.",
                      "valid_until": "IfSG hướng dẫn lại vẫn được kiểm tối đa 24 tháng theo quy tắc hiện hành."}

    def __init__(self, *args, employee, renewal=None, previous=None, category=None, **kwargs):
        kwargs["instance"] = EvidenceSubmission(employee=employee, renewal_of=renewal)
        super().__init__(*args, **kwargs)
        queryset = EvidenceType.objects.filter(active=True).filter(
            Q(branch__isnull=True) | Q(branch__in=employee.employeebranch_set.values("branch_id"))
        ).order_by("category", "code")
        if category in EvidenceType.Category.values:
            filtered = queryset.filter(category=category)
            # Older profile links requested DOCUMENT even with an all-training catalog.
            if category != EvidenceType.Category.DOCUMENT or filtered.exists():
                queryset = filtered
        self.fields["evidence_type"].queryset = queryset
        if previous is not None:
            self.initial.update({field: getattr(previous, field) for field in self.Meta.fields if field != "attachment"})
            self.initial["evidence_type"] = previous.evidence_type_id
        elif renewal is not None:
            self.initial["evidence_type"] = renewal.evidence_type_id
            self.initial["issuer_name"] = renewal.issuer_name
        self.initial["expected_state"] = submission_token(employee, renewal_of=renewal.pk if renewal else None,
                                                         previous_submission=previous.pk if previous else None)
        self.fields["attachment"].widget.attrs["accept"] = ".jpg,.jpeg,.png,.pdf"
        self.type_metadata = {str(row.pk): {"code": row.code, "category": row.category, "expiry_required": row.expiry_required}
                              for row in queryset}


class EvidenceDecisionForm(forms.Form):
    expected_state = forms.CharField(widget=forms.HiddenInput)
    action = forms.ChoiceField(choices=[("approve", "Xác nhận hồ sơ"), ("return", "Trả lại để sửa")])
    issuer_kind = forms.ChoiceField(label="Xác nhận loại đơn vị cấp / hướng dẫn", required=False,
                                    choices=[("", "Chọn khi áp dụng"), *Evidence.IssuerKind.choices])
    participation_documented = forms.BooleanField(label="Đã đối chiếu hồ sơ tham gia hướng dẫn lại IfSG", required=False)
    reason = forms.CharField(label="Lý do trả lại", max_length=500, required=False,
                            help_text="Bắt buộc khi trả lại để sửa; có thể bỏ trống khi xác nhận hồ sơ.",
                            widget=forms.Textarea(attrs={"rows": 3}))

    def __init__(self, *args, submission, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial["expected_state"] = review_token(submission)

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("action") == "return" and not cleaned.get("reason"):
            self.add_error("reason", "Hãy ghi lý do trả lại để nhân viên sửa.")
        return cleaned
