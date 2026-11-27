# Rà soát M1 đến M3 của đề tài DT05

**Nhóm N01 · Nguyễn Hữu Hiệp và Lê Thành Chung · 26/11/2026**

## Trạng thái sau khắc phục ngày 26/11

Sáu phát hiện kỹ thuật trong báo cáo đã có xử lý và kiểm thử hồi quy tại [báo cáo hoàn thiện M1–M3](12_HOAN_THIEN_M1_M3.md). Lượt cuối ngày 27/11 đạt **99/99 kiểm thử SQL Server** và **7/7 kiểm import**. Báo cáo gốc bên dưới giữ lại thao tác tái hiện và bối cảnh tại lúc rà; không dùng các mô tả lỗi đó làm trạng thái hiện hành.

Các quyết định ngày cấp hồi tố, cách tính năm vào làm, ngưỡng nghiệp vụ, xác nhận M1/M2 và minh chứng trên máy Chung còn chờ người có thẩm quyền. Lượt sửa không gửi cho người hướng dẫn hoặc cập nhật bảng chương trình. Bản mã và hồ sơ được đưa lên GitHub theo yêu cầu bàn giao sau kiểm thử.

Luồng CA01 đã chạy được trên máy Hiệp, từ chặn người thiếu điều kiện đến công bố và xem lịch cá nhân. Trước buổi giữa kỳ ngày 27/11, nhóm cần bàn giao đúng phiên bản cho Chung, bổ sung minh chứng từng người và làm rõ các phát hiện dưới đây. Hai tình huống ảnh hưởng trực tiếp đến lịch là công bố ca trước ngày nhân viên vào làm và mất thay đổi khi hai phiên cùng sửa một ca.

## M1 đến M3 trên bảng chương trình

| Mốc | Kết quả đối chiếu ngày 26/11 | Việc còn thiếu để xác nhận |
|---|---|---|
| **M1 · hạn 11/11** | Bảng Tiến độ ghi **Chưa bắt đầu**. N01 đã có đề tài, repo và nhật ký của cả hai thành viên. Trong 6 dòng nhật ký, Hiệp có 3, Chung có 3. Chỉ 1 dòng có nội dung ở cột *Kết quả / sản phẩm*. Cả 6 dòng còn trống cột nhận xét của người hướng dẫn. | Hai bạn đối chiếu bài đầu vào theo vai trò, tài khoản Git, kết quả cài máy và sản phẩm thực tế của từng người. Gắn minh chứng vào đúng buổi, xin người hướng dẫn xác nhận cách bổ sung và cập nhật mốc. |
| **M2 · hạn 18/11** | Bảng ghi **Chưa bắt đầu**. Bản 0.3 có sơ đồ, dữ liệu mẫu, đặc tả và đề xuất phạm vi. Phiếu trao đổi còn trống ngày họp, lần gửi, phản hồi Q1–Q6 và kết luận của hai bên. Hai ô người hướng dẫn và phụ trách nghiệp vụ trong đăng ký N01 còn trống. | Chung ghi nhận cuộc trao đổi và phiên bản thực tế đã gửi. Hiệp mang các ví dụ về ngày vào làm, giấy tờ, nghỉ nội ca và Chủ nhật. Người phụ trách nghiệp vụ xác nhận quy trình, người hướng dẫn xác nhận phạm vi và tiêu chí trên cùng phiên bản. |
| **M3 · hạn 27/11** | Bảng ghi **Chưa bắt đầu**. Luồng chính có kết quả kiểm thử và ảnh trên máy Hiệp. Hồ sơ tổng duyệt ghi rõ môi trường Python thứ hai cũng chạy trên máy Hiệp. | M3 yêu cầu chạy chức năng chính và đánh giá riêng từng sinh viên. Chung cần minh chứng cho phần mình trình diễn. Chạy lại trên máy Chung là mục tiêu tổng duyệt nội bộ ngày 26/11 và là bằng chứng cho CL04 ở M5. |

