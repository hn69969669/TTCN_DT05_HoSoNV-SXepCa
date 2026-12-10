# Hướng dẫn sử dụng DT05 · chuẩn tài liệu 20

Dùng sau khi migrate đến 0011 và mở `start_server.cmd`. Mọi màn hình dùng giờ **Europe/Berlin**. Đăng nhập tài khoản nghiệp vụ theo vai trò được cấp. Dữ liệu mẫu tháng 11/2026 dùng để tra cứu; thử phân công, công bố và đổi ca tại ngày hiện tại bằng ca tương lai.

## HR chuẩn bị hồ sơ

1. Vào **Nhân sự**, mở hồ sơ và sửa ngày sinh, ngày vào làm, mốc làm thực phẩm lần đầu, chi nhánh chính và nơi được nhận ca. Thông tin chưa biết cần xác minh trước khi nhập. Đánh dấu lao động đêm khi có căn cứ; nhập căn cứ bằng nghề tương đương nếu được miễn LMHV.
2. Nhập **Minh chứng**. IfSG ban đầu cần đúng nguồn và ngày cấp; IfSG nhắc lại cần hồ sơ tham gia, hạn tối đa 24 tháng. LMHV theo căn cứ đào tạo. Gia hạn tạo bản mới để giữ lịch sử; giấy hiệu lực tương lai chưa thay giấy đang dùng.
3. Vào **Hồ sơ chờ xác nhận**, mở yêu cầu nhân viên tự khai, kiểm dữ liệu/tệp rồi xác nhận hoặc trả lại có lý do. Chỉ HR chi nhánh gốc duyệt. Tệp là tùy chọn; duyệt sẽ kiểm lại các ca đã công bố.
4. Vào **Lịch nền Chủ nhật**, chọn năm, ghi các ngày có/không làm ngoài ứng dụng đã xác nhận. Chưa biết để trống; thiếu dữ liệu vẫn bị chặn. Cần đủ các Chủ nhật trong kỳ làm việc liên quan.
5. Từ chi tiết hồ sơ mở **Giờ làm và nghỉ bù**, nhập các mục trong bảng. Sau mỗi lần **Lưu và kiểm lại lịch**, tải lại để kiểm danh sách và tình trạng ca.

| Mục | Cách nhập | Kết quả cần xem |
|---|---|---|
| Kỳ bình quân | Chọn 24 tuần/6 tháng, hoặc 4 tuần/1 tháng cho lao động đêm; đúng ngày đầu/cuối, xác nhận đủ khai báo giờ ngoài toàn kỳ và ghi căn cứ. Ví dụ 24 tuần: 23/11/2026–09/05/2027. | Ca trên 8 giờ chỉ được nhận khi kỳ bao phủ và bình quân đạt. Kỳ thiếu căn cứ/khai báo không mở trần. |
| Giờ nơi khác | Nhập bắt đầu/kết thúc theo Berlin, nghỉ nội ca, bang nơi làm, có ngoại lệ nhà hàng hay không và nguồn khai báo đã kiểm. | Tham gia kiểm trùng, giờ, nghỉ, bình quân và nghỉ bù; có thể làm ca đã công bố chuyển sang cần xử lý. |
| Bố trí nghỉ bù | Chọn loại, ngày nguồn, ngày nghỉ, khoảng nghỉ liên tục và căn cứ. Ví dụ Chủ nhật 06/12 → nghỉ 10/12 00:00 đến 11/12 11:00, ngày nghỉ 10/12. | Khoản chuyển **Đã bố trí bù**, lịch cá nhân có mã riêng; ca giao khoảng nghỉ bị chặn. |

Chủ nhật cần bù trong 2 tuần, lễ ngày thường trong 8 tuần; khoảng nghỉ phải đủ 35 giờ và chứa trọn ngày nghỉ Berlin. REST12 cần ít nhất 12 giờ trong 4 tuần. Khoản còn trong hạn vẫn cần HR bố trí; quá hạn chưa đủ căn cứ sẽ chặn xếp lịch. Không dùng cùng một khoảng nghỉ để cấn hai khoản. Mở bản ghi trong danh sách để sửa/gỡ. Khi báo form cũ, tải lại và đối chiếu thay đổi của người khác.

## HR cấu hình chi nhánh và mục riêng

Vào **Nhân sự → Chính sách chi nhánh**, rồi chọn chi nhánh. Chọn đúng bang, chỉ bật cờ lễ địa phương khi đúng nơi làm. Mặc định nghỉ giữa ca 11 giờ; bật theo dõi 10–11 giờ khi áp dụng ngoại lệ nhà hàng và có cơ chế bù 12 giờ. Tiệm bánh dùng khung đêm 22:00–05:00. Quỹ Chủ nhật 10 chỉ được lưu khi có căn cứ thỏa ước; hồ sơ nhân viên cũng cần căn cứ tương ứng.

Thêm loại riêng bằng mã duy nhất, tên, nhóm, chi nhánh, yêu cầu hạn và các vị trí áp dụng. Không chọn vị trí thì chỉ theo dõi, chưa trở thành bắt buộc. Tắt **Đang áp dụng** để ngừng yêu cầu và giữ lịch sử. Ba mã chuẩn được bảo vệ. GIAY_BEP/PCCC cũ không còn bắt buộc mặc định.

