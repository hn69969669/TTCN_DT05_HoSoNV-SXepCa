# Trạng thái máy Chung

**ĐÃ KIỂM ĐỘC LẬP BẢN `61cadf0` NGÀY 10/12/2026 — CÒN 1 BÀI TEST TỰ ĐỘNG TRƯỢT (PHỤ THUỘC NGÀY) VÀ 2 LỖI UI P2.**

| Mục | Trạng thái thực tế trên máy Chung |
|---|---|
| Người/AI thực hiện trên máy Chung | Lê Thành Chung / AI trên máy Chung |
| Tên máy, ngày giờ | `DESKTOP-SNN8Q06`, `2026-12-10 11:48–12:45 UTC+07:00` |
| SHA HEAD đã kiểm | `61cadf06324015c7909991db539ea1a24e1a03cd` (worktree riêng; `origin/main` có thêm 3 commit mới hơn `d75d81e`, `4a97e79`, `b89ac39`) |
| Dấu vân tay mã chạy | `1458c9abbe7119abc626c900db3ea2672ef3f0162437b9b5043a9ed502d8a4da` (khớp manifest Hiệp `20261204-191349-7b39ef`) |
| Thay đổi mã chưa commit | Không có trên bản kiểm `61cadf0`; giữ nguyên thay đổi local của Chung tại working tree gốc |
| Python/Django/ODBC/SQL Server | Python `3.14.6`, Django `5.2.19`, `mssql-django 2.0.0`, `pyodbc 5.5.0`, `ODBC Driver 17 for SQL Server`, SQL Server 2025 RTM (`17.0.1000.7`) |
| Migration & nâng cấp | Đủ `12` migration đến `0011_minor_evening_clearance`; cài mới khớp `5/5/10/3/29/12/16/5/11/5/520` + `1` `ScheduleGate`; nâng `0007 → 0011` giữ đủ lịch sử |
| Kiểm tự động Django & Import SQL | **295/296 Django đạt, 1 FAIL** (`test_publication_rechecks_demo_rules_after_a_schedule_change` báo thêm `COMPENSATION_OVERDUE` ngày 10/12); **7/7 import SQL đạt**; **7/7 công cụ phối hợp đạt** |
| UI M3/M4 & tài liệu 20 | Đã thử trình duyệt thật (`demo_nv01/02/04`, `quanly01_ui`, `nhansu01`, `dieuphoi01`): tự khai, custom chứng từ, nhiều lần nghỉ, xóa nháp, đổi ca 3 vai trò, ca mở, responsive `320/384/720px` |
| Lỗi/vướng mắc và cách tái hiện | 1) `[P1]` `test_publication_rechecks_demo_rules_after_a_schedule_change` FAIL ngày 10/12; 2) `[P2]` `OPERATIONS` không thấy nút hủy ca trên ca `PUBLISHED` đủ người; 3) `[P2]` nút "Thêm giấy tờ" tự khai rỗng option; 4) `[P3]` route `/doi-ca/`, `/nhan-su/chinh-sach/` 404. |
| Chưa thử | Điện thoại vật lý, trình đọc màn hình, PowerPoint desktop trên máy Chung |
| Bằng chứng mới nhất | [Môi trường](bang_chung/20261210-115349-1442f0/ket_qua.json) · [Đầy đủ (1 FAIL)](bang_chung/20261210-115417-93e78f/ket_qua.json) · [Báo cáo & 17 ảnh UI](bang_chung/20261210-kiem-doc-lap-ui/BAO_CAO_KIEM_THU_DOC_LAP.md) |
| Thư đã nhận / phản hồi | Nhận [20261204-HIEP-003](../trao_doi/20261204-HIEP-003.md) · Phản hồi [20261210-CHUNG-001](../trao_doi/20261210-CHUNG-001.md) |
| Bước tiếp theo | Hiệp rà soát 3 lỗi P1–P2 (đặc biệt mock ngày trong `test_publication.py` và nút hủy ca `PUBLISHED` của `OPERATIONS`) rồi báo lại bản mới để Chung kiểm lại |
