# Rà soát kỹ thuật và trải nghiệm ngày 08/12/2026

Máy Hiệp, nền `61cadf06324015c7909991db539ea1a24e1a03cd`, nhánh `codex/ra-soat-ky-thuat-20261208`. Các thay đổi của lượt này đang ở working tree; tại thời điểm thu bằng chứng chưa commit/push; commit chứa báo cáo này là bản bàn giao. Áp dụng tài liệu 20, giữ schema 0011. Remote `origin/main` sau fetch vẫn ở cùng SHA nền; trong bản nhận chưa có phản hồi mới của Chung.

## Lỗi đã tái hiện và sửa

| Phát hiện | Tái hiện và ảnh hưởng | Sửa và kiểm lại |
|---|---|---|
| Preview còn báo trần 8 giờ; phần mốc đã lưu còn hướng dẫn M3 một lần nghỉ | Quản lý xem trước ca trên 8 giờ: JSON preview và giao diện nhận cảnh báo cũ. Mục mốc đã lưu mô tả giới hạn không còn khớp tài liệu 20. | Preview phân biệt trên 10 giờ với trên 8 đến 10 giờ cần kiểm kỳ bình quân/điều kiện nhân viên. Hướng dẫn phản ánh nhiều lần nghỉ và kiểm điều kiện khi phân công/công bố. Không thay bộ quy tắc hoặc cho preview quyền kết luận nhân viên đủ điều kiện. |
| Lỗi ngày kết thúc/lần xuất hiện giờ có thể bị ẩn trong mục thu gọn | Gửi form với `end_day`, `start_fold` hoặc `end_fold` không hợp lệ: server trả 200 có lỗi nhưng mục Tùy chọn ngày và đổi giờ không tự mở. Người dùng có thể không thấy nơi cần sửa. | Mở mục khi bất kỳ trường tùy chọn nào có lỗi. Kiểm cả ba trường, HTTP trả về và số ca không đổi. |

Hai kiểm hồi quy mới ở `lichca/test_schedule_ux.py`, có subtest các ngưỡng và trường lỗi. Lượt tái hiện ban đầu chạy 2 bài và báo thất bại; đã giữ log tại `.local/review-20261208-repro.txt`. Lượt sau sửa chạy toàn bộ `CompactScheduleTests`: **17/17 đạt**, 17,564 giây, database thử đã dọn.