Chỉ người hướng dẫn cập nhật trạng thái chính thức. Các dòng nhật ký và số kiểm thử là bằng chứng để nhóm mang đối chiếu. [Tiến độ của N01](https://docs.google.com/spreadsheets/d/1NY6msgE6lJuXRuEuBP4bVPVmSU7FKnFBtdhE9q2dKEU/edit?gid=197611547#gid=197611547&range=A3:E5) · [Nhật ký buổi làm](https://docs.google.com/spreadsheets/d/1NY6msgE6lJuXRuEuBP4bVPVmSU7FKnFBtdhE9q2dKEU/edit?gid=124059716#gid=124059716) · [Tiêu chí M1–M3](https://docs.google.com/spreadsheets/d/1NY6msgE6lJuXRuEuBP4bVPVmSU7FKnFBtdhE9q2dKEU/edit?gid=634100402#gid=634100402&range=A7:F9) · [Phiếu xác nhận M2](05_XAC_NHAN_M2.md) · [Bàn giao M3](10_BAN_GIAO_M3.md)

## Bản trên GitHub và bản dùng tổng duyệt

**Ưu tiên trước khi Chung lấy mã.** Nhánh `main` trên GitHub và HEAD tại máy cùng trỏ tới `0c6e5cb`. Khi bắt đầu rà, thư mục làm việc có 53 tệp đã sửa và 18 tệp mới ngoài commit. Riêng phiếu phạm vi M2, hồ sơ bàn giao M3, 11 ảnh và tệp kiểm thử Admin đều chưa có trong cây của commit này. Con số 79/79 bên dưới thuộc bản làm việc trên máy Hiệp. [Commit trên GitHub](https://github.com/hn69969669/TTCN_DT05_HoSoNV-SXepCa/commit/0c6e5cb2d4ba3fa777f746e81ae973f482bba2f8) · [Phiên bản ghi trong bàn giao](10_BAN_GIAO_M3.md)

Chênh lệch này còn ảnh hưởng cấu hình máy. Hướng dẫn cho Chung đặt `DT05_ENV_FILE=.env.m3-chung`. Ở commit trên GitHub, script cài đặt ghi thẳng vào `.env` và Django cũng đọc `.env`. Làm theo hướng dẫn mới với mã cũ có thể đổi cấu hình mặc định của Chung. Có thể xác nhận đã khắc phục khi Chung lấy mới đúng commit bàn giao, mở được tài liệu và ảnh, dùng được tệp cấu hình riêng và chạy được bộ kiểm thử ghi trong bàn giao. [Hướng dẫn hai máy](06_BUOC_TIEP_THEO.md) · [Script ở commit trên GitHub](https://github.com/hn69969669/TTCN_DT05_HoSoNV-SXepCa/blob/0c6e5cb2d4ba3fa777f746e81ae973f482bba2f8/scripts/setup_database.py) · [Cách đọc cấu hình trong bản làm việc](../config/settings.py#L20)

## Các vấn đề đã tái hiện trên SQL Server

### 1. Ca trước ngày vào làm vẫn được công bố

**Ưu tiên cao · YC02, YC03, YC09, Q1.** Trên form hồ sơ, đổi ngày vào làm của NV01 thành **24/11/2026**, giữ trạng thái hoạt động và minh chứng hợp lệ. Thêm NV01 và NV05 vào CA01 ngày **23/11/2026**, rồi công bố. Đọc lại từ SQL Server cho kết quả **PUBLISHED, 2/2**, gồm cả NV01. Dịch vụ xét trạng thái và minh chứng nhưng bỏ qua `Employee.started_on`. Đề xuất so ngày làm thực tế đầu tiên của ca theo giờ Berlin với ngày vào làm. Thử hai biên trước ngày vào làm và đúng ngày vào làm, cả khi phân mới lẫn khi hồ sơ thay đổi giữa lúc xếp và lúc công bố. [Quy tắc phân công](../lichca/services.py#L235) · [Kiểm lại khi công bố](../lichca/services.py#L465)

Một trường hợp riêng cần nghiệp vụ quyết định tại Q1. Với NV02, giấy mới có ngày cấp **24/11**, hiệu lực ghi từ **20/11** vẫn đủ để xếp vào CA01 ngày **23/11**. Form và dịch vụ đang dựa vào khoảng hiệu lực. Cần xác định loại nào cho phép hồi tố và căn cứ xác minh trước khi bổ sung ràng buộc ngày cấp. [Kiểm ngày của minh chứng](../lichca/models.py#L142) · [Cách chọn giấy cho ca](../lichca/services.py#L88)

### 2. Hai phiên cùng sửa ca làm mất thay đổi đã lưu

**Ưu tiên cao · YC05, CL02.** Hai phiên cùng mở form sửa CA01 ở nhu cầu **2**. Phiên A tăng lên **3** và lưu. Phiên B chỉ đổi giờ kết thúc thành **17:00** trên form đang mở rồi lưu. Cả hai lượt đều thành công. SQL Server giữ giờ mới nhưng nhu cầu quay về **2**. Khóa `ScheduleGate` tuần tự hóa hai lần ghi, còn form B vẫn mang giá trị cũ. Đề xuất so phiên bản dữ liệu người dùng đã mở với phiên bản hiện tại dưới khóa. Khi có xung đột, báo trường đã đổi để người dùng xem lại. Ca kiểm cần giữ được mức **3** sau lượt gửi form cũ. [View sửa ca](../lichca/views.py#L105) · [Dịch vụ ghi ca](../lichca/services.py#L367)

### 3. Dữ liệu đúng kịch bản T07 có thể chặn lần mở web kế tiếp

**Ưu tiên cao · YC08, T07, CL04.** Trong database thử, làm theo lượt hai của T07 và đổi lịch nền NV01 ngày **04/01/2026** từ làm sang nghỉ. CA04 lưu thành **1/1**. Chạy lại bước nạp với đúng các tùy chọn mà `runserver` dùng thì gặp lỗi `worked_elsewhere differs from the sample`. Ở lượt độc lập, khóa đăng nhập tài khoản mẫu `demo_nv02` cũng làm bước này dừng do `is_active differs`. Cả hai lỗi xảy ra trước lúc web nhận yêu cầu. [Kịch bản T07](04_NGHIEM_THU.md) · [Đường khởi động](../scripts/server_startup.py#L22) · [Đối chiếu từng hàng mẫu](../lichca/demo_dataset.py#L250)

Đề xuất giữ phép kiểm nghiêm ngặt trong lệnh nhập hoặc phục hồi mẫu và cho phép khởi động lại trên dữ liệu nghiệp vụ đã thay đổi hợp lệ. Kiểm lại bằng việc mở web lần thứ hai, đọc CA04 ở **1/1**, đọc lịch nền vừa cập nhật và xác nhận tài khoản đã khóa vẫn bị khóa.

### 4. Hồ sơ mới có thể được xếp ca nhưng chủ hồ sơ chưa có đường xem lịch

**Ưu tiên cao khi dùng người ngoài bộ mẫu · YC01, YC02, YC09, T08.** Tạo một hồ sơ mới, bổ sung minh chứng, xếp vào CA01 và công bố. Tạo một tài khoản Django cùng mã nhân viên. Trường `Employee.user` vẫn trống. Phiên kiểm thử đã xác thực của tài khoản đó mở **Lịch của tôi** nhận **404**. Form hồ sơ thiếu thao tác gắn tài khoản. Admin chỉ đọc các bảng nghiệp vụ, còn tài khoản mẫu được gắn sẵn lúc nạp. Tương tự, quyền quản lý chi nhánh cần quan hệ `ManagerBranch`. [Form hồ sơ](../lichca/forms.py#L16) · [Tra lịch theo tài khoản](../lichca/views.py#L201) · [Quyền Admin](../lichca/admin.py#L30) · [Phạm vi quản lý](../lichca/access.py#L4)

Hiệp và Chung cần thống nhất một thao tác dành cho quản trị kỹ thuật để gắn đúng tài khoản với hồ sơ hoặc chi nhánh, qua màn hình hay lệnh quản trị có kiểm quyền. Kiểm từ một tài khoản và hồ sơ vừa tạo đến khi người đó thấy CA01 sau công bố. Đồng thời thử một tài khoản khác để kiểm ranh giới lịch cá nhân.

### 5. Nhân viên mới bị chặn ở Chủ nhật và thiếu cách bổ sung lịch nền

**Ưu tiên trước khi mở rộng dùng dữ liệu mới · YC08, CL05, Q3.** Một hồ sơ vào làm **01/11/2026**, đủ giấy và được nhận ca ở CN01, thử vào CA04 ngày **29/11** nhận `SUNDAY_DATA_MISSING`. Hệ thống yêu cầu **52 Chủ nhật**, ngày đầu thiếu là **04/01**, trong khi hồ sơ mới có **0** dòng lịch nền. Việc chặn thiếu dữ liệu đúng với T07. Vướng mắc là người nhận thông báo chưa có thao tác trong ứng dụng để bổ sung và cũng chưa có quyết định cho phần năm trước ngày vào làm. [Cách đếm cả năm](../lichca/services.py#L191) · [Các màn hình hiện có](../lichca/urls.py) · [Câu hỏi Q3](05_XAC_NHAN_M2.md)

Đề nghị nghiệp vụ xác định người cung cấp dữ liệu và cách xử lý năm vào làm. Hiệp chuẩn bị một đường nhập có kiểm ngày Chủ nhật và chống trùng, Chung chỉ nơi bổ sung dữ liệu ngay trong thông báo. Kiểm cả kỳ còn thiếu và kỳ đã đủ thông tin.

### 6. Ca qua thời điểm lùi đồng hồ hiển thị như kết thúc trước lúc bắt đầu

**Ưu tiên trung bình · YC05, YC07, CL05.** Một ca hợp lệ ngày **25/10/2026** bắt đầu **02:45 UTC+02**, kết thúc **02:15 UTC+01**, kéo dài **30 phút**. Màn hình chi tiết hiển thị **02:45 → 02:15**. Lịch chi nhánh và lịch cá nhân cũng dùng định dạng thiếu độ lệch UTC. Khi giờ địa phương lặp, hiển thị độ lệch ở cả hai đầu mút. Ca thử đạt khi nhân viên nhận ra đúng thứ tự thời gian và thời lượng. [Chi tiết ca](../lichca/templates/lichca/shift_detail.html#L20) · [Lịch chi nhánh](../lichca/templates/lichca/shift_list.html#L38) · [Lịch cá nhân](../lichca/templates/lichca/personal_schedule.html#L40)

## Điểm cần chỉnh trong đặc tả và minh chứng

| Nội dung | Chênh lệch và cải tiến đề xuất |
|---|---|
| **Quyền quản trị và sửa ca nháp** | Đặc tả rút gọn mô tả gán phạm vi, cấu hình danh mục và sửa vị trí ca nháp đã có người. Bản M3 chỉ cho tra cứu bảng nghiệp vụ trong Admin. Form sửa ca chỉ nhận giờ, khoảng nghỉ và nhu cầu. Ghi rõ chức năng đã có, cách thực hiện và mốc của phần còn đề xuất trong Markdown, Word, PDF và sơ đồ. [Đặc tả rút gọn](08_DAC_TA_YEU_CAU_RUT_GON.md) · [Các trường sửa ca](../lichca/models.py#L12) · [Hình 1](diagram_bao_cao/01_use_case_tong_quan.puml) |
| **Hợp đồng cho bước sau M3** | Thiết kế và Hình 10 mô tả `evaluate_assignment` nhận lịch dự kiến và ngày đánh giá. Hàm hiện đọc lịch hiện hành trong DB, nhận thêm `previous_work_days`. Trước khi nối YC10–YC11, Hiệp và Chung cần thống nhất cách đưa cả hai thay đổi vào cùng lịch dự kiến. T09, T10, T14B/C và T15 thuộc M4. [Hợp đồng thiết kế](03_THIET_KE.md) · [Hàm hiện tại](../lichca/services.py#L235) · [Hình 10](diagram_bao_cao/10_hoat_dong_kiem_tra_quy_dinh.puml) |
| **Độ phủ theo vị trí** | Mẫu có **5 vị trí nhưng 15/15 ca đều là BEP**. Đã thử thêm một ca PHUC_VU trên DB riêng. NV01 bị chặn vì thiếu AN_TOAN_LD và DAO_TAO_PCCC, ca giữ **0/1**. Bổ sung hai minh chứng thì lưu thành **1/1**. Đưa ví dụ này vào minh chứng YC03–YC05 để người xem thấy điều kiện thay đổi theo vị trí. [Mẫu cơ bản](du_lieu_mau.json) · [Mẫu mở rộng](du_lieu_mau_mo_rong.json) |
| **Ngưỡng mô phỏng và quy định của Đức** | Tài liệu đã ghi 480 phút, 660 phút và 15 Chủ nhật là giả định demo. Q2 còn mở việc kiểm thời lượng nghỉ nội ca. Dịch vụ hiện trừ thời gian nghỉ đã nhập, còn §4 ArbZG có điều kiện riêng cho nghỉ trong giờ làm. Q1 cần xác định ai kiểm chứng nhận ban đầu và việc hướng dẫn lại theo §43 IfSG. Khi trình diễn, gắn mỗi trường hợp với quy tắc thực sự được kiểm và phần người duyệt cần quyết định. [Phiếu Q1–Q3](05_XAC_NHAN_M2.md) · [ArbZG, §4–5](https://www.gesetze-im-internet.de/arbzg/BJNR117100994.html) · [IfSG, §43](https://www.gesetze-im-internet.de/ifsg/__43.html) |
| **Minh chứng cá nhân và hướng dẫn tiếp tục** | Ảnh trước/sau của T08 thể hiện lịch trống rồi xuất hiện CA01. Trên màn hình chưa có mã tài khoản để phân biệt hai phiên chỉ bằng ảnh. Khi Chung tự chạy, ghi tài khoản demo, tuần, mã phiên bản và kết quả của từng vai. Ở tài liệu bước tiếp theo, đánh dấu các phần còn hướng dẫn *tạo* trang đã hoàn thành thành lịch sử, để người đọc đến thẳng việc kiểm trên máy Chung. [Ảnh trước](minh_chung_m3/04-nv01-truoc-cong-bo.png) · [Ảnh sau](minh_chung_m3/07-nv01-sau-cong-bo.png) · [Hướng dẫn nhóm](06_BUOC_TIEP_THEO.md) |

## Kết quả kiểm tra ngày 26/11

| Phần đã kiểm | Kết quả quan sát được |
|---|---|
| Django và SQL Server | Python **3.13.5**, Django **5.2.19**, SQL Server **16.0.1000.6**. Bộ hiện có chạy **79/79 đạt**, gồm tranh chỗ cuối bằng hai phiên, kiểm lại trước công bố, lịch cá nhân và giới hạn chi nhánh. Hai migration đã áp dụng. `manage.py check`, `makemigrations --check --dry-run`, `pip check` và `git diff --check` đều đạt. |
| Nhập mẫu | Script kiểm SQL đạt **7/7** trên database tạm, gồm khởi tạo, nạp lại, bù dòng thiếu, giữ dòng riêng, phát hiện xung đột và kiểm hoàn tác. [Script kiểm](../scripts/verify_sql_import.py) |
| Đối chiếu bổ sung | Chạy **9 phép kiểm ngoài bộ của repo** trên database thử riêng. Bảy phép đầu ghi nhận hành vi biên nêu ở trên. Hai phép còn lại kiểm ca PHUC_VU và toàn bộ ca đã công bố trong mẫu đầy đủ. **11/11 ca công bố** đúng số người và từng phân công đạt bộ quy tắc hiện hành. |
| Tài liệu và hình | Đặc tả Word kết xuất lại bằng Microsoft Word ra **6 trang**. Nội dung và hình trang khớp PDF bàn giao khi đối chiếu cả 6 trang. Bản nguồn, Word và PDF đều có YC01–YC11, CL01–CL05, Q1–Q6 và T01–T15. Bộ sơ đồ có **14 trang A4**, đủ 14 bộ nguồn PlantUML/SVG/PNG. Đã đối chiếu 11 ảnh M3 và 185 liên kết nội bộ trong 18 tệp Markdown có trước báo cáo này. Các đích tệp và mục Markdown được kiểm đều tồn tại trong thư mục làm việc. |

## Thứ tự xử lý đề xuất cho Hiệp và Chung

1. **Trước buổi giữa kỳ**, Hiệp chuẩn bị một phiên bản bàn giao lấy được từ Git. Chung dùng đúng phiên bản, instance SQL Server của mình và database thử mới. Dấu hiệu cuối buổi là Chung tự chỉ ra NV02 bị chặn ở **0/2**, rồi đăng nhập bằng NV01 và thấy CA01 sau công bố **2/2**. Ghi phiên bản cùng minh chứng cá nhân cho T01, T02 và T08.
2. **Ở lượt sửa kỹ thuật đầu tiên**, Hiệp và Chung cùng xử lý ngày vào làm, ghi đè từ form cũ và việc mở lại web sau T07. Chạy lại đúng các tình huống đã tái hiện, sau đó chạy lại 79 kiểm thử hiện có.
3. **Khi đối chiếu M1/M2**, mỗi thành viên gắn sản phẩm thực tế với dòng nhật ký của mình. Chung ghi người trả lời, quyết định và phiên bản vào phiếu. Hiệp cập nhật quy tắc, dữ liệu và ca thử chịu ảnh hưởng. Hai bên chốt cách gắn tài khoản, nhập lịch nền và phạm vi được đánh giá trước khi mở rộng luồng đổi ca.
