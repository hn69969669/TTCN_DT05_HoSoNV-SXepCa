# DT05 · Kế hoạch bàn giao cho AI triển khai

Đã được người dùng duyệt ngày 03/12/2026. Bản chốt để bàn giao triển khai trong repo `C:\Users\hn699\Downloads\TTCN`.

## Mục tiêu và phạm vi

Triển khai trong ứng dụng Django DT05 ba thay đổi: xóa ca nháp có xác nhận, mở “Hồ sơ của tôi” để nhân viên tự cập nhật dữ liệu, và cải tiến giao diện theo vai trò. Một AI có thể thực hiện tuần tự theo các đợt dưới đây. Các quyết định nghiệp vụ ghi ở ba mục đầu; tên bảng mới, cách chia form và chi tiết bố cục là hướng triển khai đề xuất.

## 1. Nhân viên tự nhập hồ sơ trên DT05

**Thông tin liên hệ.** Nhân viên mở “Hồ sơ của tôi”, sửa số điện thoại và email liên hệ, bấm “Lưu thay đổi” và thấy giá trị mới sau khi tải lại. Mã nhân viên, chi nhánh, tài khoản và các trường do HR quản lý chỉ hiển thị theo quyền hiện hành. Tách email liên hệ khỏi thông tin xác thực tài khoản.

**Giấy tờ và đào tạo.** Từ cùng màn hình, nhân viên chọn “Thêm giấy tờ”, “Gia hạn” hoặc “Khai kết quả đào tạo”, chọn loại theo danh mục của hệ thống và **tự gõ dữ liệu vào các trường trên form**, kể cả khi không có tệp. Với giấy tờ, nhập mã tham chiếu, ngày cấp, ngày bắt đầu hiệu lực, hạn và đơn vị cấp theo yêu cầu của loại giấy. Với đào tạo, chọn khóa/loại đào tạo, nhập ngày hoàn thành hoặc ngày hướng dẫn, đơn vị tổ chức, mã tham chiếu và hạn nếu áp dụng. Dùng danh mục cùng quy tắc hiện hành để quyết định trường cần nhập. Các xác nhận chuyên môn của người duyệt đặt ở màn hình duyệt.

**Tệp đính kèm là tùy chọn.** Đặt trường “Ảnh hoặc PDF (tùy chọn)” sau các trường tự nhập. Khi gửi, hệ thống lưu dữ liệu đã nhập thành yêu cầu “Chờ xác nhận” dù có hay không có tệp. Người duyệt đọc dữ liệu và mở tệp nếu có, hoặc đối chiếu bản giấy tại chi nhánh. Nhân viên theo dõi trạng thái ngay trong danh sách giấy tờ và đào tạo.

**Một người có quyền duyệt là đủ.** Quản lý chi nhánh hoặc HR của chi nhánh gốc của nhân viên xác nhận giấy tờ và đào tạo. Trong khi chờ, hệ thống xếp ca theo hồ sơ đã duyệt còn hiệu lực. Sau khi duyệt, ghi nhận người duyệt và dùng dữ liệu mới theo thời hạn, vị trí và các điều kiện xếp ca hiện hành. Đề xuất cho phép trả lại kèm lý do để nhân viên sửa và gửi lại.

## 2. Xóa ca nháp sau khi xem người bị ảnh hưởng

Từ chi tiết ca nháp, người có quyền quản lý ca tại chi nhánh chọn “Xóa ca nháp”. Màn hình xác nhận hiện mã ca, chi nhánh, ngày giờ, số lượng và danh sách người sẽ bị gỡ. Với ca trống, hiển thị “Chưa có nhân viên”. Nút cuối ghi “Xóa ca nháp”; “Quay lại” giữ nguyên dữ liệu.

Khi xác nhận thành công, ca và các phân công nháp cùng biến mất khỏi lịch sau khi tải lại. Nếu danh sách hoặc thông tin ca đã đổi từ lúc mở xác nhận, yêu cầu xem lại bản mới. Nếu ca vừa được công bố, có liên kết được bảo vệ hoặc quy tắc lịch chặn gỡ người, giữ nguyên toàn bộ ca và hiện lý do. Luồng xử lý ca đã công bố tiếp tục dùng nghiệp vụ hiện hành.

## 3. Giao diện theo vai trò

