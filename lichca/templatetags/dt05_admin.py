from django import template

register = template.Library()

# Presentation only: input always comes from AdminSite's permission-filtered app list.
GROUPS = (
    ("people", "Nhân sự & hồ sơ", "Hồ sơ nhân viên, minh chứng và phạm vi làm việc.",
     ("Employee", "EmployeeBranch", "Evidence", "EvidenceSubmission", "SundayBaseline")),
    ("schedule", "Ca làm việc", "Ca, phân công, đổi ca và lịch sử điều chỉnh.",
     ("Shift", "Assignment", "SwapRequest", "ShiftBreak", "ShiftEvent")),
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
