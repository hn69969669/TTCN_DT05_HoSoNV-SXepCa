# Việc tiếp theo của Hiệp và Chung

## Bộ tài liệu M6 ngày 08/12/2026

[Bộ M6](M6_BAN_GIAO/README.md) có báo cáo thực tập Word/PDF, nguồn nội dung, hướng dẫn vận hành/bảo trì, hồ sơ bàn giao/nghiệm thu và mẫu nhật ký/đóng góp cá nhân; liên kết tới yêu cầu, thiết kế, hướng dẫn người dùng và M5 hiện hành. Theo yêu cầu mới nhất, chưa cập nhật slide; kịch bản 15 phút là tài liệu chữ cho giai đoạn sau. Cần bổ sung thông tin hành chính/mẫu trường/nhật ký thật, bằng chứng Chung/UAT và xác nhận có thẩm quyền. Không tự đóng nghiệm thu M6 từ việc soạn tài liệu.

## Chuyển từ M4 sang M5

M4 đủ phạm vi kỹ thuật theo [27](27_CHOT_PHAM_VI_M4.md). Máy Hiệp đã chạy M5 trên commit d75d81e: 298/298 Django và 7/7 import SQL, verify DAT. [Bộ M5](M5_BAN_GIAO/README.md) sẵn sàng cho Chung kiểm độc lập và người dùng thực hiện UAT; phiếu chưa chạy không được điền đạt.

## Cập nhật ngày 08/12/2026

Hiệp đã rà soát/sửa và kiểm bản trên nhánh `codex/ra-soat-ky-thuat-20261208`: 298/298 Django, 7/7 import SQL; tại thời điểm thu bằng chứng chưa commit/push; commit chứa báo cáo này là bản bàn giao. Xem [báo cáo 26](26_RA_SOAT_KY_THUAT_VA_TRAI_NGHIEM.md) trước khi ghép kết quả máy Chung: bản sửa cần được nhận diện bằng manifest và kiểm lại đúng phiên bản. Tiếp tục kiểm điện thoại thật, screenreader, zoom trình duyệt 200% và UAT; không dùng CSS zoom thay nghiệm thu khả năng tiếp cận.

## Điểm tiếp tục sau triển khai tài liệu 20 · 04/12/2026

Các gói 1–4 đã có mã/migration/UI và kiểm trên máy Hiệp; [báo cáo 22](22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md) ghi kết quả hiện hành. Gói 5 có tài liệu người dùng/M5/M6 và slide; kết quả máy Chung/nghiệm thu thực tế chỉ đóng khi có bằng chứng riêng.

| Thứ tự | Người và điều kiện đầu vào | Thao tác cuối buổi phải chạy được |
|---|---|---|
| 1 | **HR trên máy Hiệp**, dùngDBđã nâng 0011, hồ sơ đang dùng. | Xác minh ngày sinh/bang và dữ liệu cần bù; không giả lập tuổi/bang trên dữ liệu đang dùng để vượtNEED_DATA. Tạo ca tương lai, xếp và công bố hợp lệ. |
| 2 | **Chung**, nhận đầy đủ working tree/manifest sau khi chủ repo chia sẻ, SQL Server riêng. Theo [15](15_HUONG_DAN_KIEM_THU_WINDOWS.md) và [M5](24_BAO_CAO_KIEM_THU_M5.md), migrate 0011, chạy mứcđầyđủ vàverify. | T21–T28 + đổi ca có đối tác đồng ý chạy trên chính máy Chung; lưu log/ảnh/thư có nguồn và checksum. Không dùng kết quảHiệp thay cho bước này. |
| 3 | **Hiệp và Chung**, cùng bản đã kiểm, dữ liệu hư cấu tương lai. Dùng [hướng dẫn 23](23_HUONG_DAN_SU_DUNG.md), [báo cáo M6/kịch bản 15 phút](25_BAO_CAO_M6_VA_DEMO_15_PHUT.md). | Tổng duyệt 15 phút và nộp qua kênh thực tế; ghi người/ngày/bản nhận và nhận xét tại [phiếu 05](05_XAC_NHAN_M2.md). Bổ sung nhật ký cá nhân thật. |

Người dùng đã yêu cầu commit/push toàn bộ bản đã kiểm lên main; đối chiếu thư HIEP-003 và SHA thực nhận trong Git. Không tự tuyên bố máy Chung đã nhận hoặc đã gửi cho người hướng dẫn. Các hướng dẫn 0007/GIAY_BEP ở lịch sử phía dưới giữ để đối chiếu phiên bản cũ.

## Lịch sử bàn giao từ ngày 03/12/2026 trở về trước

Các đoạn dưới ghi đúng bối cảnh và kết quả từng lượt cũ; điểm tiếp tục hiện hành nằm ở bảng trên. Những đoạn cũ ghi quản lý nhập/sửa hồ sơ đã được thay bằng quyền HR trong bản hiện hành; dùng ma trận quyền ở tài liệu 02/03 khi thao tác.

**Kênh bàn giao hai máy:** dùng [PHOI_HOP_AI](../PHOI_HOP_AI/README.md) để đọc trạng thái, thu thập bằng chứng gắn commit và gửi phản hồi qua Git. AI máy Chung cập nhật thư mục `chung/`; AI máy Hiệp cập nhật `hiep/`. Thư mới dẫn ID thư trước, không ghi thay kết quả máy kia.

