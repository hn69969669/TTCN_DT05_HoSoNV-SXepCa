# DT05 · Hồ sơ nhân viên và xếp ca

**Hướng dẫn hiện hành:** [cài local/demo](scripts/HUONG_DAN_IMPORT.md) · [chuẩn bị staging/production](scripts/TRIEN_KHAI_PRODUCTION.md) · [diễn tập phục hồi SQL và tệp](scripts/DIEN_TAP_PHUC_HOI.md) · [pilot một chi nhánh và biên bản bàn giao](scripts/PILOT_CHI_NHANH.md). Các kết quả kèm ngày bên dưới là mốc lịch sử, không đại diện cho phiên bản đang triển khai. Bộ hồ sơ M5 đóng gói giữ nguyên bằng chứng lịch sử; không dùng mốc 0011 hoặc kết quả 7/7 của bộ cài SQL đã ngừng hỗ trợ để nghiệm thu bản mới.

**M6 ngày 08/12/2026:** [bộ tài liệu và báo cáo thực tập Word/PDF](HO_SO_DT05/M6_BAN_GIAO/README.md), cập nhật bằng chứng M5 298/298 + 7/7. Bổ sung vận hành, bàn giao và mẫu nhật ký. Slide tạm dừng theo yêu cầu mới nhất; thông tin trường và xác nhận thực tế còn chờ.

**M4/M5 ngày 08/12/2026:** [chốt M4](HO_SO_DT05/27_CHOT_PHAM_VI_M4.md), [báo cáo M5](HO_SO_DT05/24_BAO_CAO_KIEM_THU_M5.md), [bộ bàn giao M5](HO_SO_DT05/M5_BAN_GIAO/README.md). 298/298 Django và 7/7 import SQL đạt trên commit d75d81e; Chung/UAT còn chờ bằng chứng.

**Mốc lịch sử 04/12/2026 theo tài liệu 20:** schema 0011,21 model, mặc định 3 loại chứng từ, 29 minh chứng trong bộ đầy đủ. HR độc quyền xác minh/duyệt hồ sơ; Operations độc quyền giảm/hủy ca đã công bố. Đã mở trần 10 h có bình quân, lao động đêm/chưa thành niên, giờ nơi khác, bù nghỉ/lễ 16 bang và đăng ký ca mở. [Báo cáo triển khai](HO_SO_DT05/22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md) · [Sử dụng](HO_SO_DT05/23_HUONG_DAN_SU_DUNG.md) · [Kiểm thửM5](HO_SO_DT05/24_BAO_CAO_KIEM_THU_M5.md) · [M6/demo 15 phút](HO_SO_DT05/25_BAO_CAO_M6_VA_DEMO_15_PHUT.md). Các kết quả/ngưỡng 0007/8 h/GIAY_BEP và quyền duyệt cũ trong các mục có ngày phía dưới là lịch sử đã được thay thế.

Nhóm N01 — Nguyễn Hữu Hiệp và Lê Thành Chung.

**Phối hợp AI hai máy:** đọc [trạng thái Hiệp/Chung, thư trao đổi và công cụ đối chiếu bằng chứng](PHOI_HOP_AI/README.md). Chung pull main để nhận cùng thư mục, chạy kiểm trên máy mình rồi push báo cáo và câu hỏi trong đó.

Dự án dùng Django 5.2, Python 3.13 và SQL Server qua mssql-django/pyodbc.

**Rà soát M1–M4 ngày 04/12/2026:** đã sửa cảnh báo giấy gia hạn chưa hiệu lực/IfSG và quyền xem đơn đổi ca cá nhân khi có thêm vai trò ở chi nhánh khác. [Báo cáo đối chiếu từng mốc, yêu cầu và kết quả kiểm](HO_SO_DT05/21_RA_SOAT_VA_HOAN_THIEN_M1_M4.md) · [Việc tiếp theo để đóng hồ sơ](HO_SO_DT05/06_BUOC_TIEP_THEO.md). Xác nhận M2 chính thức và kết quả độc lập của Chung vẫn chờ minh chứng; các bản kiểm dưới đây là lịch sử từng lượt.

**Cập nhật 04/12/2026:** đồng bộ giao diện Django Admin và ứng dụng, tổng quan theo vai trò, Sổ ca/Lịch tuần, phân công, đổi ca và xác nhận hồ sơ. Gồm hồ sơ tự khai và migration 0007 của bản bổ sung trước. [Thiết kế và kết quả UI](HO_SO_DT05/20_THIET_KE_LAI_GIAO_DIEN.md), [kiểm thử bản bàn giao](PHOI_HOP_AI/hiep/bang_chung/20261204-160354-73d966/KET_QUA.md).

