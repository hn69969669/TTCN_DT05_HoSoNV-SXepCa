# Cài đặt và nghiệm thu kỹ thuật DT05 trên từng máy Windows

**Bản 20 là bản dùng cho lượt kiểm mới:** migrate đến 0011 (12 mục), bộ mã có 296 bàiDjango và 7 bàiimport SQL. Ba kiểm đồng thời mới tạo lại ScheduleGate trong setUp của TransactionTestCase vì flush xóa cả dữ liệu migration. Dùng [báo cáo M5](24_BAO_CAO_KIEM_THU_M5.md) để đối chiếu kết quả thực và [caT20–T28](04_NGHIEM_THU.md#bộ-kiểm-hiện-hành-theo-tài-liệu-20). T16 giờ chỉ HR  duyệt; giảm/hủy ca đã công bố chỉ Operations. Kịch bản lịch sử dùngIFSG_NHAC chuyển sangIFSG_NHAC ở bộ mặc định. Các số 227/248/0007 trong đoạn có ngày phía dưới là lịch sử.

**Nhóm N01 · Nguyễn Hữu Hiệp và Lê Thành Chung**

**Mốc lịch sử trước mở rộng 0007, ngày 04/12/2026.** Bộ mã lúc đó có **248 bài kiểm Django** và **7 bài kiểm import SQL**, gồm 13 bài mới cho cảnh báo hồ sơ và quyền M4; [kết quả chốt và manifest](21_RA_SOAT_VA_HOAN_THIEN_M1_M4.md). Dùng `nhansu01` để ghi hồ sơ, minh chứng và lịch nền; `quanly01`/`dieuphoi01` tác nghiệp ca trong phạm vi được giao. Làm thêm [bài Q3/Q4](04_NGHIEM_THU.md#bài-bổ-sung-ngày-2711-cho-q3-và-q4), luồng đổi ca có đối tác xác nhận, T16/T17 ở mục 4 và T18/T19 trong báo cáo rà soát.

Hai thành viên dùng cùng một bản mã hoặc cùng manifest bàn giao, tự cài trên máy mình và ghi kết quả riêng. Dùng mã và dấu vân tay trong báo cáo 24; commit nền riêng không gồm các sửa đổi chưa commit của lượt đó. Số 99/111/136/227/235 bài và các SHA trong báo cáo cũ là lịch sử phiên bản. [Việc cần xác minh trên máy Chung](06_BUOC_TIEP_THEO.md)

## 1. Chuẩn bị Windows và xác minh bản bàn giao

1. Cài **Python 3.13 x 64**, **SQL Server Database Engine** bản Express hoặc Developer và **Microsoft ODBC Driver 17 hoặc 18 x 64**. Trên máy đã có SQL Server, dùng instance local đang chạy. Tài khoản dùng để kiểm cần quyền tạo và xóa database thử trên instance đó. Có thể dùng SQL Server Management Studio (SSMS) để xác nhận tên kết nối và phiên bản SQL Server. [Python cho Windows](https://www.python.org/downloads/windows/) · [SQL Server và SSMS](https://www.microsoft.com/en-us/sql-server/sql-server-downloads) · [Microsoft ODBC Driver](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server)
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

Script tạo môi trường Python, cài thư viện, chạy migration và nạp bộ mẫu. Kết quả phải có `DATA READY` và `Database setup completed`. Bộ đầy đủ mới có **5 chi nhánh, 5 vị trí, 10 nhân viên, 29 minh chứng, 16 ca, 5 khoảng nghỉ, 11 phân công, 5 đơn đổi ca** và một dòng `ScheduleGate(id=1)`.

Khi nâng database đang dùng, chạy `manage.py migrate` và `manage.py showmigrations lichca` bằng cấu hình của máy đó. Migration không tự biến bộ mẫu cũ thành bộ cài mới: giữ hồ sơ, phân công và quyết định đang có. Dùng database mới ở bước này khi cần thử bộ đầy đủ nguyên trạng; chỉ chạy `seed_demo`/`check_demo_data` trong quy trình kiểm mẫu chủ động.

```powershell
& $py manage.py shell -c "from django.db import connection; c=connection.cursor(); c.execute('SELECT @@SERVERNAME, DB_NAME()'); print(c.fetchone())"
```

Tiếp tục khi tên database trả về đúng `$db` vừa tạo. Nếu đang trỏ tới database khác, kiểm tra `DT05_ENV_FILE` và các biến `DT05_SQL_*` được đặt từ trước trong PowerShell. Các biến có sẵn trong tiến trình được ưu tiên hơn tệp cấu hình.

## 3. Chạy các bài kiểm tự động

Chạy trước khi thay đổi dữ liệu trên web. Khối này dừng ở lệnh lỗi và lưu nhật ký vào thư mục tạm của Windows.

```powershell
$log = Join-Path $env:TEMP "$db-tests-$(Get-Date -Format 'yyyyMMdd-HHmmss').txt"
$dt05PreviousTestDatabase = $env:DT05_TEST_DATABASE
$env:DT05_TEST_DATABASE = 'test_DT05_KiemTra_' + [guid]::NewGuid().ToString('N').Substring(0,12)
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
    $env:DT05_TEST_DATABASE = $dt05PreviousTestDatabase
    "Nhat ky: $log"
}
```

| Hạng mục | Kết quả mong đợi |
|---|---|
| Thư viện và cấu hình | `No broken requirements found` và `System check identified no issues`. |
| Cấu trúc SQL | Cả 12 migration `lichca` đều `[X]` đến `0011_minor_evening_clearance`, gồm hai nhánh `0003_alter_assignment_public_code`/`0003_ifsg_verification` và điểm ghép `0006_merge_assignment_codes`; `No changes detected`, không cảnh báo mất kết nối. |
| Nạp lại dữ liệu | `Created 0 records`, sau đó `DATA READY`. |
| Django trên SQL Server | `Ran 296 tests` và `OK` cho bản rà soát 04/12. Dòng `Web startup stopped` có thể xuất hiện trong bài mô phỏng lỗi khởi động; kết luận theo dòng tổng kết cuối. |
| Nhập SQL độc lập | **7 dòng `PASS`**, cuối lượt có `Removed disposable database`. |

Django và bộ kiểm nhập SQL tự tạo và dọn database thử riêng; khối lệnh đặt tên ngẫu nhiên để không dùng lại database thử của lượt khác. Chạy hai bộ lần lượt theo khối lệnh, đợi bộ Django kết thúc trước import. Nếu số bài khác 296, xác minh bản bàn giao và ghi đúng số thực chạy. Nếu có `FAILED`, `ERROR`, bài bị bỏ qua hoặc chạy 0 bài, lưu lỗi và xử lý trước khi đánh dấu đạt.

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
| T02, T03 | `quanly01` mở **Ca làm việc → CN01 → CA01**, xem trạng thái NV02/NV03. Người bị chặn không có nút **Thêm vào ca**. Khi cần thử bổ sung, dùng `nhansu01` xác minh đúng giấy/đào tạo rồi quản lý tải lại. | `IFSG_NHAC` của NV02 hết **22/11/2026**, NV03 thiếu `IFSG_NHAC`. Trước bổ sung ca giữ **0/2**. POST trực tiếp với người không đủ điều kiện cũng bị chặn trong bộ tự động. |
| T12 | Từ **Tạo ca nháp**, chọn mã mới, CN01/BEP, ngày 23/11/2026, vào 13:00, ra 12:00. Mở **Tùy chọn ngày và đổi giờ**, đặt **Ngày kết thúc riêng** là 22/11/2026 rồi lưu. | Biểu mẫu báo giờ/ngày kết thúc sai, không tạo mã ca. Khi không chọn ngày kết thúc riêng, giờ ra sớm hơn được hiểu là ca qua đêm hợp lệ để kiểm tiếp các quy tắc. |
| T01, T08, T12 | Xếp NV01 vào CA01, mở lại chi tiết. Trong phiên `demo_nv01`, xem lịch đúng tuần. | CA01 **Nháp**, **1/2**. Màn hình yêu cầu đủ 2 người mới công bố. NV01 chưa thấy CA01 trong lịch. |
| T04, T11 | Trong phiên `quanly02`, mở đường dẫn CA01 đã sao chép từ phiên CN01. Sau đó mở CA02 ở CN02, thử xếp NV01. | CA01 trả **404**. CA02 báo trùng giờ và giữ **0/1**. |
| T01, T08 | `quanly01` thêm NV05 và bấm **Công bố ca**. Mở lại CA01 rồi vào **Lịch của tôi** của `demo_nv01`, `demo_nv05` và `demo_nv02`. | CA01 **Đã công bố**, **2/2**, có người và thời điểm công bố. NV01 và NV05 thấy CA01. NV02 không thấy. |
| Mở lại web | Dừng bằng `Ctrl+C`, chạy lại `start_server.cmd` trong cùng PowerShell rồi mở CA01 và lịch của NV01, NV05, NV02. | CA01 vẫn **Đã công bố, 2/2**. Ba lịch cá nhân tiếp tục cho kết quả như trên. |

### Hai bài thử biểu mẫu cũ

Với **mỗi bài**, dừng web, thực hiện lại bước 2 để có một database mẫu mới và khởi động lại. Mở cả hai tab sửa bằng `nhansu01` trước khi lưu tab A; dùng `quanly01` khi xếp ca. Quản lý không có quyền ghi hồ sơ/minh chứng trong bản hiện hành.

| Bài | Tab A lưu trước | Tab B đang mở từ trước | Sau khi tải lại |
|---|---|---|---|
| Hồ sơ NV05 | **Nhân sự → NV05 → Sửa hồ sơ**. Bỏ chọn **Đang hoạt động** và lưu. | Chỉ sửa họ tên và bấm lưu. Form báo dữ liệu đã thay đổi và có liên kết **Tải lại dữ liệu mới nhất**. | Tên ban đầu và trạng thái **Ngừng hoạt động** vẫn được giữ. NV05 không còn ở ô chọn người trong CA01 và ca vẫn **0/2**. |
| Hạn giấy NV01 | **Nhân sự → NV01 → NV01-IFSG_NHAC**. Đổi **Hết hạn** từ 21/11/2028 thành **22/11/2026** và lưu. | Chỉ đổi **Ngày cấp** thành **19/11/2026** và bấm lưu. Form báo xung đột và có liên kết tải lại. | Hạn vẫn **22/11/2026** và ngày cấp vẫn **01/01/2026**. Xếp NV01 vào CA01 ngày 23/11 bị chặn vì hết hạn, ca vẫn **0/2**. |

Khi cần minh chứng riêng theo từng mã, làm thêm T05–T07 cho giờ nghỉ, tổng giờ và Chủ nhật, T12–T13 cho dữ liệu ca sai và ca qua đêm, T14A cho hai thao tác tranh chỗ cuối. Bộ tự động đã kiểm các trường hợp này và phần Q4 về cảnh báo trên **ca tương lai đã công bố**. Khi thử Q4 trên trình duyệt, chọn một ca còn sắp tới và có minh chứng bao phủ ngày ca rồi mới rút hạn giấy. [Kịch bản và kết quả mong đợi](04_NGHIEM_THU.md) · [Kiểm thử công bố và cảnh báo](../lichca/test_publication.py)

### Nhiều lần nghỉ và đổi ca M4

1. `quanly01` tạo ca nháp CN01/BEP, 09:00–17:30, dùng **Thêm lần nghỉ** để nhập 11:00–11:15 và 14:00–14:15. Lưu, mở lại và kiểm hai dòng nghỉ cùng **480 phút làm thực**. Khi thử phân công/công bố, chọn ngày còn tương lai và hồ sơ bao phủ ngày đó.
2. Trên database thử, tạo hai ca CN01/BEP vào hai ngày thường còn tương lai, mỗi ca 09:00–13:00, cần một người. Xếp NV01 vào ca A, NV04 vào ca B rồi công bố; kiểm giờ nghỉ và các ca khác của cả hai người trước khi tiếp tục.
3. `demo_nv04` mở đúng tuần trong **Lịch của tôi**, bật **Sẵn sàng đổi** cho ca B. `demo_nv01` chọn **Đề nghị đổi** từ ca A, chọn B và gửi. Hai lịch vẫn giữ nguyên, đơn là **Chờ đối tác** (`WAITING_PARTNER`).
4. Quản lý chưa được duyệt khi thiếu đồng ý. `demo_nv04` mở **Đơn đổi ca** và đồng ý; đơn chuyển **Chờ quản lý** (`PENDING`). `quanly01` duyệt, rồi tải lại đơn và hai lịch: NV01 nhận B, NV04 nhận A; mã phản ánh người mới, cả hai tắt chia sẻ. Bấm duyệt lại giữ kết quả.
5. Ở lượt riêng, thử đối tác từ chối (`DECLINED`), quản lý từ chối có lý do (`REJECTED`), hoặc HR rút hạn giấy sau khi đối tác đồng ý rồi quản lý duyệt. Cả ba nhánh phải giữ hai chủ sở hữu hiện có; nhánh mất điều kiện giữ đơn chờ và giải thích phù hợp quyền. T14B/C về đồng thời và rollback chạy bằng bộ tự động trên database thử.

### Hồ sơ tự khai và xóa ca nháp

1. Đăng nhập `demo_nv02`, mở **Hồ sơ của tôi**, sửa số điện thoại và email liên hệ, bấm **Lưu thay đổi** rồi tải lại. Mở **Thêm giấy tờ**, nhập IFSG_NHAC bằng bàn phím và để trống tệp; gửi và kiểm trạng thái **Chờ xác nhận**. Làm lại với IFSG_NHAC có PDF mẫu, rồi thử lỗi ngày để thấy dữ liệu đã gõ còn nguyên.
2. `nhansu01` mở **Xác nhận hồ sơ**, đọc dữ liệu, mở tệp nếu có và duyệt một yêu cầu. Thử trả lại không lý do (bị chặn), trả lại có lý do rồi `demo_nv02` sửa và gửi lại. Kiểm giấy IFSG_NHAC cũ đã hết hạn vẫn chặn xếp NV02 và yêu cầu cũ vẫn còn trong lịch sử.
3. `quanly01` mở một ca nháp trống và một ca nháp hai người, bấm **Xóa ca nháp**, kiểm danh sách người bị gỡ rồi **Quay lại**; dữ liệu phải giữ nguyên. Mở lại và xác nhận xóa, sau đó kiểm ca và phân công đã biến mất. Thử ca đã công bố, ca có lịch sử đổi ca và tài khoản chi nhánh khác: phải bị chặn và giữ nguyên.
4. Ảnh đối chiếu và log của lượt Hiệp ngày 03/12 ở [thư mục bằng chứng](../PHOI_HOP_AI/hiep/bang_chung/20261203-ho-so-ca-nhap-ui/). Số bài thực chạy và kết quả từng bước ghi vào [biên bản](MAU_BIEN_BAN_KIEM_THU_M3.md); không đánh dấu đạt UI chỉ từ log tự động.

## 5. Xử lý lỗi và ghi kết quả

| Hiện tượng | Cách kiểm và chạy lại |
|---|---|
| `py -3.13` không tìm thấy | Cài Python 3.13 x 64 có trình khởi chạy `py`, rồi mở PowerShell mới. |
| Driver không có trong danh sách, hoặc import báo không tìm được driver | Cài ODBC 17/18 x 64. Nếu có cả hai, có thể chỉ định `-Driver 'ODBC Driver 18 for SQL Server'` khi import. |
| `08001` hoặc hết thời gian kết nối | Kiểm dịch vụ SQL đang chạy. Thử đúng server và chế độ xác thực trong SSMS. Nếu đã nhập sai tên, dùng lại đúng server ở bước 2. |
| Import được nhưng test thiếu quyền tạo hoặc xóa database | Dùng tài khoản được cấp quyền tạo và dọn database thử trên instance dùng để kiểm. Chạy lại bước 3. |
| CA01 có người ngay khi bắt đầu, hoặc kiểm mẫu báo khác biệt sau thao tác web | Để thử lại từ **0/2**, tạo database mới theo bước 2. Để tiếp tục buổi cũ, khởi động web với đúng tệp cấu hình của buổi đó. |
| Không thấy CA01 trong lịch cá nhân | Xem lại tên tài khoản trên đầu trang, tuần **23–29/11/2026** và trạng thái công bố của CA01. |
| Cổng `8016` đã bận | Dùng `8017` ở lệnh khởi động và địa chỉ trình duyệt. |

Mỗi thành viên dùng một bản [biên bản kiểm thử M3](MAU_BIEN_BAN_KIEM_THU_M3.md), đính kèm nhật ký và ảnh kết quả. Khi có lỗi, ghi bước gây lỗi, kết quả thực tế và bằng chứng sau khi chạy lại.

Chốt **M3 kỹ thuật đạt trên cả hai máy** khi hai thành viên cùng bản bàn giao và các bài M3 bắt buộc đều đạt. Khi nghiệm thu M4, ghi thêm nhiều lần nghỉ, Q3/Q4 và **YC10–YC11** theo T09/T10/T14B–C/T15 ở trên. Kết quả tự động trên máy Hiệp không thay cho biên bản máy Chung hoặc xác nhận mốc chính thức. [Bước tiếp theo](06_BUOC_TIEP_THEO.md)
