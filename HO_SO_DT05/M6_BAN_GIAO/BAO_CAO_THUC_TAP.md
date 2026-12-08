# Báo cáo thực tập DT05

Nhóm N01: Nguyễn Hữu Hiệp và Lê Thành Chung. Bản kỹ thuật ngày 08/12/2026. Thông tin trường, MSSV, đơn vị và người hướng dẫn chưa cung cấp.


## Tóm tắt và chỉ dẫn đọc

DT05 là ứng dụng web quản lý hồ sơ nhân viên và xếp ca cho các chi nhánh nhà hàng trong bối cảnh nghiệp vụ Đức. Hệ thống kết hợp hồ sơ đã xác minh, thời gian làm việc, thời gian nghỉ và phạm vi chi nhánh trước khi cho phép phân công hoặc công bố lịch.

Bản M6 này tổng hợp sản phẩm, thiết kế và bằng chứng kiểm thử của nhóm N01 đến ngày 08/12/2026. Phạm vi nghiệp vụ theo tài liệu 20 đã được chủ dự án chốt. Báo cáo trình bày kết quả kỹ thuật trên máy Hiệp; kiểm độc lập của Chung và nghiệm thu thực tế vẫn cần bằng chứng riêng.

Kết quả M5 gần nhất: 298/298 bài Django và 7/7 kiểm import SQL đạt. Phần báo cáo có thể sử dụng để trao đổi kỹ thuật và tổng duyệt. Trước nộp chính thức, cần điền thông tin trường, đơn vị, người hướng dẫn và đối chiếu mẫu trường.


### Bố cục nội dung

| Phần | Nội dung |
| --- | --- |
| 1 | Bối cảnh, mục tiêu và phạm vi |
| 2 | Nghiệp vụ và phân quyền |
| 3 | Mô hình dữ liệu và thời gian |
| 4 | Kiến trúc và bảo toàn giao dịch |
| 5 | Hiện thực quy tắc và ngoại lệ |
| 6 | Các luồng sử dụng quan trọng |
| 7 | Kiểm thử M5 và kết quả |
| 8 | Lỗi đã sửa và kinh nghiệm kỹ thuật |
| 9 | Phối hợp và minh chứng đóng góp |
| 10 | Kết luận và điều kiện nghiệm thu |
| Phụ lục | Nguồn và tài liệu tổng duyệt |

Thông tin phiên bản: mã ứng dụng d75d81e; hồ sơ M4/M5 đã bàn giao tại 4a97e79. Runtime SHA-256 bắt đầu d66e63941b2a4e8c. Manifest đầy đủ nằm trong mục tài liệu tham khảo. Báo cáo không tự xác nhận điểm, chữ ký hoặc số giờ thực tập.


## 1. Bối cảnh, mục tiêu và phạm vi

Việc xếp đủ người cho một ca chưa bảo đảm lịch có thể công bố. Nhân viên có thể thiếu chứng từ, làm ở chi nhánh khác hoặc khai báo công việc bên ngoài. Một thay đổi hồ sơ sau công bố cũng có thể làm người đang được phân công mất điều kiện.

Mục tiêu của DT05 là hỗ trợ người quản lý chọn người và giải thích lý do khi hệ thống chặn. HR chịu trách nhiệm xác minh dữ kiện. Nhân viên có thể đọc lịch cá nhân, tự khai hồ sơ và đề nghị đổi ca. Hệ thống giữ lịch sử để đối chiếu quyết định sau khi dữ liệu thay đổi.


### Phạm vi sản phẩm

| Nhóm chức năng | Kết quả cần quan sát |
| --- | --- |
| Hồ sơ và chứng từ | Lưu, xác minh, gia hạn, tự khai và tải tệp theo quyền |
| Lập và công bố lịch | Ca nhiều lần nghỉ, phân công có kiểm, công bố toàn ca |
| Đổi ca và ca mở | Đối tác đồng ý trước quản lý; người nhận ca mở chờ công bố |
| Dữ liệu tuân thủ | Kỳ bình quân, giờ ngoài, nghỉ bù, tuổi và ngày lễ theo bang |

Đặc tả hiện hành gồm YC01–YC15 và CL01–CL06. Chuẩn hóa danh mục mặc định chỉ còn ba loại IfSG ban đầu, IfSG nhắc lại và LMHV. Chứng từ riêng của doanh nghiệp là cấu hình tùy chọn theo chi nhánh/vị trí, không phải yêu cầu mặc định tự suy diễn.

