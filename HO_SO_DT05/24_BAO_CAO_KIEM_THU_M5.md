# Báo cáo kiểm thử M5 · tài liệu 20

## Cập nhật rà soát ngày 08/12/2026

Máy Hiệp trên nhánh `codex/ra-soat-ky-thuat-20261208`, nền `61cadf0` cộng working tree đã kiểm: **298/298 Django**, **7/7 import SQL**. Đã sửa thông điệp preview/hướng dẫn giờ làm và hiển thị lỗi tùy chọn ngày/giờ; cố định đồng hồ một bài kiểm công bố bị phụ thuộc ngày chạy. Kiểm Edge đạt 64 bố cục/9 nhóm tương tác, có đối chiếu DB; kiểm bổ sung bàn phím, cây accessibility và tắt JavaScript. Điện thoại thật, trình đọc màn hình, zoom trình duyệt 200%, kết quả Chung và UAT còn chưa xác minh. Lượt đầy đủ đầu có lỗi được giữ làm lịch sử; kết quả chốt ở [báo cáo 26](26_RA_SOAT_KY_THUAT_VA_TRAI_NGHIEM.md). Bản sửa tại thời điểm thu bằng chứng chưa commit/push; commit chứa báo cáo này là bản bàn giao.

Ngày 04/12/2026, máy Hiệp `hiepnh`, SQL Server local qua ODBC17, Python 3.13/Django 5.2. Phạm vi gồm M1–M4, phần mở rộng tài liệu 20, hồ sơ tự khai và xóa ca nháp. Nguồn nền `ef086bd09e622d6f8fa90bb2451d3d9a105a15c9` cộng working tree tại thời điểm thu bằng chứng chưa commit/push; commit chứa báo cáo này là bản bàn giao. Manifest chứa dấu vân tay runtime và checksum từng log.

## Kiểm tự động

Lượt chốt **19:13:49–19:20:10 ngày 04/12/2026 (UTC+07:00)**:

| Hạng mục | Kết quả thực tế |
|---|---|
| Toàn bộ Django trên SQL Server thử | **296/296 đạt**, 293,400 giây, 0 bài bỏ qua. |
| Import SQL | **7/7 PASS**; database thử tự dọn sau chạy. |
| Python/kết nối, Django, migration, model, thư viện | Đều đạt; đủ 12 migration đến 0011, No changes detected, No broken requirements found. |
| Đối chiếu bằng chứng | `VERIFIED logs and runtime source / RESULT: DAT`; mã giữ nguyên trong lượt. |

[Manifest và checksum](../PHOI_HOP_AI/hiep/bang_chung/20261204-191349-7b39ef/ket_qua.json) · [Tóm tắt](../PHOI_HOP_AI/hiep/bang_chung/20261204-191349-7b39ef/KET_QUA.md) · [Log Django](../PHOI_HOP_AI/hiep/bang_chung/20261204-191349-7b39ef/django_tests.txt) · [Log import](../PHOI_HOP_AI/hiep/bang_chung/20261204-191349-7b39ef/sql_import.txt). Dấu vân tay runtime: `1458c9abbe7119abc626c900db3ea2672ef3f0162437b9b5043a9ed502d8a4da`.

Lượt đầu 296 bài có 3 lỗi chuẩn bị kiểm đồng thời: TransactionTestCase flush xóa hàng ScheduleGate do migration tạo. Đã sửa setUp tạo lại khóa, chạy riêng 3/3 đạt trong 3,703 giây rồi chạy lại toàn bộ như trên. Đường khóa sản phẩm vẫn yêu cầu hàng khóa tồn tại. Lượt lỗi giữ ở `20261204-190509-4307d6`, không dùng làm bằng chứng đạt.

| Nhóm | Bao phủ |
|---|---|
| Nền M1–M4 | Seed lặp/rollback, quyền, IfSG/LMHV, ngày bắt đầu, trùng giờ/nghỉ/DST/Chủ nhật, sức chứa/công bố, xác nhận đối tác, đổi hai người nguyên tử, duyệt lặp/đơn cũ/lỗi giữa hai lần ghi. |
| Hồ sơ, tệp, xóa | Yêu cầu chờ không đổi hồ sơ; HR duyệt duy nhất, trả lại có lý do; tệp private/chữ ký/5MB, CSRF, token cũ; xóa nháp có xem trước và rollback. |
| T20–T26 | Ba loại mặc định/custom/miễn LMHV; quyền HR/Operations; 10 h/bình quân/kỳ đêm/nghỉ 45 phút; 10 h nghỉ có bù 12 h; 35 h/2–8 tuần/lễ 16 bang/tariff; tuổi và giờ ngoài. |
| T27–T28 | Đăng ký/chọn/công bố ca mở, sai quyền/hết chỗ; hai phiên đăng ký 1 dòng, chọn chỗ cuối 1 người, HR dùng 1 token chỉ 1 lưu; rollback công nợ, loại/ngày sai và thiếuCSRF không đổiDB. |
| Import SQL | Cài mới, lịch sử migration, nạp lặp, bù mẫu thiếu/giữ dữ liệu riêng, rollback xung đột, constraint vô hiệu, nâng bộ cơ bản/giữ quản lý cũ. |

