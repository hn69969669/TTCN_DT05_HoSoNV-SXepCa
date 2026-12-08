# Chốt phạm vi kỹ thuật M4

Đối chiếu ngày 08/12/2026 trên commit `d75d81eb3b3294845302b5d5410cffc569b37b20`, theo tài liệu 20 và YC01–YC15 hiện hành. M4 đã có đầy đủ phần triển khai trong phạm vi này; chưa có bằng chứng nghiệm thu chính thức từ người hướng dẫn hoặc kiểm độc lập của Chung. Không dùng báo cáo 21 trước mở rộng để xác định phần còn thiếu hiện nay.

## Đối chiếu các luồng M4

| Luồng phải có | Điểm thực thi hiện hành | Kiểm chứng |
|---|---|---|
| Chia sẻ và gửi đề nghị | `services.share_assignment`, `request_swap`; route chia sẻ và tạo đơn từ mã phân công | `test_swaps`, `test_schedule_ux`: sai chủ, ca nháp/quá khứ/chưa chia sẻ/khác chi nhánh, gửi lặp |
| Đối tác đồng ý trước quản lý | `respond_swap`, `views.swap_respond`; WAITING_PARTNER → PENDING hoặc DECLINED | `test_schedule_ux`, `test_integration`: đúng đối tác, duyệt sớm bị chặn, link cũ cùng dịch vụ |
| Kiểm cả hai lịch dự kiến | `evaluate_swap`, `decide_swap`; đọc lại chủ sở hữu, quyền và điều kiện dưới khóa | `test_swaps`: mất điều kiện, hai ca liền kề, trùng người và đơn bị cũ |
| Đổi nguyên tử và duyệt lặp | `decide_swap`, atomic + ScheduleGate; đổi hai phân công và quyết định cùng giao dịch | `test_swaps`, `test_schedule_ux`: hai phiên duyệt, lỗi giữa hai lần ghi, bảo toàn cả lịch/mã/chia sẻ/trạng thái |
| Phân quyền và riêng tư | `access.py`, `swap_detail`, `visible_assignment_issues` | `test_m4_access`: tài khoản nhiều vai trò vẫn mở đơn cá nhân; người ngoài bị chặn |
| Ca sau công bố | `adjust_published_shift`, `publish_shift`; Manager thay người, Operations giảm/hủy có lý do | `test_published_adjustment`, `test_publication`, `test_expanded_compliance` |
| Trường hợp đặc biệt tài liệu 20 | `compliance_rules.py`, `compliance_services.py`, `holidays.py`; route HR và ca mở có thật | `test_expanded_compliance`, `test_compliance_concurrency`: bình quân/đêm/tuổi/giờ ngoài/bù/lễ và tranh chỗ |
| Thao tác người dùng | Các màn lịch, phân công, đổi ca và duyệt hồ sơ | [Báo cáo 26](26_RA_SOAT_KY_THUAT_VA_TRAI_NGHIEM.md): 64 bố cục, 9 nhóm thao tác, đối chiếu DB |

## Tối ưu đã được kiểm

Giữ cùng dịch vụ đánh giá ở phân công/công bố/đổi ca, cùng khóa ở đường ghi; tách trạng thái chờ đối tác, chờ quản lý và chờ công bố cập nhật. Các sửa gần nhất làm rõ ca trên 8 giờ, nhiều lần nghỉ, hiển thị lỗi ngày/giờ và tính ổn định của bộ kiểm. Chưa phát hiện lỗi M4 mới có thể tái hiện trong đợt đối chiếu này; không thêm tính năng ngoài phạm vi chỉ để thay đổi mã.

Lượt 298 bài và 7 bài import của báo cáo 26 đã qua verify trên đúng runtime. Lượt M5 mới chạy trên commit đã push được ghi tại [bộ M5](M5_BAN_GIAO/README.md). M4 chuyển sang kiểm thử/bàn giao; xác nhận mốc chính thức vẫn cần người có thẩm quyền.

## Những mục cần bằng chứng ngoài máy Hiệp

- Chung chạy đúng commit và tự ghi log/ảnh; không ghi hộ trạng thái máy Chung.
- Người dùng/người hướng dẫn thực hiện UAT và ghi nhận xét, người/ngày/bản đã nhận.
- Kiểm điện thoại thật, screenreader, zoom trình duyệt 200%. Phóng CSS không thay các kiểm này; hạn chế cắt chữ điều hướng đã nêu ở báo cáo 26.
