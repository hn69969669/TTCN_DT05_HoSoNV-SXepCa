# Báo cáo kiểm thử độc lập máy Chung · Bản bàn giao tài liệu 20

## 1. Thông tin bản kiểm và môi trường thực tế

| Hạng mục | Giá trị thực tế trên máy Chung |
|---|---|
| Máy kiểm | `DESKTOP-SNN8Q06` (Windows 10 Pro X64 Build 19045) |
| Thời gian kiểm | 2026-12-10 11:48 – 12:45 UTC+07:00 |
| Repo / Nhánh | `https://github.com/hn69969669/TTCN_DT05_HoSoNV-SXepCa` / `main` |
| Commit mục tiêu đã kiểm | `61cadf06324015c7909991db539ea1a24e1a03cd` (kiểm trên worktree riêng `d:\DT05_kiem_61cadf0` để giữ nguyên thay đổi local chưa commit của Chung tại `d:\Ho So Nhan Vien va Xep Ca`) |
| Khác biệt với `origin/main` lúc fetch | `origin/main` đã có thêm 3 commit mới hơn (`d75d81e`, `4a97e79`, `b89ac39`), không đưa `main` lùi lại |
| Dấu vân tay runtime | `1458c9abbe7119abc626c900db3ea2672ef3f0162437b9b5043a9ed502d8a4da` (khớp 100% với manifest Hiệp `20261204-191349-7b39ef`) |
| Python / Django | Python `3.14.6` (`C:\Users\Curtiamm\AppData\Local\Python\bin\python.exe`), Django `5.2.19`, `mssql-django 2.0.0`, `pyodbc 5.5.0` |
| SQL Server & Driver | Microsoft SQL Server 2025 RTM (`17.0.1000.7` X64), `ODBC Driver 17 for SQL Server` (cùng có `ODBC Driver 18`) |
| Database thử riêng | `DT05_Kiem_Chung_61cadf0` (kiểm cài mới & UI) và `DT05_Upgrade_Chung_61cadf0` (kiểm nâng cấp `0007 → 0011`, đã dọn) |

## 2. Kết quả cài mới, nạp lặp và nâng cấp 0007 → 0011

- **Migration:** đủ 12 mục `[X]` đến `0011_minor_evening_clearance` (gồm hai nhánh `0003` và điểm ghép `0006_merge_assignment_codes`).
- **Bộ đầy đủ cài mới (`seed_demo --full`):**
  - Lần 1 (`Created 578 records`): `5` chi nhánh, `5` vị trí, `10` nhân viên, `3` loại chứng từ (`IFSG_DAU`, `IFSG_NHAC`, `LMHV_SCHULUNG`), `29` minh chứng, `12` yêu cầu vị trí, `16` ca, `5` khoảng nghỉ, `11` phân công, `5` đơn đổi ca, `520` hàng lịch nền Chủ nhật, `ScheduleGate` có `1` hàng (`id=1`).
  - Lần 2 (`Created 0 records`): không sinh bản ghi trùng.
- **Nâng cấp `0007` (`ef086bd`) → `0011` (`61cadf0`) trên `DT05_Upgrade_Chung_61cadf0`:**
  - Trước nâng cấp (`0007`): `10` nhân viên, `6` loại chứng từ (`AN_TOAN_LD`, `DAO_TAO_PCCC`, `GIAY_BEP`, `IFSG_DAU`, `IFSG_NHAC`, `LMHV_SCHULUNG`), `49` minh chứng, `12` yêu cầu vị trí (`5` yêu cầu `GIAY_BEP`/`DAO_TAO_PCCC`), `16` ca, `11` phân công, `5` đơn đổi, `520` lịch nền.
  - Sau nâng cấp (`0011`): giữ nguyên `10` nhân viên, `49` minh chứng lịch sử, `16` ca, `11` phân công, `5` đơn đổi, `520` lịch nền; gỡ đúng `5` yêu cầu vị trí mặc định (`12 → 7`); `GIAY_BEP` và `DAO_TAO_PCCC` chuyển sang `(is_custom=True, active=False)` để bảo toàn lịch sử.

## 3. Kết quả kiểm tự động (tách bạch từng bộ)

