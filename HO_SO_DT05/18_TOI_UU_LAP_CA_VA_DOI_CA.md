# Lập ca nhiều lần nghỉ và đổi ca có xác nhận đối tác

Ngày 27/11/2026 · Bản kỹ thuật 0.7. Các lựa chọn giao diện và quy trình trong bản này được người dùng chốt trong phiên thiết kế. Minh chứng nghiệm thu trên máy Chung và xác nhận của người hướng dẫn/doanh nghiệp tiếp tục được ghi theo kết quả thực tế.

## Lập lịch

Quản lý mở **Ca làm việc**, chọn tuần/chi nhánh rồi **Tạo ca nháp**. Biểu mẫu lấy ngày và chi nhánh từ lịch đang xem, nhu cầu mặc định một người. Mã ca có thể để trống để hệ thống sinh. Nhập ngày một lần, giờ vào và giờ ra. Giờ ra sớm hơn hoặc bằng giờ vào được hiểu là ngày hôm sau, với ngày kết thúc hiển thị trong phần tổng thời gian. **Tùy chọn ngày và đổi giờ** cho phép chỉ định ngày kết thúc riêng và lần xuất hiện khi giờ Berlin bị lặp.

**Thêm lần nghỉ** tạo một dòng gồm giờ bắt đầu và số phút 15/30/45/60 hoặc tùy chỉnh. Giờ gợi ý nằm giữa đoạn làm liên tục dài nhất còn trống. Có thể chỉnh và thêm nhiều lần nghỉ. Đánh dấu **Xóa** trên dòng để bỏ lần nghỉ khi lưu. Các mốc trong ngày mới được chuyển theo ngày làm, giữ giờ địa phương. Khi thay giờ vào/ra, khoảng nghỉ đã chọn được giữ để quản lý đối chiếu.

Tổng thời gian và lỗi được kiểm tra trên máy chủ trước khi lưu. Ca nháp chưa có người có thể lưu với cảnh báo nghỉ chưa đủ. Thêm người, sửa ca có người và công bố đều kiểm lại quy tắc hiện hành. Chỉ các mốc hợp lệ, có đủ hai đầu và các khoảng không chồng nhau mới được ghi. **Tạo ca tương tự** sao chép giờ, nghỉ, vị trí và nhu cầu để chọn ngày mới. Ca mới nhận mã riêng, bắt đầu ở trạng thái nháp với 0 người.

Chi tiết ca hiển thị các ứng viên chưa được xếp, ưu tiên người đủ điều kiện và nút **Thêm vào ca**. Lý do bị chặn tuân theo vai trò Nhân sự, quản lý và Điều phối hiện hành. Nhân sự có liên kết đến hồ sơ hoặc năm lịch nền cần bổ sung. Lịch nền chia theo tháng, lọc ngày chưa biết và cho gán giá trị cho các ngày được chọn rõ ràng. Biểu mẫu minh chứng điều chỉnh các trường theo loại IfSG và yêu cầu ngày hết hạn.

## Đổi ca M4

1. Nhân viên bật **Sẵn sàng đổi** trên ca tương lai đã công bố của mình. Danh sách chia sẻ chỉ gồm các ca được chủ động mở trong cùng chi nhánh.
2. Từ ca của mình, chọn **Đề nghị đổi**, chọn ca đối tác, xem hai ca rồi **Gửi đề nghị**. Đơn có trạng thái `WAITING_PARTNER`.
3. Đối tác mở **Đơn đổi ca** và chọn **Đồng ý đổi** để chuyển sang `PENDING`, hoặc **Từ chối đề nghị** để chuyển sang `DECLINED`. Phản hồi lưu người và thời điểm.
4. Quản lý mở **Duyệt đổi ca**. Khi cả hai còn đủ điều kiện với lịch dự kiến mới, **Duyệt đổi hai ca** đổi chủ cả hai phân công, tắt chia sẻ và lưu `APPROVED` trong cùng giao dịch. **Từ chối** cần lý do và lưu `REJECTED`. Hai bên đọc được quyết định và lịch mới.

