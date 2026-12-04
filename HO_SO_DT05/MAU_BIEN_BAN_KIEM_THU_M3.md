# Biên bản kiểm thử DT05 trên một máy Windows

Mỗi thành viên sao chép mẫu này và điền theo lượt tự chạy. Dùng **Đạt**, **Trượt**, hoặc **Chưa chạy** cho từng dòng.

| Thông tin | Ghi nhận |
|---|---|
| Người chạy, ngày giờ và tên máy | |
| Commit nguồn hoặc mã phiên bản | |
| SHA-256 của `BAN_GIAO.json` | |
| Phiên bản Windows, Python và Django | |
| Phiên bản SQL Server, ODBC và trình duyệt | |
| Tên database chính, hai database kiểm biểu mẫu | |
| Đường dẫn nhật ký và ảnh minh chứng | |
| Đường dẫn `ket_qua.json` và dấu vân tay mã chạy | |

| Hạng mục | Kết quả quan sát | Trạng thái / minh chứng |
|---|---|---|
| Xác minh bản bàn giao, cài từ cơ sở dữ liệu mới | | |
| Cấu hình, 8 migration đều [X] đến 0007; nạp lại `Created 0 records` trên bộ mẫu mới | | |
| Django: số thực chạy/đạt/trượt/bỏ qua; đối chiếu bộ 227 bài (gồm 35 bài mới) | | |
| Import SQL độc lập: 7 PASS và dọn database thử | | |
| T02/T03 và T12, giấy hết hạn, thiếu đào tạo và giờ ca sai | | |
| T01/T08, CA01 nháp ở 1/2 và ẩn khỏi lịch cá nhân | | |
| T04/T11, chặn trùng giờ và truy cập ngoài chi nhánh | | |
| T01/T08, CA01 công bố 2/2, NV01/NV05 thấy, NV02 không thấy | | |
| Khởi động lại web và kiểm lại kết quả trên | | |
| Hai tab NV05, giữ trạng thái ngừng hoạt động | | |
| Hai tab giấy NV01, giữ hạn 22/11 và tiếp tục chặn xếp CA01 | | |
| M4: tạo ca hai lần nghỉ, tải lại đúng 480 phút làm thực | | |
| M4: gửi WAITING_PARTNER, đối tác đồng ý PENDING, quản lý duyệt APPROVED và hai lịch đổi đúng | | |
| M4: đối tác từ chối DECLINED, quản lý từ chối REJECTED, mất điều kiện chặn duyệt | | |
| M4/Q3/Q4: quỹ năm vào làm, quyền HR/Điều phối và xử lý sau công bố | | |
| T16: sửa liên hệ, gửi giấy/đào tạo không tệp và có PDF, duyệt/trả lại/gửi lại, tệp ngoài quyền | | |
| T17: xem trước và xóa ca nháp trống/hai người, quay lại giữ dữ liệu, ca đã công bố và chi nhánh khác bị chặn | | |

**Lỗi và kết quả chạy lại**

| Hạng mục và bước tái hiện | Mong đợi | Thực tế / thông báo | Phiên bản và kết quả chạy lại |
|---|---|---|---|
| | | | |

**Kết luận kỹ thuật trên máy này**

Ghi rõ phạm vi kết luận **M3** hay **M3–M4**, rồi ghi **Đạt** khi hoàn thành các hạng mục bắt buộc tương ứng. Nếu có hạng mục trượt hoặc chưa chạy, nêu phần còn thiếu và người xử lý tiếp. Không tự điền kết quả máy khác hoặc trạng thái mốc đã được duyệt. [Quy trình kiểm thử](15_HUONG_DAN_KIEM_THU_WINDOWS.md)
