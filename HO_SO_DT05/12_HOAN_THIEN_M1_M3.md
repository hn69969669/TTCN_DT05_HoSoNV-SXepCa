# Kết quả hoàn thiện kỹ thuật M1 đến M3

**DT05 · Nhóm N01 · Hoàn tất kiểm tra ngày 27/11/2026**

Sáu nhóm vấn đề kỹ thuật trong [báo cáo rà soát](11_RA_SOAT_M1_M3.md) đã được xử lý. Bộ kiểm SQL Server đạt **99/99**, gồm 20 ca mới so với bộ 79 trước sửa; kiểm import SQL đạt **7/7**. Luồng hồ sơ → phân công → công bố → lịch cá nhân hoạt động cả với hồ sơ và tài khoản mới. M1/M2 và đánh giá M3 chính thức vẫn cần minh chứng cá nhân, phản hồi nghiệp vụ và xác nhận người hướng dẫn.

## Các vấn đề đã xử lý

| Phát hiện | Hành vi sau sửa và bằng chứng |
|---|---|
| Ca trước ngày vào làm vẫn được xếp/công bố | `evaluate_assignment` xét ngày làm thực đầu tiên theo Berlin với `Employee.started_on`. Trước ngày vào làm trả `EMPLOYEE_NOT_STARTED`; đúng ngày đạt. Phân mới, sửa ca và công bố đều kiểm lại. Khi thất bại, giữ nguyên ca và phân công. Có ca nghỉ từ đầu ca qua nửa đêm để kiểm đúng ngày bắt đầu làm thực. |
| Form cũ ghi đè thay đổi đã lưu | Form gửi trạng thái có chữ ký. Dịch vụ đối chiếu với DB dưới khóa `ScheduleGate`; khác dữ liệu trả `SHIFT_EDIT_CONFLICT`, nêu trường đã đổi và yêu cầu tải lại. Hai phiên SQL dùng cùng trạng thái chỉ một lượt lưu. Kiểm cả token thiếu, bị sửa và thuộc ca khác. |
| Mở lại web sau T07 hoặc khóa tài khoản mẫu bị dừng | Khởi động dùng `--seed-if-empty`: chỉ nạp mẫu khi database chưa có dữ liệu nghiệp vụ. Database đã có dữ liệu được giữ nguyên, không tự bổ sung hay đối chiếu mẫu. Lệnh import/seed/check chạy riêng vẫn nghiêm ngặt và rollback khi xung đột. Web thật mở lần hai giữ CA04 ở 1/1, lịch nền 04/01 đã sửa và tài khoản đã khóa. |
| Hồ sơ mới chưa có cách gắn tài khoản | Có lệnh `configure_account` dành cho quản trị kỹ thuật local riêng đang hoạt động. Gắn một hồ sơ hoặc đặt/thu hồi toàn bộ phạm vi quản lý. Không giành liên kết của hồ sơ/tài khoản khác, không cấp cho staff/superuser nghiệp vụ. Kiểm từ tạo hồ sơ trên form, gắn tài khoản, xếp/công bố đến lịch cá nhân; người khác không thấy lịch bằng sửa tham số. |
| Thiếu đường nhập lịch nền Chủ nhật | Quản lý chi nhánh chính mở **Nhân sự → hồ sơ → Lịch nền Chủ nhật**, chọn năm và nhập từng ngày đã xác nhận. Có liên kết từ thông báo thiếu dữ liệu nếu quản lý được sửa hồ sơ. “Chưa có thông tin” giữ thiếu dữ liệu, không tự suy ra ngày trước khi vào làm là nghỉ. Chặn ngày/năm/lựa chọn sai, form cũ, POST thiếu trường, thiếu CSRF và truy cập ngoài phạm vi. |
| Giờ lặp khi lùi đồng hồ khó hiểu | Chi tiết ca, lịch chi nhánh và lịch cá nhân hiển thị UTC offset ở từng mốc, kể cả nghỉ nội ca. Chi tiết còn hiện thời lượng đã trôi qua gồm nghỉ. Ca 25/10/2026 từ **02:45 UTC+02:00** đến **02:15 UTC+01:00** hiện **30 phút**. |

[Dịch vụ nghiệp vụ](../lichca/services.py) · [Biểu mẫu](../lichca/forms.py) · [Trạng thái đối chiếu](../lichca/state_tokens.py) · [Bộ kiểm hồi quy](../lichca/test_m1_m3.py) · [Khởi động web](../scripts/server_startup.py)