Chấm công, tính lương, tối ưu xếp ca tự động và triển khai Internet chưa thuộc phạm vi. Quyết định nghiệp vụ, nguồn pháp lý và các lựa chọn kỹ thuật có ngoại lệ được ghi tại tài liệu 20 và báo cáo 22.[^FN1]


## 2. Nghiệp vụ và phân quyền

Quy trình bắt đầu bằng dữ liệu hồ sơ đủ căn cứ. Quản lý tạo ca nháp và xem ứng viên theo điều kiện. Sau khi đủ người, công bố kiểm lại toàn ca. Lịch cá nhân chỉ xác nhận đúng người và đúng trạng thái công bố.

| Vai trò | Trách nhiệm trong phạm vi được giao |
| --- | --- |
| HR | Hồ sơ, minh chứng, ngày sinh, lịch nền, kỳ bình quân, giờ ngoài và nghỉ bù |
| MANAGER | Lập lịch, phân công, thay người, công bố và duyệt đổi/nhận ca mở |
| OPERATIONS | Tác nghiệp lịch liên chi nhánh; giảm định biên/hủy ca công bố có lý do |
| Nhân viên | Lịch của mình, liên hệ/tự khai, chia sẻ/đổi ca và đăng ký ca mở |

Tài khoản cài đặt và tài khoản kiểm quyền được tách riêng. Cả GET và POST đều lọc phạm vi phía máy chủ; dịch vụ ghi kiểm lại quyền. Người nhận nhân viên liên chi nhánh chỉ thấy dữ kiện tối thiểu để quyết định lịch, dù hệ thống vẫn kiểm xung đột trên mọi nơi làm.


### Dữ kiện thiếu và trạng thái

Kết quả đánh giá phân biệt đủ điều kiện, vi phạm và thiếu dữ liệu. Thiếu ngày sinh hoặc bang không được mặc định là người trưởng thành hay một bang bất kỳ. HR phải xác minh trước khi mở điều kiện tương ứng. Giao diện hiển thị lý do và giữ lịch khi thao tác không hợp lệ.

Khi nhân viên mất điều kiện sau công bố, hệ thống đánh dấu phân công cần xử lý. HR có thể khôi phục căn cứ hoặc quản lý gỡ/thay người và công bố cập nhật. Giảm nhu cầu hay hủy ca đã công bố thuộc Operations, kèm lý do vận hành.


## 3. Mô hình dữ liệu và thời gian

Ứng dụng dùng Django 5.2, Python 3.13 và SQL Server qua mssql-django/ODBC. Schema có 21 model nghiệp vụ; lịch sử gồm 12 mục migration đến 0011, bao gồm hai nhánh 0003 và migration ghép 0006.

| Nhóm dữ liệu | Vai trò trong mô hình |
| --- | --- |
| Employee, Branch, Position | Hồ sơ, chi nhánh gốc/nơi nhận ca và nhu cầu vị trí |
| EvidenceType, Evidence, EvidenceSubmission | Loại hồ sơ, chứng từ xác minh và yêu cầu tự khai có lịch sử |
| Shift, ShiftBreak, Assignment, SwapRequest | Ca, nhiều đoạn nghỉ, phân công và quá trình đổi ca |
| AveragingPeriod, ExternalWork | Kỳ bình quân và giờ khai báo bên ngoài |
| ProtectedRest, CompensationDebt | Khoảng nghỉ bù và khoản cần bố trí bù |
| OpenShiftClaim, ScheduleGate | Đăng ký ca mở và khóa điều phối các đường ghi |

Các thời điểm lưu theo UTC, hiển thị theo Europe/Berlin. Khoảng ca có dạng [bắt đầu, kết thúc), nhờ đó ca kết thúc đúng 00:00 không tính thêm một ngày làm việc không thực sự có. Thời lượng lấy theo thời gian thực, kể cả ca qua đêm đổi giờ mùa.

Ngày giờ lặp khi đổi DST cần độ lệch UTC hoặc lựa chọn lần xuất hiện rõ ràng. Các khoảng nghỉ được trừ trước khi kiểm tổng giờ; giờ từ công việc ngoài doanh nghiệp được cộng vào cùng lịch dự kiến.

Migration nâng cấu trúc và bảo toàn dữ liệu hiện có. Không seed đè hồ sơ đang dùng để làm mất cảnh báo. Bộ mẫu hư cấu dùng cho cài mới và kiểm riêng; dữ liệu thật, mật khẩu và tệp cấu hình nằm ngoài Git.


