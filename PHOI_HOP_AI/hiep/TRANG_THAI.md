# Trạng thái máy Hiệp

## Kiểm lại phản hồi của Chung ngày 10/12/2026

Bản mã `285fd2e389d135860037af02dbde8bc7d99e12d8` sửa hủy ca đã công bố cho Điều phối, phạm vi danh sách nhân sự, danh mục tự khai và các điểm điều hướng. Đã thử trên trình duyệt với dữ liệu hư cấu. Chung kiểm độc lập lại bản mới theo [thư HIEP-001](../trao_doi/20261210-HIEP-001.md).

Lượt cuối máy Hiệp đạt **302/302 Django**, **7/7 import SQL** và **7/7 công cụ phối hợp**. Môi trường, migration, model và phụ thuộc đều đạt, không phát sinh migration. Manifest báo `VERIFIED / DAT`. [Bằng chứng](bang_chung/20261210-133425-32e889/ket_qua.json).

## Hoàn thiện tài liệu M6 ngày 08/12/2026

[Bộ M6](../../HO_SO_DT05/M6_BAN_GIAO/README.md) bổ sung báo cáo thực tập Word/PDF 13 trang, vận hành/bảo trì, bàn giao/nghiệm thu và mẫu nhật ký/đóng góp cá nhân. Bản xuất Word/PDF đã kiểm bố cục 13 trang, bốn chú thích nguồn; kiểm tài liệu và checksum được ghi trong bộ. Mã ứng dụng giữ nguyên, verify lại manifest M5 đạt VERIFIED/DAT. Theo yêu cầu mới nhất, dừng slide; không cập nhật PowerPoint lịch sử. Thông tin trường/MSSV/đơn vị, nhật ký, Chung/UAT và chữ ký còn chờ dữ liệu thật. [Thư bàn giao M6](../trao_doi/20261208-HIEP-003.md); commit chứa thư là bản M6, đối chiếu SHA remote khi nhận.

## Chốt kỹ thuật M4 và kiểm M5 · 08/12/2026

Nguồn `d75d81eb3b3294845302b5d5410cffc569b37b20`, runtime `d66e63941b2a4e8c0fae6956278c49e211f6923422df6746936a4516822ae2ca`. **298/298 Django**, 464.122 giây, **7/7 import SQL**, môi trường/check/migration/model/pip đều đạt; manifest VERIFIED/DAT. [Bằng chứng](bang_chung/20261208-134530-988512/ket_qua.json), [bộ M5](../../HO_SO_DT05/M5_BAN_GIAO/README.md). Chưa có bằng chứng Chung/UAT mới; không ghi thay kết quả.

## Rà soát kỹ thuật và trải nghiệm · 08/12/2026

- Nhánh `codex/ra-soat-ky-thuat-20261208`, nền `61cadf06324015c7909991db539ea1a24e1a03cd` cộng working tree; tại thời điểm thu bằng chứng chưa commit/push; commit chứa báo cáo này là bản bàn giao.
- **298/298 Django**, 369.020 giây; **7/7 import SQL**, check/migration/model/pip đạt, **7/7 kiểm công cụ**; manifest VERIFIED/DAT.
- Bằng chứng chốt: [manifest](bang_chung/20261208-131411-58eed0/ket_qua.json); [UI](bang_chung/20261208-review-ui/); runtime `d66e63941b2a4e8c0fae6956278c49e211f6923422df6746936a4516822ae2ca`.
- Sửa preview/hướng dẫn trần giờ và mục lỗi ngày/giờ bị thu gọn; cố định đồng hồ bài công bố, cấu hình kết nối độc lập cho subprocess kiểm. Không đổi schema hoặc dữ liệu ứng dụng.
- Edge: 64 bố cục, 9 nhóm thao tác và đối chiếu SQL đạt; thêm kiểm bàn phím/AX/no-JS. Lượt đầy đủ đầu có 1 failure, 1 error, giữ riêng ở `20261208-130318-5cad59`.
- Còn mở: điện thoại thật, screenreader, zoom trình duyệt 200%, Chung kiểm đúng bản và UAT; CSS zoom có cắt chữ điều hướng nên không dùng thay kết quả zoom trình duyệt.
- Chi tiết: [báo cáo 26](../../HO_SO_DT05/26_RA_SOAT_KY_THUAT_VA_TRAI_NGHIEM.md).