Ảnh từ database thử riêng: [lịch nền desktop](minh_chung_m3/12-lich-nen-chu-nhat.png), [điện thoại](minh_chung_m3/13-lich-nen-dien-thoai.png), [chặn form ca cũ](minh_chung_m3/14-chan-form-ca-cu.png), [ca lùi đồng hồ](minh_chung_m3/15-ca-lui-dong-ho.png). Các ảnh này thể hiện kết quả kiểm trên máy Hiệp.

Có thêm kiểm thử vị trí **PHUC_VU**: NV01 thiếu `AN_TOAN_LD` và `DAO_TAO_PCCC` bị chặn ở 0/1; bổ sung đủ thì lưu 1/1. Hai bộ JSON gốc được giữ nguyên để các kịch bản trước tiếp tục tái lập được. Quy tắc demo vẫn là 480 phút làm, 660 phút nghỉ và 15 Chủ nhật nghỉ; không thêm quy định về ngày cấp hồi tố hoặc tự đổi cách tính năm vào làm.

## Kết quả xác minh

| Kiểm tra | Kết quả thực tế |
|---|---|
| Toàn bộ `manage.py test lichca --noinput` | **99/99 đạt**, 81,571 giây, database thử do Django tạo và xóa. Có tranh chỗ cuối và hai phiên SQL cùng sửa ca. |
| `scripts/verify_sql_import.py` | **7/7 đạt** trên database tạm riêng: cài mới, lịch sử migration, nạp lặp, bù hàng thiếu/giữ hàng riêng, rollback xung đột, phát hiện constraint bị vô hiệu hóa và nâng bộ mẫu nhỏ. |
| Web thật trên SQL Server tạm | Lần đầu khởi tạo mẫu và HTTP 200; sau T07 và khóa `demo_nv02`, lần hai HTTP 200, CA04 giữ 1/1, lịch nền giữ thay đổi, xác thực tài khoản khóa thất bại. |
| Edge thật ở chế độ headless | Trang lịch nền có 52 lựa chọn năm 2026; desktop 1366 px và điện thoại 390 px không tràn ngang. Hai tab sửa ca tái hiện và chặn ghi đè, DB giữ nhu cầu 3. Ca đổi giờ hiện đúng offset và 30 phút. |
| Django, migration và thư viện | `check --database default`, `showmigrations lichca`, `makemigrations --check --dry-run`, `pip check` và `git diff --check` đạt. Vẫn hai migration 0001/0002; không cần đổi schema. |
| Đặc tả và sơ đồ | Markdown/Word/PDF bản **0.4** thống nhất phạm vi thực tế. Word xuất bằng Microsoft Word local, PDF **6 trang** được kiểm từng trang. Hình 1 ghi rõ lệnh gắn tài khoản; Hình 10 phản ánh đầu vào M3 hiện hành và việc cần mở rộng ở M4. |

Database thử được dọn sau kiểm; database ứng dụng và cấu hình `.env` mặc định được giữ nguyên. Lượt kiểm web có một lỗi ở phép kiểm độ dài tên khi dọn; đã xác minh tên database tạm theo tiền tố và mã ngẫu nhiên, xóa đúng database đó và kiểm lại không còn tồn tại.

## Cách sử dụng phần bổ sung

Quản trị kỹ thuật tạo tài khoản nghiệp vụ thường trong Django Admin, tắt `is_staff`/`is_superuser`, rồi chạy tại thư mục dự án. Thay các tên dưới đây bằng tài khoản và mã đã tồn tại:

```powershell
.\.venv\Scripts\python.exe manage.py configure_account --actor ADMIN_CAI_DAT --username nhanvien_moi --employee NV-MOI
.\.venv\Scripts\python.exe manage.py configure_account --actor ADMIN_CAI_DAT --username quanly_moi --branches CN01 CN02
```

`--branches` đặt toàn bộ phạm vi mới; để trống danh sách sau tùy chọn này để thu hồi hết. Lệnh chỉ dành cho máy quản trị có quyền truy cập database. Không nhập mật khẩu trong tham số lệnh. Người dùng tự đặt mật khẩu local trong Admin hoặc bằng `changepassword`.

Nhân viên mới cần liên kết tài khoản và minh chứng đủ loại trước khi phân công. Khi nhận `SUNDAY_DATA_MISSING`, quản lý chi nhánh chính nhập lịch nền đã được cung cấp; chưa có căn cứ thì giữ “Chưa có thông tin” và thao tác xếp ca tiếp tục bị chặn đúng quy tắc demo.

## Tài liệu và bản bàn giao

