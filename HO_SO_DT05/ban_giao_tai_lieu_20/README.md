# Bộ bàn giao DT05 theo tài liệu 20

Bản 04/12/2026, Nhóm N01. Toàn bộ mã, migration, dữ liệu JSON và SQL cài mới nằm trong repo; tài liệu chính thức của bản này là các file được liên kết dưới đây. Bộ bàn giao để nguyên thư mục, không nén.

| Dùng để | Mở tài liệu |
|---|---|
| Biết đã triển khai và cách nâng database cũ | [Báo cáo 22](../22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md) |
| Thao tác theo vai trò | [Hướng dẫn sử dụng 23](../23_HUONG_DAN_SU_DUNG.md) |
| Xem kết quả và bằng chứng | [Báo cáo M5](../24_BAO_CAO_KIEM_THU_M5.md) |
| Báo cáo kỹ thuật và tổng duyệt | [M6/kịch bản 15 phút](../25_BAO_CAO_M6_VA_DEMO_15_PHUT.md) |
| Trình chiếu | [PowerPoint 10 trang có ghi chú](DT05_Demo_15_phut.pptx) |
| Cài trên máy khác | [Hướng dẫn Windows](../15_HUONG_DAN_KIEM_THU_WINDOWS.md), [import](../../scripts/HUONG_DAN_IMPORT.md) |
| Phản hồi giữa hai máy | [HIEP-003](../../PHOI_HOP_AI/trao_doi/20261204-HIEP-003.md) |

Kiểm máy Hiệp: 296/296 Django, 7/7 import SQL; schema 0011,12 migration. [Manifest](../../PHOI_HOP_AI/hiep/bang_chung/20261204-191349-7b39ef/ket_qua.json) định danh runtime; commit chứa thư HIEP-003 định danh bản bàn giao. Dùng `git log -1` sau khi nhận để ghi SHA thực.

PowerPoint được tạo bằng kỹ năng Presentations, xuất 10 trang 16:9, chữ và sơ đồ chỉnh sửa được, ảnh kiểm trình duyệt được nhúng. Đã kiểm cấu trúc, phông Arial, vị trí, ghi chú và nhập lại bằng Artifact Tool; đã render/xem toàn bộ trang. Chưa xác nhận chạy trên PowerPoint desktop của máy Chung. Xem `KIEM_TRA_SLIDE.json` và `SHA256.json` để đối chiếu tệp.

HR cần nhập ngày sinh/bang/căn cứ cho hồ sơ cũ còn chưa biết. Mật khẩu, .env, database, backup và tệp hồ sơ thật không kèm Git. Máy Chung/UAT/người hướng dẫn/nhật ký cá nhân vẫn cần minh chứng riêng. Các bản Word/PDF đã xuất trước đây là bản lưu lịch sử, không dùng thay tài liệu 22–25 của lượt này.
