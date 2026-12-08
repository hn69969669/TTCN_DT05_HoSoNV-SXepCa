# Bộ kiểm thử và bàn giao M5

Nhóm N01 — Nguyễn Hữu Hiệp và Lê Thành Chung. Phạm vi: YC01–YC15, CL01–CL06, T01–T28 theo tài liệu 20. Mã ứng dụng chốt M4 là `d75d81eb3b3294845302b5d5410cffc569b37b20`; tài liệu bổ sung không thay runtime này.

## Đọc và sử dụng

1. Đọc [biên bản M4](../27_CHOT_PHAM_VI_M4.md) và [báo cáo kiểm thử M5](../24_BAO_CAO_KIEM_THU_M5.md).
2. Dùng [ma trận yêu cầu – ca kiểm – module kiểm](01_MA_TRAN_KIEM_THU.md) để xác định phạm vi. Các module bao phủ nhiều tình huống; không coi một module là một ca nghiệm thu duy nhất.
3. Cài máy theo [hướng dẫn cài đặt M5](04_CAI_DAT_VA_CHAY_THU.md) và [hướng dẫn Windows](../15_HUONG_DAN_KIEM_THU_WINDOWS.md), dùng `.env` và SQL Server riêng. Hướng dẫn nhập dữ liệu ở [scripts](../../scripts/HUONG_DAN_IMPORT.md). Không nạp mẫu đè DB đã dùng.
4. Người dùng thao tác theo [hướng dẫn 23](../23_HUONG_DAN_SU_DUNG.md). Ghi thử thực tế vào [phiếu UAT](02_PHIEU_UAT.md), ghi lỗi vào [sổ lỗi](03_SO_LOI_VA_TIEU_CHI_BAN_GIAO.md).

## Chạy kiểm trên máy nhận

Từ gốc repo, sau khi cấu hình instance và tạo môi trường Python theo hướng dẫn:

```powershell
git rev-parse HEAD
.\.venv\Scripts\python.exe PHOI_HOP_AI/kiem_tra_may.py --may chung --muc moi-truong
.\.venv\Scripts\python.exe PHOI_HOP_AI/kiem_tra_may.py --may chung --muc day-du
```

Chỉ chạy mức đầy đủ khi môi trường đạt. Công cụ tạo database thử có tên ngẫu nhiên và dọn sau chạy; không dùng database ứng dụng làm database thử. Nếu dùng cấu hình riêng, đặt `DT05_ENV_FILE` trước lệnh. Endpoint SQL lấy theo máy nhận; không sao chép `.env` hoặc thông tin đăng nhập máy Hiệp.

Lấy đường dẫn manifest thực do công cụ in ra, rồi chạy:

```powershell
.\.venv\Scripts\python.exe PHOI_HOP_AI/kiem_tra_may.py --verify 'DUONG_DAN_MANIFEST_THUC/ket_qua.json'
```

`VERIFIED` xác nhận checksum và runtime; `RESULT: DAT` chỉ xác nhận mức kiểm đã chạy. Sau đó Chung cập nhật trạng thái/thư và bằng chứng của máy mình theo [quy trình phối hợp](../../PHOI_HOP_AI/README.md).

## Điều kiện bàn giao

Kiểm tự động không có bài lỗi, thất bại hoặc bỏ qua chưa giải thích; migrate đủ 12 mục đến 0011; import 7/7; giữ được lịch và hồ sơ sau thao tác thất bại. Các lỗi sai quyền/lộ dữ liệu/công bố người không đủ điều kiện/ghi một nửa giao dịch phải được sửa và kiểm lại trước đề nghị nghiệm thu.

Đủ phần kiểm và hồ sơ máy Hiệp không thay xác nhận của Chung, kiểm thử viên hoặc người hướng dẫn. Mục chưa thử ghi **Chưa chạy/Chưa xác minh**, không điền đạt hoặc ký thay. Lượt M5 máy Hiệp đã đạt 298/298 Django và 7/7 import SQL, verify DAT. [Kết quả và manifest](../24_BAO_CAO_KIEM_THU_M5.md). Kết quả Chung/UAT còn chờ.

SHA256.json tính SHA-256 trên văn bản UTF-8 chuẩn hóa CRLF thành LF để đối chiếu giữa hai máy.
