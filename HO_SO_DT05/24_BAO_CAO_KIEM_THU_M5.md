# Báo cáo kiểm thử và bàn giao M5

Nhóm N01 — Nguyễn Hữu Hiệp và Lê Thành Chung. Chuẩn nghiệp vụ: [tài liệu 20](20_TRI_THUC_XAC_THUC_VA_CA_HOI_CON_MO.md). Phạm vi YC01–YC15, CL01–CL06, T01–T28. [M4 đã triển khai đủ phạm vi kỹ thuật](27_CHOT_PHAM_VI_M4.md); xác nhận mốc chính thức và UAT vẫn cần người có thẩm quyền.

## Kết quả M5 trên máy Hiệp

Lượt độc lập sau khi mã đã được push lên main, ngày 08/12/2026, máy `hiepnh`, commit `d75d81eb3b3294845302b5d5410cffc569b37b20`. Bắt đầu 2026-12-08T13:45:31+07:00, kết thúc 2026-12-08T13:55:09+07:00. Runtime không đổi trong lượt; không sửa model, migration hoặc mã ứng dụng trong đợt đóng hồ sơ này.

| Hạng mục | Kết quả và nguồn |
|---|---|
| Django trên SQL Server thử riêng | **298/298 đạt**, 464.122 giây, 0 bỏ qua; đọc số thực từ log |
| Import SQL | **7/7 đạt**, database thử dọn sau chạy |
| Môi trường, check, schema, model, pip | Đều đạt; 12 migration đến 0011; không có migration mới |
| Tính toàn vẹn bằng chứng | `--verify`: VERIFIED logs and runtime source / RESULT: DAT |
| Trình duyệt trên cùng runtime | Tái sử dụng bằng chứng ngày 08/12 ở [26](26_RA_SOAT_KY_THUAT_VA_TRAI_NGHIEM.md): 64 bố cục/9 nhóm tương tác, đối chiếu DB; không tính là lượt UAT mới |
| Thiết bị thật/khả năng tiếp cận | Bàn phím và cây accessibility đã kiểm theo báo cáo 26; điện thoại thật, screenreader, zoom trình duyệt 200% chưa xác minh |

[Manifest](../PHOI_HOP_AI/hiep/bang_chung/20261208-134530-988512/ket_qua.json) · [Tóm tắt](../PHOI_HOP_AI/hiep/bang_chung/20261208-134530-988512/KET_QUA.md) · [Log Django](../PHOI_HOP_AI/hiep/bang_chung/20261208-134530-988512/django_tests.txt) · [Log import](../PHOI_HOP_AI/hiep/bang_chung/20261208-134530-988512/sql_import.txt). Dấu vân tay runtime: `d66e63941b2a4e8c0fae6956278c49e211f6923422df6746936a4516822ae2ca`.

## Phương pháp và phạm vi

Dùng SQL Server/ODBC và Python của máy Hiệp; collector ghi phiên bản cụ thể trong python.txt. Database thử có tên ngẫu nhiên, tách khỏi DB ứng dụng. Các ca phụ thuộc lịch dùng đồng hồ fixture có kiểm soát; UI mẫu tháng 11 không được trình bày như thử tại ngày thực. Không dùng superuser để kết luận quyền nghiệp vụ. Hai phiên SQL và lỗi giữa hai lần ghi kiểm nguyên tử, duyệt lặp và tranh sức chứa.

[Ma trận](M5_BAN_GIAO/01_MA_TRAN_KIEM_THU.md) nối yêu cầu với T và module kiểm có thật; danh mục hàm test được kiểm qua AST. Ma trận không phải phép đo coverage, không thay thế log thực chạy và không chứng minh mọi tình huống thực tế đều không có lỗi.

## Lỗi và kiểm lại

Các lỗi xác minh trước M5 đã được sửa ở `d75d81e`: cảnh báo/hướng dẫn giờ trên form, mục lỗi ngày/giờ bị thu gọn; bài kiểm công bố có đồng hồ cố định và collector dùng kết nối thử độc lập. Lượt lỗi ban đầu, bước sửa và kết quả kiểm lại giữ trong [báo cáo 26](26_RA_SOAT_KY_THUAT_VA_TRAI_NGHIEM.md). Lượt M5 hiện tại không có test thất bại/lỗi/bỏ qua; chưa phát hiện lỗi M4 mới có thể tái hiện trong đợt này.

## Sản phẩm bàn giao

- [Bộ M5](M5_BAN_GIAO/README.md): hướng dẫn chạy kiểm, ma trận, phiếu UAT và sổ lỗi.
- [Cài đặt và chạy thử](M5_BAN_GIAO/04_CAI_DAT_VA_CHAY_THU.md), [hướng dẫn người dùng theo vai trò](23_HUONG_DAN_SU_DUNG.md), [hướng dẫn Windows chi tiết](15_HUONG_DAN_KIEM_THU_WINDOWS.md).
- Mã ứng dụng tại SHA trên cùng seed, migration, kiểm thử và log. Không kèm .env, mật khẩu, DB/backup hay tệp hồ sơ thật.

## Kết luận và phần chờ xác nhận

**Hoàn thành phần kiểm kỹ thuật và hồ sơ M5 trên máy Hiệp; sẵn sàng chuyển kiểm độc lập/nghiệm thu.** Không ghi M5 đã được duyệt chính thức.

| Bên kiểm/duyệt | Trạng thái thực tế | Đầu ra cần nhận |
|---|---|---|
| Hiệp | Đã chạy và verify lượt M5 nêu trên | Manifest/log/báo cáo trong repo |
| Chung | Chưa có bằng chứng mới trong repo | SHA, manifest đầy đủ, log và ảnh UI do chính máy Chung chạy |
| Người dùng/kiểm thử viên | UAT chưa chạy | [Phiếu UAT](M5_BAN_GIAO/02_PHIEU_UAT.md) có người/ngày/bản/thao tác/kết quả thật |
| Người hướng dẫn/nghiệp vụ | Chưa có xác nhận | Nhận xét và quyết định trên đúng bản nhận |

Các lịch sử kiểm ngày 04/12 xem [22](22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md); lượt rà/sửa ngày 08/12 xem [26](26_RA_SOAT_KY_THUAT_VA_TRAI_NGHIEM.md). Kết quả cũ không dùng thay bằng chứng của máy/người khác.
