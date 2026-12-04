# Kết quả bổ sung ngày 03/12/2026

> **Lượt chốt mới nhất:** [227/227 test và 7/7 import, có manifest/checksum](../20261203-200402-9edf7e/ket_qua.json), 20:04:02–20:10:50 UTC+07:00 ngày 03/12/2026, working tree trên HEAD `dcb5c17`. Đã qua `--verify` và khớp mã hiện tại. Các số 226/34 và log trong bảng bên dưới là lượt trước; giữ nguyên để đọc lịch sử, không dùng thay cho kết quả chốt. Bộ hiện hành có 35 bài mới sau khi bổ sung ca PNG/đào tạo không có hạn.

**Phạm vi:** hồ sơ tự khai của nhân viên, hàng chờ duyệt của Quản lý/HR chi nhánh gốc, tệp minh chứng riêng, xóa ca nháp có xem trước và giao diện theo vai trò.

**Trạng thái mã:** working tree trên nền `22c7cb1b9769e0b5f2aff2fcd714dc2b5e6e71e4`, **chưa commit/push** tại thời điểm ghi. Vì vậy thư mục này là bằng chứng của máy Hiệp, không thay bằng chứng theo commit gửi Chung.

## Kết quả kiểm

| Hạng mục | Kết quả | Log |
|---|---|---|
| Django toàn bộ | **226/226 đạt**, 285,179 giây | [kiem-thu-day-du.txt](kiem-thu-day-du.txt) |
| Riêng `test_draft_delete` + `test_self_service` | **34/34 đạt**, 27,814 giây | [kiem-thu-tinh-nang-moi.txt](kiem-thu-tinh-nang-moi.txt) |
| Import SQL độc lập | **7/7 PASS**, gồm cài mới và nâng bộ mẫu cơ bản; nâng schema 0006→0007 được kiểm trong bộ Django | [kiem-tra-import-sql.txt](kiem-tra-import-sql.txt) |
| `manage.py check` | Không có lỗi | [kiem-tra-cau-hinh.txt](kiem-tra-cau-hinh.txt) |
| `makemigrations --check --dry-run` | `No changes detected` | [kiem-tra-cau-hinh.txt](kiem-tra-cau-hinh.txt) |
| `showmigrations lichca` | Đủ 8 mục `[X]` đến `0007_employee_contact_email_employee_phone_and_more` | [kiem-tra-cau-hinh.txt](kiem-tra-cau-hinh.txt) |
| `pip check` | `No broken requirements found` | [kiem-tra-cau-hinh.txt](kiem-tra-cau-hinh.txt) |
| `git diff --check` | Không có lỗi khoảng trắng; còn cảnh báo LF/CRLF của `lichca/test_admin.py` | [kiem-tra-cau-hinh.txt](kiem-tra-cau-hinh.txt) |

Môi trường: Windows, Python 3.13, Django 5.2.19, SQL Server 16.0.1000.6 Developer, ODBC Driver 17. Mỗi lượt test dùng database thử mới có tên ngẫu nhiên và đã được dọn sau khi chạy.

## Kịch bản đã kiểm

**T16 — hồ sơ tự khai.** NV02 sửa số điện thoại/email liên hệ và tải lại; gửi yêu cầu gia hạn chỉ bằng bàn phím, không tệp; gửi đào tạo có PDF; Quản lý CN01 và HR CN01 duyệt độc lập; trả lại bắt buộc lý do; gửi lại giữ yêu cầu cũ; tài khoản chi nhánh khác không mở được yêu cầu hoặc tệp; giấy GIAY_BEP cũ hết hạn vẫn chặn NV02. Kết quả đạt ở mức tự động và thao tác trình duyệt trên dữ liệu hư cấu.

**T17 — xóa ca nháp.** Xem trước ca trống và ca hai người, quay lại giữ dữ liệu, xác nhận xóa ca + phân công + khoảng nghỉ, chặn ca đã công bố/có lịch sử/ngoài chi nhánh, hai người xóa đồng thời chỉ một lần thành công. Kết quả đạt ở mức tự động; ảnh xem trước desktop/mobile được chụp lại trên dữ liệu UI.

## Ảnh giao diện

Thư mục có 18 ảnh, gồm ba vai trò trên desktop/mobile:

- Nhân viên: `nhan-vien-desktop.jpg`, `nhan-vien-mobile.jpg`.
- Hồ sơ và gửi yêu cầu: `ho-so-desktop.jpg`, `ho-so-mobile.jpg`, `loi-nhap-mobile.jpg`, `dao-tao-co-pdf-mobile.jpg`.
- Quản lý/HR: `quan-ly-desktop.jpg`, `quan-ly-mobile.jpg`, `hr-desktop.jpg`, `hr-mobile.jpg`, `duyet-ho-so-desktop.jpg`, `duyet-ho-so-mobile.jpg`, `hr-da-xac-nhan-mobile.jpg`.
- Lịch và xóa ca: `lich-desktop.jpg`, `lich-mobile.jpg`, `xoa-ca-desktop.jpg`, `xoa-ca-mobile.jpg`.
- Màn hẹp: `trang-trong-320.jpg`.

`xoa-ca-mobile.jpg` được chụp lại ở viewport 390×844 trên `localhost` (100% zoom) sau khi ảnh cũ bị trùng với bản desktop.

