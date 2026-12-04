# Giao diện DT05 sau thiết kế lại

Người dùng chốt phương án trong phiên ngày 03/12/2026. Giao diện kết hợp Sổ ca, Lịch tuần và tổng quan công việc, với nền trắng ngà, màu xanh đậm, phông Inter lưu tại repo và các trạng thái bằng chữ/số. Bản kế hoạch ở [Page thiết kế DT05](https://chatgpt.com/space/page_28c1cbdc96988191b5000c6dcb08e912).

## Công việc theo vai trò

- Quản lý và điều phối lập lịch trên máy tính, mở ca thiếu người để phân công trên điện thoại. Sổ ca là cách xem đầu tiên. Phiên đăng nhập lưu lựa chọn Sổ ca/Lịch tuần gần nhất. Mỗi trình duyệt có phiên riêng.
- Hai cách xem dùng cùng chi nhánh, tuần và bộ lọc ca thiếu người. Chuyển tuần giữ bộ lọc. Mở chi tiết rồi quay lại giữ địa chỉ lịch đang xem.
- Lịch tuần chia ca qua đêm ở các ngày liên quan. Các ca trùng giờ có cột riêng. Ngày đổi giờ dùng thời lượng thực của ngày và hiển thị giờ Berlin cùng độ lệch UTC khi cần. Điện thoại đọc lịch theo từng ngày.
- Điện thoại có bộ chọn ngày trong tuần. Khi có JavaScript, chỉ ngày được chọn hiện ra. Khi mở rộng cửa sổ, lịch trở lại đủ bảy ngày. Trình duyệt tắt JavaScript vẫn đọc được toàn bộ các ngày.
- Chi tiết ca đưa người đủ điều kiện lên trước. Quản lý mở thông tin liên hệ khi có quyền đọc hồ sơ, trao đổi với nhân viên rồi chủ động thêm vào ca. Nhóm chưa đủ điều kiện cho mở lý do. Nếu hết lựa chọn, nhóm lý do tự mở.
- Người đã xếp và bước công bố nằm trong phần riêng. Sau khi gửi biểu mẫu, máy chủ kiểm lại điều kiện và sức chứa theo dịch vụ hiện có. Trạng thái đủ người và công bố có nhãn riêng.
- Nhân viên có ca tiếp theo ở tổng quan, lịch cá nhân với giờ nghỉ, hồ sơ và đơn đổi ca. Đơn phân biệt chờ đối tác với chờ quản lý.
- HR và quản lý có quyền xác nhận dùng hàng đợi hồ sơ và trang đối chiếu dữ liệu khai, hồ sơ hiện hành, minh chứng và quyết định. Tài khoản kiêm nhiệm có cả điều hướng công việc và cá nhân.

## Các tệp chính

- Khung và điều hướng ở [base.html](../lichca/templates/lichca/base.html), [workspace.css](../lichca/static/lichca/workspace.css) và [interface.js](../lichca/static/lichca/interface.js). Inter và giấy phép OFL nằm tại static/lichca/fonts.
- Sổ ca và lịch ở [shift_list.html](../lichca/templates/lichca/shift_list.html), [schedule_display.py](../lichca/schedule_display.py) và [views.py](../lichca/views.py).
- Phân công ở [shift_detail.html](../lichca/templates/lichca/shift_detail.html). Tổng quan, lịch cá nhân, nhân sự, đổi ca và đăng nhập dùng chung ngôn ngữ thị giác.
- Các bài hồi quy mới ở [test_interface.py](../lichca/test_interface.py).

## Kiểm tra và tiếp tục

**Chốt kiểm chứng ngày 04/12/2026.** Đủ 232 bài có kết quả đạt trên SQL Server, đối chiếu theo ID từng bài. Lượt đầu ghi được 215 bài đạt trước khi gặp chờ khóa ở kết nối. Lượt chạy tiếp hoàn tất 17 bài còn thiếu trong 152,507 giây, kết thúc OK và dọn database thử. Không có bài bỏ qua. [Tổng hợp 232 ID](../.local/ui-redesign/coverage-summary.json), [log 215 bài đã ghi nhận](../.local/ui-redesign/django-20261204-final.txt), [log 17 bài chạy tiếp](../.local/ui-redesign/django-resumed-final.txt).

Bộ băm mật khẩu dùng cấu hình ứng dụng. Lượt chạy tiếp tắt pooling ODBC trong riêng tiến trình kiểm thử để các phiên SQL dùng kết nối vật lý độc lập. Ca hai quản lý xóa cùng một ca cũng đã kiểm riêng và đạt trong 3,143 giây. [Log ca đồng thời](../.local/ui-redesign/concurrency-independent.txt). Các lần bị dừng hoặc lỗi native trước đó được giữ trong thư mục log để đối chiếu.

Giao diện đã kiểm 30 lượt hiển thị trên Edge headless ở 1440 px và 390 px trong lượt 03/12. Ngày 04/12 kiểm lại bốn lượt Sổ ca/Lịch tuần sau khi sửa cách ghi ngày và số người. Menu điện thoại, chọn ngày, tải phông và POST có CSRF đều hoạt động. Thêm NV01 vào CA01 được đối chiếu lại trên DB thử thành 1/2. Các lượt này không có tràn ngang trang hoặc ngoại lệ JavaScript. [Kết quả 30 lượt](../.local/ui-redesign/results.json), [bốn lượt cập nhật](../.local/ui-redesign/calendar-check.json).

Các lệnh check, makemigrations --check --dry-run, pip check, node --check và git diff --check đều đạt. Migration của database local đã được xác minh đến 0007. [Manifest 96 tệp mã chạy](../.local/ui-redesign/runtime-manifest.json) ghi SHA-256 của working tree đã kiểm. Log và ảnh ở .local thuộc bản local của máy Hiệp.

Các tình huống liên quan gồm xếp người và công bố tại YC05–YC09/T01–T08/T12–T14, phạm vi quyền tại YC01–YC04/T11, đổi ca tại YC10–YC11/T09/T10/T15 và hồ sơ tự khai tại YC12/T16. Các bài của xóa ca nháp YC13/T17 cũng nằm trong bộ 232 bài.

Lượt kiểm giao diện dùng database thử riêng và tài khoản nghiệp vụ hư cấu. Chưa có quan sát của người quản lý/nhân viên thực tế, điện thoại vật lý hoặc xác nhận độc lập từ máy Chung trong lượt này.

**Sửa hồi quy ngày 04/12/2026.** Bài kiểm biên tuần đã phát hiện cách ghi số người thiếu và ngày đầu tuần bị rút gọn trong lần thiết kế. Sổ ca dùng lại “Còn thiếu … người” và khoảng ngày đầy đủ để giữ hợp đồng hiển thị với các luồng hiện có.

Để chạy ứng dụng trên máy đã cấu hình, dùng start_server.cmd ở gốc repo. Để xem dữ liệu mẫu lịch sử, chọn tuần 23–29/11/2026. Ca tương lai phải có ngày và điều kiện hồ sơ phù hợp khi thử phân công hoặc đổi ca theo thời điểm thật.

Bản xem local trong phiên này ở [DT05](http://127.0.0.1:8001/). Ảnh đối chiếu gồm [Sổ ca máy tính](../.local/ui-redesign/screenshots/ledger-1440.png), [Lịch tuần máy tính](../.local/ui-redesign/screenshots/calendar-1440.png), [Sổ ca điện thoại](../.local/ui-redesign/screenshots/ledger-390.png) và [Lịch theo ngày](../.local/ui-redesign/screenshots/calendar-390.png).

## Bổ sung giao diện Django Admin ngày 04/12/2026

Trang quản trị dùng cùng phông Inter lưu trong repo, nền kem và màu xanh của không gian làm việc. Đã thiết kế trang đăng nhập riêng, tổng quan theo bốn nhóm Nhân sự & hồ sơ / Ca làm việc / Danh mục & cấu hình / Tài khoản & quyền, bảng tra cứu, bộ lọc, chi tiết và các biểu mẫu tài khoản. Trang đăng nhập có đường dẫn sang đăng nhập nghiệp vụ để quản lý, HR và nhân viên chọn đúng nơi làm việc. Chế độ sáng, tối và tự động dùng cơ chế lưu lựa chọn của Django.

Các nhóm và đường dẫn lấy từ danh sách đã lọc quyền của AdminSite. Bảng nghiệp vụ vẫn chỉ đọc; tài khoản kỹ thuật chỉ thấy bảng được cấp quyền. Tài khoản nghiệp vụ vẫn chịu giới hạn truy cập hiện có. Đăng nhập, CSRF, kiểm tra URL chuyển hướng, tìm kiếm, phân trang, biểu mẫu tài khoản và đăng xuất tiếp tục dùng Django Admin. Thao tác phân ca/cập nhật hồ sơ đi qua không gian làm việc và dịch vụ nghiệp vụ.

Điện thoại dùng một cột, bộ lọc có nút mở/thu gọn và bảng cuộn ngang trong vùng riêng, có thể lấy focus bằng bàn phím. Khi tắt JavaScript, bộ lọc và bảng vẫn hiển thị. Các trường nhập được giới hạn theo chiều rộng biểu mẫu.

Template đặt tại [templates/admin](../templates/admin/), được nạp qua TEMPLATES.DIRS. Nhãn tiếng Việt và nhóm bảng nằm ở [dt05_admin.py](../lichca/templatetags/dt05_admin.py); không đổi tên model, hàm, quyền hoặc schema. Giao diện chung nằm ở [admin.css](../lichca/static/lichca/admin.css) và [admin.js](../lichca/static/lichca/admin.js).

Kiểm chứng trên máy Hiệp: 7 bài trong lichca.test_admin đạt trên database SQL Server thử riêng, gồm kiểm quyền, từ chối ghi, tìm kiếm, hiển thị đủ bảng được cấp quyền và CSRF/chuyển hướng/đăng xuất. [Log kiểm thử](../.local/ui-redesign/admin-tests.txt). Kiểm Edge headless ở 1440 px và 390 px gồm 32 lượt hiển thị, các trạng thái sáng/tối, biểu mẫu tài khoản, tài khoản chỉ được xem ca và tài khoản chưa được cấp bảng. Tìm kiếm, lọc điều hướng, mở/thu gọn bộ lọc điện thoại, cuộn bảng bằng bàn phím, đăng nhập sai/đúng, từ chối tài khoản không phải staff và đăng xuất đã chạy. Không phát hiện tràn ngang trang, trường nhập bị cắt, lỗi JavaScript hoặc HTTP của trang/tài nguyên ứng dụng. [Kết quả giao diện](../.local/admin-redesign/results.json), [log lượt cuối](../.local/admin-redesign/browser-final.txt). Một lượt chụp lại ảnh gặp timeout ở Page.captureScreenshot; lượt cuối kiểm lại bố cục và tương tác, không chụp lặp các ảnh đã có.

Các lệnh check, makemigrations --check --dry-run, pip check, node --check và git diff --check đạt; database local có đủ migration đến 0007. Không chạy lại toàn bộ 232 bài trong lượt sửa Admin. Chưa kiểm trên điện thoại vật lý, trình đọc màn hình hoặc máy Chung. Liên quan đến quyền và tra cứu hồ sơ tại YC01–YC04/T11; các bài từ chối ghi bảo vệ luồng xếp ca hiện có.

Bản xem mới trong phiên ở [Django Admin cổng 8000](http://127.0.0.1:8000/admin/). Đối chiếu [đăng nhập máy tính](../.local/admin-redesign/screenshots/login-light-1440.png), [tổng quan máy tính](../.local/admin-redesign/screenshots/dashboard-light-1440.png), [tổng quan điện thoại](../.local/admin-redesign/screenshots/dashboard-light-390.png) và [bảng ca điện thoại](../.local/admin-redesign/screenshots/shifts-light-390.png). Log và ảnh trong .local chỉ có trên máy Hiệp. Thay đổi chưa commit/push trong phiên này.

## Dashboard và thanh danh mục có phân cấp, lượt tiếp ngày 04/12/2026

Theo góp ý của người dùng, bản tiếp theo tạo điểm nhấn và phân biệt loại dữ liệu bằng một hệ màu dùng thống nhất trong thanh danh mục và các nhóm trên dashboard:

| Nhóm | Màu nhận diện | Lối vào chính |
|---|---|---|
| Nhân sự & hồ sơ | Xanh ngọc | Nhân viên |
| Ca làm việc | Xanh lam | Ca làm việc |
| Danh mục & cấu hình | Hổ phách | Chi nhánh |
| Tài khoản & quyền | Tím | Người sử dụng |

Thanh danh mục xuất hiện cả trên dashboard, trang tra cứu và chi tiết. Mỗi nhóm có biểu tượng, số mục và nút mở/thu gọn. Trang chi tiết tự mở nhóm chứa mục đang xem và đánh dấu mục hiện hành. Trên dashboard, nhóm đầu tiên được mở sẵn. Tìm trong danh mục tự hiện các nhóm có kết quả; xóa tìm kiếm khôi phục nhóm đang mở. Trên điện thoại, nút Danh mục mở điều hướng trong luồng trang; Escape đóng và trả focus về nút.

Dashboard đi theo thứ tự: tiêu đề và lối về không gian làm việc → tìm mục → bộ lọc nhóm → các nhóm dữ liệu → hướng dẫn thao tác và lịch sử cá nhân. Mỗi mục có mô tả ngắn; lối vào chính của nhóm nổi bật hơn. Tìm kiếm chấp nhận tiếng Việt không dấu, có thông báo số kết quả, trạng thái không tìm thấy và nút xóa bộ lọc. Phím / đưa focus vào ô tìm. Số mục/nhóm là số lựa chọn được cấp quyền, không phải số bản ghi nghiệp vụ.

Màu trạng thái tách khỏi màu nhóm: xanh lá cho đã công bố/đã duyệt/đã xác nhận; hổ phách cho đang chờ; đỏ cho không hợp lệ/từ chối/trả lại; xám cho nháp/đã gỡ/đã hủy. Các nhãn chữ gốc luôn được giữ. Bảng ca đưa trạng thái và số người lên cạnh mã ca để đọc được trước khi cuộn ngang. Khi không có JavaScript, các nhóm điều hướng và dữ liệu vẫn hiện, các trạng thái vẫn có nhãn chữ.

Phần mới dùng [admin-workspace.css](../lichca/static/lichca/admin-workspace.css), [admin.js](../lichca/static/lichca/admin.js), [nav_sidebar.html](../templates/admin/nav_sidebar.html), [index.html](../templates/admin/index.html) và các biểu tượng SVG tại templates/admin. Quyền và nhóm dữ liệu tiếp tục lấy từ danh sách của AdminSite; không đổi schema hoặc dịch vụ nghiệp vụ.

Kiểm chứng trên máy Hiệp: 7 bài kiểm thử Admin đạt trên SQL Server thử riêng; kiểm tra hệ thống, cú pháp JavaScript và git diff --check đạt. [Log 7 bài](../.local/admin-redesign/dashboard-v2-tests.txt). Lượt trình duyệt cuối đạt 36 bố cục và 17 nhóm thao tác, gồm sáng/tối, dashboard ở 1440/768/390/320 px, các trang Admin còn lại ở 1440/390 px, tìm không dấu, lọc nhóm, menu thu gọn, Escape/focus, nhãn trạng thái và các luồng đăng nhập/đăng xuất sẵn có. Không có tràn ngang trang, trường nhập bị cắt, lỗi JavaScript ứng dụng, lỗi extension hay HTTP của trang/tài nguyên ứng dụng. [Kết quả](../.local/admin-dashboard-v2/results.json), [log](../.local/admin-dashboard-v2/browser-log.txt).

Đã đối chiếu [dashboard sáng](../.local/admin-dashboard-v2/screenshots/dashboard-light-1440.png), [dashboard tối](../.local/admin-dashboard-v2/screenshots/dashboard-dark-1440.png), [điện thoại 390 px](../.local/admin-dashboard-v2/screenshots/dashboard-light-390.png), [điện thoại 320 px](../.local/admin-dashboard-v2/screenshots/dashboard-light-320.png) và [bảng ca có trạng thái](../.local/admin-dashboard-v2/screenshots/shifts-light-1440.png). Chưa kiểm trên điện thoại vật lý, trình đọc màn hình hoặc máy Chung. Chưa chạy lại toàn bộ bộ kiểm thử nghiệp vụ trong lượt này; thay đổi vẫn ở local, chưa commit/push.

## Đồng bộ màu và điểm nhấn cho ứng dụng chính ngày 04/12/2026

Theo yêu cầu tiếp theo của người dùng, giao diện chính dùng chung bảng màu với Admin trong [categories.css](../lichca/static/lichca/categories.css). Biểu tượng SVG dùng chung ở [components](../lichca/templates/lichca/components/); các template biểu tượng Admin chuyển sang gọi thành phần này. Màu nhận diện theo khu vực tách khỏi nhãn mức độ của dữ liệu. Không thay đổi model, migration, ngưỡng nghiệp vụ hoặc dịch vụ ghi.

- Tổng quan có khối mở đầu, nút vào công việc theo vai trò và các thẻ số liệu mang màu của ca làm hoặc hồ sơ. Số liệu và việc cần xử lý tiếp tục lấy từ dữ liệu đã lọc theo quyền; số đang chờ bằng 0 dùng nhãn trung tính.
- Thanh danh mục chia Lịch & điều phối, Nhân sự & hồ sơ, Không gian của tôi. Nhóm có biểu tượng/màu nhận diện; mục hiện hành có nền và viền riêng. Các link vẫn kiểm quyền bằng điều kiện máy chủ. Menu điện thoại hỗ trợ Escape và trả focus về nút Danh mục.
- Sổ ca/Lịch tuần có màu xanh lam làm nền nhận diện, bộ lọc và nút đổi cách xem đồng bộ. Chú giải giữ nhãn chữ: đã công bố xanh lá, thiếu người/chờ công bố lại hổ phách, có phân công bị chặn đỏ, nháp/đã hủy trung tính. Ca qua đêm, khoảng ca, ngày đổi giờ, chọn ngày điện thoại, lưu cách xem và URL quay lại giữ luồng hiện có.
- Danh sách/chi tiết nhân viên và Hồ sơ của tôi có nhận diện xanh ngọc, vùng tên/mã nhân viên, thông tin liên hệ và giấy tờ tách rõ. Chứng từ cần chú ý có viền và nhãn vàng/đỏ; nút sửa, thêm minh chứng và tải lại dữ liệu tiếp tục dùng các route, token và quyền hiện có.
- Các trang phân công, đổi ca, lịch cá nhân, biểu mẫu và hàng đợi hồ sơ nhận màu theo khu vực qua khung chung. Đăng nhập mang điểm nhấn tài khoản tím. Giao diện chính tiếp tục dùng nền sáng xanh–kem; bảng màu tối của Admin được giữ bằng cơ chế theme của Django.

Mã chính ở [workspace-accents.css](../lichca/static/lichca/workspace-accents.css), [base.html](../lichca/templates/lichca/base.html), [interface.js](../lichca/static/lichca/interface.js) và các template tổng quan/lịch/hồ sơ. Context processor chỉ bổ sung ui_category để chọn màu theo route, cùng các quyền điều hướng đang có.

Kiểm giao diện: 40 lượt hiển thị trên Edge headless với các vai trò quản lý, HR, nhân viên và khách; các trang chính ở 1440/768/390/320 px, các trang còn lại ở 1440/390 px. Menu, Escape/focus, chọn ngày và POST phân công có CSRF đạt; NV01 được đối chiếu trên database SQL thử riêng thành 1/2 người. Không phát hiện tràn ngang trang hoặc ngoại lệ JavaScript. [Kết quả 40 lượt](../.local/workspace-colors/results.json), [log](../.local/workspace-colors/browser-log.txt). Sau tinh chỉnh cuối, kiểm lại 16 bố cục tổng quan, Sổ ca, Lịch tuần và chi tiết hồ sơ, cùng POST phân công, đều đạt. [Kết quả 16 lượt](../.local/workspace-colors/calendar-check.json), [log lượt cuối](../.local/workspace-colors/browser-final.txt).

Hồi quy: đủ 74 bài ở lichca.test_interface, test_dashboard, test_schedule_ux, test_profiles, test_self_service và test_admin đạt trong 442,809 giây trên SQL Server thử riêng, kết thúc OK và dọn database thử. Gồm quyền/chi nhánh, tổng quan/cảnh báo hồ sơ, lịch qua đêm/đổi giờ, lưu cách xem, phân công/đổi ca, tự khai/duyệt hồ sơ, migration và các ca duyệt đồng thời. [Log 74 bài](../.local/ui-redesign/workspace-colors-tests.txt). manage.py check, node --check và git diff --check đạt. Không chạy lại toàn bộ bộ kiểm thử ngoài sáu module này trong lượt đồng bộ màu.

Ảnh đối chiếu: [Tổng quan quản lý](../.local/workspace-colors/screenshots/manager-home-1440.png), [Sổ ca](../.local/workspace-colors/screenshots/ledger-1440.png), [Lịch tuần điện thoại](../.local/workspace-colors/screenshots/calendar-390.png), [Danh sách nhân viên](../.local/workspace-colors/screenshots/employees-1440.png), [Hồ sơ nhân viên](../.local/workspace-colors/screenshots/employee-detail-1440.png), [Hồ sơ của tôi](../.local/workspace-colors/screenshots/my-profile-390.png). Ảnh dùng tài khoản và dữ liệu thử hư cấu; lượt cuối cố định đồng hồ thử ở 20/11/2026 để thao tác các ca mẫu 23–29/11. Không nạp lại dữ liệu nghiệp vụ trên database local.

Bản xem tại [ứng dụng chính cổng 8000](http://127.0.0.1:8000/); [Sổ ca mẫu tuần 23/11](http://127.0.0.1:8000/lich/?tuan=2026-11-23) dành cho tài khoản có quyền. Chưa kiểm điện thoại vật lý, trình đọc màn hình, zoom 200% hoặc máy Chung. Thay đổi chưa commit/push.

## Rà soát phân công, đổi ca và xác nhận hồ sơ ngày 04/12/2026

Người dùng giao rà soát và sửa trực tiếp ba luồng. Giữ dịch vụ, khóa ScheduleGate, giao dịch và các điều kiện quyền hiện có; thay đổi tập trung ở template, CSS, phản hồi lỗi và thao tác bàn phím. EvidenceDecisionForm chỉ bổ sung hướng dẫn về lý do trả lại, giữ nguyên kiểm tra bắt buộc phía máy chủ.

| Luồng | Điểm đã sửa |
|---|---|
| Phân công ca | Lối đi nhanh tới chọn người, danh sách đã xếp và công bố; thẻ ứng viên tách tên/điều kiện với nút xem liên hệ và thêm vào ca; tìm ứng viên không dấu có trạng thái rỗng và nút xóa; tên truy cập nút thêm gắn mã nhân viên/ca. Danh sách không đủ điều kiện giữ lý do và link xử lý. Công bố có vùng riêng; gỡ phân công và hủy ca có màu riêng. |
| Đổi ca | Hai ca đối chiếu cạnh nhau trên máy tính, xếp dọc trên điện thoại; nêu người nhận dự kiến hoặc đã nhận; tiến trình gửi đề nghị → đồng nghiệp phản hồi → quản lý quyết định. Dùng khoảng giờ chi nhánh gọn, giữ chi tiết nghỉ và thông tin UTC khi đổi giờ. Nút từ chối viền đỏ, lý do có hướng dẫn; đơn đã kết thúc ẩn nút quyết định theo quyền/trạng thái hiện có. |
| Xác nhận hồ sơ | Hàng chờ có tên/mã nhân viên, loại hồ sơ, mã tham chiếu, chi nhánh, lúc gửi và tình trạng tệp. Trang đối chiếu có ba vùng đánh số, lối đi nhanh và nút đến quyết định; phân biệt dữ liệu tự khai với hồ sơ đã ghi nhận. Trả lại dùng hổ phách, xác nhận dùng xanh ngọc. Checkbox đối chiếu IfSG nằm cùng nhãn có thể bấm cả dòng. |

Thông báo Django phân màu theo cấp: lỗi đỏ và role=alert, cảnh báo vàng, thành công xanh lá, thông tin xanh lam. Khi lỗi, đưa focus tới thông báo/tóm tắt có link đến vùng cần sửa; lỗi chi tiết và dữ liệu người dùng đã gõ vẫn ở biểu mẫu. Không thêm điều kiện duyệt phía trình duyệt; kiểm tra lý do, IfSG, quyền và trạng thái vẫn đi qua dịch vụ hiện hành. Khi không có JavaScript, các ứng viên vẫn hiển thị đầy đủ; các lối đi trong trang và biểu mẫu vẫn dùng được.

Phần dùng chung ở [workflows.css](../lichca/static/lichca/workflows.css), [interface.js](../lichca/static/lichca/interface.js), [base.html](../lichca/templates/lichca/base.html), hai component swap_status/swap_progress và các template của ba luồng.

**Hồi quy trên SQL Server:** đủ 93 ID bài kiểm liên quan có kết quả đạt. Lượt đầu ghi nhận 91 bài đạt trước khi hai bài Q4/đồng thời lỗi reconnect named pipe; hai bài còn lại chạy lại trên database thử mới qua TCP theo tên máy, đạt trong 4,288 giây và kết thúc OK. [93 ID đối chiếu](../.local/workflow-ui/test-summary.json), [log lượt đầu](../.local/workflow-ui/tests.txt), [log hai bài chạy lại](../.local/workflow-ui/tests-resumed.txt). Bao gồm điều kiện/phạm vi phân công, công bố, gỡ/hủy ca, trao đổi/duyệt/từ chối đổi ca, tự khai/duyệt/trả lại hồ sơ, bảo vệ tệp và kiểm đồng thời. Không chạy lại toàn bộ bộ kiểm thử ngoài các module/class đã chọn.

**Kiểm trình duyệt:** 44 bố cục Edge headless ở 1440/768/390/320 px và 9 nhóm tương tác đều đạt. Có dữ liệu chờ đồng nghiệp, chờ quản lý, hồ sơ giấy tờ/IfSG, có và không có tệp. Đã thử tìm ứng viên/reset/focus; phân công hai người rồi công bố; xem trước/gửi lại đề nghị không tạo trùng; đồng nghiệp đồng ý; lỗi thiếu lý do từ chối; quản lý duyệt hoặc từ chối; trả lại thiếu/có lý do; IfSG thiếu/đủ xác nhận. Các POST dùng CSRF thật. Không có tràn ngang trang, lỗi JavaScript hoặc HTTP của trang/tài nguyên ứng dụng. [Kết quả](../.local/workflow-ui/results.json), [log lượt cuối](../.local/workflow-ui/browser-final.txt).

Sau tinh chỉnh checkbox IfSG, kiểm lại riêng 4 kích thước và bấm nhãn để đánh dấu, kiểm lỗi/duyệt, đều đạt. [Kết quả checkbox](../.local/workflow-ui/review-check-results.json), [log](../.local/workflow-ui/review-check-log.txt). Đối chiếu trực tiếp DB thử: ca CA01 đạt 2/2 và PUBLISHED; hai chủ phân công đổi đúng; yêu cầu bị trả lại và hồ sơ được duyệt lưu trạng thái đúng; hồ sơ IfSG chỉ tạo một Evidence; gửi lại đề nghị giữ đúng một đơn.

Ảnh: [Phân công máy tính](../.local/workflow-ui/screenshots/assignment-1440.png), [Phân công điện thoại](../.local/workflow-ui/screenshots/assignment-390.png), [Quyết định đổi ca](../.local/workflow-ui/screenshots/swap-decision-1440.png), [Đối tác điện thoại](../.local/workflow-ui/screenshots/swap-partner-390.png), [Hàng chờ hồ sơ](../.local/workflow-ui/screenshots/review-queue-1440.png), [Đối chiếu IfSG điện thoại](../.local/workflow-ui/screenshots/review-training-390.png), [Lỗi thiếu lý do](../.local/workflow-ui/screenshots/review-error-390.png). Dữ liệu/tài khoản/PDF là mẫu hư cấu trên database thử và vùng tệp tạm riêng.

Trong phiên này kết nối theo tên instance/shared memory/named pipe gặp lỗi mở lại phiên. Endpoint TCP localhost:1433 đã xác minh hoạt động; bản local cổng 8000 dùng endpoint này trong tiến trình, không sửa .env hoặc nạp lại dữ liệu DT05_Demo. Chưa kiểm điện thoại vật lý, trình đọc màn hình, zoom 200% hoặc máy Chung. Thay đổi chưa commit/push.

**Tài nguyên kiểm thử — đã dọn xong ngày 04/12/2026:** database hồi quy còn sót `DT05_UIREG_0c06bad95e` đã được DROP bằng SQL sau khi người dùng cho phép restart riêng instance HIEP. Đã xác minh database không còn trong sys.databases/sys.master_files và cả MDF/LDF không còn trên đĩa (144 MiB cấp phát trước khi xóa). Các database của lượt kiểm cuối và database UI lỗi kết nối trước đó cũng đã dọn. Không xóa file database bằng tay.

Trước bảo trì, phiên thử 55 đã nhận KILL nhưng vẫn giữ DATABASE/S, báo rollback 0%, không có task gắn với phiên; có hàng đợi THREADPOOL ở scheduler 0 và DAC timeout. Sau restart được duyệt lúc 15:57 giờ Việt Nam, phiên và hàng đợi này đã hết, DROP hoàn tất. Chưa xác định nguyên nhân gốc; không đổi cấu hình server hoặc .env.

Đối chiếu trước–sau bảo trì: toàn bộ 26 bảng DT05_Demo giữ nguyên số dòng và SHA-256 nội dung, trong đó 16 bảng nghiệp vụ có 683 bản ghi. DT05_Demo vẫn ONLINE/MULTI_USER; metadata các database người dùng khác không đổi. Chỉ ngày tạo tempdb thay đổi cùng lần restart. Ứng dụng cổng 8000 giữ nguyên PID 14032, trang chủ, đăng nhập, đăng nhập Admin và CSS đều HTTP 200; `manage.py check --database default` không có lỗi. [Kết quả cuối](../.local/sql-cleanup-20261204/verification-final.json), [log restart](../.local/sql-cleanup-20261204/service-restart.json), [log DROP](../.local/sql-cleanup-20261204/cleanup-attempt.json), [kiểm file](../.local/sql-cleanup-20261204/file-verification.json), [bằng chứng chi tiết](../.local/sql-cleanup-20261204/README.md). Các file bằng chứng ở .local chỉ có trên máy này, không được Git theo dõi.

**Bản đưa lên GitHub:** [lượt kiểm đầy đủ ngày 04/12](../PHOI_HOP_AI/hiep/bang_chung/20261204-160354-73d966/KET_QUA.md) ghi 235 bài Django trên một database thử mới; [bản tóm tắt dọn database](../PHOI_HOP_AI/hiep/bang_chung/20261204-160354-73d966/don_database_thu.json) được lưu cùng repo, không chứa nội dung hồ sơ hoặc bí mật local. Chạy migrate đến 0007 trên máy nhận; phần .local vẫn chỉ là bằng chứng bổ sung tại máy Hiệp.
