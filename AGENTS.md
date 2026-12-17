# Hướng dẫn làm việc trong repo DT05

Áp dụng cho toàn bộ repo. Nhóm N01 (Nguyễn Hữu Hiệp và Lê Thành Chung) xây ứng dụng **Hồ sơ nhân viên và xếp ca** cho chi nhánh nhà hàng theo luật Đức. Giao tiếp với nhóm bằng tiếng Việt. Giữ tên model, hàm và mã lỗi theo thiết kế để hai người có thể tích hợp phần việc của nhau.

**Phân quyền hiện hành:** Từ migration `0018_consolidate_branch_management_roles`, dùng ba tác nhân nghiệp vụ: Nhân viên, Quản lý chi nhánh và Quản trị hệ thống nghiệp vụ. Quản trị kỹ thuật là tài khoản cài đặt riêng. Các mã HR và OPERATIONS đã gộp vào MANAGER trong đúng chi nhánh được giao. Những tham chiếu tới HR/OPERATIONS như vai trò tách riêng trong đặc tả hoặc bằng chứng cũ chỉ có giá trị lịch sử; không áp dụng lại cho quyền hiện hành. Xem [hướng dẫn sử dụng](HO_SO_DT05/23_HUONG_DAN_SU_DUNG.md).

## Quyết định nghiệp vụ đã chốt (KHÔNG hỏi lại)

Người dùng xác nhận áp dụng tài liệu 20 làm chuẩn mới trong cuộc trao đổi ngày 04/12/2026. Bản 248 kiểm thử và các báo cáo trước là mốc nền, không chứng minh phần mở rộng đã hoàn thành. Giữ mọi sửa lỗi trước đó. Các quyết định phạm vi đã được chấp thuận; chỉ ghi kết quả máy Chung hoặc nghiệm thu khi có bằng chứng thực tế. Đối chiếu luật bằng nguồn chính thức; ghi rõ lựa chọn kỹ thuật khi luật có nhiều phương án hoặc ngoại lệ.

Chủ dự án đã chốt 100% các nguyên tắc sau (chi tiết đầy đủ tại [Tri thức đã chốt](HO_SO_DT05/20_TRI_THUC_XAC_THUC_VA_CA_HOI_CON_MO.md)). Mọi phiên AI phải áp dụng trực tiếp, không hỏi lại người dùng hay người hướng dẫn:

1. **Google Sheet quản lý mốc:** Trạng thái 0% / trễ M1–M3 trên Sheet là do lỗi trang Sheet, không ảnh hưởng dự án — **bỏ qua hoàn toàn**, không nhắc lại.
2. **Phạm vi luật thời giờ làm việc (ArbZG & JArbSchG):** **Không giới hạn ở trần 8 h/11 h.** Mở rộng bao quát đầy đủ đúng luật Đức: tối đa 10 h/ngày kèm theo dõi bình quân 8 h trong 24 tuần/6 tháng (4 tuần/1 tháng với `Nachtarbeitnehmer`), nghỉ nội ca 30 phút (>6–9 h) / 45 phút (>9 h) từng đoạn ≥15 phút và không quá 6 h liên tục, nghỉ giữa ca 11 h kèm ngoại lệ nhà hàng 10 h bù 12 h trong 4 tuần, quỹ 15 Chủ nhật/năm (tỷ lệ làm tròn lên cho người vào giữa năm, hỗ trợ hạ xuống 10 theo `Tarifvertrag`), theo dõi ngày nghỉ bù `Ersatzruhetag` (2 tuần sau Chủ nhật, 8 tuần sau lễ, nối liền 35 h), lịch ngày lễ 16 bang, lao động vị thành niên `JArbSchG` (<18 tuổi) và khai báo giờ làm nhiều nơi (`Mehrfachbeschäftigung`).
3. **Danh mục giấy tờ mặc định:** Chỉ dùng đúng 3 loại theo luật và thực tế Đức (**IfSG § 43 ban đầu**, **IfSG § 43 nhắc lại 24 tháng**, **LMHV § 4**). **Bỏ giấy tờ nội bộ hư cấu (`GIAY_BEP`)** khỏi mặc định và cung cấp **mục tùy chọn riêng** để doanh nghiệp tự thêm nếu cần.
4. **Phân quyền & vận hành theo chuẩn thực tế Đức:** `HR` quản lý hồ sơ/xác minh chứng từ/lịch nền/khai báo giờ ngoài; `MANAGER` quản lý lịch, thay người và duyệt đổi ca trong chi nhánh mình (ẩn chi tiết hồ sơ khi nhận người từ chi nhánh khác theo DSGVO/BDSG); `OPERATIONS` điều phối liên chi nhánh và giữ thẩm quyền giảm định biên/hủy ca đã công bố (ghi lý do); đổi ca qua 2 bước `WAITING_PARTNER` → `PENDING` → `APPROVED` trong cùng chi nhánh, hỗ trợ mở rộng **Ca mở (`Offene Schicht`)**.

