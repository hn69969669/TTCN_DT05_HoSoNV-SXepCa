-- Bộ cài SQL lịch sử dừng ở migration 0011; không dùng để cài hoặc nâng cấp.
-- Phiên bản cũ chỉ còn trong lịch sử Git. Cách cài được hỗ trợ: scripts/HUONG_DAN_IMPORT.md.
-- Lệnh này không chọn, tạo hay sửa bất kỳ database nào.
THROW 51000, N'DT05: standalone SQL installer retired. Use Django manage.py migrate; see scripts/HUONG_DAN_IMPORT.md.', 1;