Đơn chờ giữ lịch đang có. Dừng chia sẻ ngăn đề nghị mới, các đề nghị đã gửi vẫn được xử lý theo trạng thái của đơn. Lượt duyệt lặp trả kết quả đã ghi. Đơn khác cùng nhắm một chỗ sẽ bị phát hiện lỗi thời nếu chủ sở hữu đã đổi. Nhân viên chỉ thấy lịch của mình, các ca được chia sẻ và hai ca thuộc đơn có liên quan.

## Hợp đồng kỹ thuật

- `ShiftBreak(shift, sequence, start_at, end_at)` lưu danh sách nghỉ theo UTC. Các trường `Shift.break_start/break_end` được giữ để tương thích với bộ nạp và các lời gọi một khoảng nghỉ, đồng bộ với lần nghỉ đầu. Các đường tính giờ dùng toàn bộ `break_intervals`.
- `create_shift` và `edit_shift` nhận thêm `breaks=[(start_at, end_at), ...]`. Với lời gọi cũ, cặp `break_start/break_end` tiếp tục mang nghĩa lịch một lần nghỉ. Biểu mẫu mới luôn gửi toàn bộ danh sách. Token sửa ca bao gồm danh sách nghỉ và chặn form cũ ghi đè.
- `Assignment.swap_available` ghi việc chủ ca đồng ý chia sẻ. `request_swap`, `respond_swap`, `decide_swap` và `share_assignment` đều kiểm quyền phía máy chủ và dùng `ScheduleGate` trong giao dịch.
- `evaluate_assignment` nhận thêm `excluded_assignment_ids` phục vụ lịch sau hoán đổi, kiểm cả ngày bị ảnh hưởng khi bỏ ca cũ. Hồ sơ, tổng giờ, nghỉ giữa ca, thời gian làm liên tục và quỹ Chủ nhật dùng cùng quy tắc với phân công.

## Nâng cấp và dữ liệu mẫu

Chạy `migrate` từ cấu hình của máy đang dùng. Migration `0005_multiple_breaks_and_swap_consent` chuyển mỗi khoảng nghỉ cũ thành một `ShiftBreak`, chuyển các đơn `PENDING` cũ sang `WAITING_PARTNER`. Đơn đã kết thúc giữ lịch sử, thông tin xác nhận đối tác để trống nếu trước đây chưa có. Seed kiểm xung đột và rollback theo quy ước hiện hành.

Bộ đầy đủ mới có 16 ca, 5 khoảng nghỉ, 11 phân công và 5 đơn mẫu. `CA_MAU_NGHI` tại CN05 ngày 30/11 làm 09:00–17:30, nghỉ 11:00–11:15 và 14:00–14:15, làm thực 480 phút. Các đơn lịch sử vẫn dựa trên mốc 20/11/2026. Khi thử đổi ca thật, dùng ca tương lai hoặc đồng bộ ngày demo và hồ sơ trong database thử.

## Kiểm thử và bàn giao

T01/T02/T03/T06/T12/T13 kiểm lại với biểu mẫu mới và nhiều lần nghỉ. T09/T10/T14B/C/T15 thêm bước đối tác xác nhận. Thử cả đối tác từ chối, người khác giả mạo phản hồi, quản lý quyết định sớm, hồ sơ hết hạn sau xác nhận, hai phiên cùng duyệt và lỗi sau lần ghi phân công đầu. Kiểm tải lại DB sau lỗi và sau thành công.

Hiệp tích hợp nghiệp vụ, migration và SQL import. Chung dùng cùng phiên bản để kiểm các vai trò và ghi minh chứng trên máy mình.

### Kết quả trên máy Hiệp ngày 27/11/2026

