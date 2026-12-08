# Cài đặt và chạy thử bản M5

Dùng trên Windows có Python 3.13, SQL Server và ODBC Driver 17/18. Mở PowerShell tại gốc repo. Giữ riêng cấu hình, dữ liệu và tài khoản của từng máy; các tên instance dưới đây phải thay bằng tên thực của máy đang cài.

## Máy mới

Nếu chưa có `.venv`, tạo môi trường rồi cài thư viện:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Chọn tệp cấu hình riêng và database mới dành cho buổi thử. Script sau tạo/cập nhật tệp đã chọn, cấu trúc và bộ dữ liệu hư cấu; không chọn DB đang làm việc nếu muốn bắt đầu lại buổi thử.

```powershell
$env:DT05_ENV_FILE = '.env.m5-chung'
.\.venv\Scripts\python.exe scripts/setup_database.py --server 'localhost\TEN_INSTANCE_THUC' --database DT05_M5_ThuMoi
```

Lần đầu script yêu cầu tạo/chọn quản trị local để nạp mẫu. Tài khoản cài đặt này dùng riêng; kiểm quyền bằng HR, Manager, Operations và nhân viên được cấp đúng phạm vi theo [hướng dẫn 23](../23_HUONG_DAN_SU_DUNG.md#cấp-quyền-trên-máy-mới). Đặt mật khẩu thử của chính máy mình bằng `manage.py changepassword TEN_TAI_KHOAN`.

## Máy đã cài

Giữ nguyên `.env` của máy, chạy `manage.py migrate`, `showmigrations lichca` và kiểm đủ 12 mục `[X]` đến 0011. Không nạp lại seed để sửa hồ sơ đã chỉnh. Mọi lệnh dưới đây phải dùng cùng `DT05_ENV_FILE` nếu đã chọn cấu hình riêng.

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py showmigrations lichca
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pip check
```

## Mở ứng dụng và tự kiểm

```powershell
.\start_server.cmd -Address '127.0.0.1:8000'
```

Mở [đăng nhập local](http://127.0.0.1:8000/login/). HR kiểm hồ sơ/bang/lịch nền và căn cứ trước; quản lý tạo ca tương lai rồi phân/công bố; nhân viên kiểm lịch của mình. Làm tiếp đổi ca ba vai trò theo [phiếu UAT](02_PHIEU_UAT.md). Đọc lại DB/giao diện sau tải trang. Giờ nhập và hiển thị theo Berlin, không lấy giờ Windows ở Việt Nam làm giờ ca.

Nếu chỉ tra mẫu tháng 11, chọn tuần 23/11/2026. Muốn thực hiện đổi ca hoặc công bố ở ngày đang chạy, dùng ca tương lai và dữ kiện bao phủ ngày đó; không lùi đồng hồ máy thật. Bộ kiểm tự động tự mô phỏng đồng hồ khi cần.

Kết thúc bằng Ctrl+C. Nếu SQL báo lỗi, giữ nguyên log, kiểm instance/ODBC/quyền tạo DB theo [hướng dẫn import](../../scripts/HUONG_DAN_IMPORT.md); không xóa DB hoặc restart dịch vụ để vượt lỗi chưa xác định. Chạy M5 tự động theo [README bộ này](README.md#chạy-kiểm-trên-máy-nhận), rồi lưu manifest và kết quả thao tác thực tế riêng.