| Bộ kiểm | Kết quả thực chạy | Thời lượng | Exit code | Bằng chứng |
|---|---|---|---|---|
| `kiem_tra_may.py --verify` (manifest Hiệp) | `VERIFIED / RESULT: DAT` | — | `0` | [Manifest Hiệp](../../../hiep/bang_chung/20261204-191349-7b39ef/ket_qua.json) |
| `kiem_tra_may.py --may chung --muc moi-truong` | `5/5 DAT` (`python`, `django_check`, `migrations`, `model_check`, `pip_check`) | `~17s` | `0` | [20261210-115349-1442f0/ket_qua.json](../20261210-115349-1442f0/ket_qua.json) |
| `kiem_tra_may.py --may chung --muc day-du` · Django SQL Server | **295/296 đạt, 1 FAIL, 0 lỗi, 0 bỏ qua** (`test_publication_rechecks_demo_rules_after_a_schedule_change`) | `1088,541s` | `1` | [django_tests.txt](../20261210-115417-93e78f/django_tests.txt) |
| `kiem_tra_may.py --may chung --muc day-du` · Import SQL | **7/7 PASS**, dọn DB tạm `test_DT05_SqlImport_adabcd1c2b5c` | trong lượt `21m32s` | `0` (bộ SQL) | [sql_import.txt](../20261210-115417-93e78f/sql_import.txt) |
| `kiem_tra_may.py --verify` (manifest Chung) | `VERIFIED logs and runtime source / RESULT: CON_LOI_HOAC_CHUA_CHAY` | — | `1` | [20261210-115417-93e78f/ket_qua.json](../20261210-115417-93e78f/ket_qua.json) |
| Bộ kiểm công cụ phối hợp (`PHOI_HOP_AI`) | **7/7 đạt** | `0,102s` | `0` | Chạy `unittest discover -s PHOI_HOP_AI` |

## 4. Bảng bao phủ YC01–YC15, CL01–CL06 và T01–T28