## 4. Kiến trúc và bảo toàn giao dịch

Luồng xử lý đi từ Django View/Form và session/CSRF đến dịch vụ nghiệp vụ, bộ đánh giá, ORM rồi SQL Server. Tách dịch vụ giúp phân công, công bố và đổi ca dùng cùng quy tắc thay vì tự triển khai kiểm riêng trên từng màn hình.

| Lớp | Nhiệm vụ |
| --- | --- |
| View và Form | Nhận dữ liệu, kiểm vai trò/phạm vi, hiển thị lỗi và bảo toàn nội dung nhập |
| Dịch vụ | Mở transaction.atomic, khóa ScheduleGate, đọc lại trạng thái rồi quyết định ghi |
| Bộ quy tắc | Đánh giá hồ sơ và lịch dự kiến, trả mã lỗi/lý do/dữ kiện còn thiếu |
| SQL Server | Ràng buộc dữ liệu, lưu quyết định, lịch sử và trạng thái bù |


### Ví dụ đổi ca nguyên tử

Sau khi đối tác đồng ý, dịch vụ duyệt khóa hàng ScheduleGate(id=1), đọc lại đơn và chủ sở hữu của hai phân công. Dịch vụ dựng lịch dự kiến cho cả hai người, loại phân công nguồn đúng cách, kiểm điều kiện rồi mới đổi cả hai phân công và lưu quyết định.

Nếu lỗi xảy ra giữa hai lần ghi, giao dịch hoàn tác cả hai lịch và quyết định. Bấm duyệt lại không tạo lần đổi mới. Hai phiên cùng chọn chỗ cuối chỉ một phiên thành công. Các kiểm đồng thời chạy trên SQL Server thử riêng, không dùng kết luận từ SQLite thay thế.

Token trạng thái có chữ ký phát hiện form cũ khi người khác đã sửa dữ liệu. Khóa dùng cho quy mô đề tài ưu tiên tính nhất quán; báo cáo chưa có phép đo tải đồng thời lớn hay cam kết năng lực vận hành thực tế.


## 5. Hiện thực quy tắc và ngoại lệ

Theo ArbZG §3, thời gian làm thông thường là tám giờ; mở đến mười giờ cần đáp ứng bình quân trong kỳ luật định. DT05 yêu cầu kỳ do HR xác minh đủ dữ liệu trước khi đánh giá ca trên tám giờ.[^FN2] Preview chưa chọn nhân viên chỉ nhắc điều kiện, không kết luận người cụ thể đủ điều kiện.

| Nhóm kiểm trong DT05 | Cách xử lý kỹ thuật |
| --- | --- |
| Giờ và nghỉ | Kiểm cửa sổ 24 giờ, tổng nghỉ và đoạn làm liên tục; kỳ thường/kỳ đêm riêng |
| Ngoại lệ nhà hàng | Nghỉ giữa ca rút ngắn khi bật đúng căn cứ; theo dõi khoản bù REST12 |
| Chủ nhật và lễ | Quỹ Chủ nhật theo kỳ làm việc; khoản bù có nguồn/hạn, lịch lễ theo bang |
| Nhóm đặc thù | Ngày sinh, giờ học/giờ tối có căn cứ và giờ làm bên ngoài tham gia đánh giá |

IfSG §43 quy định nguồn/chứng nhận cho lần đầu làm thực phẩm, hướng dẫn sau nhận việc và nhắc lại mỗi hai năm có ghi nhận tham gia. DT05 tách chứng từ ban đầu khỏi nhắc lại; giấy có hiệu lực tương lai không che tình trạng thiếu hoặc hết hạn hôm nay.[^FN3]

Nhân viên dưới 18 tuổi chuyển sang bộ kiểm riêng theo dữ liệu HR. Thỏa ước, lịch lễ địa phương và các ngoại lệ chỉ bật khi có căn cứ tương ứng. Báo cáo mô tả lựa chọn triển khai theo phạm vi đã chốt, không thay tư vấn pháp lý cho từng hợp đồng hay tình huống thực tế.

Nguồn và ranh giới chi tiết nằm ở báo cáo 22. Những dữ kiện chưa xác minh tiếp tục trả NEED_DATA; hệ thống không suy đoán để làm ca được công bố.


## 6. Các luồng sử dụng quan trọng


