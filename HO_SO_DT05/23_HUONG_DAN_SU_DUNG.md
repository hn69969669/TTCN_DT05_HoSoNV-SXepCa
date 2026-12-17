# Hướng dẫn sử dụng DT05

Dùng bản có đủ migration của đúng SHA đang chạy; xem [cài local/demo](../scripts/HUONG_DAN_IMPORT.md) hoặc [vận hành trên máy chủ](../scripts/TRIEN_KHAI_PRODUCTION.md). Ứng dụng hiển thị giờ theo **Europe/Berlin**. Các ca mẫu trong năm 2026 dùng để tra cứu; khi thử phân công, công bố hay đổi ca cần tạo ca tương lai với hồ sơ và dữ liệu nền phù hợp.

## Ai sử dụng?

| Tác nhân | Công việc chính |
|---|---|
| **Admin nghiệp vụ** | Quản lý cấu hình toàn hệ thống và tài khoản nghiệp vụ. Không phải superuser và không tự cấp hoặc sửa Admin nghiệp vụ. |
| **Quản lý chi nhánh** | Trong phạm vi được cấp: xếp ca, duyệt đổi ca/xin nghỉ/đăng ký ca mở, điều chỉnh hoặc hủy ca có lý do. Quản lý chi nhánh chính của nhân viên phụ trách hồ sơ, minh chứng và tuân thủ của người đó. |
| **Nhân viên** | Xem lịch và hồ sơ của mình, báo bận, gửi minh chứng, xin nghỉ, đổi ca và đăng ký ca mở. |

Superuser là tài khoản **kỹ thuật riêng** để cài đặt và quản trị, không phải tác nhân nghiệp vụ thứ tư. Không có vai trò HR, OPERATIONS hoặc quản lý vùng để cấp mới. Nếu cần một người theo dõi nhiều chi nhánh, chỉ cấp các chi nhánh được giao; không dùng chung tài khoản Admin hay superuser.

## Quản lý chuẩn bị hồ sơ và dữ liệu tuân thủ

1. Vào **Nhân sự**, mở hồ sơ và xác nhận ngày sinh, ngày vào làm, mốc làm thực phẩm lần đầu, chi nhánh chính và nơi được nhận ca. Thông tin chưa biết cần xác minh trước khi nhập. Ghi căn cứ lao động đêm hoặc bằng nghề tương đương khi có.
2. Nhập **Minh chứng**. IfSG ban đầu cần đúng nguồn và ngày cấp; IfSG nhắc lại cần hồ sơ tham gia, hạn tối đa 24 tháng. LMHV theo căn cứ đào tạo. Gia hạn tạo bản mới để giữ lịch sử; giấy hiệu lực tương lai chưa thay giấy đang dùng.
3. Vào **Hồ sơ chờ xác nhận**, xem yêu cầu nhân viên tự khai và tệp (nếu có), rồi xác nhận hoặc trả lại có lý do. Đăng nhập bằng quản lý có quyền với **chi nhánh chính** của nhân viên. Biết nhân viên đang nhận ca ở chi nhánh khác không đồng nghĩa với quyền duyệt hồ sơ của họ.
4. Vào **Lịch nền Chủ nhật**, chọn năm và ghi các ngày làm ngoài ứng dụng đã xác nhận. Chưa biết để chưa xác minh; không tự suy ra là nghỉ. Đủ dữ liệu cho kỳ liên quan trước khi xem khả năng xếp ca.
5. Từ hồ sơ mở **Giờ làm và nghỉ bù**. Sau khi lưu, mở lại tình trạng các ca liên quan.