Đối chiếu [ArbZG § 3](https://www.gesetze-im-internet.de/arbzg/__3.html) ngày 08/12: 8 giờ thông thường, kéo dài đến 10 giờ khi đáp ứng bình quân. Preview ca chưa có nhân viên, vì vậy chỉ thông báo điều kiện cần kiểm; quyết định vẫn thuộc dịch vụ phân công và công bố theo tài liệu 20.

## Rà soát kỹ thuật

- Lần route GET/POST qua `access.py`, view và dịch vụ; đối chiếu ma trận 02/20. Manager được đọc hồ sơ chi nhánh gốc theo đặc tả, không có quyền xác minh/tệp riêng. Tệp riêng qua `visible_submissions` và response tải xuống có `nosniff`/CSP sandbox; chi tiết lỗi liên chi nhánh qua `visible_assignment_issues`.
- Kiểm cơ chế `ScheduleGate`: atomic bắt buộc, `UPDLOCK/HOLDLOCK`, đọc lại quyền/trạng thái/sức chứa trước ghi. Đổi ca ghi cả hai phân công và quyết định trong giao dịch; ca mở dùng cùng khóa.
- **50/50 kiểm đạt** trên SQL Server thử riêng, 79,555 giây: `test_m4_access`, `test_profiles`, `test_self_service`, `test_compliance_concurrency`, `test_swaps`. Gồm tệp riêng, GET/POST ngoài phạm vi, tài khoản nhiều vai trò, hai phiên tranh chỗ cuối, token HR cũ, duyệt lặp và rollback khi lỗi giữa hai lần ghi.
- Bộ hồi quy đầy đủ kiểm tiếp các quy tắc bình quân/đêm/nghỉ/bù/Chủ nhật/lễ 16 bang/tuổi/giờ ngoài/DST qua các module hiện có. Kết quả chốt nằm ở phần bằng chứng bên dưới; không diễn giải số test thành chứng nhận tuân thủ pháp luật cho mọi hoàn cảnh thực tế.

## Rà soát trải nghiệm

Kiểm Edge headless trên database hư cấu riêng và đồng hồ fixture 20/11/2026 để ca mẫu 23–27/11 còn tương lai trong thử nghiệm. Đây là kiểm hồi quy có đồng hồ cố định, không phải buổi demo dùng ngày hiện tại.

Luồng thực hiện: tìm ứng viên → thêm hai người → công bố; xem trước/gửi đổi ca → đối tác đồng ý → quản lý duyệt hoặc từ chối; HR trả lại có lý do và duyệt IfSG có căn cứ. Đọc lại DB xác nhận 2/2 đã công bố, cả hai chủ phân công đã đổi, quyết định hồ sơ lưu một lần và gửi lặp chỉ giữ một đơn.

Kiểm **64 bố cục và 9 nhóm tương tác**, gồm Sổ ca, Lịch tuần, tạo ca, quy tắc HR, ca mở và các màn hình của ba luồng ở bốn bề rộng 1440/768/390/320 CSS px. Không phát hiện tràn ngang trang hoặc lỗi JavaScript/HTTP của ứng dụng trong các ca này; yêu cầu favicon được loại khỏi thống kê. Bộ đo đầu dùng sai giá trị tham số cách xem; đã sửa thành `view=list/week` và chạy lại trước lấy bằng chứng cuối. [Log, JSON, script và ảnh](../PHOI_HOP_AI/hiep/bang_chung/20261208-review-ui/).

Kiểm bổ sung: Tab tới liên kết bỏ qua điều hướng, Enter chuyển focus vào nội dung chính; heading và tên trường giờ trong cây accessibility; form reflow ở 1440/720/390/320; khi tắt JavaScript vẫn có điều hướng và nút thêm nghỉ qua server. Bộ đo accessibility ban đầu giả định trường giờ có role textbox; đã sửa để nhận đúng điều khiển thời gian của Chromium, không sửa sản phẩm vì giả định bộ đo này.

**Giới hạn:** chưa dùng điện thoại vật lý, trình đọc màn hình hoặc zoom trình duyệt 200%. Phóng CSS 200% không tràn toàn trang nhưng ảnh cho thấy chữ ở thanh điều hướng bị cắt; không dùng phép phóng này để xác nhận zoom trình duyệt đạt. Reflow màn hình hẹp được kiểm riêng. Chưa tổ chức UAT với người dùng/người hướng dẫn, chưa có bằng chứng kiểm độc lập của Chung. Những phần này còn mở.

## Bằng chứng chốt

Lượt đầy đủ đầu `20261208-130318-5cad59` chạy **298 bài**, 407,533 giây, có **1 thất bại và 1 lỗi**, import SQL **7/7 đạt**. Không dùng lượt này làm kết quả đạt. Bài công bố lịch dùng ca 22/11 nhưng chưa cố định đồng hồ: ngày 08/12 thêm đúng cảnh báo `COMPENSATION_OVERDUE`, ngoài hai mã mà kịch bản muốn kiểm. Đã cố định thời điểm riêng của bài ở 20/11/2026 để thử đúng điều kiện nghỉ/tổng giờ; không bỏ kiểm công nợ khỏi sản phẩm hoặc nới assertion.

Lỗi còn lại là ODBC prelogin timeout ở một luồng SQL. Chưa xác lập nguyên nhân gốc; bộ thu bằng chứng nay dùng kết nối vật lý riêng (tắt pooling) và timeout 30 giây cho subprocess test, giống bộ kiểm UI độc lập. Cấu hình sản phẩm giữ nguyên. Kiểm riêng công bố và cạnh tranh sau chỉnh: **10/10 đạt**, 11,454 giây. Kết quả lượt đầy đủ mới nằm ở đoạn tiếp theo.

Lượt chốt `20261208-131411-58eed0`: **298/298 Django đạt**, 369.020 giây, 0 bỏ qua; **7/7 import SQL đạt**. Python/kết nối, Django check, migration, model và pip đều đạt; không cần migration mới. Công cụ phối hợp: **7/7 đạt** sau sửa. `git diff --check` và `node --check` đạt. [Manifest](../PHOI_HOP_AI/hiep/bang_chung/20261208-131411-58eed0/ket_qua.json) · [Tóm tắt](../PHOI_HOP_AI/hiep/bang_chung/20261208-131411-58eed0/KET_QUA.md). Dấu vân tay runtime `d66e63941b2a4e8c0fae6956278c49e211f6923422df6746936a4516822ae2ca`; mã giữ nguyên trong lượt. Manifest đã qua `--verify`: VERIFIED logs and runtime source / RESULT: DAT. Log khởi chạy SQL trong sandbox thất bại vì không có Windows credentials cho ODBC; lượt được chạy với quyền truy cập local phù hợp đã kết nối được, dùng database thử riêng. Không sửa `.env`, không seed lại DB ứng dụng.

## Bước tiếp theo

Đối chiếu bản bàn giao với bản Chung đang kiểm. Khi nhận phản hồi, kiểm SHA/manifest và các lỗi tái hiện trước tổng duyệt. Chung cần kiểm bản có các sửa đổi này nếu dùng làm bản bàn giao cuối; kết quả cũ không tự chuyển sang phiên bản mới. Tiếp tục kiểm thiết bị thật, trình đọc màn hình, zoom trình duyệt và UAT bằng bằng chứng riêng.
