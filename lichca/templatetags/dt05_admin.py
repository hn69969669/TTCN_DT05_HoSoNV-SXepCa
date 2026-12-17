from urllib.parse import urlencode

from django import template
from django.contrib import admin
from django.contrib.admin.templatetags.admin_list import result_list
from django.db.models import Count, Model, Q
from django.urls import reverse
from django.utils.html import format_html

from lichca import models

register = template.Library()

# Presentation only: input always comes from AdminSite's permission-filtered app list.
GROUPS = (
    ("people", "Nhân sự & hồ sơ", "Hồ sơ nhân viên, minh chứng và phạm vi làm việc.",
     ("Employee", "EmployeeBranch", "Evidence", "EvidenceSubmission")),
    ("schedule", "Ca làm việc", "Ca, phân công, đổi ca và lịch sử điều chỉnh.",
     ("Shift", "Assignment", "SwapRequest", "OpenShiftClaim", "ShiftBreak", "ShiftEvent")),
    ("clock", "Giờ làm & nghỉ bù", "Thời gian làm việc, kỳ bình quân và lịch nghỉ bù.",
     ("ExternalWork", "SundayBaseline", "AveragingPeriod", "CompensationDebt", "ProtectedRest")),
    ("catalog", "Danh mục & cấu hình", "Chi nhánh, vị trí và các điều kiện xếp ca.",
     ("Branch", "Position", "EvidenceType", "PositionRequirement", "ManagerBranch", "ScheduleGate")),
)

LABELS = {
    "Branch": "Chi nhánh", "Position": "Vị trí công việc",
    "ManagerBranch": "Quyền theo chi nhánh", "Employee": "Nhân viên",
    "EmployeeBranch": "Chi nhánh làm việc", "EvidenceType": "Loại minh chứng",
    "PositionRequirement": "Yêu cầu theo vị trí", "Evidence": "Minh chứng hồ sơ",
    "EvidenceSubmission": "Đề nghị cập nhật hồ sơ", "SundayBaseline": "Lịch Chủ nhật bên ngoài",
    "Shift": "Ca làm việc", "Assignment": "Phân công", "ShiftBreak": "Nghỉ trong ca",
    "ShiftEvent": "Lịch sử điều chỉnh ca", "SwapRequest": "Đơn đổi ca",
    "ScheduleGate": "Khóa điều phối lịch",
    "AveragingPeriod": "Kỳ tính giờ bình quân", "ExternalWork": "Giờ làm nơi khác",
    "ProtectedRest": "Khoảng nghỉ bảo vệ", "CompensationDebt": "Nghĩa vụ nghỉ bù",
    "OpenShiftClaim": "Đề nghị nhận ca mở",
}


DESCRIPTIONS = {
    "Employee": "Tra cứu thông tin và hồ sơ nhân viên",
    "EmployeeBranch": "Phạm vi làm việc của từng nhân viên",
    "Evidence": "Giấy tờ, đào tạo và thời hạn hiệu lực",
    "EvidenceSubmission": "Các đề nghị bổ sung, gia hạn hồ sơ",
    "SundayBaseline": "Đối chiếu số Chủ nhật đã làm nơi khác",
    "Shift": "Tra cứu lịch, trạng thái và định biên ca",
    "Assignment": "Người được xếp và trạng thái phân công",
    "SwapRequest": "Theo dõi yêu cầu và quyết định đổi ca",
    "ShiftBreak": "Các khoảng nghỉ được bố trí trong ca",
    "ShiftEvent": "Đối chiếu những thay đổi của lịch làm việc",
    "Branch": "Địa điểm và thông tin chi nhánh",
    "Position": "Các vị trí công việc tại nhà hàng",
    "EvidenceType": "Phân loại giấy tờ và minh chứng đào tạo",
    "PositionRequirement": "Điều kiện hồ sơ cho từng vị trí",
    "ManagerBranch": "Vai trò quản lý theo từng chi nhánh",
    "ScheduleGate": "Thông tin khóa điều phối của hệ thống",
    "AveragingPeriod": "Kỳ tính bình quân giờ làm việc",
    "ExternalWork": "Ca đã khai báo tại đơn vị khác",
    "ProtectedRest": "Thời gian nghỉ đã bố trí và xác minh",
    "CompensationDebt": "Hạn bố trí nghỉ bù cho từng nhân viên",
    "OpenShiftClaim": "Nhân viên đăng ký nhận ca mở",
    "auth.User": "Tài khoản đăng nhập và quyền truy cập",
    "auth.Group": "Nhóm quyền dùng chung cho tài khoản",
}


