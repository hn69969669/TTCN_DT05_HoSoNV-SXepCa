# Bàn giao M3 · DT05

**Nhóm N01 · Nguyễn Hữu Hiệp và Lê Thành Chung · Tổng duyệt ngày 26/11/2026**

## Cập nhật sau rà soát M1–M3

Bản sửa bắt đầu ngày 26/11, kiểm xong ngày 27/11, đã đạt **99/99 kiểm thử SQL Server** và **7/7 kiểm import SQL**. Bổ sung chặn ca trước ngày vào làm, đối chiếu form sửa ca dưới khóa, khởi động lại giữ dữ liệu nghiệp vụ, lệnh gắn tài khoản, màn hình nhập lịch nền Chủ nhật và độ lệch UTC ở giờ ca. Có thêm ca kiểm vị trí PHUC_VU. Không đổi schema hoặc ngưỡng mô phỏng. [Kết quả, lệnh chạy và danh sách chờ xác nhận](12_HOAN_THIEN_M1_M3.md).

Số 79/79, dấu vân tay và ảnh bên dưới thuộc lần tổng duyệt trước các sửa lỗi này. Bản bàn giao mới cần đối chiếu theo manifest riêng. Hai môi trường đã ghi ở phần lịch sử vẫn đều thuộc máy Hiệp.

## Kết quả tổng duyệt

