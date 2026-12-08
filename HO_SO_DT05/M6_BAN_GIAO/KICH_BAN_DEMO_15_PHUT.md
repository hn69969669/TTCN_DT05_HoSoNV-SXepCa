# Kịch bản demo DT05 trong 15 phút

Tài liệu chữ chuẩn bị cho giai đoạn sau. Theo yêu cầu mới nhất ngày 08/12/2026, ưu tiên viết tài liệu, chưa làm slide hoặc tổng duyệt thực tế.

10 slide, tổng thời lượng phân bổ **900 giây**. Thời gian hỏi đáp nằm sau demo. Đây là lịch trình để tổng duyệt, chưa phải biên bản đã chạy đủ 15 phút có bấm giờ.

| Slide | Mốc giờ | Giây | Nội dung và dấu hiệu cần thấy |
|---|---|---|---|
| 1 | 00:00–01:00 | 60 | Bài toán, nhóm N01, dữ liệu hư cấu, bản ứng dụng d75d81e |
| 2 | 01:00–02:00 | 60 | Bốn vai trò; HR xác minh, Manager công bố, Operations giảm/hủy, nhân viên xem lịch |
| 3 | 02:00–05:00 | 180 | Thử người bị chặn giữ số chỗ; thêm đủ người, công bố và mở lịch cá nhân |
| 4 | 05:00–06:30 | 90 | Ca 9 giờ có nghỉ; thiếu kỳ bị chặn, đủ kỳ/căn cứ mới đánh giá nhận ca |
| 5 | 06:30–08:00 | 90 | Khoản nghỉ bù có nguồn/hạn, HR đã bố trí, lịch có mã nghỉ riêng |
| 6 | 08:00–11:00 | 180 | Chia sẻ, gửi, đúng đối tác đồng ý, quản lý duyệt; cả hai lịch đổi một lần |
| 7 | 11:00–13:00 | 120 | Đăng ký ca OPEN, quản lý chọn, công bố cập nhật rồi lịch xác nhận |
| 8 | 13:00–13:30 | 30 | View/Form, dịch vụ khóa và kiểm lại, SQL giao dịch |
| 9 | 13:30–14:15 | 45 | M5: 298/298 Django, 464,122 giây, 7/7 import, manifest VERIFIED/DAT |
| 10 | 14:15–15:00 | 45 | Bàn giao, giới hạn, phần Chung/UAT còn cần bằng chứng |

## Chuẩn bị trước buổi diễn

1. Dùng DB hư cấu riêng, chọn một tuần tương lai tại ngày diễn. Không lùi đồng hồ máy thật hoặc nạp mẫu đè DB đang làm việc. HR xác minh ngày sinh/bang, chứng từ, lịch nền, kỳ và giờ ngoài bao phủ ngày ca.
2. Chuẩn bị tài khoản HR, Manager, Operations, hai nhân viên ở các profile/trình duyệt riêng. Không dùng superuser để chứng minh quyền. Mở sẵn lịch/ca/hồ sơ/đơn cần dùng, tránh gõ dữ liệu dài khi trình bày.
3. Ca A cần hai người, có người hợp lệ và người bị chặn có lý do cụ thể. Ca B và C đã công bố cùng chi nhánh, hai nhân viên đủ điều kiện nhận lịch của nhau, người B đã chia sẻ. Xem trước cả hai lịch để tránh xung đột/nghỉ không đủ.
4. Ca 9 giờ có đủ nghỉ, một trạng thái thiếu kỳ và một trạng thái HR đã xác minh để đối chiếu. Khoản nghỉ bù có nguồn và một bản đã bố trí. Ca OPEN còn chỗ do xử lý sau công bố, ứng viên nhận ca còn trống.
5. Mở báo cáo M5 và manifest `20261208-134530-988512`. Kiểm nguồn ứng dụng d75d81e; hồ sơ M4/M5 tại 4a97e79. Lượt slide/Word không thay mã ứng dụng.
6. Mở PowerPoint, kiểm chữ tiếng Việt/ghi chú và chuyển trang trên đúng máy chiếu. Bấm giờ một lượt đủ các bước, ghi thời lượng và điểm vấp vào bảng tổng duyệt dưới đây. Phân vai nói là đề xuất tổng duyệt, không dùng để xác nhận đóng góp cá nhân.

## Khi thao tác không đạt dự kiến

Đọc mã lỗi và ghi lại, kiểm bản nguồn/tài khoản/ngày ca trước. Không sửa dữ kiện thật hoặc tắt kiểm để có thông báo thành công. Nếu mỗi sự cố mất hơn khoảng 20 giây, chuyển ảnh bằng chứng đã chuẩn bị và nói rõ phần đó đang trình bày từ ảnh lịch sử. Ảnh ngày 04/12 không phải ca live mới. Không khẳng định đã tổng duyệt trên máy Chung khi chưa có kết quả.

Nếu đến 10:30 mà đổi ca chưa xong, chuyển ảnh quyết định và hai lịch rồi sang ca mở. Nếu dữ liệu OPEN chưa chuẩn bị được, giải thích trạng thái trên slide. Giữ 45 giây cuối cho kết quả và phần chưa xác minh.

## Nhật ký tổng duyệt thực tế

| Lượt | Người/máy/ngày/bản | Thời lượng đo thực | Điểm vấp và xử lý |
|---|---|---|---|
| 1 | Chưa chạy | Chưa đo | Chưa ghi |
| 2 | Chưa chạy | Chưa đo | Chưa ghi |

## Câu hỏi bảo vệ cần tự trả lời

- Vì sao preview 9 giờ chưa đủ kết luận một người nhận được ca? Preview chưa chọn nhân viên; dịch vụ còn kiểm kỳ, hồ sơ, lịch nơi khác và nhóm tuổi.
- Vì sao khóa ScheduleGate? Đọc lại dưới cùng khóa trước ghi để hai phiên không cùng nhận chỗ cuối hoặc duyệt lại một thay đổi.
- Lỗi giữa hai lần đổi thì sao? Atomic rollback cả hai phân công và quyết định, có bài kiểm chủ động gây lỗi.
- Vì sao lưu UTC nhưng nhập Berlin? Thời lượng thực và giờ lặp DST cần phân biệt; giao diện theo múi giờ chi nhánh.
- 298 bài chứng minh điều gì? Bộ kiểm đã chạy trên đúng nguồn/môi trường đạt; không thay kiểm Chung, UAT hoặc khẳng định không còn lỗi mọi tình huống.
- Vì sao người được chọn ca mở chưa thấy lịch xác nhận? Cần công bố cập nhật sau kiểm lại toàn ca.