@register.filter
def dt05_model_label(model):
    return dt05_opts_label(model["model"]._meta)


@register.filter
def dt05_opts_label(opts):
    if opts.app_label == "lichca":
        return LABELS.get(opts.object_name, opts.verbose_name_plural)
    return opts.verbose_name_plural


@register.filter
def dt05_model_description(model):
    opts = model["model"]._meta
    key = opts.object_name if opts.app_label == "lichca" else f"{opts.app_label}.{opts.object_name}"
    return DESCRIPTIONS.get(key, "Tra cứu dữ liệu và thông tin chi tiết")


@register.filter
def dt05_app_label(app):
    return {"lichca": "Nhân sự & xếp ca", "auth": "Tài khoản & quyền"}.get(app["app_label"], app["name"])


@register.simple_tag
def dt05_admin_groups(app_list):
    groups = []
    for app in sorted(app_list, key=lambda app: app["app_label"] != "lichca"):
        if app["app_label"] != "lichca":
            groups.append({"key": app["app_label"],
                           "title": "Tài khoản & quyền" if app["app_label"] == "auth" else app["name"],
                           "description": "Quản lý quyền truy cập hệ thống." if app["app_label"] == "auth" else "Các bảng dữ liệu của ứng dụng.",
                           "models": sorted(app["models"], key=lambda model: model["object_name"] != "User")
                           if app["app_label"] == "auth" else app["models"]})
            continue
        remaining = {model["object_name"]: model for model in app["models"]}
        for key, title, description, names in GROUPS:
            models = [remaining.pop(name) for name in names if name in remaining]
            if models:
                groups.append({"key": key, "title": title, "description": description, "models": models})
        if remaining:
            groups.append({"key": "other", "title": "Dữ liệu khác", "models": list(remaining.values())})
    return groups

# Only for the read-only technical views. Keep the schema, field identifiers
# and native Django sorting, links, facets and search parameters untouched.
FIELD_LABELS = {
    "id": "Mã bản ghi", "active": "Đang làm việc", "actor": "Người thao tác",
    "approved_evidence": "Minh chứng đã duyệt", "assignment": "Phân công",
    "assignment_a": "Phân công A", "assignment_b": "Phân công B",
    "augsburg_peace": "Lễ Hòa bình Augsburg", "bakery": "Cơ sở bánh mì",
    "branch": "Chi nhánh", "break_end": "Kết thúc nghỉ", "break_start": "Bắt đầu nghỉ",
    "category": "Nhóm", "code": "Mã", "contact_email": "Thư điện tử liên hệ",
    "created_at": "Ngày tạo", "created_by": "Người tạo", "date_of_birth": "Ngày sinh",
    "decided_at": "Thời điểm xử lý", "decided_by": "Người xử lý", "display_name": "Họ tên",
    "due_at": "Hạn bố trí", "employee": "Nhân viên", "end_at": "Kết thúc", "end_on": "Đến ngày",
    "evidence_type": "Loại minh chứng", "expiry_required": "Yêu cầu ngày hết hạn",
    "external_data_complete": "Đủ dữ liệu giờ làm ngoài", "federal_state": "Bang",
    "first_food_activity_on": "Ngày đầu làm việc với thực phẩm",
    "food_qualification_reference": "Căn cứ chuyên môn thực phẩm",
    "home_branch": "Chi nhánh chính", "is_custom": "Tùy chọn", "issued_on": "Ngày cấp",
    "issuer_kind": "Loại đơn vị cấp", "issuer_name": "Đơn vị cấp", "kind": "Loại",
    "local_assumption": "Lễ Đức Mẹ Lên Trời", "local_corpus_christi": "Lễ Mình Thánh Chúa",
    "minor_evening_from": "Cho phép làm tối từ", "minor_evening_until": "Cho phép làm tối đến",
    "minor_evening_reference": "Căn cứ làm tối", "name": "Tên", "new_count": "Số người mới",
    "night_worker": "Lao động đêm", "occurred_at": "Thời điểm",
    "original_a_employee": "Nhân viên A ban đầu", "original_b_employee": "Nhân viên B ban đầu",
    "participation_documented": "Có xác nhận tham dự", "partner_responded_at": "Thời điểm phản hồi",
    "partner_responded_by": "Người phản hồi", "phone": "Điện thoại", "position": "Vị trí",
    "previous_count": "Số người trước đó", "previous_submission": "Đề nghị trước",
    "public_code": "Mã phân công", "published_at": "Thời điểm công bố",
    "published_by": "Người công bố", "reason": "Lý do", "reference": "Tham chiếu",
    "removed_at": "Thời điểm gỡ", "renewal_of": "Gia hạn minh chứng",
    "required_count": "Số người cần", "rest": "Khoảng nghỉ", "rest_on": "Ngày nghỉ",
    "restaurant_rest_exception": "Ngoại lệ nghỉ của nhà hàng", "role": "Vai trò",
    "sequence": "Thứ tự", "shift": "Ca làm việc", "source_day": "Ngày phát sinh",
    "source_key": "Mã nguồn phát sinh", "start_at": "Bắt đầu", "start_on": "Từ ngày",
    "started_on": "Ngày vào làm", "state": "Trạng thái", "status": "Trạng thái",
    "submitted_at": "Thời điểm gửi", "submitted_by": "Người gửi", "sunday_date": "Ngày Chủ nhật",
    "sunday_minimum": "Số Chủ nhật nghỉ tối thiểu", "swap_available": "Cho phép đổi ca",
    "tariff_reference": "Tham chiếu thỏa ước", "user": "Tài khoản", "valid_from": "Hiệu lực từ",
    "valid_until": "Hiệu lực đến", "verified_by": "Người xác minh",
    "worked_elsewhere": "Đã làm nơi khác",
}


