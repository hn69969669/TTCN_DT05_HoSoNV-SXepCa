# Hướng dẫn cài đặt, vận hành và bảo trì DT05

Phạm vi tài liệu này: Windows, Python 3.13, Django 5.2 và SQL Server qua ODBC 17/18. Để cài, nâng cấp và nghiệm thu staging/production theo mã hiện hành, dùng [quy trình theo SHA](../../scripts/TRIEN_KHAI_PRODUCTION.md). Tài khoản cài đặt tách khỏi tài khoản nghiệp vụ.

## 1. Chuẩn bị máy mới

Cài Python, SQL Server và ODBC; xác định đúng instance, quyền kết nối/tạo database thử. Lấy bản main bàn giao, ghi `git rev-parse HEAD`. Mỗi máy giữ cấu hình riêng; không lấy mật khẩu máy Hiệp làm cấu hình máy khác. Chạy từ gốc repo trong PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:DT05_ENV_FILE = '.env.m6-thu'
.\.venv\Scripts\python.exe scripts/setup_database.py --server 'localhost\TEN_INSTANCE_THUC' --database DT05_M6_ThuMoi
```

Thay instance mẫu bằng giá trị thực. Script ghi cấu hình vào tệp được chọn và tạo/nạp mẫu theo [hướng dẫn import](../../scripts/HUONG_DAN_IMPORT.md). Chọn DB hư cấu riêng, không dùng DB đang chứa hồ sơ làm việc để bắt đầu lại. Tạo/chọn quản trị local theo hướng dẫn script; không đưa `.env` hoặc mật khẩu vào Git.

## 2. Nâng cấp máy đã có dữ liệu

Ghi SHA cũ, xác định database đích, sao lưu trước đổi cấu trúc và dừng ứng dụng khi nâng cấp. Giữ cấu hình và tệp hồ sơ; đọc migration mới rồi chạy với cùng `DT05_ENV_FILE` của môi trường đích:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py showmigrations lichca
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pip check
```

Mong đợi tất cả migration của đúng SHA có [X] và `migrate --check` thành công. Nếu lỗi, giữ log và dừng; không sửa bảng migration, xóa bảng hay seed đè để vượt lỗi. Không quay mã về bản cũ khi schema đã nâng mà chưa có bản phục hồi tương thích.

## 3. Cấp tài khoản và khởi động