- Bản làm việc và bản sao mã nguồn chạy bằng môi trường Python thứ hai trên máy Hiệp đều đạt **79/79 kiểm thử** trên SQL Server. Mỗi lượt dùng một database thử mới. Bộ mẫu đầy đủ có 5 chi nhánh, 10 nhân viên, 15 ca và 11 phân công.
- Bản kiểm dựa trên commit `0c6e5cb` cùng các thay đổi M3 tại máy. SHA-256 đối chiếu đường dẫn và nội dung của 56 tệp ứng dụng, công cụ cài đặt, bộ kiểm thử và dữ liệu mẫu là `46d5c5f02d0984c571cc01cd27cee1a6adfd4073f3fb371f11b9c2fe7e375b68`.
- Chín ảnh nghiệp vụ ghi nhận lần tổng duyệt từ bản cài thứ hai. Kết nối SQL mới xác nhận CA01 đã công bố với NV01 và NV05, CA02 giữ trống, hồ sơ mới đã lưu và NV02 có cả giấy cũ lẫn giấy bổ sung. Hai ảnh Admin bên dưới chụp trực tiếp trên database trình diễn, nơi CA01 còn nháp ở 0/2. [Cách mở bản trình diễn](06_BUOC_TIEP_THEO.md#tổng-duyệt-m3-ngày-26112026)
- Hai migration của `lichca` đã áp dụng. Lệnh kiểm migration, Django và thư viện Python đều đạt. Script kiểm import SQL đạt cả 7 trường hợp, gồm tạo từ database trống, nạp lại, phục hồi dòng mẫu thiếu, giữ dữ liệu ngoài bộ mẫu và hoàn tác khi gặp xung đột.

### Django Admin của Chung và bộ sơ đồ

- Trên Edge, tài khoản tra cứu kỹ thuật đăng nhập được, thấy 13 bảng và mở được chi tiết. Tìm NV02 trả về giấy GIAY_BEP có hạn 22/11/2026. Tìm CA01 cho thấy ca nháp và 0/2 người. Bộ kiểm thử kiểm riêng quyền xem từng bảng và chặn các đường ghi, kể cả với superuser trên bảng nghiệp vụ. [Minh chứng NV02](minh_chung_m3/10-admin-minh-chung-nv02.png) · [Ca CA01](minh_chung_m3/11-admin-ca01.png) · [Kiểm thử Admin](../lichca/test_admin.py)
- Bộ 14 sơ đồ đã đồng bộ quan hệ tài khoản, thứ tự kiểm phân công và phạm vi Admin. Hình 13 kết thúc ở lịch cá nhân M3. Hình 14 trình bày thiết kế đổi ca M4. Bản A4 mỗi hình một trang, chữ chính Hình 7–9 đạt 9,7–10,5 pt và Hình 13 đạt 9,5 pt. [Bản PDF A4](diagram_bao_cao/So_do_DT05_A4.pdf) · [Danh mục và nguồn hình](diagram_bao_cao/README.md)

## Đối chiếu yêu cầu M3

| Yêu cầu | Ca kiểm | Kết quả thực tế |
|---|---|---|
| YC01–YC02 · Đăng nhập, hồ sơ và phạm vi | T08, T11 | Đã tạo hồ sơ NV-M3 với chi nhánh chính CN01 và quyền nhận ca tại CN01/CN02. Quản lý CN02 mở CA01 và hồ sơ NV02 đều nhận 404. Kiểm thử ghi cũng chặn thao tác ngoài phạm vi và chặn phân công người ngừng hoạt động. [Hồ sơ mới](minh_chung_m3/08-tao-ho-so.png) · [Bộ kiểm hồ sơ](../lichca/test_profiles.py) |
| YC03–YC04 · Giấy tờ và đào tạo | T02, T03, T13 | NV02 bị chặn vì `GIAY_BEP` hết hạn 22/11, NV03 bị chặn vì thiếu `IFSG_NHAC`. Hai lượt giữ CA01 ở 0/2. Sau khi bổ sung đúng minh chứng, các kiểm thử T02/T03 lưu được người và giữ hồ sơ cũ. [Lý do giấy hết hạn](minh_chung_m3/01-giay-het-han.png) · [Hai chứng từ của NV02](minh_chung_m3/02-minh-chung-nv02.png) |
| YC05–YC06 · Lịch tuần, ca nháp và phân công | T01, T04, T12, T14A | CA01 tăng từ 0/2 lên 1/2 và hiện rõ còn thiếu 1 người. Thử xếp NV01 sang CA02 báo trùng giờ và giữ 0/1. Ca sai giờ, thiếu mốc nghỉ hoặc nhu cầu bằng 0 bị chặn. Hai phiên tranh chỗ cuối chỉ ghi thành công một lượt. [CA01 thiếu người](minh_chung_m3/03-ca01-con-thieu.png) · [Xung đột liên chi nhánh](minh_chung_m3/05-trung-ca-lien-chi-nhanh.png) · [Bộ kiểm phân công](../lichca/test_assignments.py) |
| YC07 · Giờ làm, thời gian nghỉ và ca qua đêm | T05, T06, T13 | 659 phút nghỉ bị chặn, 660 phút đạt ở cả hai thứ tự xếp. 480 phút làm đạt, 481 phút bị chặn khi vượt trong một ca hoặc khi cộng giờ ở hai chi nhánh. Ca kết thúc đúng 00:00 dùng được giấy hết hạn ngày trước. Ca kéo sang 06:00 bị chặn đến khi bổ sung hiệu lực đến ngày 24/11, rồi lưu và tải lại được với mốc nghỉ 23:45–00:15. [Bộ kiểm thời gian](../lichca/test_assignments.py) |
| YC08 · Quỹ Chủ nhật | T07 | Còn 14 Chủ nhật nghỉ trả `SUNDAY_QUOTA`. Còn đúng 15 thì lưu. Thiếu dòng lịch nền 04/01 trả `SUNDAY_DATA_MISSING` và ca giữ 0/1. [Bộ kiểm Chủ nhật](../lichca/test_assignments.py) |
| YC09 · Công bố và lịch cá nhân | T01, T08, T12, Q4 | CA01 còn nháp khi mới có 1/2. Khi đủ người và điều kiện, công bố lưu người thực hiện và thời điểm. NV01, NV05 thấy CA01, NV02 chỉ thấy lịch của mình. Ca tương lai ngày 30/11 giữ trạng thái đã công bố khi xuất hiện cảnh báo giấy của NV01 hết hạn. Cảnh báo hết sau khi phục hồi hạn giấy. [CA01 đã công bố](minh_chung_m3/06-ca01-da-cong-bo.png) · [Lịch NV01 trước](minh_chung_m3/04-nv01-truoc-cong-bo.png) · [Lịch NV01 sau](minh_chung_m3/07-nv01-sau-cong-bo.png) · [Cảnh báo Q4](minh_chung_m3/09-canh-bao-sau-cong-bo.png) |

## Trình diễn phần Hiệp và Chung

1. **Hiệp** đăng nhập `quanly01`, chọn **Ca làm việc**, tuần 23–29/11 và CA01. Thử NV02 rồi NV03. Đọc nguyên nhân và tải lại để thấy ca vẫn trống. Xếp NV01, rồi chỉ ra 1/2 và số chỗ còn thiếu.
2. **Chung** mở **Nhân sự**, trình bày hồ sơ NV02 và dùng **Thêm minh chứng** để nhập một giấy mới. Chọn loại `GIAY_BEP`, ngày cấp và hiệu lực từ 20/11, hạn 23/11 và mã `M3-NV02-GIAY_BEP` trên database trình diễn mới. Mở lại hồ sơ để đối chiếu giấy cũ và mới. Có thể dùng mẫu NV-M3 để trình bày thao tác tạo hồ sơ và chi nhánh được nhận ca.
3. **Chung** mở **Lịch của tôi** bằng `demo_nv01` ở một phiên riêng để kiểm CA01 nháp. Quay lại phiên `quanly01`, thêm NV05 và công bố. Tải lại CA01 để đối chiếu 2/2 và thông tin công bố. Mở lại lịch tuần của NV01 để thấy CA01. So sánh với lịch của `demo_nv02`.

## Xác nhận cần ghi sau tổng duyệt

- **Máy Chung.** Chung có thể dùng lệnh cài và tài khoản mẫu trong hướng dẫn, sau đó ghi tên máy, phiên bản SQL Server, phiên bản mã và kết quả chạy. Mốc đối chiếu cuối là CA01 đã công bố trong lịch của NV01. Hai môi trường đã kiểm ở trên đều chạy trên máy Hiệp. [Hướng dẫn máy Chung](06_BUOC_TIEP_THEO.md#tổng-duyệt-m3-ngày-26112026)
- **Nghiệp vụ và đánh giá.** Các ngưỡng 480 phút làm, 660 phút nghỉ và 15 Chủ nhật nghỉ là giá trị mô phỏng. Phiếu Q1–Q6 còn chờ phản hồi của người phụ trách và người hướng dẫn. [Phiếu xác nhận](05_XAC_NHAN_M2.md)
