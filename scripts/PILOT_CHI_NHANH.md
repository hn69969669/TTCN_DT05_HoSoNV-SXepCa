# Pilot DT05 tại một chi nhánh nhà hàng

**Mặc định: chưa duyệt pilot.** Đây là quy trình và mẫu biên bản, không phải xác nhận đã triển khai. Chọn một chi nhánh, một quản lý trực và giờ cao điểm khoảng 18:00–22:00 theo Europe/Berlin vào ngày đã thống nhất. Chỉ dùng chi nhánh giả lập khác trên staging để kiểm ranh giới truy cập.

## 1. Điều kiện trước khi bắt đầu

- Chốt SHA Git đầy đủ, người chịu trách nhiệm, phạm vi, thời gian địa phương kèm UTC offset, danh sách vai trò được sử dụng và đầu mối sự cố. Không ghi mật khẩu, nội dung giấy tờ hay thông tin sức khỏe trong biên bản.
- Hoàn thành [cổng phát hành](TRIEN_KHAI_PRODUCTION.md) và [diễn tập phục hồi SQL + tệp](DIEN_TAP_PHUC_HOI.md) của đúng SHA. Kiểm SQLite không thay cho SQL Server. Nếu còn migration chờ, tài khoản web có quyền DDL, HTTPS hoặc phân quyền không đạt, chưa mở pilot.
- Quản lý giữ bản lịch đã chốt, chỉ đọc, để dự phòng. Trong lần đầu, DT05 chạy song song để đối chiếu; **lịch đã chốt trước pilot vẫn là nguồn chính**. Không tự gửi lịch thử cho nhân viên hoặc đổi lịch thật từ kết quả chạy thử. Chỉ đổi nguồn lịch sau quyết định riêng của chủ chi nhánh.
- Giao người vận hành, người duyệt nghiệp vụ, người kiểm tra đối chiếu và người sao lưu/phục hồi. Người theo dõi số liệu không cần quyền đọc giấy tờ.
- Chốt RPO (mức mất dữ liệu tối đa tính theo thời gian) và RTO (mức gián đoạn tối đa). Gợi ý thảo luận: RPO 30 phút, RTO 60 phút; đây không phải cam kết đã đo. Pilot chưa được duyệt nếu hai mục này còn bỏ trống.

## 2. Tình huống cao điểm

| Mốc đề xuất | Tình huống | Điều kiện đạt |
|---|---|---|
| 17:45 | Quản lý mở lịch đã chốt, nhân viên xem lịch cá nhân trên điện thoại. | Ca, người, vị trí và giờ Berlin trùng bản dự phòng. Không lộ dữ liệu ngoài phạm vi. |
| 18:00 | Thêm một người hợp lệ; thử một người báo bận hoặc thiếu điều kiện; xem trước rồi công bố trên staging/luồng thử. | Ca hợp lệ thành công, trường hợp không hợp lệ có lý do; bấm lại không tạo bản ghi trùng. |
| 19:00 | Xin nghỉ khẩn và thay người, hai tài khoản thao tác gần đồng thời trên cùng phân công. | Không ghi đè quyết định; người cũ/mới thấy đúng lịch của mình. Lịch đang vận hành không tự đổi. |
| 20:30 | Điều chỉnh ca qua nửa đêm hoặc thời gian nghỉ. | Hiển thị đúng ngày hôm sau, chặn trường hợp vi phạm và không ghi thay đổi nửa chừng. Kiểm DST riêng trên staging nếu buổi thử không rơi vào thời điểm đổi giờ. |
| 21:00 | Mô phỏng mất kết nối máy khách; trên staging thử mất SQL hoặc schema thiếu. | Không báo đã lưu khi chưa lưu. Readiness trả 503 khi chưa sẵn sàng, 200 sau phục hồi, không lộ lỗi nội bộ. |
| 22:00 | Đối chiếu lịch, các thay đổi và phản hồi của quản lý/nhân viên. | Ghi số thao tác thiếu/trùng, chênh lệch lịch, thao tác phải bù và lỗi; chưa khớp thì không đổi nguồn lịch. |

Đo tối thiểu 20 thao tác đọc lịch và 20 thao tác ghi/công bố trên tổ hợp thiết bị và mạng dự kiến. Gợi ý để chốt trước: p95 đọc không quá 2 giây, p95 ghi không quá 5 giây. Không khẳng định đạt khi chưa đủ mẫu; đo từ lúc bấm đến khi có kết quả nhìn thấy. Ghi môi trường, không ghi danh tính thật.

## 3. Dừng và quay về lịch dự phòng

Dừng pilot nếu xếp sai người, sai giờ/chi nhánh, công bố sai, ghi trùng, lộ minh chứng, không rõ thao tác đã lưu hay chưa hoặc vượt ngưỡng gián đoạn đã chốt. Quản lý tiếp tục dùng lịch dự phòng và sổ theo dõi thay đổi nội bộ. Người trực kỹ thuật dừng ghi, giữ log theo mốc giờ và tái hiện trên staging. Nếu cần phục hồi, dùng cặp SQL và tệp cùng bộ sao lưu, đối chiếu trước khi mở lại. Không seed để bù dữ liệu. Chỉ chủ nghiệp vụ quyết định tiếp tục.

## 4. Mẫu biên bản bàn giao

Lưu bản điền tại nơi nội bộ đã được cấp quyền. Không đưa hồ sơ thật hoặc backup vào Git.

| Mục | Giá trị / bằng chứng |
|---|---|
| Đúng phiên bản | SHA 40 ký tự: …; tag (nếu có): …; môi trường: … |
| Phạm vi | Nhãn chi nhánh: …; ngày giờ Europe/Berlin và UTC offset: …; nguồn lịch đang có hiệu lực: … |
| Người quyết định / trực kỹ thuật | Chủ nghiệp vụ, quản lý trực, người giữ lịch dự phòng, người phục hồi và người đối chiếu độc lập: … |
| RPO / RTO đã duyệt | … phút / … phút; người duyệt và giờ duyệt: … |
| Bản sao cùng mốc | Mã bộ sao lưu: …; giờ chốt ghi: …; SQL/tệp và SHA-256 đối chiếu tại kho nội bộ: … |
| Thời gian thực đo | Điểm dữ liệu gần nhất đã khôi phục: …; giờ sự cố: …; giờ xác nhận phục hồi phục vụ: …; mất dữ liệu … phút / gián đoạn … phút |
| Đối chiếu dữ liệu và quyền | Ca/nhân viên/trạng thái khớp: …; tệp khớp …/…, thiếu …, thừa …, khác checksum …; quyền tải đạt …/… |
| Cao điểm | Đạt …/… tình huống; mẫu đọc/ghi …/…; p95 đọc/ghi …/…; lỗi chặn: … |
| Chứng cứ và quyết định | Log nội bộ: …; receipt giả lập: …; **GO / NO-GO / CHƯA XÁC MINH**; người ký và thời gian: … |

Kết quả diễn tập giả lập chỉ chứng minh công cụ và quy trình có thể thực hiện. Không dùng thời gian giả lập để tuyên bố RPO/RTO của nhà hàng đã đạt.