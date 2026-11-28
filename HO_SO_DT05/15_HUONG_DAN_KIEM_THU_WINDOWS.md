# Cài đặt và nghiệm thu kỹ thuật DT05 trên từng máy Windows

**Nhóm N01 · Nguyễn Hữu Hiệp và Lê Thành Chung**

**Với bản 0.6**, làm thêm [bài Q3/Q4](04_NGHIEM_THU.md#bài-bổ-sung-ngày-2711-cho-q3-và-q4). `nhansu01` chỉnh hồ sơ và minh chứng. `quanly01` xếp ca và xử lý sau công bố. Nhật ký phải ghi bản đang dùng. Số bài kiểm bên dưới thuộc bản 0.5.

Hai thành viên dùng cùng một bản mã, tự cài trên máy mình và ghi kết quả riêng. Bản kỹ thuật 0.5 ngày 27/11 bổ sung quy tắc theo [phản hồi pháp lý](16_TIEP_NHAN_PHAN_HOI_PHAP_LY_M1_M3.md), có **136 bài kiểm Django trên SQL Server** và **7 bài kiểm nhập SQL**. Các thay đổi 0.5 còn ở bản làm việc, cần dùng đúng thư mục bàn giao mới hoặc commit xuất bản sau này. Bản đối chiếu `e98bcb7` chỉ có 111 bài; bản `fe09b786` có 99 bài và còn hai lỗi ghi đè. [Báo cáo khắc phục cũ](14_KHAC_PHUC_GHI_DE_HO_SO_MINH_CHUNG.md)

## 1. Chuẩn bị Windows và xác minh bản bàn giao

1. Cài **Python 3.13 x64**, **SQL Server Database Engine** bản Express hoặc Developer và **Microsoft ODBC Driver 17 hoặc 18 x64**. Trên máy đã có SQL Server, dùng instance local đang chạy. Tài khoản dùng để kiểm cần quyền tạo và xóa database thử trên instance đó. Có thể dùng SQL Server Management Studio (SSMS) để xác nhận tên kết nối và phiên bản SQL Server. [Python cho Windows](https://www.python.org/downloads/windows/) · [SQL Server và SSMS](https://www.microsoft.com/en-us/sql-server/sql-server-downloads) · [Microsoft ODBC Driver](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server)
2. Mở PowerShell mới và chạy các lệnh dưới đây. Cần thấy Python `3.13.x`, driver 17 hoặc 18 và dịch vụ SQL `Running`. Tên dịch vụ `MSSQLSERVER` tương ứng với server `localhost`. Tên `MSSQL$SQLEXPRESS` tương ứng với `localhost\SQLEXPRESS`. Với instance có tên khác, dùng `localhost\TÊN_INSTANCE` hoặc tên đã kết nối thành công trong SSMS.

   ```powershell
   py -3.13 --version
   Get-OdbcDriver -Name 'ODBC Driver * for SQL Server' -Platform '64-bit' | Select-Object Name
   Get-Service -Name 'MSSQL*' | Where-Object {
       $_.Name -eq 'MSSQLSERVER' -or $_.Name -like 'MSSQL$*'
   } | Select-Object Name, Status
   ```

3. **Hiệp** giữ một thư mục nguồn để chuyển cho nhóm. Khi cần xuất lại từ repo có Git, chạy ở thư mục chứa `manage.py`:

   ```powershell
   $goi = ".local\DT05-kiemthu-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
   py -3.13 .\scripts\export_handover.py $goi
   ```

4. **Mỗi người** dùng một bản sao của thư mục bàn giao để thao tác. Trong PowerShell, mở đúng thư mục có `manage.py` và `BAN_GIAO.json` rồi chạy:

   ```powershell
   py -3.13 .\scripts\export_handover.py --verify .
   (Get-FileHash -LiteralPath .\BAN_GIAO.json -Algorithm SHA256).Hash
   ```

   Hai máy cần cùng báo `VERIFIED` và cùng mã SHA-256 của `BAN_GIAO.json`. Chỉ chuyển thư mục nguồn đã xuất. Thư mục thao tác sẽ có môi trường Python và cấu hình kết nối riêng được tạo ở bước 2.

## 2. Nạp mẫu vào database thử mới

Dùng cùng cửa sổ PowerShell cho các bước 2–4. Khối đầu tạo tên database và tệp cấu hình riêng cho mỗi lượt:

```powershell
$lan = [guid]::NewGuid().ToString('N').Substring(0,8)
$db = "DT05_KiemThu_$lan"
$env:DT05_ENV_FILE = ".env.kiemthu-$lan"
$py = '.\.venv\Scripts\python.exe'
$sql = Read-Host 'Nhap ten SQL Server cua may nay'
"Database $db | Cau hinh $env:DT05_ENV_FILE"
```

Mặc định dùng Windows Authentication. Nếu môi trường của bạn dùng SQL Authentication, trước khi import hãy sao chép `.env.example` thành tệp `$env:DT05_ENV_FILE` và điền `DT05_SQL_USER`, `DT05_SQL_PASSWORD` trong tệp đó. Giữ thông tin này trên máy chạy.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\import_database.ps1 -Server $sql -Database $db
```

Script tạo môi trường Python, cài thư viện, chạy migration và nạp bộ mẫu. Kết quả phải có `DATA READY` và `Database setup completed`. Database mới có **5 chi nhánh, 10 nhân viên, 15 ca, 11 phân công, 5 đơn đổi ca mẫu** và một dòng `ScheduleGate`.

```powershell
& $py manage.py shell -c "from django.db import connection; c=connection.cursor(); c.execute('SELECT @@SERVERNAME, DB_NAME()'); print(c.fetchone())"
```

Tiếp tục khi tên database trả về đúng `$db` vừa tạo. Nếu đang trỏ tới database khác, kiểm tra `DT05_ENV_FILE` và các biến `DT05_SQL_*` được đặt từ trước trong PowerShell. Các biến có sẵn trong tiến trình được ưu tiên hơn tệp cấu hình.

## 3. Chạy các bài kiểm tự động

Chạy trước khi thay đổi dữ liệu trên web. Khối này dừng ở lệnh lỗi và lưu nhật ký vào thư mục tạm của Windows.

```powershell
$log = Join-Path $env:TEMP "$db-tests-$(Get-Date -Format 'yyyyMMdd-HHmmss').txt"
function Invoke-DT05Check {
    $ErrorActionPreference = 'Continue'
    & $py @args 2>&1 | ForEach-Object { [string]$_ } | Tee-Object -FilePath $log -Append
    if ($LASTEXITCODE -ne 0) {
        throw "DT05 check failed with exit code $LASTEXITCODE. See the output above."
    }
}

try {
    Invoke-DT05Check --version
    Invoke-DT05Check -m pip check
    Invoke-DT05Check manage.py check --database default
    Invoke-DT05Check manage.py showmigrations lichca
    Invoke-DT05Check manage.py makemigrations --check --dry-run
    Invoke-DT05Check manage.py seed_demo --full
    Invoke-DT05Check manage.py check_demo_data
    Invoke-DT05Check manage.py test lichca --noinput
    Invoke-DT05Check .\scripts\verify_sql_import.py
} finally {
    "Nhat ky: $log"
}
```

| Hạng mục | Kết quả mong đợi |
|---|---|
| Thư viện và cấu hình | `No broken requirements found` và `System check identified no issues`. |
| Cấu trúc SQL | `[X] 0001_initial`, `[X] 0002_schedule_gate` và `No changes detected`, không kèm cảnh báo mất kết nối. |
| Nạp lại dữ liệu | `Created 0 records`, sau đó `DATA READY`. |
| Django trên SQL Server | Bản 0.5: `Ran 136 tests` và `OK`. Dòng `Web startup stopped` có thể xuất hiện giữa bài mô phỏng lỗi khởi động. |
| Nhập SQL độc lập | **7 dòng `PASS`**, cuối lượt có `Removed disposable database`. |

Django và bộ kiểm nhập SQL tự tạo và dọn database thử riêng. Nếu chỉ chạy 99 bài, xác minh lại bản bàn giao. Nếu có `FAILED`, `ERROR`, bài bị bỏ qua hoặc chạy 0 bài, lưu đoạn lỗi và xử lý trước khi đánh dấu đạt.

## 4. Kiểm từ trình duyệt

Đặt mật khẩu thử ngay trên máy cho các tài khoản hư cấu. Dừng nếu có lỗi khi đặt mật khẩu. Khởi động web trong cửa sổ đang giữ cấu hình của lượt thử:

```powershell
foreach ($ten in 'quanly01','quanly02','nhansu01','dieuphoi01','demo_nv01','demo_nv02','demo_nv04','demo_nv05') {
    & $py manage.py changepassword $ten
    if ($LASTEXITCODE -ne 0) { throw "Cannot set password for $ten." }
}
.\start_server.cmd -Address '127.0.0.1:8016'
```

Đợi dòng `Starting development server`, rồi mở trang đăng nhập. Mỗi lần đổi vai, đăng xuất hoặc dùng hồ sơ trình duyệt riêng. Chọn **ngày 23/11/2026** trong ô **Ngày trong tuần**, rồi bấm **Lọc ca** hoặc **Xem tuần**. Trang phải hiện tuần **23–29/11/2026** theo giờ Berlin. [Đăng nhập](http://127.0.0.1:8016/login/) · [Lịch của tôi trong tuần mẫu](http://127.0.0.1:8016/lich-cua-toi/?tuan=2026-11-23)

### Phân công, công bố và kiểm quyền

| Bài | Thao tác | Kết quả cần quan sát |
|---|---|---|
| T02, T03 | `quanly01` mở **Ca làm việc → CN01 → CA01**, thử chọn NV02 rồi NV03 và bấm **Lưu phân công** sau mỗi lần. | `GIAY_BEP` của NV02 hết **22/11/2026**. NV03 thiếu `IFSG_NHAC`. Mở lại CA01 từ danh sách vẫn thấy **0/2**. |
| T12 | Từ **Tạo ca nháp**, nhập mã thử mới, chọn CN01 và vị trí BEP, nhập bắt đầu 23/11/2026 13:00, kết thúc cùng ngày 12:00, cần 1 người. Bấm **Lưu ca nháp**. | Có lỗi ở trường kết thúc. Quay về danh sách và kiểm mã vừa nhập chưa được tạo. |
| T01, T08, T12 | Xếp NV01 vào CA01, mở lại chi tiết. Trong phiên `demo_nv01`, xem lịch đúng tuần. | CA01 **Nháp**, **1/2**. Màn hình yêu cầu đủ 2 người mới công bố. NV01 chưa thấy CA01 trong lịch. |
| T04, T11 | Trong phiên `quanly02`, mở đường dẫn CA01 đã sao chép từ phiên CN01. Sau đó mở CA02 ở CN02, thử xếp NV01. | CA01 trả **404**. CA02 báo trùng giờ và giữ **0/1**. |
| T01, T08 | `quanly01` thêm NV05 và bấm **Công bố ca**. Mở lại CA01 rồi vào **Lịch của tôi** của `demo_nv01`, `demo_nv05` và `demo_nv02`. | CA01 **Đã công bố**, **2/2**, có người và thời điểm công bố. NV01 và NV05 thấy CA01. NV02 không thấy. |
| Mở lại web | Dừng bằng `Ctrl+C`, chạy lại `start_server.cmd` trong cùng PowerShell rồi mở CA01 và lịch của NV01, NV05, NV02. | CA01 vẫn **Đã công bố, 2/2**. Ba lịch cá nhân tiếp tục cho kết quả như trên. |

### Hai bài thử biểu mẫu cũ

Với **mỗi bài**, dừng web, thực hiện lại bước 2 để có một database mẫu mới và khởi động lại. Mở cả hai tab sửa trước khi lưu tab A. Ở bản 0.6, hai tab sửa dùng `nhansu01`, còn thao tác xếp ca dùng `quanly01`. Ở bản 0.5, dùng `quanly01` cho cả hai việc.

| Bài | Tab A lưu trước | Tab B đang mở từ trước | Sau khi tải lại |
|---|---|---|---|
| Hồ sơ NV05 | **Nhân sự → NV05 → Sửa hồ sơ**. Bỏ chọn **Đang hoạt động** và lưu. | Chỉ sửa họ tên và bấm lưu. Form báo dữ liệu đã thay đổi và có liên kết **Tải lại dữ liệu mới nhất**. | Tên ban đầu và trạng thái **Ngừng hoạt động** vẫn được giữ. NV05 không còn ở ô chọn người trong CA01 và ca vẫn **0/2**. |
| Hạn giấy NV01 | **Nhân sự → NV01 → NV01-GIAY_BEP**. Đổi **Hết hạn** từ 31/12 thành **22/11/2026** và lưu. | Chỉ đổi **Ngày cấp** thành **19/11/2026** và bấm lưu. Form báo xung đột và có liên kết tải lại. | Hạn vẫn **22/11/2026** và ngày cấp vẫn **01/01/2026**. Xếp NV01 vào CA01 ngày 23/11 bị chặn vì hết hạn, ca vẫn **0/2**. |

Khi cần minh chứng riêng theo từng mã, làm thêm T05–T07 cho giờ nghỉ, tổng giờ và Chủ nhật, T12–T13 cho dữ liệu ca sai và ca qua đêm, T14A cho hai thao tác tranh chỗ cuối. Bộ tự động đã kiểm các trường hợp này và phần Q4 về cảnh báo trên **ca tương lai đã công bố**. Khi thử Q4 trên trình duyệt, chọn một ca còn sắp tới và có minh chứng bao phủ ngày ca rồi mới rút hạn giấy. [Kịch bản và kết quả mong đợi](04_NGHIEM_THU.md) · [Kiểm thử công bố và cảnh báo](../lichca/test_publication.py)

## 5. Xử lý lỗi và ghi kết quả

| Hiện tượng | Cách kiểm và chạy lại |
|---|---|
| `py -3.13` không tìm thấy | Cài Python 3.13 x64 có trình khởi chạy `py`, rồi mở PowerShell mới. |
| Driver không có trong danh sách, hoặc import báo không tìm được driver | Cài ODBC 17/18 x64. Nếu có cả hai, có thể chỉ định `-Driver 'ODBC Driver 18 for SQL Server'` khi import. |
| `08001` hoặc hết thời gian kết nối | Kiểm dịch vụ SQL đang chạy. Thử đúng server và chế độ xác thực trong SSMS. Nếu đã nhập sai tên, dùng lại đúng server ở bước 2. |
| Import được nhưng test thiếu quyền tạo hoặc xóa database | Dùng tài khoản được cấp quyền tạo và dọn database thử trên instance dùng để kiểm. Chạy lại bước 3. |
| CA01 có người ngay khi bắt đầu, hoặc kiểm mẫu báo khác biệt sau thao tác web | Để thử lại từ **0/2**, tạo database mới theo bước 2. Để tiếp tục buổi cũ, khởi động web với đúng tệp cấu hình của buổi đó. |
| Không thấy CA01 trong lịch cá nhân | Xem lại tên tài khoản trên đầu trang, tuần **23–29/11/2026** và trạng thái công bố của CA01. |
| Cổng `8016` đã bận | Dùng `8017` ở lệnh khởi động và địa chỉ trình duyệt. |

Mỗi thành viên dùng một bản [biên bản kiểm thử M3](MAU_BIEN_BAN_KIEM_THU_M3.md), đính kèm nhật ký và ảnh kết quả. Khi có lỗi, ghi bước gây lỗi, kết quả thực tế và bằng chứng sau khi chạy lại.

Chốt **M3 kỹ thuật đạt trên cả hai máy** khi Hiệp và Chung cùng dùng một bản bàn giao và các bài bắt buộc ở trên đều đạt. Toàn bộ DT05 còn cần nghiệm thu **YC10–YC11** cho gửi và duyệt đổi ca với T09, T10, T14B/C, T15. Minh chứng cá nhân và xác nhận chính thức theo từng mốc được ghi theo việc thực tế đã làm. [Việc còn cần xác nhận](14_KHAC_PHUC_GHI_DE_HO_SO_MINH_CHUNG.md#bước-tiếp-theo-của-nhóm)