### Phân công và công bố

Quản lý mở Sổ ca/Lịch tuần, chọn ca thiếu người, xem ứng viên đủ/chưa đủ điều kiện và lý do theo quyền. Thêm người rồi tải lại số đã xếp/cần; công bố kiểm lại toàn ca. Ca không đủ điều kiện giữ nguyên trạng thái nháp hoặc trạng thái cần xử lý.


### Đổi ca có xác nhận

Chủ phân công chia sẻ ca tương lai. Người gửi chọn một ca cùng chi nhánh đã được chia sẻ, tạo đơn WAITING_PARTNER. Đúng đối tác đồng ý chuyển PENDING; quản lý duyệt thành APPROVED. Từ chối của đối tác hoặc quản lý giữ lịch và lưu trạng thái/lý do tương ứng.


### Ca mở và hồ sơ tự khai

Nhân viên đăng ký ca OPEN còn chỗ. Quản lý chọn sẽ tạo phân công chờ công bố cập nhật; thông báo được chọn chưa phải lịch xác nhận. Nhân viên chỉ kiểm được ca xác nhận sau bước công bố cập nhật.

Hồ sơ tự khai có tệp PDF/JPG/PNG tùy chọn, giới hạn 5 MB. Chỉ chủ hồ sơ hoặc HR đúng phạm vi tải tệp qua view riêng; Manager không có quyền duyệt yêu cầu tự khai. HR trả lại cần lý do, duyệt một lần tạo chứng từ xác minh và đánh giá lại lịch liên quan.

Hướng dẫn theo vai trò và cách cài máy mới nằm ở tài liệu 23 và bộ M5. Demo dùng tài khoản hư cấu riêng, các ca tương lai và dữ kiện bao phủ đúng ngày ca.


## 7. Kiểm thử M5 và kết quả

Lượt M5 chốt trên máy hiepnh ngày 08/12/2026 bắt đầu 13:45:31, kết thúc 13:55:09 UTC+07:00. Nguồn kiểm là commit d75d81eb3b3294845302b5d5410cffc569b37b20, không có sửa runtime chưa commit trong lượt. Manifest ghi checksum log, dấu vân tay mã và kết quả từng lệnh.[^FN4]

| Hạng mục | Kết quả thực tế |
| --- | --- |
| Django trên SQL Server thử | 298/298 đạt, 464,122 giây, 0 bỏ qua |
| Import SQL | 7/7 PASS, database thử được dọn |
| Môi trường/schema/thư viện | Python/kết nối, check, migration, model và pip đều đạt |
| Đối chiếu bằng chứng | VERIFIED logs and runtime source; RESULT: DAT |
| Trình duyệt cùng runtime | 64 bố cục, 9 nhóm tương tác; có đối chiếu DB sau ghi |

Ma trận M5 liên kết YC01–YC15, CL01–CL06 và T01–T28 với module kiểm có thật. Kiểm hai phiên SQL, token cũ, duyệt lặp và lỗi giữa hai lần ghi bổ sung cho các ca được phép/bị chặn. Bộ import kiểm cài mới, nạp lặp, bảo toàn dữ liệu riêng và rollback xung đột.

Bằng chứng trình duyệt gồm màn hình rộng/hẹp, phân công/công bố, đổi ca ba vai trò và HR trả lại/duyệt. Bộ kiểm mô phỏng đồng hồ khi dùng ca mẫu tháng 11. Không gọi kết quả viewport là kiểm điện thoại thật hoặc UAT của người dùng.

298 bài đạt là kết quả của bộ kiểm đã chạy trên đúng môi trường và runtime, không chứng minh không còn lỗi trong mọi hoàn cảnh. Máy Chung, UAT và kiểm thiết bị/công cụ tiếp cận còn cần kết quả riêng.


## 8. Lỗi đã sửa và kinh nghiệm kỹ thuật

| Phát hiện | Cách xử lý và kiểm lại |
| --- | --- |
| Preview còn trần 8 giờ cũ | Phân biệt trên 10 giờ và trên 8 giờ cần kỳ bình quân; kiểm các ngưỡng qua JSON và giao diện |
| Lỗi ngày/giờ tùy chọn bị thu gọn | Mở mục khi trường tùy chọn có lỗi; kiểm ba trường và số ca không đổi |
| Bài công bố phụ thuộc ngày chạy | Cố định đồng hồ riêng cho tình huống, giữ kiểm quá hạn của sản phẩm |
| ODBC timeout trong bộ kiểm | Giữ log lỗi, dùng kết nối thử độc lập/timeout 30 giây; chưa khẳng định nguyên nhân gốc |

