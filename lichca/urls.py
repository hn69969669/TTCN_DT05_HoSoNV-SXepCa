from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from . import profile_views
from . import compliance_views
from . import admin_views
from . import leave_views
from . import timetable_views
from . import availability_views
from . import shift_notice_views
from . import staffing_views

app_name = "lichca"

urlpatterns = [
    path("thoi-khoa-bieu/", timetable_views.timetable_view, name="timetable"),
    path("lich-ranh/", availability_views.my_availability, name="my_availability"),
    path("lich-ranh/dung-lai/", availability_views.copy_my_availability, name="copy_my_availability"),
    path("quan-ly/lich-ranh/", availability_views.manage_availability, name="manage_availability"),
    path("ca/xep-nhanh/", views.shift_batch_create, name="shift_batch"),
    path("quan-tri/tai-khoan/", admin_views.account_list, name="admin_accounts"),
    path("quan-tri/tai-khoan/tao/", admin_views.account_edit, name="admin_account_create"),
    path("quan-tri/tai-khoan/<int:user_id>/sua/", admin_views.account_edit, name="admin_account_edit"),
    path("nghi-ca/", leave_views.my_leaves, name="my_leaves"),
    path("nghi-ca/gui/<str:code>/", leave_views.leave_submit, name="leave_submit"),
    path("nghi-ca/<int:leave_id>/huy/", leave_views.leave_cancel, name="leave_cancel"),
    path("quan-ly/nghi-ca/", leave_views.manage_leaves, name="manage_leaves"),
    path("quan-ly/nghi-ca/<int:leave_id>/quyet-dinh/", leave_views.leave_decide, name="leave_decide"),
    path("ca-mo/", compliance_views.open_shifts, name="open_shifts"),
    path("quan-ly/dang-ky-ca-mo/", compliance_views.open_claims, name="open_claims"),
    path("nhan-su/<int:employee_id>/quy-tac/", compliance_views.employee_compliance, name="employee_compliance"),
    path("nhan-su/chinh-sach/", compliance_views.branch_policy_list, name="branch_policy_list"),
    path("nhan-su/chinh-sach/<int:branch_id>/", compliance_views.branch_policy, name="branch_policy"),
    path("nhan-su/chung-tu-tuy-chon/", compliance_views.custom_types, name="custom_types"),
    path("", views.home, name="home"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(next_page="lichca:home"), name="logout"),
    path("lich/", views.shift_list, name="shift_list"),
    path("ca/tao/", views.shift_create, name="shift_create"),
    path("ca/<int:shift_id>/", views.shift_detail, name="shift_detail"),
    path("ca/<int:shift_id>/sua/", views.shift_edit, name="shift_edit"),
    path("ca/<int:shift_id>/xoa/", views.shift_delete, name="shift_delete"),
    path("ca/<int:shift_id>/phan-cong/", views.shift_assign, name="shift_assign"),
    path("ca/<int:shift_id>/bo-phan-cong/", views.shift_remove_assignment, name="shift_remove_assignment"),
    path("ca/<int:shift_id>/cong-bo/", views.shift_publish, name="shift_publish"),
    path("ca/<int:shift_id>/nguoi-truc/", staffing_views.staffing_floor, name="shift_staffing_floor"),
    path("quan-ly/nguoi-truc/", staffing_views.staffing_dashboard, name="staffing_dashboard"),
    path("ca/<int:shift_id>/xu-ly/", views.shift_adjust, name="shift_adjust"),
    path("lich-cua-toi/", views.personal_schedule, name="personal_schedule"),
    path("thong-bao-ca/", shift_notice_views.my_shift_notices, name="my_shift_notices"),
    path("quan-ly/thong-bao-ca/cho-xac-nhan/", shift_notice_views.managed_shift_notice_queue, name="managed_shift_notice_queue"),
    path("thong-bao-ca/<int:notice_id>/da-doc/", shift_notice_views.ack_shift_notice, name="ack_shift_notice"),
    path("ho-so-cua-toi/", profile_views.my_profile, name="my_profile"),
    path("ho-so-cua-toi/gui/", profile_views.evidence_submit, name="evidence_submit"),
    path("ho-so/cho-xac-nhan/", profile_views.evidence_queue, name="evidence_queue"),
    path("ho-so/yeu-cau/<int:submission_id>/", profile_views.evidence_review, name="evidence_review"),
    path("ho-so/yeu-cau/<int:submission_id>/tep/", profile_views.evidence_attachment, name="evidence_attachment"),
    path("doi-ca/", views.swap_list, name="swap_index"),
    path("doi-ca/tao/", views.swap_create_legacy, name="swap_create"),
    path("doi-ca/cua-toi/", views.swap_list, name="my_swaps"),
    path("quan-ly/doi-ca/", views.swap_list, {"manager": True}, name="manage_swaps"),
    path("quan-ly/doi-ca/<int:swap_id>/duyet/", views.swap_approve, name="swap_approve"),
    path("quan-ly/doi-ca/<int:swap_id>/tu-choi/", views.swap_reject, name="swap_reject"),
    path("phan-cong/<str:code>/chia-se/", views.assignment_share, name="assignment_share"),
    path("doi-ca/tao/<str:code>/", views.swap_create, name="swap_create"),
    path("doi-ca/cua-toi/", views.swap_list, name="swap_list"),
    path("doi-ca/<int:swap_id>/", views.swap_detail, name="swap_detail"),
    path("doi-ca/<int:swap_id>/phan-hoi/", views.swap_respond, name="swap_respond"),
    path("quan-ly/doi-ca/", views.swap_list, {"manager": True}, name="swap_management"),
    path("quan-ly/doi-ca/<int:swap_id>/quyet-dinh/", views.swap_decide, name="swap_decide"),
    path("nhan-su/", views.employee_list, name="employee_list"),
    path("nhan-su/tao/", views.employee_write, name="employee_create"),
    path("nhan-su/<int:employee_id>/", views.employee_detail, name="employee_detail"),
    path("nhan-su/<int:employee_id>/sua/", views.employee_write, name="employee_edit"),
    path("nhan-su/<int:employee_id>/chu-nhat/", views.employee_sundays, name="employee_sundays"),
    path("nhan-su/<int:employee_id>/minh-chung/them/", views.employee_evidence, name="evidence_add"),
    path("nhan-su/<int:employee_id>/minh-chung/<int:evidence_id>/sua/", views.employee_evidence, name="evidence_edit"),
]
