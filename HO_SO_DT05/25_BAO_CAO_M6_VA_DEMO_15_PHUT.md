# Báo cáo kỹ thuật M6 và demo 15 phút · DT05

Nhóm N01: Nguyễn Hữu Hiệp và Lê Thành Chung. Bản 04/12/2026 theo tài liệu 20. Báo cáo này mô tả sản phẩm kỹ thuật trong repo. Hai thành viên bổ sung thông tin đơn vị/người hướng dẫn, nhật ký cá nhân và nhận xét thật vào mẫu của trường; các chữ ký và đánh giá chưa có không được tự điền.

## 1. Bài toán và mục tiêu

Chi nhánh nhà hàng cần xếp đủ người, đồng thời giữ điều kiện hồ sơ, giờ làm/nghỉ và phạm vi quyền. Một người có thể nhận ca ở nhiều chi nhánh và làm nơi khác. Ca đã công bố có thể mất điều kiện; đổi ca cần đối tác đồng ý và kiểm cả hai lịch trước khi ghi.

DT05 xây web cho HR, quản lý, điều phối và nhân viên. Sản phẩm gồm hồ sơ/chứng từ, lịch/phân công/công bố, đổi ca, bình quân/nghỉ bù, giờ ngoài và ca mở. Chuẩn nghiệp vụ được chủ dự án chốt tại tài liệu 20; [đặc tả 02](02_YEU_CAU.md) là bản đối chiếu hiện hành.

## 2. Phân tích và thiết kế

HR xác minh hồ sơ/tệp, kỳ bù và dữ liệu ngoài. Manager lập lịch trong chi nhánh. Operations được giảm/hủy ca đã công bố. Nhân viên tự khai và thao tác lịch của mình. Quyền được kiểm ở GET/POST/dịch vụ; dữ liệu trả về theo phạm vi được xem.

Kiến trúc Django Forms/Views → dịch vụ nghiệp vụ → bộ kiểm → ORM/SQL Server. Có 21 model nghiệp vụ và 12 migration đến 0011. Ca lưuUTC, hiển thị Berlin; thời lượng theo phút thực và khoảng nửa mở. Chứng từ giữ lịch sử gia hạn, tệp tự khai nằm ngoài vùngpublic.

```mermaid
flowchart LR
  U[HR / Manager / Operations / Nhân viên] --> V[View + Form + CSRF + phạm vi]
  V --> S[Dịch vụ atomic + ScheduleGate]
  S --> R[Hồ sơ + lịch dự kiến + giờ ngoài + bù]
  R --> D[(SQL Server)]
  S --> E[Lịch sử quyết định / công nợ / kiểm lại ca]
  D --> P[Lịch cá nhân theo vai trò]
```