Tạo tài khoản nghiệp vụ không staff/superuser, cấp vai trò/phạm vi theo [hướng dẫn 23](../23_HUONG_DAN_SU_DUNG.md#cấp-quyền-trên-máy-mới). `--branches` đặt toàn bộ phạm vi, không cộng thêm. Mỗi nhân viên gắn đúng hồ sơ để lịch cá nhân lấy từ người đăng nhập.

```powershell
.\start_server.cmd -Address '127.0.0.1:8000'
```

Mở [đăng nhập local](http://127.0.0.1:8000/login/), dừng bằng Ctrl+C. Script dùng cho phát triển/demo local; chưa có cấu hình Internet được nghiệm thu. Không migrate song song với request. Giờ ca theo Europe/Berlin; không lấy giờ Windows tại Việt Nam làm giờ chi nhánh.

## 4. Kiểm đầu buổi và sau cập nhật

| Người | Thao tác trên DB thử | Dấu hiệu hoàn tất |
|---|---|---|
| Kỹ thuật | Kiểm SHA, cấu hình đích, migration, đăng nhập | Đúng bản/DB, không lỗi kết nối |
| HR | Đọc hồ sơ/chứng từ, kiểm ngày sinh/bang và tải tệp theo quyền | Dữ kiện có căn cứ, đúng phạm vi |
| Manager | Tạo ca tương lai, thử người bị chặn rồi người hợp lệ | Bị chặn không tăng người; dữ liệu hợp lệ còn sau tải lại |
| Manager và nhân viên | Công bố rồi đọc lịch cá nhân | Ca xác nhận đúng người, đúng trạng thái |
| Người kiểm quyền | Quản lý chi nhánh khác mở cùng ca | Không thấy chi tiết ngoài phạm vi |

Không dùng superuser để kết luận quyền. Ca tháng 11 dùng tra cứu; thao tác mới cần ca tương lai, chứng từ và kỳ dữ liệu bao phủ đúng ngày.

## 5. Xử lý sự cố

| Hiện tượng | Kiểm và xử lý |
|---|---|
| Không kết nối SQL | Đối chiếu instance, dịch vụ, ODBC, xác thực và cấu hình đang chọn; giữ lỗi gốc, không xóa DB hoặc restart ngẫu nhiên |
| NEED_DATA | HR xác minh ngày sinh/bang/lịch nền/kỳ bình quân/giờ ngoài; không điền giả để vượt chặn |
| Ca mất điều kiện sau công bố | Đọc nguyên nhân; HR khôi phục căn cứ hoặc Manager thay/gỡ và công bố cập nhật |
| Form cũ | Tải lại, đọc thay đổi người khác, nhập lại ý định sau đối chiếu |
| Được chọn ca mở nhưng chưa có lịch | Manager công bố cập nhật hợp lệ; nhân viên tải lại lịch |
| Đổi ca chưa chuyển lịch | Kiểm WAITING_PARTNER/PENDING, đúng đối tác/Manager và điều kiện mới; không sửa DB thủ công |
| Test lỗi hoặc 0 bài | Giữ số thực chạy/log, kiểm DB thử và quyền tạo/dọn; không ghi đạt |

Báo lỗi phải có SHA/runtime, thời điểm/múi giờ, vai trò/chi nhánh, bước tái hiện, mong đợi/thực tế và log đã che bí mật. Dùng [sổ lỗi M5](../M5_BAN_GIAO/03_SO_LOI_VA_TIEU_CHI_BAN_GIAO.md). Khi sửa hành vi, thêm kiểm hồi quy cho rủi ro đó và đọc dữ liệu sau thất bại.

## 6. Sao lưu và phục hồi

Bộ cần bảo vệ gồm database SQL Server, thư mục tệp hồ sơ riêng theo cấu hình storage, cấu hình môi trường/khóa cần thiết và SHA mã. Tệp hồ sơ không nằm trong backup SQL. Lưu bản sao hạn chế truy cập, ngoài Git và ngoài bộ công khai. Chốt cùng thời điểm logic giữa DB và tệp; ghi người thực hiện, phạm vi và nơi lưu, không ghi mật khẩu.

Người có quyền SQL dùng công cụ backup SQL Server/SSMS của đơn vị. Kiểm backup đọc được, thử phục hồi vào DB/thư mục riêng, dùng đúng phiên bản mã rồi đối chiếu schema, số hồ sơ/ca/chứng từ. Thử tải một tệp, đọc lịch đã công bố và kiểm quyền tải tệp. Không tự động phục hồi đè môi trường đang dùng. Bộ JSON/seed giúp tái lập mẫu, không thay backup dữ liệu đã chỉnh.

| Biên bản cần ghi khi thực hiện | Trạng thái đợt này |
|---|---|
| Người, ngày giờ, nguồn và SHA | Chưa thực hiện sao lưu/phục hồi trong đợt M6 |
| Backup DB, tệp riêng, checksum | Chưa ghi; đường dẫn thật giữ nội bộ |
| Môi trường phục hồi thử, kiểm dữ liệu/tệp/quyền | Chưa có bằng chứng |
| Thời gian mất dữ liệu/tái lập chấp nhận được | Đơn vị vận hành cần chốt; chưa cam kết RPO/RTO |

Bộ bàn giao M6 là mốc lịch sử. Xem [diễn tập phục hồi SQL Server bằng dữ liệu giả lập](../../scripts/DIEN_TAP_PHUC_HOI.md). Kết quả giả lập không thay cho biên bản phục hồi dữ liệu nhà hàng. Chỉ ghi thành công sau khi có biên bản thực tế. Khi restore thất bại, giữ log và môi trường nguồn; không dùng seed để che mất dữ liệu.

## 7. Bảo trì

Đổi nghiệp vụ phải cập nhật đặc tả, dịch vụ/bộ kiểm, kiểm thử, hướng dẫn và ma trận M5. Đổi schema cần migration mới và SQL Server thử. Khi runtime đổi, chạy bộ M5 phù hợp và verify manifest. Khi chỉ sửa tài liệu, kiểm nội dung/liên kết/bản xuất và dấu vân tay runtime, không ghi là vừa chạy lại bộ ứng dụng.

Trước commit xem diff và danh sách file; sau push so SHA local/remote. Không đưa hồ sơ thật, cấu hình, DB hoặc backup vào Git. Ghi kết quả từng máy riêng, không suy diễn kết quả Chung từ máy Hiệp.
