# Báo cáo kỹ thuật M6 và demo 15 phút · DT05

Nhóm N01: Nguyễn Hữu Hiệp và Lê Thành Chung. Bản 08/12/2026 theo tài liệu 20. Theo yêu cầu mới nhất, ưu tiên tài liệu và tạm dừng slide. Báo cáo thực tập Word/PDF và bộ tài liệu hiện hành tại [M6_BAN_GIAO](M6_BAN_GIAO/README.md). Báo cáo này mô tả sản phẩm kỹ thuật trong repo. Hai thành viên bổ sung thông tin đơn vị/người hướng dẫn, nhật ký cá nhân và nhận xét thật vào mẫu của trường; các chữ ký và đánh giá chưa có không được tự điền.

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

**298/298 Django**, 464,122 giây, 0 bỏ qua và **7/7 import SQL** đạt trên máy Hiệp; [báo cáo M5](24_BAO_CAO_KIEM_THU_M5.md) có manifest/log/ảnh và đối chiếu nâng cấp. Đã thử thật trên trình duyệt: HR nhập kỳ/giờ ngoài/nghỉ bù, nhân viên đăng ký → quản lý chọn → công bố cập nhật → lịch cá nhân. Các trang được đo ở 320/384/1024 px không tràn ngang toàn trang. Kiểm hai phiênSQL bảo vệ chỗ cuối và token HR cũ.

Kết quả này là minh chứng kỹ thuật máy Hiệp. Máy Chung, điện thoại vật lý, screen reader/zoom 200%, UAT và đánh giá người hướng dẫn cần bằng chứng riêng. Số bài đạt không thay điểm hoặc xác nhận học phần.

## 5. Giới hạn và hướng phát triển

Chưa có chấm công thực tế, tính lương, tối ưu tự động, ứng dụng di động riêng hoặc triển khai Internet. Dữ liệu nơi khác do HR xác minh, không kết nối tự động với chủ sử dụng khác. Lịch lễ 2020–2099 và cờ địa phương cần cấu hình đúng. Kỳ bình quân/thỏa ước phụ thuộc căn cứ được kiểm; không tự bật ngoại lệ ngoài tài liệu 20.

Việc tiếp theo là kiểm độc lập/UAT, hoàn thiện nhật ký cá nhân thật và nghiệm thu. [06](06_BUOC_TIEP_THEO.md) ghi người thực hiện, đầu vào và thao tác cuối buổi. Phân công trong kế hoạch là phân công dự kiến; hai thành viên đối chiếu Git/nhật ký trước khi ghi đóng góp cá nhân thực tế.

## 6. Kịch bản demo 15 phút

| Slide | Mốc giờ | Giây | Nội dung và dấu hiệu cần thấy |
|---|---|---|---|
| 1 | 00:00–01:00 | 60 | Bài toán, nhóm N01, dữ liệu hư cấu, bản ứng dụng d75d81e |
| 2 | 01:00–02:00 | 60 | Bốn vai trò; HR xác minh, Manager công bố, Operations giảm/hủy, nhân viên xem lịch |
| 3 | 02:00–05:00 | 180 | Thử người bị chặn giữ số chỗ; thêm đủ người, công bố và mở lịch cá nhân |
| 4 | 05:00–06:30 | 90 | Ca 9 giờ có nghỉ; thiếu kỳ bị chặn, đủ kỳ/căn cứ mới đánh giá nhận ca |
| 5 | 06:30–08:00 | 90 | Khoản nghỉ bù có nguồn/hạn, HR đã bố trí, lịch có mã nghỉ riêng |
| 6 | 08:00–11:00 | 180 | Chia sẻ, gửi, đúng đối tác đồng ý, quản lý duyệt; cả hai lịch đổi một lần |
| 7 | 11:00–13:00 | 120 | Đăng ký ca OPEN, quản lý chọn, công bố cập nhật rồi lịch xác nhận |
| 8 | 13:00–13:30 | 30 | View/Form, dịch vụ khóa và kiểm lại, SQL giao dịch |
| 9 | 13:30–14:15 | 45 | M5: 298/298 Django, 464,122 giây, 7/7 import, manifest VERIFIED/DAT |
| 10 | 14:15–15:00 | 45 | Bàn giao, giới hạn, phần Chung/UAT còn cần bằng chứng |


Tổng phân bổ 900 giây, chưa phải kết quả tổng duyệt bấm giờ. [Chuẩn bị và dự phòng](M6_BAN_GIAO/KICH_BAN_DEMO_15_PHUT.md).

Dùng database hư cấu riêng, tài khoản đã đặt mật khẩu local, ca tương lai trong cùng tuần và hồ sơ/lịch nền bao phủ kỳ cần thử. Chạy trước toàn bộ kịch bản. Ca 06–11/12 trong ảnh là bằng chứng của lượt 04/12; sau ngày đó tạo ca mới phù hợp. Chuẩn bị hai người đủ điều kiện và nghỉ/bù trước phần đổi ca.

Slide cũ ngày 04/12 trong thư mục bàn giao lịch sử chưa được cập nhật trong đợt này. Khi tiếp tục, dùng số liệu M5 ngày 08/12 và kịch bản chữ trên; không dùng slide cũ làm kết quả hiện hành.

## 7. Báo cáo thực tập và bản xuất

[Báo cáo Word](M6_BAN_GIAO/DT05_Bao_cao_thuc_tap_M6.docx) và [PDF cùng nội dung](M6_BAN_GIAO/DT05_Bao_cao_thuc_tap_M6.pdf), 13 trang, có chú thích nguồn thật. Thông tin hành chính/mẫu trường/nhật ký/đánh giá còn chờ theo [danh sách bổ sung](M6_BAN_GIAO/THONG_TIN_CAN_BO_SUNG.md). [Bộ M6](M6_BAN_GIAO/README.md) tập hợp yêu cầu, thiết kế, hướng dẫn người dùng, kiểm thử và bổ sung vận hành/bảo trì, bàn giao/nghiệm thu, nhật ký/đóng góp cá nhân. Slide chưa thuộc bản bàn giao này.
