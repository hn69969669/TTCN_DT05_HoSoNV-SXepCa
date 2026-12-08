# Sổ lỗi và quyết định bàn giao M5

## Lỗi đã xử lý có bằng chứng

| ID | Hiện tượng | Bản sửa/bằng chứng | Trạng thái |
|---|---|---|---|
| R26-01 | Preview còn thông báo trần 8 giờ, hướng dẫn nghỉ cũ | d75d81e; [báo cáo 26](../26_RA_SOAT_KY_THUAT_VA_TRAI_NGHIEM.md), 2 kiểm hồi quy mới cùng bộ 298 bài | Đã sửa và kiểm máy Hiệp |
| R26-02 | Trường ngày/giờ tùy chọn lỗi bị ẩn trong mục thu gọn | d75d81e; kiểm 3 trường và bảo toàn DB, cùng bộ 298 bài | Đã sửa và kiểm máy Hiệp |
| R26-03 | Bài kiểm công bố phụ thuộc ngày chạy; ODBC timeout trong bộ kiểm | d75d81e; cố định đồng hồ bài kiểm, kết nối subprocess riêng/timeout 30 giây. Nguyên nhân gốc timeout chưa xác lập | Lượt chốt 298/298, 7/7 import đạt; giữ lượt lỗi |

## Phần còn cần kiểm

Điện thoại thật, screenreader, zoom trình duyệt 200%, máy Chung và UAT chưa có kết quả. CSS zoom từng cho thấy cắt chữ thanh điều hướng; không kết luận đây là kết quả zoom trình duyệt hoặc đánh dấu đạt dựa vào viewport. Kiểm thực tế theo U08 trước đóng mục khả năng tiếp cận.

## Mẫu ghi lỗi mới

Ghi ID, người/ngày/máy, SHA/manifest, vai trò/chi nhánh, dữ liệu đầu vào, URL và từng thao tác; mô tả mong đợi, thực tế, dữ liệu trước/sau tải lại, ảnh/log. Ghi mức ảnh hưởng, người xử lý, bản sửa và kết quả kiểm lại. Không đưa mật khẩu, session cookie, `.env`, tệp thật hoặc dữ liệu riêng vào log bàn giao.

- Nghiêm trọng: lộ hồ sơ/vượt quyền/mất dữ liệu/xếp hoặc công bố sai/ghi một nửa giao dịch — phải sửa và kiểm lại trước đề nghị chốt.
- Cản trở luồng chính: người đúng quyền không hoàn tất được thao tác — phải xử lý hoặc thống nhất phương án có ghi nhận trước bàn giao.
- Hiển thị/hướng dẫn: ghi rõ ảnh hưởng và ưu tiên theo thao tác thực tế; không gộp vào kết luận không còn lỗi.

Quyết định M5 của người có thẩm quyền: **Chưa ghi**. Kết quả máy Hiệp và bộ hồ sơ là căn cứ đề nghị kiểm/nghiệm thu, không phải chữ ký thay người duyệt.