Bài học đầu tiên là quy tắc và thông báo phải đồng nhất. Một bộ đánh giá đúng nhưng form còn mô tả giới hạn cũ vẫn khiến người dùng hiểu sai. Kiểm hồi quy cần quan sát cả dữ liệu và nội dung được trả về, thay vì chỉ mã HTTP.

Bài học tiếp theo là thời gian trong kiểm thử phải có chủ đích. Ca tháng 11 và khoản bù có hạn làm bài kiểm đổi kết quả theo ngày thực; cố định đồng hồ đúng tình huống giúp tách lỗi fixture khỏi lỗi sản phẩm mà không nới điều kiện nghiệp vụ.

Với đồng thời, đọc trước rồi ghi sau mà không khóa và kiểm lại có thể vượt sức chứa hoặc duyệt một đơn hai lần. Các kiểm lỗi giữa giao dịch cho thấy cần kiểm toàn bộ trạng thái sau rollback, bao gồm mã phân công và lịch sử quyết định.

Giới hạn quan sát còn phải ghi cụ thể. Ảnh CSS zoom từng có cắt chữ điều hướng; ảnh viewport và cây accessibility không thay thế zoom trình duyệt, screenreader hoặc người dùng thật.


## 9. Phối hợp và minh chứng đóng góp

Nhóm N01 gồm Nguyễn Hữu Hiệp và Lê Thành Chung. Kế hoạch phân Hiệp tập trung quy tắc/dữ liệu và Chung tập trung hồ sơ/giao diện. Đây là phân công dự kiến trong hồ sơ; đóng góp cá nhân cuối kỳ cần đối chiếu commit, sản phẩm và nhật ký do từng người xác nhận.

| Nội dung có thể đối chiếu | Nguồn và trạng thái |
| --- | --- |
| Bản kỹ thuật theo tài liệu 20 | Commit 61cadf0 và báo cáo 22, đã có trong repo |
| Rà soát và sửa lỗi gần nhất | Commit d75d81e; báo cáo 26 và log hồi quy |
| Đóng hồ sơ M4/M5 | Commit 4a97e79; biên bản 27, bộ M5 và manifest trên máy Hiệp |
| Máy Chung | Trạng thái trong repo chưa có kết quả kiểm độc lập mới |
| Nhật ký/giờ và nhận xét cá nhân | Chưa cung cấp trong đợt soạn này; không tự suy ra từ số commit |

Bằng chứng mỗi máy được ghi riêng trong PHOI_HOP_AI. Thư có ID, bản nguồn và đường dẫn log; người trên máy Hiệp không ghi thay kết quả máy Chung. Khi nhận phản hồi, cần so runtime và phạm vi kiểm trước khi ghép vào kết luận.

Việc dùng công cụ AI hỗ trợ rà soát, mã hóa và soạn hồ sơ không thay trách nhiệm hiểu và giải thích sản phẩm. Khi bảo vệ, mỗi sinh viên cần tự trình diễn phần đã làm, trả lời về một lỗi đã xử lý và đưa ra bằng chứng tương ứng.

Thông tin trường, lớp, MSSV, đơn vị thực tập và người hướng dẫn còn chờ người dùng cung cấp. Báo cáo không tự tạo tên đơn vị, xác nhận tham dự, lời cảm ơn về hoạt động chưa có bằng chứng hoặc chữ ký.


## 10. Kết luận và điều kiện nghiệm thu

DT05 đã triển khai phạm vi kỹ thuật M4 theo tài liệu 20 và có bộ M5 trên máy Hiệp. Sản phẩm thực hiện hồ sơ có xác minh, phân công/công bố có kiểm điều kiện, đổi ca nguyên tử, dữ liệu bình quân/nghỉ bù và ca mở. Các tài liệu bàn giao cho phép máy nhận cài riêng và đối chiếu log.

M6 sử dụng lại đúng nguồn kiểm d75d81e và bộ hồ sơ M4/M5 tại 4a97e79. Hồ sơ này không thay đổi mã ứng dụng. Số test, kết quả UI và phần còn mở đều giữ đúng phạm vi bằng chứng, giúp người đọc phân biệt sẵn sàng kiểm độc lập với đã nghiệm thu chính thức.