| Người dùng | Thấy gì đầu tiên | Thao tác chính |
|---|---|---|
| Nhân viên | Ca tiếp theo, giờ làm, vị trí và chi nhánh. Bên dưới là giấy sắp hết hạn và hồ sơ đang chờ. | Xem lịch, mở hồ sơ hoặc gửi bản gia hạn. |
| Quản lý chi nhánh | Việc cần xử lý, chẳng hạn ca thiếu người, ca cần rà soát và hồ sơ chờ duyệt. Lịch tuần ở bên dưới. | Mở đúng ca hoặc yêu cầu từ dòng cảnh báo. |
| HR | Hồ sơ chờ xác nhận trong phạm vi được phụ trách. | Đọc thông tin nhân viên đã nhập, mở tệp nếu có và quyết định. |

**Định hướng thị giác đề xuất.** Dùng cùng thang cỡ chữ, khoảng cách và kiểu nút trên trang chủ, lịch, chi tiết ca và hồ sơ. Ưu tiên giờ ca và số người đã xếp (ví dụ 1/2) trên lịch. Nhãn trạng thái có chữ và màu nhất quán. “Lưu thay đổi”, “Gửi để xác nhận” và “Xóa ca nháp” dùng nhãn riêng để người dùng đoán đúng kết quả. Trên màn hình hẹp, ưu tiên thẻ theo ngày, form một cột và lỗi ngay cạnh trường. Hiển thị trạng thái trống có nghĩa như “Chưa có ca sắp tới”. Tài khoản kiêm nhiệm vẫn truy cập được các khu vực tương ứng với quyền của mình.

## Điểm vào đã đối chiếu trong repo

Mốc khảo sát `22c7cb1`. Trước khi sửa, đọc `AGENTS.md`, chạy `git status --short --branch` và kiểm tra lại các điểm vào trên bản đang làm. Dùng dữ liệu mẫu hư cấu và DB thử SQL Server của repo.

- `lichca/models.py`, `lichca/forms.py`, `lichca/access.py` — `Employee`, `Evidence`, danh mục theo loại và quyền hiện hành. `Evidence.verified_by` bắt buộc; đường ghi hồ sơ hiện có kiểm quyền HR. Tạo quyền riêng cho việc duyệt yêu cầu để Quản lý chi nhánh duyệt được mà vẫn giữ đúng phạm vi sửa hồ sơ chung.
- `lichca/services.py`, `lichca/schedule_lock.py`, `lichca/state_tokens.py` — `save_evidence` kiểm tra dữ liệu, lưu người xác nhận và đánh giá lại phân công đã công bố; `remove_assignment` kiểm điều kiện gỡ, quy tắc Chủ nhật và liên kết được bảo vệ. Tái sử dụng logic chung cùng quy ước khóa.
- `lichca/urls.py`, `lichca/views.py`, `lichca/templates/lichca/`, `lichca/static/lichca/app.css` — mở rộng các trang hiện tại và bổ sung luồng hồ sơ cá nhân, hàng chờ duyệt, xác nhận xóa. Xem `home.html`, `base.html`, `shift_detail.html`, `shift_list.html` trước khi đổi bố cục.

## Thứ tự triển khai đề xuất

1. **Hoàn thành luồng xóa ca nháp.** Tạo màn hình xem trước và điểm POST có CSRF. Trong `transaction.atomic()`, lấy khóa `ScheduleGate(id=1)`, kiểm lại vai trò, chi nhánh, trạng thái và danh sách đã xác nhận. Xử lý các phân công và khoảng nghỉ theo ràng buộc thật của DB, giữ lịch sử có liên kết được bảo vệ; đánh giá lại lịch liên quan của từng nhân viên. Nếu một bước thất bại, rollback toàn bộ. Kết thúc đợt bằng ca trống, ca có người và tình huống hai quản lý cùng thao tác.

2. **Xây hồ sơ cá nhân và tiếp nhận yêu cầu.** Thêm trường liên hệ tương thích dữ liệu cũ, tạo migration mới. Đề xuất bảng yêu cầu riêng lưu dữ liệu tự khai, trạng thái, người nộp, thời điểm, tệp tùy chọn và kết quả xử lý. Giữ các `Evidence` hiện có là minh chứng đã duyệt. Xác định nhân viên qua tài khoản đăng nhập. Dùng danh sách trường được phép, kiểm tra ngày và dữ liệu theo loại; giữ giá trị đã gõ khi form báo lỗi. Lưu tệp ở vùng riêng, kiểm tra định dạng/dung lượng phía máy chủ và kiểm quyền mỗi lần mở. Chạy thử được cả nộp bằng nội dung gõ tay và nộp kèm ảnh/PDF.