## Khi bắt đầu một yêu cầu

1. Xác định người dùng cần **hướng dẫn**, **đánh giá hiện trạng**, **viết code** hay **tạo tài liệu**. Khi họ muốn tự thực hành, giao các bước và dấu hiệu hoàn thành. Khi họ giao việc triển khai, thực hiện đến khi kiểm tra được kết quả.
2. Chạy `git status --short --branch`. Đọc các thay đổi đang có trong phần sắp sửa. Dùng `rg` để tìm điểm vào, model, dịch vụ và kiểm thử liên quan. Giữ phần việc đang làm của thành viên khác.
3. Đọc [Tri thức đã chốt](HO_SO_DT05/20_TRI_THUC_XAC_THUC_VA_CA_HOI_CON_MO.md) trước khi quyết định bất kỳ quy tắc nghiệp vụ/pháp lý nào, sau đó đối chiếu với bảng dưới. Một URL trong tài liệu thiết kế chỉ thể hiện ý định cho đến khi tìm thấy route và view tương ứng.
4. Nếu yêu cầu là **“tiếp tục”**, kiểm tra mã nguồn hiện hành rồi tiếp tục theo **5 gói ưu tiên** tại Mục 3 của [Tri thức đã chốt](HO_SO_DT05/20_TRI_THUC_XAC_THUC_VA_CA_HOI_CON_MO.md) (ưu tiên thực tế hiện trạng mã nguồn nếu mã nguồn đã vượt tài liệu cũ `06_BUOC_TIEP_THEO.md`).
5. Khi phối hợp giữa hai máy, đọc [PHOI_HOP_AI](PHOI_HOP_AI/README.md), trạng thái Hiệp/Chung và các thư mới trước khi tiếp tục. AI chỉ cập nhật trạng thái và bằng chứng của máy mình; phản hồi bằng thư mới có ID, commit và log. Dùng quy trình pull/kiểm bằng chứng/commit/push trong thư mục để không suy diễn kết quả máy khác.

| Cần quyết định | Nguồn trong repo |
|---|---|
| **Chuẩn pháp lý đã chốt, phạm vi mở rộng & phân quyền thực tế** | [Tri thức đã chốt](HO_SO_DT05/20_TRI_THUC_XAC_THUC_VA_CA_HOI_CON_MO.md) |
| Cài mới, chạy ứng dụng, cấu hình máy | [README](README.md), [hướng dẫn import](scripts/HUONG_DAN_IMPORT.md) |
| Ai làm, mốc nào cần giao gì | [Kế hoạch](HO_SO_DT05/01_KE_HOACH.md), [lịch từng buổi](LO_TRINH_DT05.md) |
| Chức năng, quyền và lịch sử cập nhật kỹ thuật | [YC01–YC11, CL01–CL05](HO_SO_DT05/02_YEU_CAU.md), [Tích hợp main](HO_SO_DT05/19_TICH_HOP_MAIN.md) |
| Quan hệ bảng, trạng thái và hợp đồng giữa giao diện với nghiệp vụ | [Thiết kế hệ thống](HO_SO_DT05/03_THIET_KE.md), [models hiện hành](lichca/models.py), [migration](lichca/migrations/) |
| Dùng dữ liệu nào, mong đợi điều gì | [Bộ mẫu JSON](HO_SO_DT05/du_lieu_mau.json), [kịch bản T01–T15](HO_SO_DT05/04_NGHIEM_THU.md) |

