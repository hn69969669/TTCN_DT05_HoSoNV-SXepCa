# Ma trận đối chiếu kiểm thử M5

Nguồn yêu cầu: [02](../02_YEU_CAU.md), kịch bản chi tiết: [04](../04_NGHIEM_THU.md). Phạm vi sản phẩm theo tài liệu 20. Các module dưới đây đã được kiểm có tồn tại và có hàm test; danh mục này là chỉ dẫn truy vết, không thay log chạy hay phép đo coverage. Mỗi module có thể phục vụ nhiều T.

## YC01–YC15

| Yêu cầu | Kết quả cần có | Ca kiểm |
|---|---|---|
| YC01 | Đăng nhập đúng vai trò/phạm vi; người ngoài bị chặn đọc lẫn ghi; tài khoản nhiều vai trò vẫn mở được đơn cá nhân liên quan. | T08, T11, T19, T20 |
| YC02 | HR lưu hồ sơ với mã, tên, chi nhánh chính/nơi được nhận ca, ngày vào làm, ngày sinh, trạng thái, mốc làm thực phẩm lần đầu và căn cứ đặc thù. Form cũ không ghi đè bản mới. | T11, T20, T26 |
| YC03 | Chứng từ đúng loại, hiệu lực suốt ca; IfSG ban đầu đúng nguồn, không hồi tố và trong 3 tháng lịch trước lần đầu làm thực phẩm. Cảnh báo cùng căn cứ với phân ca. | T02, T13, T18 |
| YC04 | IfSG nhắc lại có hồ sơ tham gia, trần 24 tháng; LMHV không áp hạn luật cố định, có thể miễn bằng căn cứ bằng nghề tương đương. Mặc định chỉ 3 loại, mục riêng theo chi nhánh/vị trí. | T03, T18, T20 |
| YC05 | Quản lý/Điều phối tạo ca một vị trí, số người, giờ Berlin, nhiều lần nghỉ; tạo ca tương tự, xem Sổ ca/Lịch tuần. | T01, T12 |
| YC06 | Đánh giá trước khi thêm/gỡ người, không vượt sức chứa/trùng người/sai nơi nhận ca; người thay trên ca mở chờ công bố cập nhật. | T01, T04, T14, T27 |
| YC07 | Người lớn tối đa 10 h/24 h; >8 h chỉ khi có kỳ bình quân đầy đủ đạt 8 h/ngày làm việc. Nghỉ nội ca/giữa ca, lao động đêm và giờ nơi khác cùng tham gia kiểm. | T05, T06, T13, T21, T22, T26 |
| YC08 | Quỹ Chủ nhật 15 ngày/năm theo tỷ lệ kỳ làm việc; 10 ngày chỉ có căn cứ thỏa ước tại chi nhánh và nhân viên. Thiếu lịch nền trả NEED_DATA. Theo dõi nghỉ bù Chủ nhật/lễ và lịch lễ 16 bang. | T07, T23, T24 |
| YC09 | Kiểm lại toàn ca khi công bố. Người mất điều kiện được đánh dấu; HR khôi phục hoặc quản lý thay người. Chỉ OPERATIONS giảm định biên/hủy ca đã công bố. Lưu lịch sử và thông báo lịch cá nhân. | T01, T08, T12, T20 |
| YC10 | Chủ động chia sẻ ca tương lai đã công bố; gửi đề nghị cùng chi nhánh → WAITING_PARTNER; đúng đối tác đồng ý → PENDING, từ chối → DECLINED. | T09, T15, T19 |
| YC11 | Duyệt kiểm hai lịch dự kiến và chủ sở hữu mới nhất; đổi cả hai phân công cùng quyết định trong một giao dịch. Lặp, lỗi giữa hai lần ghi hoặc đơn cũ không đổi lịch sai. | T09, T10, T14, T15 |
| YC12 | Nhân viên sửa liên hệ/tự khai, tệp JPG/PNG/PDF ≤5 MB tùy chọn. HR chi nhánh gốc duyệt đúng một lần tạo Evidence; trả lại có lý do. Manager không duyệt theo chuẩn mới. | T16, T20 |
| YC13 | Xóa ca nháp có xem trước người bị ảnh hưởng và một xác nhận; token/giao dịch bảo vệ ca có thay đổi hoặc lịch sử. | T17 |
| YC14 | HR quản lý kỳ bình quân 24 tuần/6 tháng hoặc 4 tuần/1 tháng, khai báo giờ nơi khác và khoảng nghỉ bù; mỗi lưu kiểm lại ca đã công bố. | T21–T26, T28 |
| YC15 | Nhân viên đăng ký ca đã công bố mở lại còn chỗ; quản lý chọn hoặc từ chối có lý do, kiểm lại điều kiện/sức chứa; chọn xong cần công bố cập nhật. | T27, T28 |

## T01–T28