| Mục | Cách nhập | Kết quả cần xem |
|---|---|---|
| Kỳ bình quân | Chọn 24 tuần/6 tháng, hoặc 4 tuần/1 tháng với lao động đêm; chọn đúng ngày và ghi căn cứ khai báo giờ ngoài. | Ca trên 8 giờ chỉ được nhận khi bình quân đạt và đủ căn cứ. |
| Giờ nơi khác | Nhập bắt đầu/kết thúc theo Berlin, giờ nghỉ, bang và ngoại lệ nếu có, kèm nguồn đã kiểm. | Tham gia kiểm trùng, giờ làm, nghỉ và bình quân. Ca đã công bố có thể chuyển sang cần xử lý. |
| Bố trí nghỉ bù | Chọn loại, ngày nguồn, ngày nghỉ, khoảng nghỉ liên tục và căn cứ. | Lịch cá nhân có mục nghỉ bù; ca xung đột bị chặn. |

Chủ nhật cần bù trong 2 tuần, lễ ngày thường trong 8 tuần; khoảng nghỉ liên tục 35 giờ phải chứa trọn ngày nghỉ Berlin. Khoản REST12 cần ít nhất 12 giờ trong 4 tuần. Không dùng một khoảng nghỉ để cấn hai khoản. Khi báo biểu mẫu đã cũ, tải lại và đối chiếu thay đổi trước khi sửa tiếp.

## Quản lý cấu hình chi nhánh và mục riêng

Vào **Nhân sự → Chính sách chi nhánh** và chọn chi nhánh được giao. Chọn đúng bang, chỉ bật cờ lễ địa phương khi đúng nơi làm. Mặc định nghỉ giữa ca 11 giờ; chỉ bật ngoại lệ nhà hàng khi có cơ chế bù 12 giờ. Tiệm bánh dùng khung đêm 22:00–05:00. Quỹ Chủ nhật 10 chỉ lưu khi có căn cứ thỏa ước; hồ sơ nhân viên cần căn cứ tương ứng.

Khi thêm loại minh chứng riêng, chọn mã duy nhất, tên, nhóm, chi nhánh, yêu cầu hạn và vị trí áp dụng. Không chọn vị trí thì chỉ theo dõi, chưa là điều kiện bắt buộc. Có thể tắt **Đang áp dụng** để giữ lịch sử. Ba mã chuẩn được bảo vệ; GIAY_BEP/PCCC cũ không còn mặc định bắt buộc.

Người 16–17 tuổi làm nhà hàng đến 22 giờ chỉ khi quản lý hồ sơ ghi đủ căn cứ về ngày học và khoảng ngày được phép. Thiếu căn cứ hoặc ngoài khoảng đã xác nhận giữ trần 20 giờ. Dưới 15 tuổi không nhận qua luồng lao động thông thường.

## Quản lý lập, công bố và điều chỉnh lịch

1. Vào **Ca làm việc**, chọn tuần/chi nhánh. Dùng **Tạo ca** hoặc **Tạo ca tương tự**, nhập vị trí, giờ, nhu cầu và các đoạn nghỉ. Người lớn làm trên 6 giờ cần 30 phút nghỉ, trên 9 giờ cần 45 phút; dưới 18 tuổi dùng ngưỡng riêng.
2. Mở ca, xem ai đủ/chưa đủ điều kiện, liên hệ trước khi thêm. Nếu thiếu hồ sơ của nhân viên thuộc nơi khác, nhờ quản lý **chi nhánh chính** bổ sung. Tải lại để kiểm số người đã xếp và định biên.
3. Khi đủ người, chọn **Công bố**. Hệ thống kiểm lại toàn ca; nếu chặn, ca không công bố và màn hình nêu lý do.
4. Ca tương lai mất điều kiện xuất hiện cần xử lý. Yêu cầu cập nhật hồ sơ có căn cứ, hoặc gỡ người không hợp lệ, tìm người thay và **Công bố cập nhật**. Người mới vẫn chờ cho đến bước công bố.
5. Với ca đã công bố thuộc chi nhánh được giao, dùng thao tác giảm định biên hoặc **Hủy ca** khi cần và nhập lý do. Trước khi xác nhận, kiểm lại người bị ảnh hưởng và nội dung sẽ hiển thị trên lịch cá nhân.
6. Vào **Đăng ký ca mở**, chọn người hoặc từ chối có lý do. Chọn xong cần **Công bố cập nhật**. Hết chỗ hoặc điều kiện đã đổi thì đăng ký không tự chuyển thành phân công.
7. Với ca nháp, **Xóa ca nháp** hiển thị người bị ảnh hưởng. Quay lại sẽ giữ nguyên; chỉ xóa khi xác nhận.