**Điểm tiếp tục sau bổ sung ngày 03/12/2026.** Bộ đầy đủ đạt **227/227 kiểm Django**, gồm 35 bài trong hai module hồ sơ tự khai/xóa ca nháp; import SQL đạt **7/7**. `manage.py check` sạch và `DT05_Demo` đã áp dụng đủ 8 mục migration đến `0007_employee_contact_email_employee_phone_and_more`. Mã làm việc đang trên nền HEAD `dcb5c17` và **chưa commit/push** tại thời điểm ghi. [Bằng chứng chốt](../PHOI_HOP_AI/hiep/bang_chung/20261203-200402-9edf7e/ket_qua.json) đã qua `--verify`. Đặc tả, thiết kế, nghiệm thu và hướng dẫn Windows đã đồng bộ với YC12–YC13, T16–T17. [Chi tiết và nhật ký kiểm](19_TICH_HOP_MAIN.md#bổ-sung-hồ-sơ-tự-khai-và-xóa-ca-nháp-ngày-03122026)

**Chung thực hiện tiếp.** Pull `main` sau khi người dùng push bản mới, đọc [trạng thái Hiệp](../PHOI_HOP_AI/hiep/TRANG_THAI.md) và [thư HIEP-003](../PHOI_HOP_AI/trao_doi/20261203-HIEP-003.md). Đầu vào gồm Python 3.13, ODBC 17/18 và SQL Server riêng. Làm theo [hướng dẫn Windows](15_HUONG_DAN_KIEM_THU_WINDOWS.md), kiểm đủ 8 migration và chạy 227 bài; dùng công cụ phối hợp ghi log rồi ghi kết quả UI từ chính máy mình vào [biên bản](MAU_BIEN_BAN_KIEM_THU_M3.md). Thao tác cuối buổi: sửa liên hệ NV02, gửi một giấy gia hạn không tệp, duyệt/trả lại rồi gửi lại; xóa một ca nháp hai người sau khi xem trước và kiểm dữ liệu sau tải lại. Sau đó vẫn chạy lại thao tác ca hai lần nghỉ và một hoán đổi ba vai trò để kiểm hồi quy.

**Cả hai bổ sung hồ sơ nghiệm thu.** Gắn sản phẩm cá nhân vào nhật ký, nhận xác nhận nghiệp vụ/phạm vi M2 và đánh giá M3 từ người hướng dẫn. Kết quả trên máy Hiệp chưa thay cho minh chứng máy Chung hoặc trạng thái mốc chính thức.

## Lịch sử các lần bàn giao trước ngày 03/12

Các mục sau ghi phiên bản và kết quả của từng lượt trước; dùng điểm tiếp tục hiện hành ở đầu tài liệu khi triển khai hiện tại.

**Điểm tiếp tục sau tích hợp main ngày 28/11.** Hiệp bàn giao [bản ghép hai nhánh](19_TICH_HOP_MAIN.md), giữ tổng quan/cảnh báo, mã phân công dễ đọc và luồng lập ca/đổi ca mới. Chung cập nhật cùng commit, chạy migration đến `0006_merge_assignment_codes` bằng SQL Server riêng. Thao tác cuối buổi: tạo ca có hai lần nghỉ, kiểm tổng thời gian rồi gửi, xác nhận và duyệt một đổi ca giữa hai ca tương lai. Ghi minh chứng trên máy Chung.

**Điểm tiếp tục sau bản 0.7.** Hiệp bàn giao phần lập ca nhiều lần nghỉ và đổi ca có xác nhận đối tác theo [bản 0.7](18_TOI_UU_LAP_CA_VA_DOI_CA.md). Chung dùng cùng bản mã, migration và SQL Server riêng để thử các vai trò. Thao tác cuối buổi gồm tạo ca hai lần nghỉ rồi gửi, xác nhận và duyệt một hoán đổi giữa hai ca tương lai. Ghi kết quả thực tế trên máy Chung và các xác nhận còn thiếu.

## Điểm tiếp tục với bản Q3 Q4 ngày 27/11/2026

**Hiệp** giao bản có quỹ Chủ nhật cho người vào làm giữa năm, quyền Nhân sự và luồng khôi phục/thay người/giảm định biên/hủy sau công bố. **Chung** nạp bộ mẫu vào database mới trên máy mình, đặt mật khẩu mẫu cho `nhansu01`, `quanly01` và hai nhân viên. Tạo một ca tương lai, công bố rồi dùng HR rút hạn minh chứng của một người. Thao tác cuối buổi là công bố người thay và thấy ca mới trong lịch cá nhân của họ. Ghi phiên bản, tên máy và kết quả thực tế. [Thiết kế, cách thử và kết quả](17_CA_SAU_CONG_BO_VA_CHU_NHAT.md)

## Điểm tiếp tục sau phản hồi pháp lý ngày 27/11/2026

Hiệp đã cập nhật quy tắc và bộ mẫu theo [bản kỹ thuật 0.5](16_TIEP_NHAN_PHAN_HOI_PHAP_LY_M1_M3.md). Chung kiểm lại trên máy mình bằng cùng bản mã và database mới; đầu vào gồm SQL Server local, Python 3.13, ODBC 17/18. Dữ liệu cũ sau migration cần bổ sung mốc lần đầu làm thực phẩm và nguồn IfSG bằng chứng từ đã xác minh; không tự lấy ngày vào làm hoặc chạy seed để ghi đè.

Thao tác cuối buổi: thử NV02/NV03 bị chặn, xếp NV01/NV05 vào CA01 rồi công bố, đăng nhập NV01 thấy lịch. Thử thêm giấy cấp sau ngày ca và ca trên 6 giờ thiếu nghỉ, tải lại xác nhận số người giữ nguyên. Phần pháp lý đã có phản hồi; minh chứng M1, kết quả máy Chung và xác nhận quy trình/phạm vi từ người hướng dẫn/doanh nghiệp vẫn cần bổ sung. Các mục ngày trước bên dưới là lịch sử thực hiện.

## Điểm tiếp tục sau khắc phục ghi đè ngày 27/11/2026

Hai lỗi ghi đè từ form hồ sơ/minh chứng cũ đã được sửa theo [báo cáo khắc phục](14_KHAC_PHUC_GHI_DE_HO_SO_MINH_CHUNG.md). Toàn bộ đạt **111/111 kiểm thử SQL Server** và **7/7 kiểm import**, gồm kiểm hai phiên cùng ghi. Các mục xây trang ở cuối tệp là hướng dẫn lịch sử.

**Hiệp bàn giao đúng bản mã đã sửa; Chung kiểm lại trên máy mình.** Đầu vào gồm bản mới có hai sửa lỗi, instance SQL Server local, Python 3.13 và ODBC 17/18. Thử hai tab để xác nhận form cũ không bật lại NV05 hoặc phục hồi hạn giấy NV01. Thao tác cuối buổi: đăng nhập `demo_nv01` và thấy CA01 đã công bố sau khi kiểm lượt chặn NV02, xếp NV01/NV05 và công bố. Khi nhận từ GitHub, lấy bản mới trên `main` theo mục đồng bộ hai máy bên dưới và ghi `git rev-parse HEAD`; riêng commit nền `fe09b78` chưa gồm hai sửa lỗi này.

Hiệp chuẩn bị bản mã và kết quả kiểm; Chung ghi chính tên máy, phiên bản, thao tác và minh chứng của mình. Hai bạn bổ sung sản phẩm cá nhân vào nhật ký M1 và nhận phản hồi Q1–Q6 cho M2 theo [danh sách còn chờ](12_HOAN_THIEN_M1_M3.md#việc-cần-xác-nhận-thực-tế). Không ghi kết quả máy Chung hay trạng thái đã duyệt trước khi có bằng chứng.

Hai thành viên dùng [quy trình kiểm thử Windows](15_HUONG_DAN_KIEM_THU_WINDOWS.md) để xác minh cùng bản, cài vào database riêng và ghi kết quả từ đầu đến cuối.

## Tổng duyệt M3 ngày 26/11/2026

Xem kết quả theo YC01–YC09, phần trình diễn của mỗi thành viên và 11 ảnh chụp từ web, gồm hai ảnh tra cứu Django Admin. [Hồ sơ bàn giao M3](10_BAN_GIAO_M3.md)

### Mở môi trường tổng duyệt

Trên máy Hiệp, database tổng duyệt đã nạp bộ mẫu đầy đủ và CA01 bắt đầu ở mức 0/2. Từ gốc repo, chạy hai lệnh sau trong cùng cửa sổ PowerShell.

```powershell
$env:DT05_ENV_FILE = '.env.m3-20261126'
.\start_server.cmd -Address '127.0.0.1:8016'
```

Mở [trang đăng nhập tổng duyệt](http://127.0.0.1:8016/login/). Thông tin đăng nhập các tài khoản mẫu nằm ở `.local/m3-20261126/tai-khoan.txt` trên máy Hiệp. Dừng server bằng Ctrl+C.

Trên máy Chung, điều kiện đầu vào là đã cài thư viện Python, biết instance SQL Server và có quyền tạo database trên máy của mình. Từ gốc repo, mở một cửa sổ PowerShell riêng. Thay `localhost\TEN_INSTANCE` bằng instance local, rồi chọn một tên database mới cho lần tổng duyệt.

```powershell
$env:DT05_ENV_FILE = '.env.m3-chung'
.\.venv\Scripts\python.exe scripts/setup_database.py --server 'localhost\TEN_INSTANCE' --database DT05_M3_TongDuyet
```

Khi lệnh báo hoàn tất, đặt mật khẩu mẫu trên máy đó cho `quanly01`, `quanly02`, `demo_nv01`, `demo_nv02` và `demo_nv05`. Ví dụ với tài khoản CN01, chạy `.\.venv\Scripts\python.exe manage.py changepassword quanly01`. Mở web bằng `.\start_server.cmd -Address '127.0.0.1:8016'` trong cùng cửa sổ. Thiết lập và khởi động đều dùng tệp được chọn bởi `DT05_ENV_FILE`. Để bắt đầu lại từ 0/2, dùng một tên database mới cùng tệp cấu hình riêng.

### Kịch bản trình diễn

| Người trình diễn | Thao tác | Dấu hiệu đạt |
|---|---|---|
| Hiệp · T02, T03 | Dùng `quanly01` mở **Ca làm việc**, lọc CN01 và tuần **23–29/11/2026**. Mở CA01, thử chọn NV02 rồi NV03. | NV02 báo `GIAY_BEP` hết hạn 22/11/2026. NV03 báo thiếu `IFSG_NHAC`. Tải lại vẫn ở 0/2. |
| Hiệp · T01 | Chọn NV01 và tải lại trang ca. | CA01 hiện 1/2 và còn ở trạng thái nháp. Chỉ hiện nút **Công bố ca** khi đủ hai người. |
| Chung · T08, T11 | Dùng phiên đăng nhập riêng cho `demo_nv01`, chọn tuần **23–29/11/2026**. Trong phiên `quanly02`, thử mở đường dẫn chi tiết CA01 lấy từ phiên CN01. | Nhân viên chưa thấy CA01. Quản lý CN02 bị từ chối truy cập CA01. |
| Chung · T01, T08 | Trở lại phiên `quanly01`, thêm NV05 và công bố CA01. Tải lại chi tiết, rồi xem **Lịch của tôi** ở cùng tuần bằng `demo_nv01`, `demo_nv05` và `demo_nv02`. | Ca hiện **Đã công bố**, đúng 2/2 người và có người, giờ công bố. NV01 và NV05 thấy ca, NV02 không thấy. |

Để diễn cảnh báo Q4 trong buổi 27/11, dùng ca bếp mới ở CN01 ngày **30/11/2026** từ **09:00 đến 13:00** giờ Berlin và nhu cầu 1 người. Xếp NV01, công bố, rồi trong hồ sơ NV01 sửa hạn của `NV01-GIAY_BEP` về 29/11. Mở lại chi tiết ca mới để thấy cảnh báo và trạng thái **Đã công bố**. Sửa hạn về 31/12/2026 và tải lại để kiểm cảnh báo đã hết.

### Ghi nhận buổi thử

Ngày 26/11, bản làm việc và bản sao mã nguồn chạy bằng môi trường Python thứ hai trên máy Hiệp đều đạt **79/79 kiểm thử SQL Server**. Database trình diễn của Hiệp giữ CA01 ở 0/2 để bắt đầu từ đầu.

**Chung trình diễn Django Admin.** Mở [Admin trên máy Hiệp](http://127.0.0.1:8000/admin/) và dùng tài khoản tra cứu kỹ thuật trong tệp riêng `.local/m3-20261126/admin-tra-cuu.txt` của máy đó. Trong giao diện mới, chọn **Minh chứng hồ sơ** ở nhóm **Nhân sự & hồ sơ**, tìm **NV02** để thấy giấy **GIAY_BEP** hết hạn 22/11/2026. Chọn **Ca làm việc**, tìm **CA01** để đọc trạng thái **Nháp** và cột **Đã xếp / cần** ở mức **0/2** nếu dữ liệu mẫu chưa được phân công thêm. Với bản giao diện cũ, hai bảng có tên **Evidences** và **Shifts**. Cổng chạy tùy máy; xem địa chỉ do lệnh start_server.cmd thông báo.

Trên máy Chung, quản trị viên cài đặt có thể tra cứu trực tiếp hoặc cấp tài khoản kỹ thuật riêng bằng **Người sử dụng** trong Django Admin. Với tài khoản chỉ tra cứu, bật trạng thái nhân viên quản trị (`is_staff`), cấp các quyền `view` của ứng dụng `lichca`, để trống quyền quản trị tối cao và liên kết hồ sơ hay chi nhánh. Từng bảng hiển thị theo quyền xem đã cấp. Tài khoản quản lý và nhân viên có liên kết nghiệp vụ dùng giao diện của chi nhánh hoặc lịch cá nhân.

Hồ sơ bàn giao đã có ảnh minh chứng cho hai phần trình diễn. Chung thử lại T01–T03, T08, T11, T12 và Q4 trên SQL Server của mình, rồi ghi mã phiên bản và kết quả thực tế. Thao tác cuối buổi là đăng nhập NV01 và mở đúng tuần để thấy CA01 đã công bố. [Bộ kiểm công bố và lịch cá nhân](../lichca/test_publication.py) · [Kịch bản T01–T15](04_NGHIEM_THU.md)

## Tiến độ M3 ngày 20/11/2026

Quản lý CN01 mở **Ca làm việc → CA01**, xếp đủ người rồi bấm **Công bố ca**. Dịch vụ lấy khóa `ScheduleGate`, kiểm lại quyền, số người và điều kiện của từng phân công trước khi lưu người và thời điểm công bố. Quy tắc demo Q2–Q3 dùng trần 480 phút làm thực mỗi ca và mỗi ngày, tối thiểu 660 phút nghỉ giữa hai ca và ít nhất 15 Chủ nhật nghỉ mỗi năm.

Để bắt đầu từ dữ liệu mới, quản lý chọn **Ca làm việc → Tạo ca nháp**, nhập mã ca, chi nhánh, vị trí, giờ Berlin và số người cần. Nút **Bỏ phân công** ở cạnh từng người trên ca nháp. Nếu thao tác ảnh hưởng đến Chủ nhật, dịch vụ tính quỹ nghỉ theo lịch sau khi bỏ.

Trên **Ca làm việc**, chọn chi nhánh được giao và một ngày trong tuần để lọc lịch theo giờ Berlin. Trong chi tiết ca nháp, nút **Sửa ca nháp** mở giờ ca, khoảng nghỉ và số người cần. Máy chủ kiểm lại tất cả người đã xếp và chỉ lưu khi lịch dự kiến đạt.

Nhân viên đăng nhập vào **Lịch của tôi**, chọn một ngày trong tuần 23–29/11/2026. Bộ mẫu đầy đủ gắn sẵn `demo_nv01` và `demo_nv05` với hồ sơ tương ứng. Nhóm đặt mật khẩu local theo [hướng dẫn tài khoản mẫu](../scripts/HUONG_DAN_IMPORT.md) để trình diễn.

Quản lý vào **Nhân sự** để tạo hồ sơ hoặc chọn hồ sơ thuộc chi nhánh chính mình quản lý. Tại hồ sơ, dùng **Sửa hồ sơ** để cập nhật tên, ngày vào làm, trạng thái và chi nhánh. Khi gia hạn, dùng **Thêm minh chứng** với mã chứng từ mới. Phần mềm lưu quản lý đang đăng nhập làm người xác minh.

| Kịch bản đã chạy trên database SQL Server thử riêng | Kết quả |
|---|---|
| T02, gia hạn giấy của NV02 | CA01 trả `DOCUMENT_EXPIRED` cho `GIAY_BEP` hết hạn 22/11/2026 và giữ 0/2. Thêm giấy mới hiệu lực 20–23/11 trên form, giữ giấy cũ. Thử lại và tải lại bằng kết nối SQL mới thấy NV02 ở 1/2. |
| T03, bổ sung đào tạo cho NV03 | Trong lượt thử riêng, CA01 trả `EVIDENCE_MISSING` cho `IFSG_NHAC` và giữ 0/2. Thêm lần hướng dẫn lại có hiệu lực qua 23/11 trên form. NV03 được xếp 1/2 sau tải lại, chứng nhận `IFSG_DAU` giữ nguyên. |
| T01, phân công và công bố CA01 | Thêm NV01 rồi NV05 và tải lại thấy 0/2 → 1/2 → 2/2. POST công bố ở 1/2 trả `HEADCOUNT_MISMATCH`. Sau khi rút hạn giấy của NV05, ca vẫn nháp ở 2/2. Khôi phục giấy hợp lệ thì công bố được và lưu người/thời điểm cùng hai phân công hiện có. |
| Q4, giấy mất hiệu lực sau công bố | Ở mốc mô phỏng 20/11, công bố CA01 rồi sửa hạn `GIAY_BEP` của NV01 xuống 22/11/2026. Quản lý CN01 mở lại chi tiết thấy cảnh báo cần rà soát. SQL Server vẫn lưu trạng thái đã công bố, thông tin công bố và đúng hai phân công. Sau khi thêm giấy có hiệu lực đến hết ngày ca, tải lại thấy cảnh báo đã hết. |
| T05, nghỉ giữa hai ca | 659 phút trả `REST_SHORT` và giữ nguyên lịch. 660 phút lưu được. Cả hai kết quả đều đúng khi đảo thứ tự phân công. |
| T06, giờ làm thực | CA01 có 480 phút sau khi trừ nghỉ và lưu được. 481 phút trả `HOURS_EXCEEDED` cả khi vượt trong một ca lẫn khi cộng hai ca cùng ngày ở hai chi nhánh. |
| T07, xếp NV01 vào CA04 | Còn 14 Chủ nhật nghỉ trả `SUNDAY_QUOTA` và giữ 0/1. Còn đúng 15 Chủ nhật nghỉ lưu được 1/1. Thiếu dòng ngày 04/01/2026 trả `NEED_DATA` với mã `SUNDAY_DATA_MISSING` và giữ 0/1. |
| T08, lịch tuần 23–29/11 | CA01 chỉ hiện cho NV01 và NV05 sau công bố. NV02, NV03 và NV04 không thấy CA01, kể cả khi gửi ID của NV01 trên URL. NV04 vẫn thấy CA03 của mình. |
| T11, hồ sơ theo chi nhánh | Quản lý CN02 vẫn chọn được NV01 ở CA02 nhưng bị từ chối khi gửi yêu cầu xem, sửa hồ sơ hoặc cập nhật minh chứng của NV01 thuộc CN01. NV05 chuyển sang ngừng hoạt động qua form và bị chặn khi thử phân công. |
| T12, tạo ca và giới hạn số người | Giờ kết thúc trước giờ bắt đầu, khoảng nghỉ thiếu một đầu và nhu cầu bằng 0 đều báo lỗi ở đúng trường và không tạo ca. CA01 ở 1/2 giữ nháp khi thử công bố. CA01 ở 2/2 vẫn giữ hai người khi thử thêm người thứ ba. |
| Ca mới CA-MOI, ngày 24/11 | Tạo nháp 0/2, thêm NV01 và NV05 thành 2/2, bỏ NV05 còn 1/2 và bị chặn công bố. Thêm lại NV05 thành 2/2 rồi công bố thành công. Tải lại qua kết nối SQL mới xác nhận CA-MOI đã công bố và có đúng hai người. |
| Sửa CA01 đã có hai người | Sửa kết thúc thành 17:31 làm tăng giờ làm thực lên 481 phút và bị chặn. Tải lại qua kết nối SQL mới vẫn thấy 17:30, nhu cầu 2 và đúng các phân công ban đầu. Sửa hợp lệ thành 17:29 và nhu cầu 3 lưu được, màn hình hiện 2/3. |
| Lọc lịch quản lý | Tuần 23–29/11 cho kết quả riêng theo CN01 hoặc CN02. Ca giao qua nửa đêm đầu tuần được tính nếu còn giờ trong tuần. Yêu cầu CN03 ngoài phạm vi trả lỗi bộ lọc và danh sách rỗng. |
| T14 phần A, hai phiên cùng thêm người vào chỗ cuối | Một lượt lưu và một lượt trả `CAPACITY_FULL`. Sau hai giao dịch, ca có đúng 2 người. |

Chạy lại T12 và luồng ca mới bằng `\.venv\Scripts\python.exe manage.py test lichca.test_shift_management` từ thư mục gốc với SQL Server đã cấu hình. [Bộ kiểm tạo ca và bỏ phân công](../lichca/test_shift_management.py) · [Bộ kiểm công bố và lịch cá nhân](../lichca/test_publication.py) · [Bộ kiểm phân công và Q2–Q3](../lichca/test_assignments.py)

Chạy lại phần sửa và lọc lịch bằng `\.venv\Scripts\python.exe manage.py test lichca.test_shift_edit`. [Bộ kiểm sửa ca và lọc lịch](../lichca/test_shift_edit.py)

Chạy lại T02, T03 và phần hồ sơ của T11 bằng `\.venv\Scripts\python.exe manage.py test lichca.test_profiles`. [Bộ kiểm hồ sơ và minh chứng](../lichca/test_profiles.py)

Chạy lại Q4 bằng `\.venv\Scripts\python.exe manage.py test lichca.test_publication`. Cảnh báo xuất hiện trên chi tiết ca đã công bố và còn sắp tới, dựa trên điều kiện hiện tại của từng người. [Bộ kiểm công bố và cảnh báo](../lichca/test_publication.py)

**Cập nhật tổng duyệt ngày 26/11.** Phần chuẩn bị và kết quả trên máy Hiệp đã ghi trong [hồ sơ bàn giao M3](10_BAN_GIAO_M3.md). Chung đối chiếu lại trên máy của mình.

## 1. Đồng bộ hai máy trước khi chia code

**Chung** làm theo mục cài máy mới trong [README](../README.md). Nếu đã clone, chạy git status trước. Khi thư mục sạch, dùng git pull --ff-only. Nếu đang có thay đổi, lưu thay đổi vào nhánh riêng rồi mới đồng bộ main.

| Kiểm tra | Hiệp | Chung | Dấu hiệu hoàn thành |
|---|---|---|---|
| Phiên bản code | Gửi mã commit đang dùng | Lấy đúng commit đó | git rev-parse HEAD trả cùng mã |
| Môi trường | Đã có .env local và SQL Server HIEP | Điền .env theo SQL Server máy Chung, cài requirements | pip check đạt trên mỗi máy |
| Database | Đối chiếu migration | Tạo DT05_Dev và chạy migrate | Có 13 bảng lichca_ và một dòng lichca_schedulegate id=1 |
| Tài khoản | Kiểm tra đăng nhập Admin với tài khoản đã có | Tạo quản trị local bằng createsuperuser | Mỗi bạn tự đăng nhập được trên máy mình |
| Ứng dụng | Chạy runserver | Chạy runserver | Trang chủ và trang đăng nhập quản trị mở được |

Tại thư mục có manage.py, hai người chạy:

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py showmigrations lichca
.\.venv\Scripts\python.exe manage.py runserver
```

Dừng máy chủ bằng Ctrl+C sau khi thử. Ghi commit, kết quả và lỗi còn mở vào nhật ký. Máy Hiệp đã được kiểm tra kết nối và migration. Việc Chung chạy thành công cần được xác nhận trên chính máy của Chung.

## 2. Chốt phần đã rõ và gửi các câu còn mở của M2

**Cả hai** dùng [phiếu xác nhận M2](05_XAC_NHAN_M2.md) trong cuộc gặp. Hiệp chuẩn bị dữ liệu và hai kết quả dự kiến, Chung ghi phản hồi. Hoàn thiện tên người hướng dẫn, phụ trách nghiệp vụ, ngày trao đổi và phiên bản đã gửi.

Các phần có thể triển khai trước gồm danh mục, nhập hồ sơ, hiển thị dữ liệu và form ca theo cấu trúc hiện có. Đối với ngưỡng giờ, Chủ nhật, công bố và đổi ca, lưu quyết định Q1–Q6 cạnh mã yêu cầu chịu ảnh hưởng. Nếu chưa nhận phản hồi, ghi rõ quy tắc demo đang áp dụng khi trình diễn.

## 3. Lịch sử triển khai lệnh nạp bộ mẫu

Lệnh đã có trong lichca/management/commands/seed_demo.py, đọc [du_lieu_mau.json](du_lieu_mau.json). Script [import trên máy mới](../scripts/HUONG_DAN_IMPORT.md) đã tự nạp mẫu. Để kiểm khả năng chạy lặp, dùng lại đúng tài khoản của lần import:

```powershell
.\.venv\Scripts\python.exe manage.py seed_demo --manager TEN_DANG_NHAP_LOCAL
```

Tham số manager trỏ đến tài khoản đang có trên máy. Lệnh phải tìm đúng tài khoản đó trước khi ghi dữ liệu. Ánh xạ các trường verified_by và published_by trong bộ mẫu vào tài khoản được chỉ định. Tạo quan hệ ManagerBranch cho CN01 của tài khoản này để thử vai trò quản lý.

| Thứ tự | Việc lệnh nạp phải làm |
|---|---|
| 1 | Đọc và kiểm cấu trúc JSON, mã trùng, khóa tham chiếu, ngày giờ và các trường bắt buộc. Báo lỗi kèm mã bản ghi khi dữ liệu sai. |
| 2 | Tạo Branch CN01/CN02 và Position BEP. Tên hiển thị có thể lấy “Chi nhánh mẫu 1”, “Chi nhánh mẫu 2”, “Bếp” trong lệnh. |
| 3 | Tạo 5 Employee cùng quan hệ EmployeeBranch. Trường user để trống ở giai đoạn này, sau đó nhóm gắn tài khoản nhân viên khi làm lịch cá nhân. |
| 4 | Tạo EvidenceType, PositionRequirement và 14 Evidence. Dùng reference ổn định trong bộ mẫu để tìm lại minh chứng đã nạp. |
| 5 | Tạo 52 SundayBaseline cho NV01. CA04 là Chủ nhật cần kiểm quỹ ngày nghỉ. |
| 6 | Tạo 4 Shift và một Assignment CA03–NV04. Đây là ảnh chụp dữ liệu mẫu có CA03 đã công bố, cần giữ đủ thông tin người và thời điểm công bố. |
| 7 | Thực hiện việc ghi trong transaction.atomic(). Nếu có lỗi, rollback toàn bộ lần nạp. In số tạo mới/đã có và mã bản ghi khác dữ liệu nguồn để người chạy biết cách xử lý. |

**Chạy lại an toàn.** Dùng code cho danh mục/nhân viên/ca, reference cho minh chứng, public_code cho phân công, cặp nhân viên-ngày cho lịch nền và cặp FK cho các bảng nối. Nếu bản ghi đã có cùng nội dung, giữ nguyên. Nếu có cùng khóa nhưng dữ liệu khác, báo khác biệt và dừng cả lần nạp để hai bạn quyết định. Giữ riêng những bản ghi do người dùng tạo ngoài bộ mẫu.

**Chung kiểm tra độc lập.** Chạy migrate rồi seed_demo trên máy mình. Đối chiếu được 2 chi nhánh, 1 vị trí, 5 nhân viên, 3 loại minh chứng, 3 yêu cầu theo vị trí, 14 minh chứng, 52 hàng Chủ nhật, 4 ca và 1 phân công. Chạy seed_demo lần hai, số bản ghi giữ nguyên. Cố tình đổi một tham chiếu trong bản JSON dùng riêng để thử, bảo đảm lỗi chỉ rõ bản ghi và database giữ nguyên.

## 4. Lịch sử triển khai màn hình đọc dữ liệu

Trong lúc Hiệp kiểm tra lệnh nạp hiện có, **Chung** làm ba việc theo thứ tự.

1. Tra cứu 12 bảng nghiệp vụ và hàng khóa kỹ thuật trong Django Admin theo hướng dẫn tổng duyệt ở đầu tài liệu. Đối chiếu mã nhân viên, giấy còn hiệu lực, trạng thái ca và số người. Thao tác thay đổi lịch đi qua dịch vụ nghiệp vụ.
2. Tạo trang /nhan-su/ và /nhan-su/{id}/ để quản lý xem nhân viên, nơi được làm và minh chứng. Dùng quan hệ ManagerBranch, home_branch và EmployeeBranch đúng phạm vi trong thiết kế. Kiểm quyền ở máy chủ khi người dùng thay ID trên đường dẫn.
3. Tạo trang /ca/{id}/ hiển thị CA01 gồm chi nhánh, vị trí, ngày/giờ, khoảng nghỉ, trạng thái và số người đã xếp/cần. Màn hình mở ra ở mức 0/2 trên dữ liệu gốc. Chuẩn bị form chọn nhân viên nhưng chỉ báo lưu thành công khi bước 5 đã thực sự ghi được xuống database.

**Tệp dự kiến chỉnh** gồm lichca/admin.py, urls.py, views.py và các template nhân sự/chi tiết ca. Đưa truy vấn chọn dữ liệu theo quyền vào một chỗ rõ ràng để trang danh sách và chi tiết dùng cùng cách lọc. Quyền superuser local chỉ dùng để kiểm tra kỹ thuật. Khi thử phạm vi CN01/CN02, dùng các tài khoản quản lý có quan hệ chi nhánh tương ứng.

**Cách biết đã xong.** Mở NV02 và thấy GIAY_BEP hết hạn 22/11/2026, mở NV03 và nhận ra còn thiếu IFSG_NHAC, mở CA01 và thấy nhu cầu hai người. Một quản lý CN02 không thể mở hồ sơ chi tiết thuộc CN01 bằng cách đổi URL.

## 5. Lịch sử triển khai phân công đầu tiên

**Hiệp** tạo lichca/services.py. Chung gọi các hàm đó từ form POST. Hợp đồng chi tiết có trong [thiết kế](03_THIET_KE.md). Trước tiên hoàn thành đúng ví dụ CA01, sau đó bổ sung từng quy tắc còn lại.

| Bước | Hiệp thực hiện | Chung thực hiện | Kết quả để kiểm tra |
|---|---|---|---|
| A | Viết evaluate_assignment trả OK/BLOCKED/NEED_DATA cùng mã và lý do. Thử điều kiện giấy tờ đầu tiên. | Hiện thông báo trả về cạnh ô chọn người. | Chọn NV02 vào CA01 thấy ngày hết hạn 22/11, số phân công vẫn là 0. |
| B | Viết assign_employee dùng giao dịch, khóa ScheduleGate và đọc lại dữ liệu trước khi ghi. Kiểm quyền, ca nháp, nhân viên hoạt động, nơi được làm, giấy tờ và sức chứa. | Nối form POST có CSRF, sau thành công quay lại chi tiết ca và đọc dữ liệu mới. | Chọn NV01, tải lại vẫn thấy đúng một phân công và 1/2. |
| C | Bổ sung trùng giờ, nghỉ trước/sau, tổng giờ và Chủ nhật theo Q1–Q3. | Hiện số giờ/ngưỡng hoặc mục dữ liệu cần bổ sung, giới hạn thông tin liên chi nhánh. | Các T04–T07 có kết quả như phạm vi đã duyệt. |
| D | Kiểm công bố toàn ca và lưu người/thời điểm. | Nối nút công bố và lịch của nhân viên đăng nhập. | CA01 chỉ xuất hiện trong lịch cá nhân sau khi đủ điều kiện công bố. |

Khi chạy bước A/B, nhóm trình bày rõ các quy tắc đang phát triển. Mở công bố sau khi các điều kiện của phạm vi M3 đã chạy đầy đủ phía máy chủ. Dùng [bộ nghiệm thu](04_NGHIEM_THU.md) để ghi kết quả thực tế thay vì suy ra từ thông báo giao diện.

## 6. Chia nhánh và bàn giao

Hiệp dùng nhánh `codex/kiem-tra-du-lieu-mau`, Chung dùng `codex/nhan-su-va-ca` từ cùng main. Mỗi thay đổi ghi file đã sửa, cách chạy thử và kết quả. Khi nhánh làm xong một phần có thể thử, đưa lên repo để bạn còn lại kiểm tra trước khi gộp vào main.

Ví dụ với nhánh của Hiệp:

```powershell
git switch main
git pull --ff-only
git switch -c codex/kiem-tra-du-lieu-mau
```

Trước khi bàn giao phần code:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pip check
git status --short
```

Với phần models thay đổi, tạo migration rồi thử migrate trên SQL Server trước khi bàn giao. Phần phân ca cần được thử bằng dữ liệu thật trong database local và thử trường hợp thất bại. Các lệnh kiểm cấu hình phía trên chỉ là một phần của việc kiểm tra.

## 7. Kết quả nhóm gửi lại sau bước này

- Mã commit hai máy đang dùng và xác nhận Chung đã chạy ứng dụng.
- Kết quả nạp lần một/lần hai cùng số bản ghi.
- Kết quả ba thao tác xem NV02, xem CA01 và lưu NV01.
- Phiếu Q1–Q6 đã ghi ý kiến thật hoặc còn mục nào đang chờ, ai trả lời và ngày cần phản hồi.

Khi hoàn thành các mục trên, nhóm có dữ liệu và luồng phân công đầu tiên để phát triển tiếp kiểm tra đầy đủ, công bố lịch và đổi ca theo mốc M3/M4.

## Giao diện đã bổ sung ngày 04/12/2026

Bản local đã có Sổ ca/Lịch tuần, nhớ cách xem trong phiên và bộ chọn ngày trên điện thoại. Quản lý mở ca thiếu người để xem ứng viên đủ điều kiện trước, xem liên hệ theo quyền và thêm người sau khi trao đổi. Kết quả kiểm tự động và ảnh ở [báo cáo thiết kế lại](20_THIET_KE_LAI_GIAO_DIEN.md).

Hiệp và Chung dùng bản mã đã được bàn giao, tài khoản nghiệp vụ đúng vai trò và một ca tương lai trong DB thử của mỗi máy. Khi dùng thử, quản lý cần tự tìm được ca thiếu người từ cả hai cách xem, thêm một người hợp lệ và quay lại vẫn thấy số người đã lưu. Nhân viên tự tìm được ca tiếp theo và phân biệt đơn đang chờ đồng nghiệp với chờ quản lý. Ghi riêng kết quả trên điện thoại thật và các điểm người thử chưa hiểu.