| Ca | Module thực thi | Bằng chứng thực chạy |
|---|---|---|
| T01 | [test_assignments](../../lichca/test_assignments.py), [test_publication](../../lichca/test_publication.py), [test_shift_management](../../lichca/test_shift_management.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T02 | [test_profiles](../../lichca/test_profiles.py), [test_legal_rules](../../lichca/test_legal_rules.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T03 | [test_profiles](../../lichca/test_profiles.py), [test_legal_rules](../../lichca/test_legal_rules.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T04 | [test_assignments](../../lichca/test_assignments.py), [test_legal_rules](../../lichca/test_legal_rules.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T05 | [test_shift_edit](../../lichca/test_shift_edit.py), [test_legal_rules](../../lichca/test_legal_rules.py), [test_expanded_compliance](../../lichca/test_expanded_compliance.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T06 | [test_legal_rules](../../lichca/test_legal_rules.py), [test_expanded_compliance](../../lichca/test_expanded_compliance.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T07 | [test_m1_m3](../../lichca/test_m1_m3.py), [test_published_adjustment](../../lichca/test_published_adjustment.py), [test_expanded_compliance](../../lichca/test_expanded_compliance.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T08 | [test_publication](../../lichca/test_publication.py), [test_interface](../../lichca/test_interface.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T09 | [test_swaps](../../lichca/test_swaps.py), [test_schedule_ux](../../lichca/test_schedule_ux.py), [test_integration](../../lichca/test_integration.py), [test_m4_access](../../lichca/test_m4_access.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T10 | [test_swaps](../../lichca/test_swaps.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T11 | [test_profiles](../../lichca/test_profiles.py), [test_admin](../../lichca/test_admin.py), [test_m4_access](../../lichca/test_m4_access.py), [test_expanded_compliance](../../lichca/test_expanded_compliance.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T12 | [test_schedule_ux](../../lichca/test_schedule_ux.py), [test_shift_edit](../../lichca/test_shift_edit.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T13 | [test_legal_rules](../../lichca/test_legal_rules.py), [test_integration](../../lichca/test_integration.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T14 | [test_assignments](../../lichca/test_assignments.py), [test_swaps](../../lichca/test_swaps.py), [test_schedule_ux](../../lichca/test_schedule_ux.py), [test_compliance_concurrency](../../lichca/test_compliance_concurrency.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T15 | [test_swaps](../../lichca/test_swaps.py), [test_schedule_ux](../../lichca/test_schedule_ux.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T16 | [test_self_service](../../lichca/test_self_service.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T17 | [test_draft_delete](../../lichca/test_draft_delete.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T18 | [test_evidence_alerts](../../lichca/test_evidence_alerts.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T19 | [test_m4_access](../../lichca/test_m4_access.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T20 | [test_expanded_compliance](../../lichca/test_expanded_compliance.py), [test_self_service](../../lichca/test_self_service.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T21 | [test_expanded_compliance](../../lichca/test_expanded_compliance.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T22 | [test_expanded_compliance](../../lichca/test_expanded_compliance.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T23 | [test_expanded_compliance](../../lichca/test_expanded_compliance.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T24 | [test_expanded_compliance](../../lichca/test_expanded_compliance.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T25 | [test_expanded_compliance](../../lichca/test_expanded_compliance.py), [test_integration](../../lichca/test_integration.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T26 | [test_expanded_compliance](../../lichca/test_expanded_compliance.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T27 | [test_expanded_compliance](../../lichca/test_expanded_compliance.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |
| T28 | [test_expanded_compliance](../../lichca/test_expanded_compliance.py), [test_compliance_concurrency](../../lichca/test_compliance_concurrency.py) | Bộ Django đầy đủ của lượt M5; UI và UAT ghi riêng theo phạm vi thực chạy |

## CL01–CL06

| Tiêu chí | Module/kiểm đối chiếu |
|---|---|
| CL01 · quyền | test_m4_access, test_profiles, test_self_service, test_admin |
| CL02 · atomic/đồng thời | test_swaps, test_schedule_ux, test_compliance_concurrency, test_profile_conflicts |
| CL03 · lịch sử | test_published_adjustment, test_self_service, test_swaps |
| CL04 · cài đặt/seed/migration | lichca.tests, test_integration, test_schedule_ux; scripts/verify_sql_import.py |
| CL05 · lỗi/giờ/DST | test_shift_edit, test_schedule_ux, test_integration, test_expanded_compliance; bằng chứng UI ở báo cáo 26 |
| CL06 · tệp riêng | test_self_service và các kiểm GET/POST/CSRF |

Lượt M5 trên máy Hiệp chỉ đóng các phép kiểm tự động và thao tác UI có bằng chứng. UAT, thiết bị thật và kết quả Chung được ghi ở phiếu riêng, không suy diễn đạt từ ma trận.