| Kiểm tra | Kết quả thực tế |
|---|---|
| Bộ kiểm Django trên SQL Server thử riêng | 162/162 đạt. Gồm T01–T15 liên quan, vai trò HR/Điều phối, ca đã công bố và các trường hợp mới. |
| Kiểm riêng sau chỉnh dropdown | 18/18 đạt, gồm giữ phần giây của khoảng nghỉ khi mở và lưu lại form, ca qua đêm/giờ lặp, đơn lỗi thời, hai phiên cùng duyệt và rollback giữa hai lần ghi. |
| Điều hướng và form bổ sung dữ liệu cuối | 17/17 đạt sau khi giữ đường quay về ca, tuần và chi nhánh qua các thao tác POST và thay năm lịch nền. |
| Bộ import SQL cuối | 7/7 đạt. Cài mới, lịch sử migration, nạp lặp, khôi phục mẫu thiếu, rollback xung đột, phát hiện constraint vô hiệu và mở rộng bộ cơ bản. |
| Nâng cấp database đang cấu hình | `DT05_Demo` lên migration 0005. Đối chiếu giữ 15 ca, 11 phân công và 5 đơn cũ. Ba khoảng nghỉ cũ chuyển thành ba dòng `ShiftBreak`. |
| Bộ đầy đủ mới trên database demo riêng | 16 ca, 5 khoảng nghỉ. Nạp lần hai tạo thêm 0 bản ghi. Các thao tác UI sau đó dùng bản sao demo này. |
| UI tạo/sửa/sao chép ca | Tạo ca 09:00–17:30 với hai lần 15 phút, tải lại thấy làm thực 480 phút. Sao chép CA01 sang 08/12 giữ nghỉ 12:00–12:30 và nhu cầu hai người. |
| Phản hồi khi chỉnh nhanh dropdown | Trên Edge, đặt dòng nghỉ đầu 13:00 trong 15 phút và dòng sau 11:00 trong 30 phút. Xem trước giữ đúng cặp giờ/thời lượng từng dòng, tổng nghỉ 45 phút và làm thực 465 phút. Lưu ca thành công. |
| UI đổi ca ba vai trò | NV01 gửi UX-SWAP-A ↔ UX-SWAP-B, NV04 đồng ý, quản lý CN01 duyệt. Đăng nhập lại NV01 thấy UX-SWAP-B trong tuần 30/11. |
| UI Nhân sự | LMHV ẩn nguồn IfSG và hạn khi không cần. IFSG_NHAC hiện nguồn và hồ sơ tham gia. Chọn hai Chủ nhật, áp dụng cùng giá trị và lưu thành công trên database demo. |
| Bố cục | Kiểm trên trình duyệt desktop và viewport điện thoại rộng 390 px cho form ca và chi tiết đổi ca. |
| Kiểm cấu hình | Django check, makemigrations --check --dry-run, pip check, kiểm cú pháp JavaScript và git diff --check đạt. |

Nhật ký kiểm nằm trong `.local/schedule-test-final.txt`, `.local/schedule-widgets-pass2.txt`, `.local/schedule-navigation-final.txt`, `.local/schedule-sql-import-final.txt` và `.local/ux-upgrade-20261127.json` trên máy chạy. Bộ demo UI dùng `.env.ux-20261127` và cổng 8019. Minh chứng kiểm độc lập trên máy Chung cần được bổ sung bởi Chung.

## Rà soát và sửa thao tác ngày 28/11/2026

Đã thử trực tiếp trên Edge với database riêng `DT05_Review_20261128`, gồm quản lý CN01, NV01 và NV04. Các tình huống đổi ca dùng hai ca tương lai REVIEW-A ngày 14/12 và REVIEW-B ngày 16/12. Dữ liệu của bản demo cổng 8019 được dùng để tái hiện lỗi form ban đầu, các thao tác ghi của lượt rà soát thực hiện trên cổng 8020 và database riêng.

### Tạo ca