## Hiện hành · tài liệu 20 ngày 04/12/2026

| Mục | Kết quả máy Hiệp |
|---|---|
| Nguồn | Nền `ef086bd09e622d6f8fa90bb2451d3d9a105a15c9` + thay đổi được ghi trong manifest; commit chứa thư HIEP-003 là bản bàn giao |
| Kiểm chốt | 19:13:49–19:20:10 UTC+07:00, máy hiepnh |
| Kết quả | **296/296 Django**, 293,400 giây, 0 bỏ qua; **7/7 import SQL**; check/migration/model/pip đạt |
| Runtime | `1458c9abbe7119abc626c900db3ea2672ef3f0162437b9b5043a9ed502d8a4da`, mã giữ nguyên; VERIFIED/DAT |
| Bằng chứng | [Manifest](bang_chung/20261204-191349-7b39ef/ket_qua.json), [tóm tắt](bang_chung/20261204-191349-7b39ef/KET_QUA.md), [UI/nângDB](bang_chung/20261204-doc20-ui/) |
| Thực hiện | Gói 1–4 theo tài liệu 20, schema 0011; HR/Operations đúng quyền; ca mở, bình quân/nghỉ bù/tuổi/giờ ngoài |
| DB đang dùng | DT05_Demo đã nâng 0011; đối chiếu dữ liệu cũ khớp, chỉ gỡ yêu cầu GIAY_BEP/PCCC. Không seed lại; HR cần xác minh ngày sinh/bang mới |
| Bàn giao | [Báo cáo 22](../../HO_SO_DT05/22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md), [bộM5/M6/slide](../../HO_SO_DT05/ban_giao_tai_lieu_20/README.md), [thư HIEP-003](../trao_doi/20261204-HIEP-003.md) |
| Git | Người dùng yêu cầu commit/push main; đối chiếu commit chứa thư vàSHA remote thực nhận |
| Còn cần thực tế | Chung kiểm độc lập, UAT/người hướng dẫn, nhật ký cá nhân. Chưa thử điện thoại vật lý/screenreader/zoom 200% |


## Lượt rà soát trước mở rộng · giữ làm lịch sử

| Mục | Kết quả trên máy Hiệp |
|---|---|
| Máy / thời gian kiểm chốt | `hiepnh`, 2026-12-04T18:06:18+07:00 → 18:10:21+07:00 |
| Nguồn | HEAD nền `ef086bd09e622d6f8fa90bb2451d3d9a105a15c9` cộng sửa đổi runtime chưa commit ghi trong manifest |
| Dấu vân tay mã chạy | `3c2df314f0bdd3ab43d1412c1c9ffa071ae2be942fb6d7b9fef74c7d5a51eacf`; giữ nguyên trong lượt |
| Thay đổi | Cảnh báo hồ sơ theo hiệu lực/căn cứ IfSG; quyền đọc đơn cá nhân khi có thêm vai trò chi nhánh; thêm 13 bài hồi quy và cập nhật tài liệu M1–M4 |
| Kết quả | **248/248 Django**, 172,709 giây, 0 bỏ qua; **7/7 import SQL**; 5 kiểm môi trường/model/migration/pip đạt; công cụ phối hợp riêng **7/7** |
| Bằng chứng hiện hành | [ket_qua.json](bang_chung/20261204-180618-a55eef/ket_qua.json), [tóm tắt](bang_chung/20261204-180618-a55eef/KET_QUA.md); `VERIFIED logs and runtime source / RESULT: DAT` |
| Phạm vi/chênh lệch | [Báo cáo 21](../../HO_SO_DT05/21_RA_SOAT_VA_HOAN_THIEN_M1_M4.md): triển khai theo 02/03 và AGENTS.md hiện hành; hai tệp yêu cầu mới chưa được theo dõi có phạm vi khác, đang cần thống nhất nguồn chuẩn |
| Dữ liệu | Không đổi model/migration, không seed lại DB ứng dụng; các bộ test tự tạo/dọn DB thử riêng |
| Thư hiện hành | [20261204-HIEP-002](../trao_doi/20261204-HIEP-002.md), chuẩn bị tại repo, chưa commit/push/gửi bên ngoài |
| Chờ Chung | Nhận cùng bản/manifest, tự chạy SQL và thử T18/T19 cùng luồng đổi ca ba vai trò, gửi bằng chứng của chính máy Chung |
| Giới hạn kiểm | Chưa có kết quả mới từ máy Chung hoặc nghiệm thu chính thức; không thử lại điện thoại vật lý/screen reader/zoom 200% trong lượt này |