Chi tiết tại [thiết kế 03](03_THIET_KE.md). [Báo cáo 22](22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md#lựa-chọn-kỹ-thuật-và-ranh-giới) ghi lựa chọn kỹ thuật và căn cứ chính thức.

## 3. Hiện thực

Từ nền YC01–YC13, bổ sung YC14 cho dữ liệu phục vụ tuân thủ và YC15 cho ca mở. Bộ kiểm dùng chung khi phân công, công bố và đổi ca. Dịch vụ dựng hai lịch dự kiến, khóa, đọc lại điều kiện rồi ghi cả hai phân công/quyết định trong cùng giao dịch. Lỗi giữa các bước hoàn tác toàn bộ.

Mở 10 giờ chỉ khi kỳ bình quân đạt; nhận biết lao động đêm và cộng giờ ngoài. Nghỉ nhà hàng rút ngắn sinh khoản bù 12 giờ. Chủ nhật/lễ sinh khoản 2/8 tuần. HR bố trí khoảng nghỉ đủ dài, không giao lịch và được bảo vệ khi xếp mới. Dưới 18 tuổi chuyển bộ kiểm theo ngày sinh và căn cứ giới hạn ngày học.

Database cũ nâng 0011 giữ hồ sơ, lịch và chứng từ lịch sử, chỉ gỡ yêu cầu GIAY_BEP/PCCC mặc định. Cài mới có 3 loại chuẩn; HR có thể thêm loại riêng theo chi nhánh/vị trí. [Hướng dẫn 23](23_HUONG_DAN_SU_DUNG.md) mô tả thao tác theo từng vai trò.

## 4. Kiểm thử và kết quả

**296/296 Django** và **7/7 import SQL** đạt trên máy Hiệp; [báo cáo M5](24_BAO_CAO_KIEM_THU_M5.md) có manifest/log/ảnh và đối chiếu nâng cấp. Đã thử thật trên trình duyệt: HR nhập kỳ/giờ ngoài/nghỉ bù, nhân viên đăng ký → quản lý chọn → công bố cập nhật → lịch cá nhân. Các trang được đo ở 320/384/1024 px không tràn ngang toàn trang. Kiểm hai phiênSQL bảo vệ chỗ cuối và token HR cũ.

Kết quả này là minh chứng kỹ thuật máy Hiệp. Máy Chung, điện thoại vật lý, screen reader/zoom 200%, UAT và đánh giá người hướng dẫn cần bằng chứng riêng. Số bài đạt không thay điểm hoặc xác nhận học phần.

## 5. Giới hạn và hướng phát triển

Chưa có chấm công thực tế, tính lương, tối ưu tự động, ứng dụng di động riêng hoặc triển khai Internet. Dữ liệu nơi khác do HR xác minh, không kết nối tự động với chủ sử dụng khác. Lịch lễ 2020–2099 và cờ địa phương cần cấu hình đúng. Kỳ bình quân/thỏa ước phụ thuộc căn cứ được kiểm; không tự bật ngoại lệ ngoài tài liệu 20.

Việc tiếp theo là kiểm độc lập/UAT, hoàn thiện nhật ký cá nhân thật và nghiệm thu. [06](06_BUOC_TIEP_THEO.md) ghi người thực hiện, đầu vào và thao tác cuối buổi. Phân công trong kế hoạch là phân công dự kiến; hai thành viên đối chiếu Git/nhật ký trước khi ghi đóng góp cá nhân thực tế.

## 6. Kịch bản demo 15 phút

| Thời gian | Nội dung và thao tác | Dấu hiệu phải quan sát |
|---|---|---|
| 00:00–01:00 | Bài toán, 4 vai trò, chuẩn tài liệu 20 | Hồ sơ hợp lệ và lịch không xung đột. |
| 01:00–03:00 | HR mở hồ sơ, chỉ ra IFSG_NHAC hết hạn, 3 loại chuẩn | HR sửa/xác minh; Manager không duyệt hồ sơ. |
| 03:00–06:00 | Ca tương lai: thử người thiếu điều kiện, thêm người đủ, công bố | Lỗi giữ số chỗ; đủ người mới công bố, lịch cá nhân đúng. |
| 06:00–08:00 | Ca 9 giờ: thiếu kỳ bị chặn, HR xác minh kỳ/giờ ngoài, thử lại | Giữ trần 10 giờ và nghỉ bắt buộc; giải thích được căn cứ. |
| 08:00–10:00 | Sổ công nợ Chủ nhật, HR bố trí 35 giờ, nhân viên xem nghỉ | Đã bố trí bù, mã nghỉ riêng; xếp đè bị chặn. |
| 10:00–12:00 | Chia sẻ → gửi → đối tác đồng ý → quản lý duyệt, bấm lại | Cả hai lịch đổi đúng một lần và giữ lịch sử. |
| 12:00–14:00 | Đăng ký ca OPEN → Manager chọn → công bố cập nhật | Phân biệt chờ quản lý/chờ công bố; tải lại lịch đúng. |
| 14:00–15:00 | Bằng chứngM5, giới hạn, kiểm Chung/UAT | Đúng dấu vân tay; ghi rõ phần chưa có bằng chứng. |

Dùng database hư cấu riêng, tài khoản đã đặt mật khẩu local, ca tương lai trong cùng tuần và hồ sơ/lịch nền bao phủ kỳ cần thử. Chạy trước toàn bộ kịch bản. Ca 06–11/12 trong ảnh là bằng chứng của lượt 04/12; sau ngày đó tạo ca mới phù hợp. Chuẩn bị hai người đủ điều kiện và nghỉ/bù trước phần đổi ca.

[Slide demo 15 phút](ban_giao_tai_lieu_20/DT05_Demo_15_phut.pptx) có ghi chú thuyết trình ở từng trang. Bộ slide mô tả sản phẩm/kết quả kỹ thuật, không tự nhận đóng góp cá nhân hoặc đánh giá học phần.
