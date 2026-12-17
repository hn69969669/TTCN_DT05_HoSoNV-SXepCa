# Diễn tập phục hồi SQL Server và tệp minh chứng

**Không dùng script này với dữ liệu nhà hàng.** Script chỉ chấp nhận instance SQL Server cục bộ trên Windows, dùng xác thực Windows. Nó không đọc cấu hình dự án, không nhận tên database đích và không dùng bản sao của database đang chạy. Cần tài khoản cài đặt có quyền tạo, sao lưu, phục hồi và xóa database thử. Không cấp các quyền này cho tài khoản của web.

## Lệnh chạy

1. Chuẩn bị Python 3.13, thư viện dự án, SQL Server và ODBC Driver 17/18 theo [hướng dẫn cài](HUONG_DAN_IMPORT.md).
2. Tạo một **thư mục thử riêng, rỗng, cục bộ**. Chỉ cấp cho người chạy và tài khoản dịch vụ SQL Server đủ quyền ghi/đọc/xóa tại chính thư mục thử và các thư mục con. Không cấp quyền rộng lên dữ liệu ứng dụng. Thay đường dẫn và instance trong ví dụ bằng cấu hình thử của máy.
3. Từ thư mục dự án, chạy:

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts\verify_restore.py --server '.\SQLEXPRESS' --backup-root 'C:\DT05-Restore-Drill'
```

Nếu dùng Driver 18, thêm `--driver 'ODBC Driver 18 for SQL Server'`. Nếu dùng Windows Authentication từ tiến trình bị giới hạn quyền, hãy mở terminal thông thường bằng đúng tài khoản Windows đã được cấp quyền SQL.

Khi kiểm bản bàn giao, checkout đúng commit sạch và truyền SHA đầy đủ 40 ký tự cùng một tên receipt mới, lưu ngoài Git:

    .\.venv\Scripts\python.exe -X utf8 scripts\verify_restore.py --server '.\SQLEXPRESS' --backup-root 'C:\DT05-Restore-Drill' --expected-sha SHA_40_KY_TU --receipt 'C:\DT05-Receipts\restore-pilot.json'

Tạo thư mục lưu receipt trước. Nếu bỏ --expected-sha, receipt ghi trạng thái cây làm việc và dấu vân tay file chạy. Bản có sửa chưa commit không phải bằng chứng của SHA bàn giao. Script không ghi receipt PASS nếu mã thay đổi trong lúc chạy hoặc khâu khôi phục/dọn database chưa xong.

## Script xác minh gì?

- Hai database có tên riêng ngẫu nhiên dạng `test_DT05_Drill_<id>_Source` và `test_DT05_Drill_<id>_Restored`. Khi có tên trùng, script dừng, không ghi đè. Mọi thao tác chỉ nhằm đúng hai database được tạo cho lần chạy. Không sử dụng tùy chọn `WITH REPLACE`.
- Khởi tạo schema 0011, tạo một ca đã công bố và một phân công hư cấu, rồi nâng cấp theo migration hiện hành. Vị trí phải được bổ sung đúng một lần và chạy migrate lần nữa không để lại migration chờ hay thêm hàng trùng.
- Tạo `BACKUP DATABASE` kiểu copy-only có checksum; chạy `RESTORE VERIFYONLY` rồi phục hồi thực tế sang database mới. Bản backup SQL và bản sao thư mục minh chứng được đối chiếu SHA-256.
- Database phục hồi phải khớp dấu vân tay schema, chi nhánh, nhân viên, ca/phân công và tham chiếu minh chứng. Hai tệp giả phải khớp đường dẫn, số byte và SHA-256; tệp thiếu, thừa hoặc khác nội dung thì không đạt. Thử âm: chỉ có SQL hoặc tệp từ bản khác phải bị từ chối. Nhân viên sở hữu và quản lý chi nhánh chính tải được cả hai tệp; quản lý chi nhánh khác và người chưa đăng nhập không tải được. Bộ mẫu mốc cũ có liên kết HR để kiểm nâng lên MANAGER.
- Kết quả `PASS` được in theo từng mốc. Receipt chứa mã bộ sao lưu, mốc UTC, SHA mã, SHA-256 SQL và manifest tệp, số tệp/quyền đã đối chiếu và thời gian phục hồi thử; không chứa nội dung tệp hay thông tin đăng nhập. Bản sao hư cấu và database do script tạo được dọn sau lần chạy. Nếu bị ngắt đột ngột khi SQL đang phục hồi, quản trị viên kiểm tra đúng tên có tiền tố `test_DT05_Drill_` trong lỗi trước khi dọn; không can thiệp database khác.

## Bằng chứng lần đầu

Ngày 17/12/2026, lần chạy trên SQL Server cục bộ với ODBC 17 hoàn tất trong 24,7 giây: migration từ 0011 và lần chạy lặp đạt, phục hồi SQL Server thật sang DB khác đạt, tệp 1/1 đúng SHA-256, cả bốn nhánh kiểm quyền đúng. Hai database và dữ liệu giả lập tạm đã được dọn.

## Lượt kiểm tăng cường

SQL Server cục bộ, 17/12/2026 15:07 (UTC+07): native BACKUP/VERIFYONLY/RESTORE đạt, 2/2 tệp, 8/8 lượt kiểm quyền, từ chối cả bộ chỉ có SQL và bộ khác nội dung tệp. Cả lượt 14,17 giây; từ lúc gọi phục hồi đến khi kiểm xong 1,17 giây. Hai database đã được dọn. Đây là bản 39ded274be07f428cb3b2bd46a99d3490bd6f6f5 cộng phần mã phục hồi đang làm, **không phải** báo cáo của commit bàn giao cuối hoặc số đo RTO nhà hàng.

## Trước khi vận hành nhà hàng thật

Kết quả giả lập không thay cho việc diễn tập trên bộ sao lưu được phép của nhà hàng. Lập lịch sao lưu và chốt người chịu trách nhiệm; bảo vệ cả SQL Server, `DT05_PRIVATE_EVIDENCE_ROOT`, cấu hình bảo mật cần thiết và phiên bản mã. Tạm ngăn thao tác ghi trong khoảng chụp hai thành phần hoặc dùng snapshot nhất quán, mã hóa bản sao và lưu ngoài máy phục vụ. Sau đó phục hồi ở môi trường tách biệt, kiểm thời gian phục hồi, số ca/hồ sơ, tất cả tệp được tham chiếu và quyền truy cập. Ghi biên bản và xác nhận RPO/RTO với nhà hàng trước khi đưa vào sử dụng. Không dùng seed để bù dữ liệu thật bị mất. Xem [bảng kiểm và mẫu biên bản một chi nhánh](PILOT_CHI_NHANH.md), tách rõ thời gian thực đo và mục tiêu RPO/RTO đã duyệt.