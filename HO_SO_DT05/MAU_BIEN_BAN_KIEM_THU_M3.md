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

| Hạng mục | Kết quả quan sát | Trạng thái / minh chứng |
|---|---|---|
| Xác minh bản bàn giao, cài từ cơ sở dữ liệu mới | | |
| Cấu hình, hai migration, nạp lại `Created 0 records` | | |
| Django và kiểm nhập SQL | | |
| T02/T03 và T12, giấy hết hạn, thiếu đào tạo và giờ ca sai | | |
| T01/T08, CA01 nháp ở 1/2 và ẩn khỏi lịch cá nhân | | |
| T04/T11, chặn trùng giờ và truy cập ngoài chi nhánh | | |
| T01/T08, CA01 công bố 2/2, NV01/NV05 thấy, NV02 không thấy | | |
| Khởi động lại web và kiểm lại kết quả trên | | |
| Hai tab NV05, giữ trạng thái ngừng hoạt động | | |
| Hai tab giấy NV01, giữ hạn 22/11 và tiếp tục chặn xếp CA01 | | |

**Lỗi và kết quả chạy lại**

| Hạng mục và bước tái hiện | Mong đợi | Thực tế / thông báo | Phiên bản và kết quả chạy lại |
|---|---|---|---|
| | | | |

**Kết luận kỹ thuật trên máy này**

Ghi **Đạt** khi hoàn thành các hạng mục bắt buộc. Nếu có hạng mục trượt hoặc chưa chạy, ghi rõ hạng mục còn thiếu và người xử lý tiếp. [Quy trình kiểm thử](15_HUONG_DAN_KIEM_THU_WINDOWS.md)