3. **Nối quyết định duyệt với phân ca.** Hàng chờ lọc theo chi nhánh gốc và vai trò. Màn hình duyệt hiển thị dữ liệu khai, hồ sơ đang có và minh chứng đối chiếu. Khi duyệt, dùng cùng khóa và logic xác thực nghiệp vụ với đường ghi `Evidence`; ghi quyết định, minh chứng và kết quả đánh giá lại ca trong một giao dịch. Chống duyệt lặp và xử lý hai người cùng duyệt. Kiểm tra cả hồ sơ tạo mới, gia hạn, dữ liệu bị sửa trong lúc duyệt, mã trùng và lỗi giữa chừng.

4. **Hoàn thiện giao diện và kiểm tra đầu cuối.** Dùng các luồng đã chạy để thiết kế thẻ ca, hàng chờ và nhãn trạng thái nhất quán. Kết nối bộ đếm với đúng danh sách đã lọc. Kiểm tra bằng trình duyệt với tài khoản từng vai trò trên màn hình máy tính và điện thoại; thử bàn phím, thu phóng, ngày giờ Berlin, tên dài, danh sách trống, lỗi nhập và dữ liệu ngoài chi nhánh. Ghi lại ảnh các màn hình chính bằng dữ liệu thử.

## Kịch bản nghiệm thu giao cho AI

| Tình huống | Dấu hiệu đạt |
|---|---|
| NV02 sửa số điện thoại và email | Tải lại vẫn đúng; NV02 không thể đổi hồ sơ NV01 bằng cách sửa URL hoặc dữ liệu POST. |
| NV02 tự nhập giấy gia hạn bằng bàn phím và bỏ trống phần tệp | Gửi thành công; hàng chờ hiện đủ giá trị đã nhập; giấy cũ đã hết hạn vẫn chặn điều kiện tương ứng khi xếp ca. |
| NV02 tự nhập kết quả đào tạo | Thử cả trường hợp có và không đính kèm; đúng khóa, ngày hoàn thành, trạng thái chờ và dữ liệu hiển thị sau khi tải lại. |
| Quản lý hoặc HR đúng chi nhánh duyệt | Mỗi vai trò khi thử độc lập đều duyệt được; một người duyệt là đủ. Dữ liệu mới có hiệu lực theo ngày và quy tắc của loại. Hai người cùng duyệt chỉ tạo một kết quả. |
| Duyệt bị lỗi hoặc yêu cầu được trả lại | Hồ sơ đã duyệt và kết quả phân ca giữ nguyên; nhân viên thấy kết quả xử lý. Nếu trả lại, hiển thị lý do. |
| Người khác mở tệp hoặc yêu cầu ngoài quyền | Từ chối cả khi truy cập URL trực tiếp; không lộ dữ liệu cá nhân qua trang chủ hoặc bộ đếm. |
| Quản lý xóa ca trống hoặc ca có hai người | Màn xác nhận phản ánh đúng dữ liệu; quay lại giữ nguyên; xác nhận xóa hết ca và các phân công trong một giao dịch. |
| Có người vừa sửa danh sách hoặc công bố ca; hoặc gỡ người thứ hai thất bại | Dừng xóa, hiển thị nguyên nhân và giữ toàn bộ dữ liệu; quản lý chi nhánh khác không xóa được bằng POST. |
| Ba vai trò mở trang đầu trên hai cỡ màn hình | Đúng nội dung ưu tiên, đọc được trạng thái và đến đúng việc từ nút trên thẻ; lịch tuần vẫn truy cập được. |

Chạy `manage.py check`, `manage.py makemigrations --check --dry-run`, `manage.py showmigrations lichca`, `manage.py test lichca` bằng Python của `.venv` và `git diff --check`. Thử migration trên SQL Server có dữ liệu cũ. Ghi phiên bản, số test thực chạy, kết quả sau tải lại, ảnh giao diện và điểm còn chưa xác minh. Dùng các bộ `test_profiles`, `test_profile_conflicts`, `test_assignments`, `test_publication`, `test_dashboard`, `test_schedule_ux` làm mốc hồi quy. Cập nhật tài liệu yêu cầu, thiết kế và nghiệm thu liên quan theo kết quả thực tế.