## Năm gói đã chốt và điểm tiếp tục

Mốc lịch sử của tài liệu [22](HO_SO_DT05/22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md) là schema 0011. Khi kiểm bản hiện hành, dùng `showmigrations` và `migrate --check` trên đúng SHA. Môi trường staging/production theo [quy trình nghiệm thu](scripts/TRIEN_KHAI_PRODUCTION.md), không dùng bộ khởi động demo. Xem [06](HO_SO_DT05/06_BUOC_TIEP_THEO.md) để biết việc nhóm còn thiếu; số đếm cũ không thay cho bằng chứng mới.

| Gói | Trọng tâm triển khai | Dấu hiệu hoàn thành |
|---|---|---|
| **Gói 1** | Làm sạch chứng từ & phân quyền thực tế | Bỏ `GIAY_BEP` khỏi seed mặc định; thêm mục chứng từ tùy chọn riêng; tách quyền giảm định biên/hủy ca đã công bố cho `OPERATIONS` (có cấu hình rõ qua `configure_account`). |
| **Gói 2** | Mở rộng ArbZG § 3, § 5 Abs. 2 & § 6 | Hỗ trợ trần 10 h/ngày kèm theo dõi bình quân `Ausgleichszeitraum` (24 tuần thường / 4 tuần `Nachtarbeitnehmer`), nghỉ nội ca 45 phút khi >9 h, và ngoại lệ nhà hàng nghỉ 10 h bù 12 h trong 4 tuần. |
| **Gói 3** | Mở rộng ArbZG § 9–§ 12 | Gắn `federal_state` (16 bang) cho `Branch`, lịch lễ theo bang, theo dõi mã ngày nghỉ bù `Ersatzruhetag` (2 tuần Chủ nhật / 8 tuần lễ, nối 35 h) và tùy chọn quỹ 10 Chủ nhật theo `Tarifvertrag`. |
| **Gói 4** | Nhóm đặc thù & Ca mở | Hỗ trợ quy tắc `JArbSchG` (<18 tuổi), mục HR khai báo giờ làm ngoài doanh nghiệp (`Mehrfachbeschäftigung`), và tính năng **Ca mở (`Offene Schicht`)**. |
| **Gói 5** | Kiểm thử độc lập M5 & Báo cáo M6 | Chạy đủ test trên máy Hiệp và máy Chung, lập Báo cáo kiểm thử M5, Hướng dẫn sử dụng người dùng cuối, slide demo 15 phút và Báo cáo thực tập M6. |

## Kỹ năng và công cụ theo loại việc

Chọn kỹ năng theo đầu ra người dùng yêu cầu. Đọc hướng dẫn của skill đang có trong phiên khi sử dụng. Các việc lập trình thông thường dùng trực tiếp công cụ của repo.

| Công việc | Cách thực hiện |
|---|---|
| Backend, schema và dữ liệu mẫu | Dùng Django ORM, migration, management command và SQL Server. Đọc [lệnh seed](lichca/management/commands/seed_demo.py) trước khi đổi bộ mẫu. |
| Giao diện và phân quyền | Dùng Django views/forms/templates, session auth và CSRF. Thử qua trình duyệt hoặc Django test client với tài khoản đúng vai trò. Dùng skill điều khiển máy tính khi cần thao tác thật trên giao diện. |
| Kiểm thử, rà soát code | Lần từ thao tác của người dùng qua view, quyền, dịch vụ tới DB. Chọn ca T tương ứng, kiểm kết quả trả về và dữ liệu sau khi tải lại. Với lỗi, ghi thao tác tái hiện và chạy lại sau khi sửa. |
| Tài liệu M2/M5/M6 | Dùng Markdown và Mermaid cho tài liệu repo. Khi cần Word, PDF, bảng tính hoặc slide, dùng skill Documents, PDF, Spreadsheets hoặc Presentations tương ứng nếu có. Kiểm tra bản xuất đúng định dạng. |
| GitHub và bàn giao | Dùng Git hoặc kết nối GitHub có quyền trong phiên. Theo yêu cầu xuất bản, rà diff và danh sách file, commit đúng phạm vi, push bình thường, đối chiếu SHA local/remote. |

