# Tích hợp lập ca và đổi ca vào main

**Bản hiện hành 04/12/2026 theo tài liệu 20:** schema 0011,21 model, mặc định 3 loại chứng từ, 29 minh chứng trong bộ đầy đủ. HR độc quyền xác minh/duyệt hồ sơ; Operations độc quyền giảm/hủy ca đã công bố. Đã mở trần 10 h có bình quân, lao động đêm/chưa thành niên, giờ nơi khác, bù nghỉ/lễ 16 bang và đăng ký ca mở. [Báo cáo triển khai](22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md) · [Sử dụng](23_HUONG_DAN_SU_DUNG.md) · [Kiểm thửM5](24_BAO_CAO_KIEM_THU_M5.md) · [M6/demo 15 phút](25_BAO_CAO_M6_VA_DEMO_15_PHUT.md). Các kết quả/ngưỡng 0007/8 h/GIAY_BEP và quyền duyệt cũ trong các mục có ngày phía dưới là lịch sử đã được thay thế.

Ngày 28/11/2026 · Nhóm N01.

## Hai đầu nhánh được ghép

- `main` tại `23e5c85`: giao diện tổng quan, cảnh báo chứng từ, mã phân công dễ đọc, M4 và lệnh `add_branch`.
- `codex/lap-ca-doi-ca-20261128` tại `ca6606e`: quy tắc hồ sơ, vai trò HR/Điều phối, xử lý ca sau công bố, lập ca nhiều lần nghỉ và đổi ca có xác nhận đối tác.

Bản tích hợp giữ lịch sử của cả hai nhánh trong một merge commit. Các chỗ giao nhau được ghép theo hợp đồng hiện hành dưới đây.

| Phần | Hành vi sau tích hợp |
|---|---|
| Trang chủ và hồ sơ | Giữ thẻ tổng quan, cảnh báo hết hạn/sắp hết hạn, nhãn trạng thái và phạm vi chi nhánh. Chỉ HR thấy nút sửa hồ sơ/minh chứng. Quản lý có thể đọc hồ sơ thuộc phạm vi. |
| Lịch chi nhánh | Giữ bảng gọn, nhãn thiếu người/trạng thái; kết hợp cảnh báo ca cần xử lý, tuần đang xem và đường quay lại sau thao tác. Phân công đã gỡ không được tính vào sức chứa. |
| Biểu mẫu ca | Giữ ngày/giờ rút gọn, dropdown nghỉ, nhiều lần nghỉ, xem trước, ca qua đêm/giờ lặp, tạo ca tương tự và chặn tạo ca lặp. |
| Lịch cá nhân | Giữ hiển thị thời gian gọn và mã phân công; bổ sung đầy đủ khoảng nghỉ, thông báo ca bị khóa/hủy/cập nhật và thao tác chia sẻ ca. Giờ lặp tại Berlin vẫn hiện độ lệch UTC, kể cả khi cả hai đầu nằm trong cùng lần lặp. |
| Đổi ca | Chọn ca được chủ động chia sẻ → đối tác xác nhận → quản lý duyệt. Các URL cũ tiếp tục dùng được và gọi cùng dịch vụ; không bỏ qua xác nhận đối tác. Giữ kiểm quyền, lịch dự kiến của cả hai người, chống duyệt lặp, lỗi thời và rollback. |
| Mã phân công | Mã mới có dạng `MÃ_CA-MÃ_NV`, thêm hậu tố khi trùng với lịch sử đã gỡ. Sau hoán đổi mã phản ánh người nhận mới. Mã đang có không bị đổi khi migrate hoặc nạp lại mẫu. |
| Thêm chi nhánh | Giữ lệnh `add_branch`, thêm giao dịch và kiểm vai trò. Chỉ cấp quyền cho tài khoản được truyền rõ ràng; lỗi tài khoản/vai trò giữ nguyên chi nhánh và quyền cũ. |