## Lượt giao diện trước đó · giữ làm lịch sử

| Mục | Thông tin đã ghi nhận |
|---|---|
| Người phụ trách | Nguyễn Hữu Hiệp; AI thao tác trên máy `hiepnh` |
| Lượt kiểm chốt | 2026-12-04T16:03:54+07:00 → 2026-12-04T16:10:11+07:00 |
| Trạng thái | Giao diện Admin/ứng dụng và hồ sơ tự khai đã kiểm đầy đủ; bản bàn giao nằm trong commit chứa thư 20261204-HIEP-001 |
| Mã nguồn đã kiểm | HEAD nền `dcb5c1778b3a5d6c3200240f4108aa065dff4b71` cộng các thay đổi runtime trong manifest; HEAD nền riêng chưa chứa bản bổ sung |
| Dấu vân tay mã chạy | `f52aa3f903cf39e5a3ad40bbc750dc946353cd70e977c51294bdd7f7d3f13a05`; gồm cả templates Admin ở gốc repo; mã giữ nguyên trong lượt |
| Kết quả | **235/235 Django**, 222,001 giây, không bài bỏ qua; **7/7 import SQL**; check/model/migration/pip đều đạt |
| Đối chiếu bằng chứng | VERIFIED logs and runtime source; RESULT: DAT. Công cụ phối hợp: 7/7 bài đạt |
| Bằng chứng mới nhất | [ket_qua.json](bang_chung/20261204-160354-73d966/ket_qua.json), [tóm tắt](bang_chung/20261204-160354-73d966/KET_QUA.md) |
| Dữ liệu và ứng dụng | Database thử cũ đã dọn sau restart SQL được người dùng cho phép; 26 bảng dữ liệu thật giữ nguyên, 683 bản ghi nghiệp vụ không đổi; ứng dụng vẫn chạy. [Đối chiếu](bang_chung/20261204-160354-73d966/don_database_thu.json) |
| Bàn giao giao diện | [Thiết kế/kết quả UI](../../HO_SO_DT05/20_THIET_KE_LAI_GIAO_DIEN.md); 44 bố cục và các tương tác của ba luồng kiểm trên database thử; ảnh/log bổ sung ở .local của máy Hiệp |
| Bằng chứng bản trước | [227 bài ngày 03/12](bang_chung/20261203-200402-9edf7e/ket_qua.json), [ảnh hồ sơ và ca nháp](bang_chung/20261203-ho-so-ca-nhap-ui/KET_QUA.md) là lịch sử, không thay lượt mới |
| Thư mới nhất | [20261204-HIEP-001](../trao_doi/20261204-HIEP-001.md), tiếp nối HIEP-003 ngày 03/12 |
| Việc tiếp theo | Chung pull main, ghi SHA thực nhận, migrate đến 0007, verify bằng chứng và kiểm độc lập trên SQL Server của mình |
| Giới hạn | Chưa có kết quả máy Chung; chưa kiểm điện thoại vật lý, trình đọc màn hình hoặc zoom 200% |

Tài khoản, mật khẩu, .env, database và tệp hồ sơ private không đi cùng bản Git. Không ghi thay kết quả máy Chung. Khi pull, dùng SHA commit thực nhận và dấu vân tay mã chạy để đối chiếu; số test và kết quả cũ là bằng chứng theo từng thời điểm.