Bài mới ở `test_expanded_compliance.py`, `test_compliance_concurrency.py`. Kiểm cảnh báo/quyền trước mở rộng ở `test_evidence_alerts.py`, `test_m4_access.py`. Bài hồi quy cần giấy nội bộ cũ dùng fixture legacy có cờ tường minh; bài mới kiểm seed mặc định chỉ có 3 loại.

## Kiểm trên trình duyệt thật

Edge, web local 8036, database hư cấu riêng `DT05_LegalUI_20261204_184659`. Tài khoản HR/Manager/nhân viên riêng, không dùng superuser. Không ghi thử lên database đang làm việc.

| Thao tác đã chạy | Quan sát sau tải lại |
|---|---|
| HR nhập 24 tuần 23/11/2026–09/05/2027, xác nhận đủ khai báo/căn cứ | Danh sách giữ đúng kỳ. |
| HR nhập giờ ngoài 08/12/2026 từ 18–20Berlin, bangBE | Giữ đúng hai mốc và căn cứ. |
| HR bố trí nghỉ bù Chủ nhật 06/12, nghỉ 10/12 00:00–11/12 11:00 | Khoản chuyển “Đã bố trí bù”, lịch cá nhân có mã nghỉ riêng. |
| HR tạo UI_CUSTOM chỉ theo dõi, bật ngoại lệ nhà hàng của chi nhánh | Lưu được; loại riêng/chính sách giữ sau tải lại. |
| Nhân viên đăng ký LEGAL-OPEN → Manager chọn → công bố cập nhật | Đơn chờ → được chọn, phân côngPENDING → ACTIVE; lịch tuần 07/12 có ca 09–13 và nghỉ bù 10/12. |
| Lịch cá nhân có bề rộng đo thực 1024/384/320 px | Không tràn ngang toàn trang; scrollWidth 1012/372/308; ca/nghỉ bù đều có. |

Ảnh và JSON đo kiểm tại [thư mục UI](../PHOI_HOP_AI/hiep/bang_chung/20261204-doc20-ui/). Trang HR được kiểm không tràn ở bề rộng đo thực 312 px. Chưa thử điện thoại vật lý, screen reader hoặc zoom 200%; không suy ra kết quả các phần này từ ảnh/viewport. Tab và server thử đã đóng sau kiểm; `.env` chính giữ nguyên.

## Nâng cấp dữ liệu

DT05_Demo đã migrate 0011. Hash các hàng/cột cũ khớp sau khi loại trừ đúng 5PositionRequirement GIAY_BEP/PCCC cần gỡ. Hồ sơ/chứng từ/lịch/đơn cũ giữ nguyên. [Tóm tắt đối chiếu](../PHOI_HOP_AI/hiep/bang_chung/20261204-doc20-ui/live-upgrade-result.json) chỉ có số lượng/hash, không có dữ liệu cá nhân. Snapshot đầy đủ, `.env` và mật khẩu giữ riêng trên máy.

## Kiểm độc lập và UAT

**Máy Chung chưa có bằng chứng chạy bản này.** Chưa có biên bản UAT người dùng thực/người hướng dẫn. Kiểm trình duyệt của AI không được đổi thành nghiệm thu của người dùng.

| Người/máy | Bản nguồn/manifest | Ca cần chạy | Log/ảnh/kết luận/ngày |
|---|---|---|---|
| Chung | Ghi sau khi nhận đúng bản | T01–T28 và mức kiểm đầy đủ | Chưa có |
| HR thử nghiệm | Ghi bản thực dùng | T20–T26: nhập/xác minh, cảnh báo, bố trí bù | Chưa có |
| Quản lý/nhân viên | Ghi bản thực dùng | T09/T15/T27: đối tác đồng ý, ca mở, công bố, tải lại | Chưa có |

Theo [hướng dẫn Windows](15_HUONG_DAN_KIEM_THU_WINDOWS.md), dùng SQL Server riêng, migrate 0011, chạy `PHOI_HOP_AI/kiem_tra_may.py --may chung --muc day-du`, rồi `--verify` manifest. Thử ca tương lai và phản hồi bằng thư mới kèm log từ chính máy Chung. [Bước tiếp theo](06_BUOC_TIEP_THEO.md).