Kích thước và SHA-256 của từng ảnh được ghi trong [anh_sha256.json](anh_sha256.json). Một số ảnh dài có bề rộng thực 374 thay vì viewport 390 (desktop dài 1350 thay vì 1366, màn 320 lưu 304); không dùng các ảnh này để kết luận toàn bộ trang không tràn ngang. Ảnh trang đầu nhân viên/quản lý/HR trên mobile và ảnh xóa ca mobile có đủ bề rộng 390. Lần chụp lại cuối không thực hiện được: kết nối trình duyệt tích hợp không khả dụng, kiểm duyệt tự động từ chối chụp cửa sổ Edge có nội dung cá nhân ngoài DT05.

## Thay đổi kỹ thuật

- Migration mới: `lichca/migrations/0007_employee_contact_email_employee_phone_and_more.py`.
- Model: `Employee.phone`, `Employee.contact_email`, `EvidenceSubmission` với `PENDING`/`APPROVED`/`RETURNED`, CHECK ngày/trạng thái, token quyết định.
- Dịch vụ: `save_contact`, `submit_evidence`, `decide_evidence`, `delete_draft_shift`; dùng `ScheduleGate`, kiểm lại quyền/trạng thái và rollback.
- Tệp: `PrivateEvidenceStorage` ngoài vùng public, tối đa 5 MB, kiểm đuôi/chữ ký PDF/PNG/JPEG; view tải kiểm quyền; Admin ẩn cột tệp.
- Giao diện: trang chủ theo vai trò, Hồ sơ của tôi, gửi yêu cầu, hàng chờ, duyệt/trả lại, xóa ca nháp; bổ sung skip link và bố cục hẹp.
- Dữ liệu/import: `scripts/auto_import.sql` cập nhật bảng/cột mới; `seed_demo` giữ liên hệ tự nhập khi chạy lặp.
- Tài liệu: `02_YEU_CAU.md`, `03_THIET_KE.md`, `04_NGHIEM_THU.md`, `06_BUOC_TIEP_THEO.md`, `15_HUONG_DAN_KIEM_THU_WINDOWS.md`, `19_TICH_HOP_MAIN.md`, `README.md` và `KE_HOACH_AI_CA_NHAP_HO_SO_GIAO_DIEN.md`.
- Bổ sung bàn giao: `HO_SO_DT05/README.md`, `08_DAC_TA_YEU_CAU_RUT_GON.md`, `MAU_BIEN_BAN_KIEM_THU_M3.md`, `scripts/HUONG_DAN_IMPORT.md`, `PHOI_HOP_AI/README.md`, `hiep/TRANG_THAI.md`, thư `20261203-HIEP-003.md`; `.env.example` mô tả hai tùy chọn test database và vùng tệp riêng.

## Tệp mã và kiểm thử đã đổi

```text
config/settings.py
lichca/access.py
lichca/admin.py
lichca/context_processors.py
lichca/demo_dataset.py
lichca/models.py
lichca/private_files.py
lichca/profile_forms.py
lichca/profile_services.py
lichca/profile_views.py
lichca/services.py
lichca/state_tokens.py
lichca/urls.py
lichca/views.py
lichca/migrations/0007_employee_contact_email_employee_phone_and_more.py
lichca/static/lichca/app.css
lichca/static/lichca/entry.js
lichca/templates/lichca/base.html
lichca/templates/lichca/employee_detail.html
lichca/templates/lichca/evidence_queue.html
lichca/templates/lichca/evidence_review.html
lichca/templates/lichca/evidence_submit.html
lichca/templates/lichca/home.html
lichca/templates/lichca/my_profile.html
lichca/templates/lichca/personal_schedule.html
lichca/templates/lichca/shift_delete.html
lichca/templates/lichca/shift_detail.html
lichca/templates/lichca/shift_list.html
lichca/templates/lichca/submission_values.html
lichca/test_admin.py
lichca/test_assignments.py
lichca/test_draft_delete.py
lichca/test_integration.py
lichca/test_publication.py
lichca/test_schedule_ux.py
lichca/test_self_service.py
scripts/auto_import.sql
```

## Chưa xác minh

- Chung pull bản sau khi người dùng push, chạy migration 0007, 227 bài và các bước UI trên máy riêng.
- Điện thoại vật lý, trình đọc màn hình, zoom 200% và việc chụp lại đủ mép các ảnh dài.
- Nghiệm thu chính thức với người hướng dẫn. Quyết định một người duyệt/tệp tùy chọn đã được người dùng duyệt trong kế hoạch 03/12; giới hạn 5 MB/JPG/PNG/PDF là lựa chọn kỹ thuật trong phạm vi kế hoạch.

## Lệnh tái lập

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py showmigrations lichca
$env:DT05_TEST_DATABASE = 'test_DT05_KiemTra_' + [guid]::NewGuid().ToString('N').Substring(0,12)
.\.venv\Scripts\python.exe manage.py test lichca --noinput -v 2
.\.venv\Scripts\python.exe manage.py test lichca.test_draft_delete lichca.test_self_service --noinput -v 2
.\.venv\Scripts\python.exe scripts\verify_sql_import.py
.\.venv\Scripts\python.exe -m pip check
git diff --check
```

Khối lệnh đặt `DT05_TEST_DATABASE` ngẫu nhiên để tránh dùng lại database thử của lượt khác. Công cụ `kiem_tra_may.py --may hiep --muc day-du` cũng tự đặt tên ngẫu nhiên, ghi manifest và dọn database thử khi kết thúc.