Người 16–17 tuổi làm nhà hàng tới 22 giờ cần HR ghi căn cứ đã kiểm giới hạn ngày học và khoảng ngày được phép trong form sửa hồ sơ. Thiếu xác nhận hoặc ngoài khoảng đó giữ trần 20 giờ. Dưới 15 tuổi bị chặn trong luồng lao động thông thường.

## Quản lý lập và công bố

1. Vào **Ca làm việc**, chọn tuần/chi nhánh. Dùng **Tạo ca** hoặc **Tạo ca tương tự**, nhập vị trí, giờ, nhu cầu và các đoạn nghỉ. Người lớn làm trên 6 giờ cần 30 phút nghỉ; trên 9 giờ cần 45 phút; dưới 18 tuổi dùng ngưỡng riêng.
2. Mở ca, đọc ứng viên đủ/chưa đủ điều kiện, liên hệ trước khi thêm. Thiếu hồ sơ/ngày sinh/bang/giờ ngoài thì nhờ HR bổ sung. Thêm người rồi tải lại kiểm số đã xếp/cần.
3. Đủ người chọn **Công bố**. Hệ thống kiểm lại toàn ca; thất bại giữ nháp và trả lý do. Lịch cá nhân chỉ xác nhận ca đã công bố.
4. Ca tương lai mất điều kiện xuất hiện cần xử lý. HR có thể khôi phục trước khi người đó bị gỡ; hoặc quản lý gỡ người lỗi, chọn người thay và **Công bố cập nhật**. Người mới vẫn chờ tới bước này.
5. Vào **Đăng ký ca mở**, chọn người hoặc từ chối có lý do. Sau khi chọn, mở ca để công bố cập nhật. Hết chỗ hoặc điều kiện đổi thì bị chặn, lịch được giữ.

Manager không duyệt hồ sơ tự khai và không giảm/hủy ca đã công bố. Với ca nháp, **Xóa ca nháp** hiển thị người bị ảnh hưởng; quay lại giữ nguyên, xác nhận mới xóa trong một giao dịch.

## Điều phối vận hành

Danh sách **Nhân sự** hiển thị thông tin phục vụ điều phối của người được bố trí làm việc tại các chi nhánh được giao. Để hủy ca tương lai đã công bố, mở chi tiết ca, chọn **Hủy ca** và nhập lý do vận hành. Hệ thống lưu lịch sử và hiển thị thông báo trên lịch cá nhân. Để giảm định biên sau khi gỡ phân công không hợp lệ, nhập số người mới và lý do trên ca đang mở, rồi công bố cập nhật.

## Nhân viên

- **Lịch của tôi:** chọn tuần để xem ca đã xác nhận, thông báo bị gỡ/hủy và nghỉ bù. Mục **Nghỉ cần bù** là các khoản cần phối hợp HR bố trí.
- **Hồ sơ của tôi:** sửa điện thoại/email, gửi giấy tờ/đào tạo hoặc gia hạn. Tệp PDF/JPG/PNG tối đa 5 MB là tùy chọn. Yêu cầu chờ chưa thay minh chứng đã xác minh; HR trả lại thì sửa và gửi lại.
- **Đổi ca:** bật **Sẵn sàng đổi** cho ca của mình, chọn ca cùng chi nhánh được đối tác chia sẻ. Gửi → chờ đối tác; đồng ý → chờ quản lý; duyệt thành công mới đổi cả hai lịch. Từ chối giữ lịch.
- **Ca mở:** chọn **Đăng ký nhận ca**. **Chờ quản lý** chưa phải được nhận; **Đã được chọn · Chờ công bố cập nhật** vẫn cần chờ. Sau công bố kiểm lại lịch tuần.

## Cấp quyền trên máy mới

Quản trị kỹ thuật tạo tài khoản nghiệp vụ không staff/superuser trước, rồi cấp phạm vi. Thay tên mẫu bằng tài khoản local thật; tài khoản `tai_khoan_cai_dat` phải là superuser riêng.

```powershell
.\.venv\Scripts\python.exe manage.py configure_account --actor tai_khoan_cai_dat --username dieu_phoi --branches CN01 CN02 --role OPERATIONS
.\.venv\Scripts\python.exe manage.py configure_account --actor tai_khoan_cai_dat --username nhan_su --branches CN01 --role HR
.\.venv\Scripts\python.exe manage.py configure_account --actor tai_khoan_cai_dat --username quan_ly --branches CN01 --role MANAGER
.\.venv\Scripts\python.exe manage.py configure_account --actor tai_khoan_cai_dat --username nhan_vien --employee NV01
```

Lệnh `--branches` đặt toàn bộ phạm vi, không cộng thêm vào giá trị cũ. Dùng tài khoản HR và quản lý riêng để kiểm quyền rõ ràng. Mật khẩu, `.env` và tệp hồ sơ giữ trên máy, không đưa vào Git.
