# Tiếp nhận câu trả lời pháp lý và cập nhật M1–M3

**Ngày 27/11/2026 · Nhóm N01 · Bản cập nhật kỹ thuật 0.5**

Người dùng cung cấp [nội dung trả lời](phan_hoi_phap_ly_20261127.txt) cho phần pháp luật Đức của Q1–Q3, Q5 và Q6. Tệp không cung cấp danh tính người trả lời, cuộc họp hoặc xác nhận của người hướng dẫn/doanh nghiệp về quy trình nội bộ. Đã đối chiếu các điều luật dưới đây; ghi nhận đây là đầu vào để sửa ứng dụng và hồ sơ M2. Trạng thái duyệt M1–M3 cần minh chứng riêng.

## Cách xử lý các câu trả lời

| Mục | Căn cứ đã đối chiếu | Thay đổi trong bản 0.5 |
|---|---|---|
| Q1 · IfSG ban đầu | Chứng nhận phải không quá 3 tháng tại lần đầu thực hiện công việc thuộc §42, do Gesundheitsamt hoặc bác sĩ được ủy quyền cấp. Không dùng chứng nhận cấp sau để cho phép ca trước đó. [IfSG §43(1)](https://www.gesetze-im-internet.de/ifsg/__43.html) | Ghi riêng ngày làm thực phẩm lần đầu, loại/tên đơn vị cấp; kiểm 3 tháng lịch, ngày cấp và ngày hiệu lực. Ngày này có thể thuộc nơi làm việc trước, không tự lấy `started_on`. Chứng nhận cũ vẫn dùng được khi mốc lần đầu đạt điều kiện; các điều kiện khác vẫn phải đạt. |
| Q1 · Hướng dẫn lại | Chủ sử dụng tổ chức sau khi bắt đầu công việc và lặp lại mỗi hai năm; có hồ sơ tham gia, lưu chứng nhận và bản ghi mới nhất tại cơ sở. [IfSG §43(4)–(5)](https://www.gesetze-im-internet.de/ifsg/__43.html) | Kiểm nguồn tổ chức và cờ đã đối chiếu hồ sơ tham gia. Hạn kiểm không vượt quá 24 tháng lịch từ ngày hướng dẫn, dù người nhập ghi hạn xa hơn. Đây là kiểm dữ liệu đã được người có trách nhiệm xác minh; phần mềm không tự xác thực chứng từ. |
| Q1 · LMHV | Công việc với thực phẩm dễ hỏng cần kiến thức phù hợp; có quy định về đào tạo nghề tương ứng và công việc chỉ liên quan thực phẩm đóng gói. Không ấn định chu kỳ 24 tháng tại điều này. [LMHV §4](https://www.gesetze-im-internet.de/lmhv_2007/__4.html) | Thêm loại `LMHV_SCHULUNG`, không bắt nhập hạn cố định. Bộ mẫu BEP có minh chứng riêng. `GIAY_BEP` vẫn là giấy nội bộ hư cấu; không gọi đó là giấy bắt buộc theo luật Đức. Cần nghiệp vụ lập danh mục theo hoạt động thực tế của từng vị trí. |
| Q2 · Giờ làm | Chuẩn 8 giờ, tối đa 10 giờ khi có cân bằng trong 6 tháng lịch/24 tuần. Người làm đêm có kỳ cân bằng khác. [ArbZG §3](https://www.gesetze-im-internet.de/arbzg/__3.html), [§6](https://www.gesetze-im-internet.de/arbzg/__6.html) | Giữ trần M3 là 480 phút; cộng các ca ở mọi chi nhánh trong cửa sổ 24 giờ từ đầu từng ca liên quan. Bỏ cách chỉ cộng theo ngày lịch. Đây là giới hạn mô phỏng thận trọng, có thể chặn lịch mà một cơ chế pháp lý đầy đủ cho phép; không tự mở 10 giờ hoặc xác nhận bình quân. |
| Q2 · Nghỉ nội ca | Trên 6 đến 9 giờ làm cần 30 phút nghỉ; trên 9 giờ cần 45 phút; từng đoạn nghỉ ít nhất 15 phút, không làm liên tục quá 6 giờ. [ArbZG §4](https://www.gesetze-im-internet.de/arbzg/__4.html) | Kiểm tổng nghỉ, vị trí nghỉ và từng đoạn làm liên tục; thời lượng theo UTC. M3 hỗ trợ một khoảng nghỉ được lập trước trong mỗi ca. Ca nháp trống có thể lưu để chỉnh tiếp; phân người và công bố đều bị chặn nếu nghỉ không đạt. |
| Q2 · Nghỉ giữa ca | Chuẩn 11 giờ; ngành nhà hàng có thể giảm còn 10 giờ nếu từng lần giảm được bù bằng một lần nghỉ ít nhất 12 giờ trong kỳ quy định. [ArbZG §5](https://www.gesetze-im-internet.de/arbzg/__5.html) | Giữ 660 phút ở M3 vì chưa có hồ sơ quản lý bù. Ca trước kết thúc 22:00 thì 08:59 bị chặn, 09:00 đạt nếu không vướng điều kiện khác. |
| Q3 · Chủ nhật | §11 quy định ít nhất 15 Chủ nhật nghỉ/năm và nghỉ bù; §12 cho phép ngoại lệ theo thỏa ước phù hợp. [ArbZG §11](https://www.gesetze-im-internet.de/arbzg/__11.html), [§12](https://www.gesetze-im-internet.de/arbzg/__12.html) | Giữ phép kiểm quỹ 15 Chủ nhật với bộ mẫu đủ năm. Câu trả lời nói tính tỷ lệ khi vào làm giữa năm, nhưng các điều đã đối chiếu chưa chỉ ra công thức và cách làm tròn. Với năm vào làm sau 01/01, trả `NEED_DATA` để rà soát; không tự chia 15 theo tháng hoặc tự coi ngày trước khi vào làm là nghỉ. |
| Q5 · Mất điều kiện khi đổi | Việc hoán đổi không loại bỏ nghĩa vụ kiểm điều kiện hồ sơ, giờ làm và nghỉ. | Các quy tắc mới nằm trong `evaluate_assignment`, dùng chung cho phân công, sửa ca và công bố. Luồng gửi/duyệt đổi ca vẫn thuộc M4, chưa được triển khai trọn luồng trong M3. |
| Q6 · Dữ liệu tối thiểu | Chỉ xử lý dữ liệu cần thiết cho mục đích và quan hệ lao động. [DSGVO Art.5(1)(c)](https://eur-lex.europa.eu/eli/reg/2016/679), [BDSG §26](https://www.gesetze-im-internet.de/bdsg_2018/__26.html) | Quản lý ngoài chi nhánh chủ quản chỉ nhận trạng thái chưa đạt/cần bổ sung và đầu mối liên hệ. Ẩn loại minh chứng, ngày hạn, nguồn và dữ kiện hồ sơ trong lỗi phân công, sửa ca, công bố và cảnh báo ca đã công bố. |

Khung 24 giờ không đồng nghĩa với mốc 00:00. Hướng dẫn của NRW cũng có cách xử lý khi đã có đủ nghỉ tối thiểu trước lúc bắt đầu lại; do đó không gọi giới hạn cửa sổ 24 giờ của M3 là toàn bộ cách áp dụng ArbZG. [Hướng dẫn thực hiện ArbZG của NRW](https://www.komnet.nrw.de/KomNet/files/29129/requ/durchfuehrung_arbzg_2013.pdf)

## Thay đổi dữ liệu và cách nâng cấp

Migration `0003_ifsg_verification` chỉ thêm trường: `Employee.first_food_activity_on`, `Evidence.issuer_kind`, `issuer_name`, `participation_documented`. Dữ liệu cũ giữ nguyên, các trường mới để chưa biết/chưa xác minh. Các trường mới cũng được đưa vào trạng thái biểu mẫu có chữ ký để ngăn form cũ ghi đè lần xác minh mới.

Với dữ liệu đang sử dụng, chạy migration rồi đối chiếu chứng từ qua **Nhân sự → Sửa hồ sơ / Sửa minh chứng**. Thiếu căn cứ thì giữ trống; `NEED_DATA` sẽ chặn phân công/công bố liên quan. Mã chứng từ và người xác minh không thay thế việc lưu bản chứng nhận, hồ sơ tham gia tại cơ sở. Ngày cấp IfSG trong ứng dụng là ngày chứng nhận/hướng dẫn đã ghi nhận, không phải ngày người quản lý nhập dữ liệu.

Với bộ demo mới, các trường được điền bằng dữ kiện **hư cấu có ghi rõ nguồn mẫu**. Bộ cơ bản có 19 minh chứng, bộ đầy đủ có 49 minh chứng; số nhân viên, chi nhánh, ca và lịch nền không đổi. Lệnh seed vẫn đối chiếu nghiêm ngặt, báo xung đột và rollback nếu database cũ khác mẫu mới. Dùng database mới khi muốn diễn lại từ đầu; không chạy seed để ghi đè dữ liệu đang dùng.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py showmigrations lichca
```

## Những nội dung chưa được kết luận

- M1: minh chứng đóng góp cá nhân và kết quả từ máy Chung còn cần chính người thực hiện cung cấp.
- M2: đã nhận phần trả lời pháp lý; quyết định Q4, danh mục theo vị trí, người xác minh, nguồn lịch ngoài ứng dụng, cách xử lý thiếu dữ liệu và xác nhận phạm vi của người hướng dẫn/doanh nghiệp còn mở.
- M3: chỉ xét người trưởng thành trong dữ liệu ứng dụng. Chưa có lịch làm thực tế ở các chủ sử dụng khác, nhiều khoảng nghỉ/ca gãy, quản lý bình quân 10 giờ, phân loại người làm đêm, bù nghỉ rút ngắn, nghỉ bù Chủ nhật/lễ và lịch ngày lễ theo bang. Phép kiểm quỹ Chủ nhật chưa chứng minh đã bố trí ngày nghỉ bù. Không coi trạng thái `OK` là xác nhận đáp ứng toàn bộ pháp luật lao động Đức.
- Dữ liệu ngày chưa chứng minh thứ tự tập huấn và bắt đầu ca trong cùng một ngày. Người xác minh phải kiểm chứng việc tập huấn/chứng nhận có trước lúc làm; cần thêm dữ liệu giờ nếu muốn tự động kiểm thứ tự đó.
- Biên bản và báo cáo trước ngày 27/11 là kết quả của phiên bản tại thời điểm ghi. Phần thay đổi quy tắc mới áp dụng theo tài liệu này và các Markdown hiện hành.

## Kiểm tra và bàn giao

Kết quả ngày 27/11 trên SQL Server local của Hiệp, ở bản làm việc 0.5 dựa trên commit `e98bcb7` và các thay đổi chưa commit:

| Phần kiểm | Kết quả thực tế |
|---|---|
| Toàn bộ Django `manage.py test lichca --noinput` | **136/136 đạt**, gồm giao dịch đồng thời và các ca mới về IfSG, LMHV, nghỉ nội ca, cửa sổ 24 giờ, biểu mẫu cũ và quyền liên chi nhánh. |
| Bộ cài SQL `scripts/verify_sql_import.py` | **7/7 đạt**: schema/bộ mẫu mới, migration khớp, nạp lặp, bù hàng mẫu thiếu, rollback xung đột, phát hiện ràng buộc bị vô hiệu, nâng từ bộ cơ bản giữ tài khoản local. Database thử đã được dọn bởi script. |
| Schema và thư viện | `check` không có lỗi; migration `0003` đã áp dụng trên database local; `makemigrations --check --dry-run` không phát sinh thay đổi; `pip check` đạt. |
| Luồng giao diện trên bộ mẫu mới | Django test client bật CSRF và đăng nhập bằng mật khẩu: chặn NV02/NV03 và giữ 0/2; NV01/NV05 lưu sau tải lại; công bố; nhân viên thấy CA01; CN02 bị chặn đọc ca/hồ sơ CN01; hồ sơ hiện mốc/nguồn/LMHV. **6 nhóm kiểm đạt** trên `DT05_M3_PhapLy_20261127`. Đây là kiểm web qua test client, không phải kết quả trình duyệt thật hoặc máy Chung. |
| Trạng thái demo sau kiểm | CA01 trở về **Nháp, 0/2**. Bộ đầy đủ có 49 minh chứng và 520 hàng lịch nền. Nạp lần hai tạo **0 bản ghi**, kiểm bộ mẫu đạt. Cấu hình và mật khẩu mẫu giữ riêng trên máy Hiệp. |
| Tài liệu | Đặc tả Markdown, Word và PDF cùng bản **0.5**. PDF xuất từ Microsoft Word, kiểm trực quan đủ **6 trang**, không có trang trắng hoặc mục lẻ. Đường dẫn nội bộ được kiểm lại trước khi xuất thư mục bàn giao. |

Các ca mới nằm trong [bộ kiểm quy tắc pháp lý](../lichca/test_legal_rules.py), bổ sung cho T02/T03/T05/T06/T07/T11/T12/T13. Không suy ra đã kiểm trên máy Chung từ kết quả chạy tại máy Hiệp. Các kiểm tra UI trước phiên này vẫn gắn với phiên bản cũ, không dùng làm bằng chứng trình duyệt của 0.5.

### Mở bộ demo 0.5 đã chuẩn bị trên máy Hiệp

```powershell
$env:DT05_ENV_FILE = '.env.m1-m3-legal-20261127'
.\start_server.cmd -Address '127.0.0.1:8018'
```

Tài khoản mẫu local nằm tại `.local/m1-m3-legal-20261127/tai-khoan-local.txt`. Không đưa cấu hình và mật khẩu này vào gói nguồn. Trên máy Chung, dùng hướng dẫn Windows để tạo cấu hình/database và đặt mật khẩu của máy mình. Bản nguồn bàn giao mới nằm tại `.local/DT05-M1-M3-0.5-20261127`, có `BAN_GIAO.json` để hai người so cùng bản; thư mục được xuất từ bản làm việc, chưa phải bằng chứng đã commit hoặc push.

## Việc tiếp theo của hai thành viên

**Hiệp** bàn giao bản 0.5, các thay đổi quy tắc và kết quả SQL Server. **Chung** dùng [hướng dẫn Windows](15_HUONG_DAN_KIEM_THU_WINDOWS.md) để tạo database mới, ghi phiên bản và minh chứng trên máy mình. Đầu vào gồm cùng bản mã, SQL Server local, Python 3.13 và ODBC 17/18. Thao tác cuối buổi: chặn NV02/NV03, xếp NV01 và NV05 vào CA01, công bố, đăng nhập `demo_nv01` để thấy đúng lịch. Sau đó thử chứng nhận cấp sau ngày ca và ca trên 6 giờ thiếu nghỉ, kiểm rằng thất bại không ghi phân công.