- [Đặc tả nguồn 0.4](08_DAC_TA_YEU_CAU_RUT_GON.md), [Word](DAC_TA_YEU_CAU_RUT_GON_DT05.docx), [PDF](DAC_TA_YEU_CAU_RUT_GON_DT05.pdf).
- [Thiết kế và chữ ký hàm hiện hành](03_THIET_KE.md), [kịch bản hồi quy](04_NGHIEM_THU.md), [hướng dẫn chạy máy Chung](06_BUOC_TIEP_THEO.md).
- [Bộ sơ đồ và bản xem](diagram_bao_cao/README.md), [PDF 14 sơ đồ](diagram_bao_cao/So_do_DT05_A4.pdf).

Bản công bố M1–M3 gồm các thay đổi tài liệu, Admin, minh chứng và phần sửa lỗi đã kiểm trong báo cáo này. Khi nhận từ GitHub, chạy `git rev-parse HEAD` để ghi đúng phiên bản; commit nền `0c6e5cb` của lần kiểm không đại diện đầy đủ bản đã sửa. Thư mục nguồn mở rộng tạo trước khi công bố tại `.local/ban-giao-dt05-m1-m3-20261127` có `BAN_GIAO.json` ghi SHA-256 từng tệp. Thư mục chứa mã nguồn, dữ liệu mẫu, tài liệu và minh chứng, không kèm `.env`, mật khẩu, database, `.git` hay `.venv`.

Kiểm bản đã nhận bằng Python chuẩn, không cần kết nối SQL Server:

```powershell
py -3.13 scripts/export_handover.py --verify .
```

Chạy lệnh từ gốc thư mục bàn giao. Sau đó cài theo README và cấu hình SQL Server của máy nhận. Để xuất một bản khác từ repo có Git:

```powershell
.\.venv\Scripts\python.exe scripts/export_handover.py .local/ban-giao-moi
```

Không xuất đè thư mục đã có dữ liệu. Bản manifest chứng minh nội dung tệp; việc đã chạy trên máy Chung hoặc đã công bố Git cần bằng chứng riêng.

## Việc cần xác nhận thực tế

| Mốc | Người thực hiện, đầu vào và thao tác cuối cần đạt |
|---|---|
| M1 | **Hiệp và Chung** đối chiếu bài đầu vào và sản phẩm cá nhân với nhật ký, dùng đúng phiên bản mã và kết quả cài trên máy mình. Gắn minh chứng vào đúng buổi; **người hướng dẫn** xác nhận cách bổ sung và trạng thái chính thức. Chưa có bằng chứng mới cho các ô còn trống trên bảng chương trình. |
| M2 | **Chung** ghi người hướng dẫn, phụ trách nghiệp vụ, ngày/kênh trao đổi và bản thực tế đã gửi. **Hiệp** mang ví dụ Q1 ngày cấp hồi tố và Q3 năm vào làm, cùng ngưỡng demo Q2. Hai vai trò phản hồi và duyệt phạm vi trên cùng phiên bản tại [phiếu M2](05_XAC_NHAN_M2.md); không tự điền ý kiến chưa nhận. |
| M3 | **Chung** dùng bản bàn giao, instance SQL Server local và database mới, chạy T01–T03/T08/T11/T12 rồi ghi tên máy, mã bản, vai trò, tuần và kết quả. Cuối buổi, `demo_nv01` thấy CA01 đã công bố và `demo_nv02` không thấy CA01. Minh chứng trong lượt này đều được tạo trên máy Hiệp. |
| Sau M3 | **Hiệp và Chung** thống nhất hợp đồng đưa lịch sau cả hai thay đổi vào bộ đánh giá trước khi làm YC10–YC11. T09, T10, T14B/C, T15, giao diện sửa danh mục và điều chỉnh sau công bố còn thuộc M4 hoặc cần quyết định nghiệp vụ. |

Nội dung sẵn dùng để bổ sung nhật ký kỹ thuật của lượt này: *“Đối chiếu sáu phát hiện M1–M3, sửa kiểm ngày vào làm và xung đột form, bảo toàn dữ liệu khi mở lại web, bổ sung gắn tài khoản và lịch Chủ nhật; chạy 99 kiểm thử SQL Server và 7 kiểm import đạt; đồng bộ đặc tả 0.4 và chuẩn bị bản bàn giao có SHA-256. Còn xác nhận nghiệp vụ, minh chứng cá nhân và chạy trên máy Chung.”* Mỗi thành viên chỉ nhận phần việc và minh chứng do mình thực sự thực hiện.