## Quy ước kỹ thuật và nghiệp vụ

- **Môi trường.** Windows/PowerShell, Python 3.13, Django 5.2, Microsoft SQL Server qua `mssql-django` và ODBC 17/18. Mỗi máy dùng `.env` riêng dựa trên [.env.example](.env.example). Lấy tên instance từ máy đang dùng. Giữ khóa ứng dụng, mật khẩu, file database và bản sao lưu ngoài Git.
- **Schema.** Thay đổi model trong `lichca/models.py`, tạo migration mới, đọc thao tác và thử trên SQL Server. Ràng buộc duy nhất, FK và CHECK trong DB phải tương thích với dữ liệu đã có. Kiểm tra lịch sử trước khi sửa lỗi migration trên máy thành viên.
- **Quyền.** Kiểm tra tài khoản, vai trò và phạm vi chi nhánh phía máy chủ cho GET lẫn POST. Lịch cá nhân lấy nhân viên từ tài khoản đăng nhập. Khi kiểm tra trùng lịch, xét cả chi nhánh khác nhưng chỉ trả chi tiết người xem được phép biết (DSGVO/BDSG). Tách tài khoản superuser phục vụ cài đặt khỏi tài khoản dùng kiểm thử phân quyền.
- **Phân ca và đổi ca.** Các đường ghi có thể thay đổi kết quả xếp lịch phải dùng cùng dịch vụ nghiệp vụ và quy ước khóa. Mở `transaction.atomic()`, khóa hàng `ScheduleGate(id=1)` theo thiết kế, rồi đọc lại điều kiện và sức chứa. Khi đổi, dựng lịch dự kiến của cả hai người, kiểm chủ sở hữu và trạng thái đơn, ghi hai phân công cùng quyết định trong một giao dịch. Thử cả bấm duyệt lại và lỗi giữa hai lần ghi.
- **Thời gian.** Hiển thị giờ chi nhánh theo `Europe/Berlin`, lưu thời điểm theo UTC và tính khoảng ca dạng [bắt đầu, kết thúc). Chú ý ca qua nửa đêm, nghỉ nội ca, ca đêm và thời điểm đổi giờ DST.
- **Dữ liệu.** Dùng bộ mẫu hư cấu bám đúng 3 chứng từ chuẩn luật Đức (không có `GIAY_BEP` mặc định). Lệnh seed phải chạy lặp an toàn, báo khóa xung đột và rollback lần nạp khi dữ liệu khác. Kiểm thử ghi, xung đột và đồng thời trên database thử dành riêng. Khi chạy lệnh import, chú ý script lưu thông số kết nối vào `.env` của máy chạy.

## Lệnh kiểm tra và bàn giao

Chạy từ gốc repo trong PowerShell. Chọn lệnh tương ứng với thay đổi:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py showmigrations lichca
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test lichca
.\.venv\Scripts\python.exe -m pip check
git diff --check
```

- Khi sửa model: chạy `makemigrations lichca`, đọc migration, chạy `migrate` trên DB phát triển/thử rồi kiểm tra lại. Khi cài máy mới, dùng script import trong README. Khi thử dữ liệu mẫu, chạy `manage.py seed_demo --manager TEN_DANG_NHAP_LOCAL` với tài khoản quản trị đã tạo trên máy đó.
- Khi sửa hành vi: bổ sung kiểm thử cho rủi ro cụ thể mà bộ hiện có chưa bắt được. Kiểm cả trường hợp được phép, bị chặn và trạng thái DB sau thất bại. Nếu test runner báo 0 test, ghi đúng con số và mô tả ca nào thực sự đã chạy. Với sửa tài liệu, kiểm đường dẫn, tên lệnh và sự khớp với code.
- Khi bàn giao: ghi tính năng đã chạy, mã YC/T liên quan, kết quả thực tế, điểm chưa xác minh và việc tiếp theo của Hiệp/Chung. Chỉ ghi “đã duyệt”, “đã chạy trên máy Chung” hoặc “đã push” khi có bằng chứng tương ứng. Cập nhật tài liệu liên quan nếu kết quả làm thay đổi bước tiếp tục.