@register.filter
def dt05_field_label(name):
    return FIELD_LABELS.get(name, name)


@register.simple_tag
def dt05_value(request, field):
    """Keep the native value, except for unavailable or unnamed related records."""
    instance = field.form.instance
    relation = instance._meta.get_field(field.field["name"])
    if not (relation.many_to_one or relation.one_to_one):
        return field.contents()
    key = getattr(instance, relation.attname)
    if key is None:
        return field.empty_value_display
    model = relation.related_model
    if not admin.site.is_registered(model) or not admin.site.get_model_admin(model).has_view_permission(request):
        return f"Mã bản ghi {key}"
    if model.__str__ is not Model.__str__:
        return field.contents()
    opts = model._meta
    record = getattr(instance, relation.name)
    label = getattr(record, "public_code", "") or f"{dt05_opts_label(opts)} #{key}"
    url = reverse(f"admin:{opts.app_label}_{opts.model_name}_change", args=[key])
    return format_html('<a href="{}">{}</a>', url, label)


@register.inclusion_tag("admin/change_list_results.html")
def dt05_results(cl):
    table = result_list(cl)
    for field, header in zip(cl.list_display, table["result_headers"]):
        header["text"] = FIELD_LABELS.get(field, header["text"])
    return table


@register.inclusion_tag("admin/filter.html")
def dt05_filter(cl, spec):
    return {"title": FIELD_LABELS.get(spec.field_path, spec.title), "choices": list(spec.choices(cl)), "spec": spec}


# A technical account can inspect records, not approve them. Keep each count
# attached to the same status used by the link to its read-only ChangeList.
WATCH = (
    (models.Shift, models.Shift.Status.DRAFT, "Ca làm việc", "Nháp", "schedule"),
    (models.EvidenceSubmission, models.EvidenceSubmission.Status.PENDING, "Đề nghị cập nhật hồ sơ", "Chờ xác nhận", "document"),
    (models.SwapRequest, models.SwapRequest.Status.PENDING, "Đơn đổi ca", "Chờ quản lý", "swap"),
    (models.OpenShiftClaim, "PENDING", "Đề nghị nhận ca mở", "Chờ quản lý", "user"),
)


@register.simple_tag
def dt05_overview(request, app_list):
    """Query only authorized lists; count the entire set and the subset together."""
    urls = {item["model"]: item["admin_url"] for app in app_list for item in app["models"] if item.get("admin_url")}
    rows = []
    for model, status, label, state, icon in WATCH:
        if model not in urls:
            continue
        model_admin = admin.site.get_model_admin(model)
        if not model_admin.has_view_permission(request):
            continue
        totals = model_admin.get_queryset(request).aggregate(
            total=Count("pk"), matching=Count("pk", filter=Q(status=status)),
        )
        rows.append({
            **totals, "label": label, "state": state, "icon": icon,
            "url": urls[model] + "?" + urlencode({"status__exact": status}),
        })
    return rows
