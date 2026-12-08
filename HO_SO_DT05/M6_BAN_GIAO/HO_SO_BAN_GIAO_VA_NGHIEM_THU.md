# Hồ sơ bàn giao và chuẩn bị nghiệm thu M6

Nhóm N01, bản 08/12/2026. Tài liệu quy định danh mục và trình tự nhận; các ô xác nhận chưa được ký, không chứng minh nghiệm thu.

## 1. Nguồn và mục đích

Người nhận cần tự cài trên SQL Server riêng, sử dụng đúng vai trò và đối chiếu bằng chứng. Nguồn ứng dụng đã kiểm: `d75d81eb3b3294845302b5d5410cffc569b37b20`; runtime: `d66e63941b2a4e8c0fae6956278c49e211f6923422df6746936a4516822ae2ca`. Hồ sơ M4/M5 ở `4a97e79`. Bản M6 là commit chứa bộ này; ghi SHA thực nhận sau pull.

## 2. Danh mục bàn giao

| Thành phần | Nguồn | Tình trạng |
|---|---|---|
| Mã/schema | `lichca/`, `config/`, `templates/`, `requirements.txt` | Mã hiện hành, migration 0011; đợt M6 không đổi |
| Phạm vi/thiết kế | [02](../02_YEU_CAU.md), [03](../03_THIET_KE.md), [20](../20_TRI_THUC_XAC_THUC_VA_CA_HOI_CON_MO.md), [22](../22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md) | Chuẩn đã chốt và ranh giới triển khai |
| Cài đặt/bộ mẫu | [JSON](../du_lieu_mau.json), [cài thử](../M5_BAN_GIAO/04_CAI_DAT_VA_CHAY_THU.md), [vận hành](HUONG_DAN_VAN_HANH_VA_BAO_TRI.md) | Dữ liệu hư cấu; không kèm DB/mật khẩu |
| Hướng dẫn người dùng | [23](../23_HUONG_DAN_SU_DUNG.md) | Bốn vai trò và cấp quyền |
| Kiểm thử | [M5](../24_BAO_CAO_KIEM_THU_M5.md), [ma trận](../M5_BAN_GIAO/01_MA_TRAN_KIEM_THU.md), [UAT](../M5_BAN_GIAO/02_PHIEU_UAT.md) | Hiệp 298/298 và 7/7; Chung/UAT chờ |
| Báo cáo thực tập | [Word](DT05_Bao_cao_thuc_tap_M6.docx), [PDF](DT05_Bao_cao_thuc_tap_M6.pdf), [nguồn](BAO_CAO_THUC_TAP.md) | Nội dung kỹ thuật; thông tin trường/đơn vị cần bổ sung |
| Hồ sơ cá nhân | [Nhật ký và đóng góp](NHAT_KY_VA_DONG_GOP_CA_NHAN.md) | Mẫu chờ ghi dữ liệu thực tế |
| Chuẩn bị trình bày | [Kịch bản chữ](KICH_BAN_DEMO_15_PHUT.md) | 900 giây dự kiến; slide tạm dừng theo yêu cầu |
| Toàn vẹn tệp | [Kiểm tra](KIEM_TRA_M6.json), [SHA-256](SHA256.json) | Kết quả kiểm bộ tài liệu |

## 3. Trình tự nhận

1. Cập nhật repo bằng Git, giữ file local ngoài phạm vi và ghi SHA nhận. Đối chiếu checksum theo quy tắc trong `KIEM_TRA_M6.json`; checksum chỉ kiểm tệp không đổi.
2. Đọc chuẩn 20 và ma trận quyền, chọn môi trường thử riêng theo hướng dẫn vận hành. Không sao chép bí mật giữa máy.
3. Cài thư viện, cấu hình, migrate và kiểm schema. Cấp tài khoản nghiệp vụ đúng phạm vi, không dùng superuser kiểm quyền.
4. Người nhận chạy kiểm bằng công cụ phối hợp trên máy mình, lưu manifest/log và verify; ghi số thực chạy thay vì chép kết quả Hiệp.
5. Thực hiện phiếu UAT, đọc dữ liệu sau tải lại, ghi đạt/trượt/chưa chạy riêng và lỗi đúng phiên bản.
6. Hiệp/Chung đối chiếu nhật ký/đóng góp, điền thông tin trường và đơn vị. Người có thẩm quyền nhận xét và quyết định nghiệm thu. Bổ sung bằng chứng mới vào M5/M6 qua thư có ID.

## 4. Tiêu chí và phần còn mở

| Tiêu chí | Căn cứ hiện có | Cần bổ sung |
|---|---|---|
| Phạm vi kỹ thuật | [Chốt M4](../27_CHOT_PHAM_VI_M4.md) và mã hiện hành | Phản hồi thực tế nếu có |
| Kiểm máy Hiệp | 298/298 Django, 7/7 SQL, VERIFIED/DAT | Không thay kết quả máy khác |
| Kiểm độc lập | Chưa có bằng chứng Chung mới | Đúng bản, log và biên bản UI máy Chung |
| UAT | Phiếu/kịch bản | Người dùng thực hiện và ghi kết quả |
| Hồ sơ thực tập | Báo cáo và tài liệu chức năng/thiết kế/vận hành | Mẫu trường, thông tin đơn vị và nhật ký thật |
| Demo | Kịch bản chữ | Làm slide khi được tiếp tục; tổng duyệt bấm giờ |
| Phục hồi | Có hướng dẫn | Biên bản phục hồi thử nếu đơn vị yêu cầu |
| Nghiệm thu | Chưa có | Người có thẩm quyền đánh giá/ký |

Không chuyển “đã soạn nội dung kỹ thuật” thành “đã nghiệm thu M6”. Lỗi quyền, mất dữ liệu hoặc sai điều kiện/lịch phải xử lý và kiểm lại trước kết luận đạt chức năng tương ứng.

## 5. Biên bản nhận và phản hồi

Điền sau thực hiện; mọi trường dưới đây đang chưa xác nhận.

| Nội dung | Người nhận ghi thực tế |
|---|---|
| Ngày giờ, địa điểm/kênh bàn giao | Chưa ghi |
| Bên giao, bên nhận, vai trò | Chưa ghi |
| SHA thực nhận, môi trường, DB thử | Chưa ghi |
| Tài liệu đã mở/checksum đã đối chiếu | Chưa ghi |
| Kiểm đã chạy, số đạt/trượt/bỏ qua, log | Chưa ghi |
| UAT và lỗi còn mở | Chưa ghi |
| Quyết định nhận tài liệu/yêu cầu sửa/nghiệm thu | Chưa có |
| Người phụ trách và hạn xử lý từng việc | Chưa chốt |
| Nhận xét và xác nhận có thẩm quyền | Chưa có |

Nhận tài liệu chỉ xác nhận danh mục đã nhận; kết luận chức năng cần kiểm thực tế và phạm vi được chấp thuận.
