# Phiếu kiểm thực tế M5

Chưa chạy UAT; các ô kết quả dành cho người thực sự thao tác. Dùng DB thử hư cấu mới, tài khoản HR/Manager/Operations/nhân viên riêng. HR xác nhận dữ liệu cần thiết trước khi xếp; không sửa dữ kiện thật để vượt NEED_DATA. Ca cần thao tác phải ở tương lai theo ngày chạy; dữ liệu mẫu tháng 11 chỉ phù hợp khi đồng hồ kiểm được mô phỏng rõ ràng.

| Thông tin buổi kiểm | Giá trị do người chạy ghi |
|---|---|
| Người, vai trò, máy, ngày/giờ | Chưa ghi |
| SHA commit và manifest | Chưa ghi |
| SQL Server/ODBC/Python/Django | Chưa ghi |
| Thiết bị, trình duyệt, zoom, cách nhập | Chưa ghi |
| Database thử, tuần và mã ca được dùng | Chưa ghi |

| Ca thực hành | Thao tác và điều cần quan sát | Kết quả/ảnh/người/ngày |
|---|---|---|
| U01 · quyền | Cùng URL chi tiết và POST bằng đúng vai trò, chi nhánh khác, người ngoài; HR tải tệp đúng hồ sơ, Manager bị chặn | Chưa chạy |
| U02 · ca hợp lệ | Tạo ca tương lai, nhiều lần nghỉ; thêm đủ người, tải lại, công bố, từng nhân viên xem lịch đúng người | Chưa chạy |
| U03 · ca bị chặn | Dùng hồ sơ thiếu/hết hiệu lực, thiếu ngày sinh/bang/kỳ; kiểm lý do và DB giữ nguyên; HR bổ sung có căn cứ rồi thử lại | Chưa chạy |
| U04 · đổi ca | Hai nhân viên chia sẻ/gửi/đồng ý, quản lý duyệt; thử duyệt sớm và duyệt lại; đọc lại cả hai lịch | Chưa chạy |
| U05 · sau công bố | HR làm mất/khôi phục điều kiện trong dữ liệu thử; Manager gỡ/thay/công bố cập nhật; Operations giảm/hủy có lý do | Chưa chạy |
| U06 · ca mở | Nhân viên đăng ký, quản lý chọn hoặc từ chối có lý do; người được chọn chỉ xác nhận lịch sau công bố cập nhật | Chưa chạy |
| U07 · hồ sơ | Nhân viên sửa liên hệ, gửi có/không tệp; HR trả lại rồi duyệt; kiểm lịch sử và quyền tải | Chưa chạy |
| U08 · trải nghiệm | Đi trọn luồng bằng bàn phím, kiểm focus/lỗi/không mất dữ liệu; điện thoại thật, screenreader và zoom trình duyệt 200% ghi từng kết quả riêng | Chưa chạy |

Ghi mã T tương ứng theo ma trận và mở rộng T20–T28 bằng dữ liệu HR đúng căn cứ khi thử phần đặc thù. Mỗi bước phải đọc lại dữ liệu sau tải trang, không chỉ nhìn thông báo thành công. Nếu lỗi, giữ nguyên bằng chứng, ghi cách tái hiện vào sổ lỗi và ghi bản kiểm lại.

Kết luận người kiểm: **Chưa kết luận**. Người hướng dẫn/nghiệp vụ, nhận xét và xác nhận: **Chưa có**.