`decide_swap` tiếp tục nhận cách gọi theo trạng thái của main và cách gọi `approve=True/False` của nhánh mới. Cả hai đều yêu cầu đối tác đồng ý. Các mã lỗi `SWAP_CROSS_BRANCH`, `SWAP_SAME_SHIFT`, `SWAP_SAME_EMPLOYEE`, `SHIFT_NOT_PUBLISHED`, `SHIFT_ALREADY_STARTED`, `SWAP_DUPLICATE`, `SWAP_STALE` và `ASSIGNMENT_NOT_FOUND` được giữ.

## Nâng cấp từ một trong hai nhánh

Giữ nguyên cả hai migration `0003_alter_assignment_public_code` và `0003_ifsg_verification`, cùng 0004/0005 đã xuất bản. Migration mới `0006_merge_assignment_codes` nối hai lịch sử; không sửa nội dung migration đã có và không viết lại mã phân công cũ.

Sau khi cập nhật mã nguồn, chạy bằng cấu hình SQL Server riêng của máy:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py showmigrations lichca
```

Đơn `PENDING` của phiên bản main cũ chuyển sang `WAITING_PARTNER` theo 0005 để đối tác xác nhận. Đơn đã kết thúc giữ lịch sử. Khoảng nghỉ cũ chuyển thành `ShiftBreak`; dữ liệu đã có nhiều khoảng nghỉ được giữ. Đã kiểm cả mã dài 60 ký tự của main và mã cũ 32 ký tự của nhánh lập ca.

Bộ mẫu nhận diện phân công bằng ca và nhân viên, chỉ đặt `public_code` khi tạo mới. Vì vậy mẫu từ hai nhánh, gồm mã `DEMO-CA03-NV04`, mã dễ đọc hoặc mã cũ 32 ký tự, không bị nạp trùng hoặc đổi mã. Kiểm tra xung đột các dữ liệu nghiệp vụ khác vẫn giữ nguyên. `auto_import.sql` được xuất lại từ migration và bộ mẫu tích hợp.

Lệnh thêm chi nhánh dùng tài khoản nghiệp vụ đã tồn tại, đang hoạt động, không có quyền staff/superuser và không gắn hồ sơ nhân viên:

```powershell
.\.venv\Scripts\python.exe manage.py add_branch --code CN06 --name 'Chi nhánh 6' --manager quanly_moi
```

Bỏ `--manager` để chỉ tạo/cập nhật chi nhánh. Lệnh không tự cấp quyền cho một tên tài khoản mặc định. Nếu người được chọn đang là HR/Điều phối tại chi nhánh này, lệnh báo lỗi để giữ vai trò đó; việc đổi vai trò thực hiện riêng bằng `configure_account`.

## Kiểm thử trên máy Hiệp

- Bộ hồi quy lập ca, quy tắc và ca sau công bố: 60/60 đạt trên SQL Server.
- Bộ kiểm từ main sau khi ghép xác nhận đối tác và quyền HR: 11/11 đạt trên SQL Server.
- Bộ đầy đủ lần đầu: 189/190 đạt; kiểm đếm chuỗi `CA01` bị ảnh hưởng bởi mã dễ đọc trong liên kết. Đã thay bằng kiểm đúng hàng lịch và dữ liệu trả về. Lần chạy lại: 190/190 đạt trên SQL Server.
- Bản cuối đạt **191/191 kiểm thử Django trên SQL Server** trong 252,843 giây, gồm ca nhập mã đối tác không tồn tại qua URL cũ. Kiểm riêng hiển thị cả hai lần xuất hiện của giờ Berlin đạt **1/1**. Tổng cộng 192 kiểm thử đạt; ca hiển thị chạy riêng sau khi hoàn thiện định dạng giờ gọn.
- Import SQL: 7/7 đạt, gồm cài mới, khớp lịch sử migration, nạp lặp, sửa mẫu thiếu, rollback xung đột, phát hiện constraint vô hiệu và nâng bộ mẫu cơ bản.
- Nâng cấp từ từng đầu nhánh: giữ mã phân công, khoảng nghỉ có phần giây, nhiều lần nghỉ, đơn chờ và quyết định đã ghi.
- Trình duyệt Edge, database riêng `DT05_MergeUI_20261128`, cổng 8021: tạo `MERGE-UI-2NGHI` ngày 18/12, nghỉ 11:00–11:15 và 14:00–14:15; tải lại đúng 480 phút làm thực. Kiểm biểu mẫu ở viewport hẹp, không tràn ngang.
- Edge qua ba vai trò: NV04 chia sẻ `MERGE-B`, NV01 gửi đề nghị #6 từ `MERGE-A`, NV04 đồng ý, quản lý duyệt. Đăng nhập lại NV01 thấy `MERGE-B` trong tuần 14/12. Kết nối DB mới xác nhận `MERGE-A` thuộc NV04, `MERGE-B` thuộc NV01, cả hai tắt chia sẻ và đơn `APPROVED`.
- Django check, kiểm migration khô, pip check và đối chiếu diff được thực hiện trước xuất bản.

Nhật ký trên máy chạy: `.local/merge-regressions-20261128.txt`, `.local/merge-main-tests-20261128.txt`, `.local/merge-full-final-20261128.txt`, `.local/merge-full-publish-20261128.txt`, `.local/merge-sql-import-20261128.txt`, `.local/merge-ui-result-20261128.json`. Không đưa cấu hình, mật khẩu thử hoặc database vào Git.

## Việc tiếp theo

Hiệp bàn giao bản tích hợp trên main. Chung cập nhật cùng commit, chạy migrate trên SQL Server của mình, thử trang tổng quan/cảnh báo rồi tạo ca hai lần nghỉ và hoàn tất một đổi ca ba vai trò. Ghi bằng chứng từ chính máy Chung. Xác nhận nghiệp vụ và nghiệm thu độc lập tiếp tục dựa trên minh chứng thực tế, không suy ra từ kết quả trên máy Hiệp.

## Kiểm lại phần Hiệp ngày 03/12/2026

Bản kiểm dựa trên `699980303dd712ba7c911ce55e42cbb212b0146f` cùng thay đổi hai test và tài liệu trong lượt này. Khi chuyển bản cho Chung, dùng đúng các thay đổi này hoặc một gói nguồn cùng manifest; commit nền riêng chưa có bản sửa ngày 03/12.

### Hai test phụ thuộc tuần đã sửa

`CA01CommitTests.test_expired_nv02_keeps_zero_then_nv01_persists_after_reload` và `AssignmentRuleTests.test_cross_branch_manager_can_pick_employee_without_access_to_main_profile` trước đây mở `/lich/` không truyền tuần, trong khi CA01/CA02 cố định ngày 23/11/2026. Ngày kiểm 03/12, màn hình đúng là tuần 30/11–06/12 nên hai assertion tìm ca mẫu thất bại.

Hai test nay chọn rõ `tuan=2026-11-23`. Test CA01 còn kiểm đường quay về lịch mang đúng tham số tuần; các kiểm quyền, CSRF, chặn NV02, lưu NV01 và tải lại DB được giữ. Không đổi ngày hệ thống hay hành vi mặc định của ứng dụng.

### Migration trên database đang dùng

Đã áp dụng `0003_alter_assignment_public_code` và `0006_merge_assignment_codes` trên **DT05_Demo**. Cột `Assignment.public_code` tăng từ 32 lên 64 ký tự; migration ghép không có thao tác dữ liệu. Không tạo hoặc sửa migration đã xuất bản.

Đối chiếu trước/sau giữ nguyên số dòng ở cả 15 bảng `lichca`, gồm **10 nhân viên, 39 minh chứng, 15 ca, 3 khoảng nghỉ, 11 phân công và 5 đơn đổi ca**. Toàn bộ cặp ID–mã phân công giữ nguyên; `ScheduleGate(id=1)` vẫn có đúng một dòng. Đây là dữ liệu đang dùng từ bản cũ; bộ cài mới đầy đủ vẫn có 16 ca, 5 khoảng nghỉ và 49 minh chứng. Không nạp mẫu đè lên dữ liệu cũ.

### Kết quả kiểm tra

| Phần kiểm | Kết quả thực tế |
|---|---|
| Hai test đã sửa, ngày hiện tại mô phỏng 12/04/2027 | **2/2 đạt**; chỉ đổi ngày hiện tại dùng cho lọc tuần, giữ nguyên phép chuyển ngày của thời điểm ca. |
| Toàn bộ Django trên SQL Server thử mới | **192/192 đạt**, chạy trong **184,995 giây**, dọn database thử sau lượt. |
| Import SQL chạy riêng sau bộ Django | **7/7 đạt**: cài mới, lịch sử migration, nạp lặp, bù mẫu thiếu, rollback xung đột, constraint và nâng từ bộ cơ bản; đã dọn database thử. |
| Django check và thư viện | Không có lỗi hệ thống; `No broken requirements found`. |
| Model/migration | `No changes detected`; cả 7 migration `lichca` đều `[X]` đến 0006. |
| Tài liệu và diff | Kiểm 113 liên kết/điểm neo nội bộ trong 10 tài liệu Markdown đều hợp lệ; `git diff --check` không báo lỗi. |

Nhật ký cục bộ trên máy Hiệp: `.local/hiep-check-20261203/migrations.txt`, `target-future-tests.txt`, `full-tests.txt`, `sql-import.txt`, `config-checks.txt`. Các tệp sau nằm cùng thư mục nhật ký đầu tiên. Cấu hình, mật khẩu và database tiếp tục nằm ngoài Git.

### Tài liệu và bước tiếp theo

Đã đối chiếu yêu cầu, thiết kế, T01–T15, tổng hợp kỹ thuật Q1–Q6, hướng dẫn Windows và mẫu biên bản với mã nguồn: HR ghi hồ sơ/minh chứng/lịch nền; Quản lý/Điều phối ghi lịch theo phạm vi; hỗ trợ nhiều lần nghỉ; quỹ Chủ nhật theo kỳ vào làm; xử lý ca sau công bố; đối tác đồng ý trước khi quản lý duyệt đổi. Các bản trình duyệt và ảnh/xuất Word/PDF trước đó giữ làm lịch sử của đợt soạn, không đổi thành bằng chứng nghiệm thu mới.

**Chung** tiếp nhận cùng bản, migrate trên SQL Server riêng và làm các bài M3/M4 trong [hướng dẫn Windows](15_HUONG_DAN_KIEM_THU_WINDOWS.md). Ghi tên máy, bản mã, người thực hiện và kết quả vào [biên bản](MAU_BIEN_BAN_KIEM_THU_M3.md). **Cả hai** bổ sung nhật ký cá nhân, xác nhận nghiệp vụ và đánh giá mốc với người hướng dẫn. Lượt này chỉ xác nhận kỹ thuật trên máy Hiệp.

### Bằng chứng chia sẻ theo commit đã chốt

Mã sửa và kênh phối hợp được commit tại `22c7cb1b9769e0b5f2aff2fcd714dc2b5e6e71e4`. Công cụ mới chạy đầy đủ trên chính commit đó, không có thay đổi mã local: **192/192 Django đạt trong 228,949 giây**, **7/7 import SQL đạt**, 5 kiểm môi trường đạt. Lượt chạy trên `hiepnh` từ 15:17:07 đến 15:22:11 ngày 03/12/2026 UTC+07:00.

[Bằng chứng JSON và log từng lệnh](../PHOI_HOP_AI/hiep/bang_chung/20261203-151706-ed5a1d/ket_qua.json) đã được đối chiếu log SHA-256 và dấu vân tay mã chạy. [Trạng thái Hiệp](../PHOI_HOP_AI/hiep/TRANG_THAI.md) ghi bản cần nhận; [thư HIEP-002](../PHOI_HOP_AI/trao_doi/20261203-HIEP-002.md) hướng dẫn Chung phản hồi. Các commit bổ sung báo cáo không thay mã ứng dụng đã kiểm. Công cụ phối hợp có bộ kiểm riêng **7/7 đạt**, không tính cộng vào 192 test ứng dụng.

## Bổ sung hồ sơ tự khai và xóa ca nháp ngày 03/12/2026

Lượt này triển khai ba thay đổi đã duyệt trong [kế hoạch bàn giao](KE_HOACH_AI_CA_NHAP_HO_SO_GIAO_DIEN.md): nhân viên tự cập nhật liên hệ và gửi yêu cầu giấy tờ/đào tạo; quản lý hoặc HR chi nhánh gốc duyệt một lần; xóa ca nháp có xem trước và một giao dịch. Giao diện theo vai trò được bổ sung trên trang chủ, hồ sơ, hàng chờ và chi tiết ca. Mã đang ở working tree trên HEAD `dcb5c1778b3a5d6c3200240f4108aa065dff4b71`, **chưa commit/push** bản sửa. Commit `22c7cb1` là nền mã ứng dụng trước đó; `dcb5c17` bổ sung bằng chứng cho nền đó.

**Thay đổi kỹ thuật chính.**

- Migration `0007_employee_contact_email_employee_phone_and_more` thêm `Employee.phone`, `Employee.contact_email` và bảng `EvidenceSubmission` với trạng thái `PENDING`/`APPROVED`/`RETURNED`, token quyết định và CHECK ngày/trạng thái.
- `PrivateEvidenceStorage` lưu tệp ngoài vùng public; giới hạn 5 MB, kiểm đuôi/chữ ký PDF/PNG/JPEG; mọi lần tải qua view kiểm quyền. Admin nghiệp vụ ẩn cột tệp.
- `delete_draft_shift` khóa `ScheduleGate`, kiểm token trạng thái ca/danh sách phân công/sự kiện, gỡ phân công nháp và xóa ca + khoảng nghỉ trong một giao dịch. Ca đã công bố hoặc có lịch sử được bảo vệ không bị xóa.
- Duyệt yêu cầu tạo `Evidence` và đánh giá lại ca đã công bố trong cùng giao dịch; từ chối/trả lại bắt buộc lý do; gửi lại giữ yêu cầu cũ. Một người duyệt là đủ, nhưng hai người duyệt đồng thời chỉ tạo một `Evidence`.
- Token liên hệ và quyết định chặn ghi đè khi hồ sơ đối chiếu đã đổi. Token gửi tự khai gắn với chủ hồ sơ và giấy/yêu cầu cần gia hạn hoặc gửi lại; yêu cầu đã được quyết định không thể duyệt lần hai.

**Kết quả thực tế.**

| Hạng mục | Kết quả |
|---|---|
| Django toàn bộ | **227/227 đạt**, 299,220 giây; 0 bài bỏ qua; gồm 35 bài mới |
| `test_draft_delete` + `test_self_service` | 35 bài cùng đạt trong bộ đầy đủ, gồm ảnh PNG và đào tạo không có hạn; log lượt 34 bài trước giữ riêng |
| Import SQL độc lập | **7/7 PASS**, gồm cài mới, khớp migration, chạy lặp và nâng bộ mẫu cơ bản. Nâng schema 0006→0007 được kiểm trong bộ Django. |
| Cấu hình | `check` sạch; `makemigrations --check` không đổi; `showmigrations` đủ 8 mục đến 0007; `pip check` sạch |
| Giao diện | 18 ảnh ba vai trò, desktop/mobile, màn 320 px, lỗi nhập, PDF và xóa ca |

Lượt chốt trên `hiepnh` từ **20:04:02 đến 20:10:50 ngày 03/12/2026 (UTC+07:00)**. [Bằng chứng JSON và log chốt](../PHOI_HOP_AI/hiep/bang_chung/20261203-200402-9edf7e/ket_qua.json) đã qua `--verify`: log khớp checksum, dấu vân tay mã chạy khớp hiện tại, mã giữ nguyên trong lượt. Dấu vân tay là `aa072c4ceb1557529c8de78945c9d394ca441ef76bc2eaf6d8e56a0c2d0f4cf9`; manifest ghi rõ toàn bộ thay đổi runtime chưa commit. Ảnh và các log 226/34 bài trước nằm trong [thư mục UI](../PHOI_HOP_AI/hiep/bang_chung/20261203-ho-so-ca-nhap-ui/); không ghi đè log cũ thành kết quả 227 bài.

**Nâng database đang dùng.** Đã chạy migration 0007 trên `DT05_Demo`; đối chiếu trước/sau giữ toàn bộ trường cũ và hàng dữ liệu của 15 bảng hiện có, gồm 10 nhân viên, 49 minh chứng, 16 ca, 11 phân công và 5 đơn đổi. Hai cột liên hệ mới rỗng, bảng yêu cầu mới rỗng; không tự tạo yêu cầu hay xác nhận thay nhân viên. Import SQL và seed tạo liên hệ rỗng khi thêm nhân viên mới, giữ liên hệ đã tự sửa khi chạy lặp.

**Phạm vi UI đã quan sát.** Nhân viên lưu liên hệ rồi tải lại; nhập sai ngày thấy lỗi cạnh trường và giữ dữ liệu; gửi giấy không tệp, đào tạo có PDF, sửa rồi gửi lại sau khi HR trả có lý do. Quản lý và HR xác nhận độc lập; HR tải được PDF. Tài khoản chi nhánh khác mở trực tiếp yêu cầu/tệp nhận 404. Trang đầu ba vai trò đã chụp ở desktop/mobile, lịch chuyển thành thẻ trên màn hẹp; màn xác nhận xóa hiện đúng hai người và Quay lại giữ 2/2. Xóa thành công, rollback, tranh chấp xóa/công bố và duyệt đồng thời được chứng minh bằng test SQL.

**Giới hạn còn lại.** Chưa có kiểm độc lập máy Chung, chưa thử trên điện thoại vật lý, trình đọc màn hình hoặc xác minh zoom 200%. Một số ảnh dài có bề rộng hụt 16 px so với viewport đã chọn; xem kích thước thật trong [manifest ảnh](../PHOI_HOP_AI/hiep/bang_chung/20261203-ho-so-ca-nhap-ui/anh_sha256.json). Việc chụp lại bị chặn vì kết nối trình duyệt tích hợp không khả dụng và tự động kiểm duyệt từ chối quan sát cửa sổ Edge đang chứa nội dung cá nhân ngoài DT05. Ảnh trang đầu ba vai trò và ảnh xóa ca mobile vẫn có sẵn để đối chiếu. Quyết định một người duyệt và tệp tùy chọn đã được người dùng duyệt ngày 03/12; kết quả kỹ thuật không thay nghiệm thu chính thức với người hướng dẫn.

**Bàn giao.** [Thư HIEP-003](../PHOI_HOP_AI/trao_doi/20261203-HIEP-003.md) chuẩn bị trong repo, chưa gửi/push. Người dùng tự commit/push; sau đó Chung pull, migrate 0007 bằng cấu hình riêng và kiểm theo T16/T17. Giữ `.env`, `.local/private-evidence`, database và tệp đính kèm thực ngoài Git. Không sửa trạng thái hay bằng chứng của Chung trong lượt này.

## Giao diện Sổ ca và Lịch tuần, chốt kiểm chứng 04/12/2026

Đã triển khai khung làm việc theo vai trò, Sổ ca mặc định và ghi nhớ chế độ xem trong phiên, Lịch tuần với bộ chọn ngày trên điện thoại, cùng phần phân công ưu tiên người đủ điều kiện. Đủ 232 ID kiểm thử SQL có kết quả đạt qua lượt ghi nhận 215 bài và lượt chạy tiếp 17 bài. Bốn lượt chụp Sổ ca/Lịch tuần mới đã qua kiểm tra sau khi khôi phục cách ghi khoảng ngày và số người thiếu. Chi tiết nguồn, điều kiện kết nối SQL và giới hạn kiểm chứng ở [báo cáo giao diện](20_THIET_KE_LAI_GIAO_DIEN.md).

## Rà soát toàn bộ M1–M4 ngày 04/12/2026

[Báo cáo rà soát 21](21_RA_SOAT_VA_HOAN_THIEN_M1_M4.md) đối chiếu từng mốc, YC01–YC11 và CL01–CL05; sửa cảnh báo hồ sơ chưa hiệu lực/căn cứ IfSG và quyền đơn đổi ca cá nhân khi có thêm vai trò chi nhánh. Báo cáo ghi kết quả kiểm mới, manifest mã chạy và phần còn chờ xác nhận M1/M2/kiểm độc lập máy Chung. Các số liệu ở những mục trên giữ làm lịch sử của đúng lượt tương ứng.