Nếu quản lý có hồ sơ nhân viên đồng thời, họ không tự duyệt minh chứng, đơn nghỉ, đổi ca hay đăng ký ca mở của mình. Chuyển cho người có thẩm quyền khác trong phạm vi; không dùng superuser để duyệt thay.

## Nhân viên

- **Lịch của tôi:** chọn tuần để xem ca đã xác nhận, ngày nghỉ bù và thông báo gỡ/hủy. Nếu lịch không khớp thông tin quản lý đã báo, xác nhận với quản lý trước khi đi làm.
- **Hồ sơ của tôi:** sửa điện thoại/email, gửi chứng từ hoặc gia hạn. PDF/JPG/PNG tối đa 5 MB là tùy chọn. Hồ sơ đang chờ không thay minh chứng đã xác minh; nếu bị trả lại, đọc lý do rồi gửi lại.
- **Báo bận và xin nghỉ:** nộp lịch bận đúng tuần; với ca đã được phân công, gửi đơn xin nghỉ rồi xem trạng thái. Đơn đang chờ chưa thay đổi lịch.
- **Đổi ca:** bật **Sẵn sàng đổi** với ca của mình, chọn ca cùng chi nhánh được chia sẻ. Gửi để chờ đối tác đồng ý, sau đó chờ quản lý duyệt. Chỉ khi duyệt thành công mới đổi cả hai lịch.
- **Ca mở:** chọn **Đăng ký nhận ca**. Được chọn vẫn cần chờ **Công bố cập nhật**; sau đó kiểm lại lịch tuần.

## Cấp tài khoản và nâng cấp từ bản cũ

Tạo tài khoản nghiệp vụ không có quyền staff/superuser. Dùng **Quản lý tài khoản** để gắn hồ sơ nhân viên hoặc thiết lập phạm vi quản lý; superuser cài đặt riêng mới cấp/sửa Admin nghiệp vụ. Không gắn hồ sơ nhân viên hay chi nhánh cho tài khoản kỹ thuật đó.

Tại máy quản trị, cũng có thể dùng lệnh sau với tài khoản nghiệp vụ và mã đã tồn tại:

    .\.venv\Scripts\python.exe manage.py configure_account --actor tai_khoan_cai_dat --username quan_ly --branches CN01
    .\.venv\Scripts\python.exe manage.py configure_account --actor tai_khoan_cai_dat --username nhan_vien --employee NV01

Tham số --branches thay toàn bộ danh sách chi nhánh hiện có, không cộng dồn. Không dùng lệnh tạo vai trò HR hoặc OPERATIONS.

Khi nâng từ bản cũ, các liên kết HR/OPERATIONS chuyển thành **quản lý tại đúng chi nhánh cũ**; không thêm chi nhánh, không đổi Admin, nhân viên hay mật khẩu. Vai trò quản lý gộp cả hồ sơ và lịch, vì vậy cần rà lại từng người còn được giao phạm vi đó trước khi mở hệ thống. Nếu nhà hàng chưa sẵn sàng giao cả hai nhóm trách nhiệm, dừng tại bước duyệt quyền thay vì đưa nâng cấp vào vận hành. Nếu phải quay về mô hình cũ, phục hồi từ bộ sao lưu trước migration; lệnh migrate ngược không suy ra được nhãn HR/OPERATIONS ban đầu. Không sửa tay bảng phân quyền hoặc nạp mẫu để chuyển vai trò.