### Việc còn cần thực tế

| Việc | Bằng chứng cần có |
| --- | --- |
| Kiểm máy Chung | SHA, manifest đầy đủ, log và ảnh do chính máy Chung chạy |
| UAT và đánh giá | Người/ngày/bản nhận, thao tác, nhận xét và quyết định thật |
| Khả năng tiếp cận | Điện thoại thật, screenreader và zoom trình duyệt 200% |
| Nộp theo trường | Mẫu, thông tin hành chính, nhật ký và xác nhận cá nhân |

Hướng phát triển sau phạm vi gồm kiểm tải, tích hợp dữ liệu nơi khác và cải thiện khả năng tiếp cận sau phản hồi. Chấm công, tính lương hoặc tối ưu tự động chỉ thực hiện khi có yêu cầu mới và tiêu chí kiểm riêng.

Kịch bản demo đi theo mạch dữ liệu đúng căn cứ, ca được phép/bị chặn, đổi hai người, ca mở và bằng chứng M5. Tổng thời lượng phân bổ là 900 giây. Đây là lịch trình soạn sẵn, chưa phải biên bản tổng duyệt có bấm giờ thực tế.


## Tài liệu tham khảo và phụ lục

Nguồn nội bộ: Nhóm N01. Đặc tả 02; thiết kế 03; tài liệu chuẩn 20; báo cáo triển khai 22; hướng dẫn 23; báo cáo M5 24; rà soát 26; chốt M4 27. Bản repo dùng để đối chiếu hồ sơ: 4a97e79, ngày 08/12/2026.

Nguồn M5: PHOI_HOP_AI/hiep/bang_chung/20261208-134530-988512/ket_qua.json; django_tests.txt và sql_import.txt. Runtime SHA-256: d66e63941b2a4e8c0fae6956278c49e211f6923422df6746936a4516822ae2ca.

Nguồn chính thức tham khảo cho quy tắc: Bundesministerium der Justiz/Bundesamt für Justiz, Arbeitszeitgesetz §3; Infektionsschutzgesetz §43. Truy cập ngày 08/12/2026. Các lựa chọn triển khai và nguồn quy tắc khác được ghi trong báo cáo 22.

Địa chỉ repo: https://github.com/hn69969669/TTCN_DT05_HoSoNV-SXepCa. Hai nguồn pháp lý: https://www.gesetze-im-internet.de/arbzg/__3.html và https://www.gesetze-im-internet.de/ifsg/__43.html.


### Phụ lục nộp và tổng duyệt

| Tài liệu kèm | Mục đích |
| --- | --- |
| Tài liệu vận hành và bàn giao | Cài đặt, bảo trì, bàn giao và nhật ký; slide làm sau |
| KICH_BAN_DEMO_15_PHUT.md | Mốc giờ, thao tác, dữ liệu chuẩn bị và phương án dự phòng |
| THONG_TIN_CAN_BO_SUNG.md | Các mục hành chính/nhật ký/nghiệm thu còn chờ |
| KIEM_TRA_M6.json và SHA256.json | Bản xuất đã kiểm và checksum tệp bàn giao |

Người nộp kiểm lại thông tin trường và mẫu chính thức trước khi in/ký. Các mục chưa có trong phụ lục để nguyên trạng thái chưa cung cấp cho tới khi có dữ kiện thật.

[^FN1]: Nhóm N01, Tri thức nghiệp vụ đã xác thực và quy chuẩn phát triển DT05, tài liệu 20, chốt ngày 04/12/2026; báo cáo triển khai 22, mục phạm vi và lựa chọn kỹ thuật. Repo hồ sơ tại commit 4a97e79.

[^FN2]: Bundesministerium der Justiz và Bundesamt für Justiz, Arbeitszeitgesetz, § 3 Arbeitszeit der Arbeitnehmer, truy cập 08/12/2026. https://www.gesetze-im-internet.de/arbzg/__3.html

[^FN3]: Bundesministerium der Justiz và Bundesamt für Justiz, Infektionsschutzgesetz, § 43, các khoản 1, 4 và 5, truy cập 08/12/2026. https://www.gesetze-im-internet.de/ifsg/__43.html

[^FN4]: Nhóm N01, Báo cáo kiểm thử M5, lượt máy Hiệp 20261208-134530-988512, 08/12/2026; ket_qua.json, django_tests.txt và sql_import.txt; nguồn ứng dụng d75d81e.