## Trạng thái bàn giao

Người dùng đã duyệt toàn bộ kế hoạch ngày 03/12/2026. Bản này là bản chốt để gửi cho một AI khác triển khai. Các quyết định nghiệp vụ ở mục 1–3 là cơ sở nghiệm thu. AI được chọn chi tiết kỹ thuật trong phạm vi kế hoạch, đối chiếu lại mã hiện tại và ghi rõ các quyết định khi bàn giao.

### Kết quả triển khai ngày 03/12/2026

Đã triển khai bốn đợt trong working tree trên HEAD `dcb5c17`; **chưa commit/push** bản sửa. Lượt chốt 20:04–20:10 ngày 03/12 đạt **227/227 kiểm Django** (35 bài mới), **7/7 import SQL**, `check`/`makemigrations --check`/`showmigrations`/`pip check` đạt. [Manifest mã và log](../PHOI_HOP_AI/hiep/bang_chung/20261203-200402-9edf7e/ket_qua.json) đã qua `--verify`; [18 ảnh UI](../PHOI_HOP_AI/hiep/bang_chung/20261203-ho-so-ca-nhap-ui/) có ghi kích thước và giới hạn ảnh dài. Kịch bản T16/T17 và kết quả chi tiết ở [nghiệm thu](04_NGHIEM_THU.md#kết-quả-bổ-sung-ngày-03122026); thay đổi kỹ thuật và điểm chưa kiểm ở [báo cáo tích hợp](19_TICH_HOP_MAIN.md#bổ-sung-hồ-sơ-tự-khai-và-xóa-ca-nháp-ngày-03122026).

**Quyết định kỹ thuật đã chọn trong phạm vi kế hoạch.**

- Dùng bảng riêng `EvidenceSubmission` theo đề xuất; yêu cầu chưa duyệt không lẫn với minh chứng đã xác minh. Duyệt mới tạo `Evidence`.
- Liên hệ nhân viên dùng `Employee.phone`/`contact_email`, không dùng `User.email`; nhân viên không sửa mã, chi nhánh, trạng thái hoạt động hay trường do HR quản lý.
- Tệp dùng `PrivateEvidenceStorage` ngoài `STATIC`/`MEDIA`, không có URL công khai; giới hạn 5 MB, kiểm đuôi/chữ ký và quyền tải.
- Xóa ca nháp dùng token trạng thái gồm ca, phân công và sự kiện; khóa `ScheduleGate`; giữ ca đã công bố/có lịch sử bảo vệ.
- Một người duyệt là đủ; hai người duyệt đồng thời chỉ tạo một `Evidence`; trả lại bắt buộc lý do.

**Chưa xác minh.** Chung pull/migrate/chạy 227 bài và UI trên máy riêng; điện thoại vật lý, trình đọc màn hình và zoom 200%. Một số ảnh dài bị hụt mép 16 px; không dùng làm bằng chứng toàn trang không tràn ngang. Các lựa chọn một người duyệt/tệp tùy chọn đã được người dùng chốt; nghiệm thu chính thức vẫn cần biên bản riêng. Giới hạn tệp 5 MB và JPG/PNG/PDF là quyết định kỹ thuật trong phạm vi kế hoạch.

## Chỉ dẫn cho AI nhận bàn giao

Thực hiện đủ bốn đợt theo thứ tự và kiểm tra kết quả qua các điểm vào thật của ứng dụng. Đọc hướng dẫn repo và các thay đổi đang có trước khi sửa. Với phối hợp hai máy, đọc tài liệu `PHOI_HOP_AI` theo hướng dẫn repo và ghi bằng chứng đúng máy thực hiện.

Khi hoàn thành, bàn giao danh sách file đã đổi, migration và lệnh cần chạy, kết quả các kịch bản nghiệm thu, số test thực chạy, ảnh giao diện theo vai trò trên máy tính và điện thoại, cùng các điểm còn chưa xác minh. Báo cáo riêng quyết định kỹ thuật đã chọn và mọi sai khác cần thiết so với kế hoạch. Chỉ ghi hoàn thành phần đã có bằng chứng chạy thành công.