| Mã | Nội dung tóm tắt | Phương pháp kiểm | Kết quả | Ghi chú / Bằng chứng |
|---|---|---|---|---|
| YC01 | Đăng nhập đúng vai trò/phạm vi, quyền đơn cá nhân | Tự động + Trình duyệt | Đạt | Thử `demo_nv02`, `quanly01_ui`, `nhansu01`, `dieuphoi01`, `demo_nv01`, `demo_nv04` (non-superuser) |
| YC02 | HR lưu hồ sơ, ngày sinh, chống ghi đè form cũ | Tự động + Trình duyệt | Đạt | `nhansu01` xem/sửa minh chứng, quy tắc; `test_profile_conflicts` đạt |
| YC03 | Chứng từ đúng loại, hiệu lực suốt ca, IfSG 3 tháng | Tự động + Trình duyệt | Đạt | Rút hạn `NV05` về `18/12` làm ca `19/12` chuyển `ACTION_REQUIRED` |
| YC04 | IfSG nhắc lại 24 tháng, miễn LMHV, mặc định 3 loại + custom | Tự động + Trình duyệt | Đạt | Tạo `UI_CHUNG_CUSTOM` ở `CN01`/`BEP` chặn `NV01` tại `UI-CA-A` |
| YC05 | Tạo ca, nhiều lần nghỉ, tạo ca tương tự, Sổ ca/Lịch tuần | Tự động + Trình duyệt | Đạt | Tạo `UI-CA-A` `09:00–17:30`, 2 khoảng nghỉ `15p`, làm thực `480p` |
| YC06 | Đánh giá sức chứa, trùng giờ, người thay chờ công bố | Tự động + Trình duyệt | Đạt | `0/2 → 1/2 → 2/2`, ca mở `UI-CA-OPS` `PENDING → ACTIVE` sau công bố |
| YC07 | Trần 10h/24h, kỳ bình quân, nghỉ 45p, đêm, giờ ngoài | Tự động + Trình duyệt | Đạt (UI một phần) | Nhập kỳ bình quân 24 tuần & giờ ngoài `NV01` trên UI; toàn bộ rule qua `test_expanded_compliance` |
| YC08 | Quỹ Chủ nhật 15/10, nghỉ bù 2/8 tuần, lễ 16 bang | Tự động + Kiểm DB | Đạt | `520` hàng lịch nền, chọn bang `BE` trên UI; toàn bộ rule qua `test_expanded_compliance` |
| YC09 | Kiểm lại khi công bố, ACTION_REQUIRED, Operations giảm/hủy | Tự động + Trình duyệt | Đạt có lưu ý | `ACTION_REQUIRED` & `OPEN` hoạt động; ca `PUBLISHED` bình thường Operations chưa có nút hủy trên UI (Lỗi #2) |
| YC10 | Chia sẻ ca, `WAITING_PARTNER → PENDING / DECLINED` | Tự động + Trình duyệt | Đạt | `demo_nv04` chia sẻ `UI-CA-B`, `demo_nv01` gửi đơn `#6`, `demo_nv04` đồng ý |
| YC11 | Duyệt đổi 2 ca nguyên tử, chống duyệt lặp/đơn cũ | Tự động + Trình duyệt | Đạt | `quanly01_ui` duyệt đơn `#6`, `UI-CA-A` đổi sang `NV04`/`NV05`, `UI-CA-B` sang `NV01` |
| YC12 | Nhân viên sửa liên hệ/tự khai, HR duyệt/trả lại có lý do | Tự động + Trình duyệt | Đạt có lưu ý | `demo_nv02` sửa liên hệ, gửi gia hạn `IFSG_NHAC`; `quanly01_ui` bị chặn; `nhansu01` trả lại có lý do; nút "Thêm giấy tờ" thiếu option (Lỗi #3) |
| YC13 | Xóa ca nháp có xem trước & 1 xác nhận | Tự động + Trình duyệt | Đạt | `UI-NHAP-XOA` xem trước → Quay lại (giữ) → Xác nhận xóa (mất trong DB) |
| YC14 | HR quản lý bình quân, giờ ngoài, nghỉ bù | Tự động + Trình duyệt | Đạt | `/nhan-su/1/quy-tac/` lưu & giữ sau tải lại |
| YC15 | Nhân viên đăng ký ca mở, quản lý chọn, công bố cập nhật | Tự động + Trình duyệt | Đạt | `demo_nv04` đăng ký `UI-CA-OPS`, `quanly01_ui` chọn & công bố, hiện ở `/lich-cua-toi/` |
| CL01–CL06 | Quyền GET/POST, ScheduleGate, lịch sử, migration 0011, DST, private file | Tự động + Kiểm DB | Đạt (trừ 1 test ngày) | 295/296 Django + 7/7 SQL import + kiểm DB sau nâng cấp & UI |
| T01–T19 | Kịch bản hồi quy M1–M4 | Tự động + Trình duyệt (T01/T08/T09/T11/T12/T16/T17) | **1 FAIL** ở `T05/T06/T09` tự động | `test_publication_rechecks_demo_rules_after_a_schedule_change` FAIL do `COMPENSATION_OVERDUE` ngày 10/12 |
| T20–T28 | Kịch bản mở rộng tài liệu 20 | Tự động + Trình duyệt (T20/T21/T26/T27) | Đạt | `test_expanded_compliance` & `test_compliance_concurrency` đều đạt trong 295 bài; UI xác nhận T20, T21, T26, T27 |

## 5. Danh sách ảnh kiểm thử trình duyệt (`17` ảnh)

Toàn bộ ảnh chụp từ trình duyệt thật (`http://127.0.0.1:8038/`, DB thử `DT05_Kiem_Chung_61cadf0`) lưu tại `screenshots/`:

| Tệp ảnh | Vai trò | Bước / Màn hình | Dữ liệu trước / sau & sau tải lại |
|---|---|---|---|
| `01_nv02_ho_so_tu_khai_1440.png` | `demo_nv02` | Hồ sơ của tôi (`1440x900`) | Sửa SĐT `017600001122`, email `nv02.chung.test@example.invalid`; tải lại giữ nguyên |
| `02_manager_cn01_khong_duyet_ho_so_1440.png` | `quanly01_ui` | Chi tiết NV02 (`1440x900`) | Không có nút duyệt yêu cầu tự khai hay sửa minh chứng thay HR |
| `03_hr_chung_tu_tuy_chon_1440.png` | `nhansu01` | Chứng từ tùy chọn (`1440x900`) | Tạo `UI_CHUNG_CUSTOM` ở `CN01`/`BEP`; tải lại còn lưu |
| `04_hr_chinh_sach_cn01_1440.png` | `nhansu01` | Chính sách CN01 (`1440x900`) | Bang `BE`, bật ngoại lệ nhà hàng; tải lại giữ nguyên |
| `05_hr_quy_tac_nv01_mobile_320.png` | `nhansu01` | Quy tắc NV01 (`320x720`) | `html/body/main` rộng `304.8px`, không tràn ngang |
| `06_hr_chinh_sach_cn01_mobile_320.png` | `nhansu01` | Chính sách CN01 (`320x720`) | `html/body/main` rộng `304.8px`, không tràn ngang |
| `07_manager_xoa_ca_nhap_xem_truoc_1440.png` | `quanly01_ui` | Xem trước xóa `UI-NHAP-XOA` | Hiển thị `0/1 người`, "Chưa có nhân viên"; sau xác nhận đã xóa khỏi DB |
| `08_manager_ca_nhieu_nghi_480p_1440.png` | `quanly01_ui` | Chi tiết `UI-CA-A` | 2 khoảng nghỉ `15p`, thời lượng `510p`, làm thực `480p` |
| `09_manager_chan_custom_chung_tu_1440.png` | `quanly01_ui` | Chặn `NV01` trên `UI-CA-A` | Nêu rõ thiếu `UI_CHUNG_CUSTOM`, giữ `0/2 người` |
| `10_manager_cong_bo_uica_a_1440.png` | `quanly01_ui` | Công bố `UI-CA-A` | `2/2 người` (`NV01`, `NV05`), trạng thái `Đã công bố` |
| `11_operations_uica_ops_published_1440.png` | `dieuphoi01` | `UI-CA-OPS` đang `PUBLISHED` | Chỉ có nút `Tạo ca tương tự`, không có nút hủy ca khi ca đang đủ 1/1 hợp lệ |
| `12_nv01_doi_ca_cho_doi_tac_1440.png` | `demo_nv01` | Đơn đổi ca `#6` | Gửi đổi `UI-CA-A` lấy `UI-CA-B` → `Chờ đối tác` (`WAITING_PARTNER`) |
| `13_nv04_dong_y_cho_quan_ly_1440.png` | `demo_nv04` | Đơn đổi ca `#6` | Đối tác đồng ý → `Chờ quản lý` (`PENDING`) |
| `14_manager_duyet_doi_ca_approved_1440.png` | `quanly01_ui` | Duyệt đơn đổi ca `#6` | `APPROVED`; `UI-CA-A` có `NV04`/`NV05`, `UI-CA-B` có `NV01` |
| `15_nv04_dang_ky_ca_mo_open_1440.png` | `demo_nv04` | Đăng ký ca mở `/ca-mo/` | Đăng ký `UI-CA-OPS` → `Chờ quản lý` |
| `16_nv04_lich_ca_nhan_sau_ca_mo_1440.png` | `demo_nv04` | Lịch cá nhân tuần `14/12` (`1440x900`) | Hiển thị đủ `UI-CA-A` (`16/12`) và `UI-CA-OPS` (`19/12`) |
| `17_nv04_lich_ca_nhan_mobile_384.png` | `demo_nv04` | Lịch cá nhân (`384x800`) | Tự chuyển card dọc, không tràn ngang |
| `19_nv04_lich_ca_nhan_zoom200_720.png` | `demo_nv04` | Lịch cá nhân (`720x450` ~ zoom 200%) | Rộng `704.8px`, không tràn ngang |

## 6. Kiểm tra tài liệu 22–25, SHA256 và slide 10 trang

- `HO_SO_DT05/ban_giao_tai_lieu_20/SHA256.json`: **7/7 tệp khớp SHA-256** (chuẩn hóa CRLF→LF cho `.md`/`.json`).
- Liên kết nội bộ trong tài liệu 22–25 và `ban_giao_tai_lieu_20/README.md`: **30/30 liên kết hợp lệ**, `0` liên kết gãy.
- `DT05_Demo_15_phut.pptx`: kiểm tra cấu trúc ZIP/XML có đủ **10 slide** và **10 notesSlide**. *Chưa mở bằng PowerPoint desktop trên máy Chung.*

## 7. Danh sách lỗi cần sửa (phát hiện độc lập trên máy Chung)

1. **[P1 · Chặn nghiệm thu bộ test tự động] Test phụ thuộc đồng hồ hệ thống trong `test_publication_rechecks_demo_rules_after_a_schedule_change`**
   - **Commit:** `61cadf06324015c7909991db539ea1a24e1a03cd`
   - **File/dòng:** `lichca/test_publication.py:254-266`
   - **Điều kiện & tái hiện:** Chạy `manage.py test lichca` vào ngày thực tế `10/12/2026`.
   - **Mong đợi / Thực tế:** Mong đợi `[('NV01', 'REST_SHORT'), ('NV01', 'HOURS_EXCEEDED')]`; thực tế trả thêm `('NV01', 'COMPENSATION_OVERDUE')` do `timezone.now()` đã vượt hạn bù trong dữ liệu mẫu.
   - **Bằng chứng:** `PHOI_HOP_AI/chung/bang_chung/20261210-115417-93e78f/django_tests.txt`
   - **Đề xuất sửa:** Mock `timezone.now()` về mốc cố định phù hợp với dữ liệu ca tháng 11 trong test; chạy lại `manage.py test lichca.test_publication` và toàn bộ bộ test.

2. **[P2 · Thiếu nút hủy ca trên UI cho `OPERATIONS` khi ca đang `PUBLISHED` bình thường]**
   - **Commit:** `61cadf06324015c7909991db539ea1a24e1a03cd`
   - **File/dòng:** `lichca/views.py:391`, `lichca/templates/lichca/shift_detail.html:165`
   - **Vai trò & tái hiện:** Đăng nhập `dieuphoi01` (`OPERATIONS`), mở ca tương lai đã công bố đủ `1/1` người hợp lệ (`UI-CA-OPS`).
   - **Mong đợi / Thực tế:** Theo tài liệu 20, `OPERATIONS` có quyền hủy ca đã công bố (có lý do); thực tế `can_adjust` chỉ bật khi `shift.status == OPEN` hoặc `review_issues` khác rỗng, nên trên ca `PUBLISHED` bình thường không hiển thị form hủy ca (`11_operations_uica_ops_published_1440.png`). Ngoài ra `/nhan-su/` với `dieuphoi01` hiển thị `"Chưa có hồ sơ trong chi nhánh được giao."`.
   - **Đề xuất sửa:** Làm rõ/mở `can_adjust` cho `OPERATIONS` trên ca `PUBLISHED` tương lai và kiểm tra `visible_profiles` cho `OPERATIONS`; thử lại UI luồng `dieuphoi01`.

3. **[P2 · Nút "Thêm giấy tờ" trong tự khai không có option chọn loại chứng từ]**
   - **Commit:** `61cadf06324015c7909991db539ea1a24e1a03cd`
   - **Vai trò & tái hiện:** Đăng nhập `demo_nv02`, vào `/ho-so-cua-toi/`, bấm `"Thêm giấy tờ"` (`/ho-so-cua-toi/gui/?category=DOCUMENT`).
   - **Mong đợi / Thực tế:** Danh sách loại chứng từ chỉ có `---------` (rỗng), phải đi qua nút `"Gia hạn"` (`/ho-so-cua-toi/gui/?renewal=9`) mới có `IFSG_NHAC`.
   - **Đề xuất sửa:** Kiểm tra queryset của trường loại chứng từ trong form tự khai khi `category=DOCUMENT` không có `renewal`.

4. **[P3 · Route tắt `/nhan-su/chinh-sach/` và `/doi-ca/` trả `404` & link sửa minh chứng trong bảng cuộn ngang]**
   - Truy cập `/nhan-su/chinh-sach/` (không có `branch_id`) hoặc `/doi-ca/` (thay vì `/doi-ca/cua-toi/`) trả `404`; trên `/nhan-su/5/`, click link sửa minh chứng trong bảng cuộn ngang khó kích hoạt điều hướng trực tiếp.

## 8. Phần chưa thử và kết luận

- **Chưa thử:** điện thoại vật lý, trình đọc màn hình (screen reader) và mở tệp `.pptx` bằng Microsoft PowerPoint desktop trên máy Chung.
- **Kết luận:** Bản `61cadf0` đạt cài mới, nâng cấp `0007 → 0011`, `7/7` SQL import, `7/7` công cụ phối hợp, `7/7` SHA256 bàn giao và phần lớn luồng UI (tự khai, custom chứng từ, nhiều lần nghỉ, xóa nháp, đổi ca 3 vai trò, ca mở, responsive `320/384/720px`). **Chưa đạt toàn bộ bộ test tự động** do `1` bài FAIL (`COMPENSATION_OVERDUE` phụ thuộc ngày 10/12) và còn lỗi UI P2 với `OPERATIONS` trên ca `PUBLISHED` cùng form `"Thêm giấy tờ"`.