**Bổ sung và kiểm lại ngày 03/12/2026:** thêm hồ sơ tự khai của nhân viên, hàng chờ duyệt và xóa ca nháp có xem trước; đạt **227/227 kiểm thử SQL Server** (35 bài mới), **7/7 kiểm import SQL**. Database `DT05_Demo` đã lên đủ 8 mục migration đến `0007_employee_contact_email_employee_phone_and_more`. Mã đang ở working tree, chưa commit/push tại thời điểm ghi. [Kết quả, ảnh và phần Chung cần kiểm độc lập](HO_SO_DT05/19_TICH_HOP_MAIN.md#bổ-sung-hồ-sơ-tự-khai-và-xóa-ca-nháp-ngày-03122026). [Bằng chứng chốt có dấu vân tay mã và checksum log](PHOI_HOP_AI/hiep/bang_chung/20261203-200402-9edf7e/ket_qua.json).

**Bản tích hợp ngày 28/11/2026** ghép giao diện tổng quan/cảnh báo và mã phân công dễ đọc với lập ca nhiều lần nghỉ, vai trò HR/Điều phối và đổi ca có đối tác xác nhận. Chạy `migrate` để nối cả hai lịch sử nâng cấp tại `0006_merge_assignment_codes` rồi áp dụng 0007. [Thay đổi, cách nâng cấp và kiểm thử](HO_SO_DT05/19_TICH_HOP_MAIN.md).

**Bản kỹ thuật 0.7 ngày 27/11/2026** rút gọn ngày/giờ ca, hỗ trợ nhiều lần nghỉ, tạo ca tương tự, chọn ứng viên ngay trên chi tiết ca và hoàn thiện đổi ca có đối tác xác nhận trước khi quản lý duyệt. Bộ đầy đủ có 16 ca và 5 khoảng nghỉ. [Cách dùng và nâng cấp](HO_SO_DT05/18_TOI_UU_LAP_CA_VA_DOI_CA.md).

**Bản kỹ thuật 0.6 ngày 27/11/2026** bổ sung quỹ Chủ nhật cho người vào làm giữa năm và xử lý ca đã công bố khi nhân viên mất điều kiện. Bộ mẫu có tài khoản Nhân sự `nhansu01` và Điều phối `dieuphoi01`. [Quy tắc, quyền, cách nâng cấp và trình diễn](HO_SO_DT05/17_CA_SAU_CONG_BO_VA_CHU_NHAT.md).

**Bản kỹ thuật 0.5 ngày 27/11/2026:** tiếp nhận phần trả lời pháp lý, bổ sung kiểm chứng nhận IfSG và LMHV, nghỉ nội ca, tổng giờ trong cửa sổ 24 giờ và thông tin tối thiểu liên chi nhánh. Giữ giới hạn mô phỏng 8 giờ/11 giờ; các cơ chế bù và quyết định nội bộ còn mở. [Thay đổi, cách nâng cấp và kết quả kiểm](HO_SO_DT05/16_TIEP_NHAN_PHAN_HOI_PHAP_LY_M1_M3.md).

Khi nâng cấp dữ liệu đang dùng, xem kế hoạch migration, xác định đúng môi trường và sao lưu trước. Sau khi áp dụng, chạy `manage.py migrate --check` ở profile phù hợp để chắc rằng toàn bộ migration của SHA đang chạy đã áp dụng. Với staging/production dùng [lệnh duy trì riêng](scripts/TRIEN_KHAI_PRODUCTION.md), không dùng bộ khởi động demo.
Khung ban đầu có trang chủ, Django Admin và ứng dụng lichca để phát triển nghiệp vụ.

## Chạy demo cục bộ trên máy Hiệp

Nếu dùng **DT05_Demo đã đánh dấu demo**, mở [bản demo cục bộ](HO_SO_DT05/28_DEMO_CUC_BO.md) trên cổng **8082**. Dùng `scripts/start_local_demo.ps1 -Server 'localhost\HIEP' -Database 'DT05_Demo'` với Python của repo (hoặc truyền `-Python` khi dùng venv chung). Mở `http://127.0.0.1:8082/` cho nghiệp vụ hoặc `/admin/` cho tài khoản kỹ thuật. Không dùng `start_server.cmd` hay `runserver` trên DB đã đánh dấu: bộ mở demo không tự nạp lại hay tạo thêm DB.

### Khởi động phát triển với DB chưa đánh dấu demo

Mở PowerShell trong thư mục dự án. Cấu hình local đã lưu ở .env. Bấm đúp [start_server.cmd](start_server.cmd), hoặc chạy:

```powershell
.\start_server.cmd
```

Script chuẩn bị `.venv`/thư viện nếu thiếu, kiểm kết nối SQL Server, tạo database nếu thiếu và chạy migration trước khi mở web. Chỉ nạp bộ mẫu khi chưa có dữ liệu nghiệp vụ. Khi database đã có dữ liệu, giữ nguyên hồ sơ, lịch nền, phân công và tài khoản, kể cả tài khoản mẫu đã khóa. Lỗi kết nối hoặc migration vẫn dừng khởi động. Lệnh import/`seed_demo` và `check_demo_data` riêng vẫn đối chiếu mẫu nghiêm ngặt và báo xung đột; dùng các lệnh đó khi chủ động kiểm hoặc phục hồi mẫu.

Lệnh Django quen thuộc cũng tự kiểm SQL/migration và khởi tạo mẫu nếu database trống (cần có môi trường Python sẵn):

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

Việc chuẩn bị dữ liệu chỉ chạy một lần khi bật server, không chạy lại theo mỗi lần autoreload code. Để đổi instance/database/cổng từ script:

```powershell
.\start_server.cmd -Server 'localhost\HIEP' -Database 'DT05_Dev' -Address '127.0.0.1:8001'
```

Thông số SQL truyền vào được lưu trong `.env`. Thêm `-InstallDependencies` nếu vừa cập nhật requirements; `-NoReload` nếu muốn tắt autoreload. Dừng server bằng Ctrl+C. Script này dùng cho phát triển/demo local; kiểm dữ liệu trước khi nhận request, không chạy migration song song với request.

Đặt `$env:DT05_ENV_FILE = '.env.m3-chung'` trước các lệnh nếu muốn dùng cấu hình tổng duyệt riêng. Cài đặt, Django và script kiểm import cùng đọc tệp được chọn; `.env` mặc định được giữ nguyên.

Mở http://127.0.0.1:8000/ hoặc http://127.0.0.1:8000/admin/.
Thông số localhost\HIEP, Windows Authentication và ODBC Driver 17 là cấu hình của máy Hiệp. Máy khác dùng thông số SQL Server được phê duyệt của máy đó. Không tạo DB mới nếu chỉ đang mở lại bản demo đã chuẩn bị.

Để tạo tài khoản quản trị, chạy lệnh sau và tự nhập thông tin:

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

## Cài trên máy Chung hoặc máy mới

Để kiểm thử từ máy Windows mới đến nghiệm thu M3, dùng [quy trình kiểm thử DT05 và mẫu ghi kết quả](HO_SO_DT05/15_HUONG_DAN_KIEM_THU_WINDOWS.md). Quy trình dùng cùng bản bàn giao cho hai thành viên và một database thử riêng trên từng máy.

Có thể dùng [script tự tạo database và nhập dữ liệu mẫu](scripts/HUONG_DAN_IMPORT.md).
Sau khi cài Python/SQL Server/ODBC, chạy tại thư mục dự án:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\import_database.ps1 -Server '.\SQLEXPRESS'
```

Thay tên server theo máy nhận. Script mặc định tạo database, migrate, nạp **bộ mẫu đầy đủ** rồi tự kiểm schema/dữ liệu: 5 chi nhánh, 5 vị trí, 10 nhân viên, 16 ca, 5 khoảng nghỉ, 11 phân công, 5 đơn đổi ca. Danh mục EvidenceType có đúng 3 loại; các bảng vận hành mới ban đầu rỗng, ScheduleGate có 1 dòngid=1. Bảng `EvidenceSubmission` ban đầu rỗng, chỉ có dữ liệu khi nhân viên gửi yêu cầu. Tài khoản mẫu tự tạo không có mật khẩu đăng nhập; tự đặt mật khẩu local bằng `manage.py changepassword TEN_TAI_KHOAN`. Dùng `-SkipSeed` nếu chỉ tạo bảng, `-BasicDemo` nếu cần bộ nhỏ cũ. Chạy lại không tạo trùng; khác dữ liệu mẫu cùng khóa sẽ báo lỗi và rollback lần nạp. Liên hệ nhân viên tự nhập được giữ khi seed lặp. Các bước thủ công tương đương nằm bên dưới.

Django migration là nguồn duy nhất để cài hoặc nâng cấp schema. Bộ cài SQL độc lập dừng ở 0011 đã ngừng hỗ trợ; không chạy lại file SQL cũ trên database đang dùng. Xem [cài mới và nâng cấp](scripts/HUONG_DAN_IMPORT.md) và [diễn tập phục hồi](scripts/DIEN_TAP_PHUC_HOI.md).

1. Cài Python 3.13, SQL Server và ODBC Driver 17 hoặc 18.
2. Clone repo rồi mở PowerShell tại thư mục có manage.py.
3. Chạy:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

4. Điền chuỗi ngẫu nhiên vừa tạo vào DJANGO_SECRET_KEY trong .env.
   Điền DT05_SQL_HOST theo Server name đăng nhập được bằng SSMS và DT05_SQL_DRIVER theo driver đã cài.
   Hai trường user/password để trống dùng Windows Authentication.
   Với SQL Authentication, điền tài khoản database vào .env trên máy mình.
   Tệp .env được Git bỏ qua.
4. Trong SSMS, tạo database dự án:

```sql
IF DB_ID(N'DT05_Dev') IS NULL
    CREATE DATABASE DT05_Dev;
```

5. Chạy lần lượt:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py seed_demo --manager TEN_DANG_NHAP_LOCAL
.\.venv\Scripts\python.exe manage.py runserver
```

DT05_SQL_TRUST_CERTIFICATE=yes dành cho SQL Server local khi phát triển.
Khi triển khai máy chủ dùng chung, cấu hình xác thực và chứng chỉ theo môi trường đó.

## Nền tảng để phát triển

Bắt đầu từ [việc tiếp theo của Hiệp và Chung](HO_SO_DT05/06_BUOC_TIEP_THEO.md).

- [Hồ sơ trình duyệt M2 và tài liệu thiết kế](HO_SO_DT05/README.md)
- [Lộ trình 18 buổi](LO_TRINH_DT05.md)
- [Hướng dẫn làm việc và chuẩn bị M2](BAT_DAU_DT05.md)

Mỗi máy có database riêng. Chia sẻ models, migration và dữ liệu giả lập qua Git.

M3 đã có các màn hình quản lý hồ sơ và minh chứng, tạo và sửa ca nháp, phân công, công bố và xem lịch cá nhân. Dịch vụ kiểm tra quyền chi nhánh, điều kiện hồ sơ, trùng lịch, giờ làm, thời gian nghỉ và số Chủ nhật nghỉ khi lưu. Lệnh `seed_demo` đọc bộ JSON và nạp dữ liệu thử.

Ngày 26/11 bổ sung kiểm ngày vào làm, chặn ghi đè ca từ form cũ, nhập lịch nền Chủ nhật theo năm và gắn tài khoản bằng lệnh quản trị. Giờ ca luôn kèm độ lệch UTC để phân biệt giờ lặp tại Berlin. [Kết quả sửa và các bước hoàn tất M1–M3](HO_SO_DT05/12_HOAN_THIEN_M1_M3.md).

Ngày 27/11 bổ sung chặn ghi đè hồ sơ và minh chứng từ form cũ, gồm chi nhánh được nhận ca và người xác minh. Khi bị chặn, chọn **Tải lại dữ liệu mới nhất** rồi đối chiếu trước khi lưu. [Kết quả 111 kiểm thử SQL Server và 7 kiểm import](HO_SO_DT05/14_KHAC_PHUC_GHI_DE_HO_SO_MINH_CHUNG.md).

## Tài khoản nghiệp vụ và lịch Chủ nhật

DT05 có **3 tác nhân nghiệp vụ**: Admin nghiệp vụ, Quản lý chi nhánh và Nhân viên. Không cấp HR, OPERATIONS hay quản lý vùng. Các mô tả phân quyền cũ trong báo cáo ghi ngày tiếp tục được giữ như chứng cứ lịch sử. Xem [hướng dẫn sử dụng theo vai trò](HO_SO_DT05/23_HUONG_DAN_SU_DUNG.md).

- **Tài khoản cài đặt:** dùng superuser riêng do người vận hành thiết lập, không gắn hồ sơ nhân viên hay vai trò chi nhánh. Trong ứng dụng chỉ vào **Quản lý tài khoản** để cấp hoặc sửa Admin nghiệp vụ; quyền kỹ thuật vẫn được quản lý riêng trong Django Admin.
- **Admin nghiệp vụ:** có phạm vi toàn hệ thống để quản lý cấu hình và tài khoản nhân viên/quản lý, nhưng không có `is_staff` hay `is_superuser` và không thể cấp/sửa Admin nghiệp vụ. Màn quản lý tài khoản không sửa tài khoản kỹ thuật.
- **Quản lý chi nhánh:** quản lý lịch, đơn nghỉ, đổi ca, ca mở và điều chỉnh ca trong phạm vi được giao; xác minh hồ sơ ở chi nhánh chính của nhân viên. Có thể cấp nhiều chi nhánh cụ thể mà không cần thêm vai trò cấp vùng.
- **Nhân viên:** xem và cập nhật hồ sơ/lịch của mình theo quyền. Nếu một quản lý kiêm hồ sơ nhân viên, họ không tự duyệt minh chứng, đơn nghỉ, đăng ký ca mở hoặc đổi ca của mình.
- **Nâng cấp từ bản cũ:** migration 0018 chuyển HR/OPERATIONS thành MANAGER ngay tại chi nhánh đã gắn, không mở thêm phạm vi hay đổi mật khẩu. Rà lại danh sách được giao cả hai nhóm công việc trước khi chạy thật. Chụp bản sao trước đổi schema và danh sách quyền cũ: chạy migration ngược không tự phục hồi được nhãn HR/OPERATIONS đã gộp. Kiểm và tách tài khoản kỹ thuật từng kiêm vai trò nghiệp vụ; migration không tự thay quyền Django.

Ngoài giao diện, quản trị kỹ thuật có thể tạo tài khoản nhân viên/quản lý trong **Người sử dụng** của Django Admin, để tắt `is_staff` và `is_superuser`, rồi dùng lệnh sau để gắn hồ sơ hoặc đặt toàn bộ phạm vi chi nhánh:

```powershell
.\.venv\Scripts\python.exe manage.py configure_account --actor ADMIN_CAI_DAT --username nhanvien_moi --employee NV-MOI
.\.venv\Scripts\python.exe manage.py configure_account --actor ADMIN_CAI_DAT --username quanly_moi --branches CN01 CN02
```

Thay tên/mã bằng bản ghi đã tồn tại. Lệnh chạy tại máy quản trị có quyền truy cập database, kiểm quyền tài khoản `--actor` và dùng khóa lịch. Không tự tạo mật khẩu, không đổi liên kết của người khác. `--branches` thay toàn bộ phạm vi cũ; truyền `--branches` không kèm mã để thu hồi hết. Tài khoản quản trị cài đặt không được gắn hồ sơ hoặc chi nhánh. Nhân viên đăng nhập thấy lịch cá nhân từ hồ sơ đã gắn.

Quản lý chi nhánh chính mở **Nhân sự → hồ sơ → Lịch nền Chủ nhật**, chọn năm, rồi ghi những ngày đã có xác nhận. “Chưa có thông tin” giữ ngày đó thiếu dữ liệu; không tự suy ra các ngày trước khi vào làm là nghỉ. Thông báo `SUNDAY_DATA_MISSING` trên ca có liên kết bổ sung nếu người xem được quản lý hồ sơ. Khi hai người cùng sửa, tải lại biểu mẫu nếu hệ thống báo dữ liệu đã thay đổi.

Mở database tổng duyệt với tệp cấu hình riêng và chạy kịch bản CA01 bằng các vai trò quản lý và nhân viên. [Hướng dẫn tổng duyệt M3](HO_SO_DT05/06_BUOC_TIEP_THEO.md#tổng-duyệt-m3-ngày-26112026) · [Kết quả và ảnh minh chứng](HO_SO_DT05/10_BAN_GIAO_M3.md)

## Kiểm tra khi thay đổi code

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py showmigrations lichca
.\.venv\Scripts\python.exe manage.py test lichca --noinput
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pip check
```

Lệnh test dùng database SQL Server thử riêng do Django tạo (mặc định `test_<tên database đang cấu hình>`); tài khoản SQL cần quyền tạo/xóa database thử. Không dùng database này để lưu dữ liệu cần giữ.

Sau khi sửa models, tạo migration và chạy migrate trước khi thử luồng nghiệp vụ.