- Mới mở form đã thấy lỗi bắt buộc và phải chọn vị trí trước khi thêm nghỉ. Phần xem trước giờ nay chỉ cần ngày và giờ ca. Thêm một dòng nghỉ cũng làm được trước khi chọn vị trí, kể cả thao tác gửi form bằng nút không dùng JavaScript. Khi lưu ca vẫn kiểm đủ chi nhánh, vị trí và các trường bắt buộc.
- Nhập mã ca trùng trước đây để lỗi trong phần thu gọn. Phần mã ca nay tự mở khi có lỗi và các giờ nghỉ đã nhập tiếp tục hiển thị để sửa tiếp.
- Gửi lặp yêu cầu tạo ca tự sinh mã trước đây tạo thêm ca. Form mới có `creation_key` được ký và gắn với người thao tác. `create_shift` nhận thêm đối số tùy chọn này, kiểm trong giao dịch đã khóa và trả ca đã tạo khi gửi lại cùng nội dung. Nếu ca của lần gửi đó đã khác dữ liệu, báo cần mở ca để chỉnh sửa. Lời gọi dịch vụ cũ tiếp tục dùng được.

### Thêm thời gian nghỉ

- Chọn Tùy chỉnh, nhập 0 rồi chuyển về 15/30 phút trước đây vẫn bị giá trị ẩn chặn. Form và giao diện nay bỏ qua ô tùy chỉnh khi đang dùng số phút có sẵn, đồng thời kiểm giá trị này khi thực sự chọn Tùy chỉnh.
- Đánh dấu xóa một lần nghỉ, đổi ngày ca rồi bỏ đánh dấu xóa trước đây làm lần nghỉ đó còn ngày cũ. Xem trước nay cập nhật ngày cho cả dòng tạm bỏ. Đã thử hai dòng nghỉ, đổi từ 10/12 sang 11/12, khôi phục dòng và xác nhận tổng nghỉ 45 phút, làm thực 465 phút.
- Đã tạo ca đêm 12/12 từ 22:00 đến 06:00 hôm sau, nghỉ 23:45–00:15, làm thực 450 phút. Giờ nghỉ được đọc lại từ database sau khi lưu.

### Đổi ca

- Chọn ca đối tác rồi đối tác ngừng chia sẻ trước khi gửi trước đây dẫn tới trang 404. Màn hình nay báo ca vừa thay đổi và cho chọn lại các ca đang chia sẻ.
- Gửi lại cùng cặp ca nay mở đơn đang chờ để theo dõi. Dịch vụ tiếp tục chặn đơn trùng, giao diện dẫn tới đơn hiện có mà người gửi được phép xem.
- Lỗi khi quản lý quyết định trước đây chuyển trang và làm mất lý do vừa nhập. Màn hình nay hiển thị lại lỗi cùng nội dung đã nhập. Đã thử lý do chỉ có khoảng trắng, sau đó duyệt thành công bằng cùng màn hình.
- Đã gửi đơn #6, NV04 đồng ý, quản lý duyệt, đọc lại qua kết nối DB mới xác nhận REVIEW-A thuộc NV04 và REVIEW-B thuộc NV01, chia sẻ của cả hai được tắt. Gửi lặp trước duyệt dẫn về cùng đơn #6.

### Kết quả kiểm tra

- Toàn bộ **171/171 kiểm thử Django trên SQL Server đạt**, gồm các kiểm thử bổ sung cho tám nhóm lỗi ở trên, dữ liệu cũ, phân quyền, ca đêm, biểu mẫu cũ, hai phiên duyệt và rollback khi ghi lỗi.
- Thử gửi lại yêu cầu tạo từ trình duyệt bằng cùng dữ liệu form nhận về đúng ca đã tạo. Đọc DB xác nhận có một ca tương ứng.
- Django check, kiểm migration khô, pip check, cú pháp JavaScript và git diff --check được đối chiếu trong lượt bàn giao.
- Nhật ký ở `.local/review-full-20261128.txt`, `.local/review-regressions-20261128.txt` và `.local/review-ui-db-20261128.json`. Bản demo cổng 8019 đã khởi động lại với các sửa lỗi.
