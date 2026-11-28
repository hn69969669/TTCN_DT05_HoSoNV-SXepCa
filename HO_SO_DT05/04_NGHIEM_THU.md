# Dữ liệu giả lập và kịch bản nghiệm thu DT05

**Bản 0.7.** Bộ đầy đủ có 16 ca và 5 khoảng nghỉ. CA_MAU_NGHI làm 09:00–17:30 ngày 30/11, nghỉ hai lần 15 phút, làm thực 480 phút. T09/T10/T14B/C/T15 có thêm bước đối tác xác nhận. Kiểm mới bao gồm từ chối của đối tác, giả mạo người phản hồi, quản lý quyết định sớm, đơn lỗi thời và nâng cấp từ dữ liệu cũ. Xem [bản 0.7](18_TOI_UU_LAP_CA_VA_DOI_CA.md).

Toàn bộ hồ sơ và lịch dưới đây là dữ liệu hư cấu. [Bộ cơ bản](du_lieu_mau.json) có **2 chi nhánh, 1 vị trí, 5 nhân viên, 19 minh chứng, 52 hàng lịch nền Chủ nhật cho NV01, 4 ca và 1 phân công**. Khi nạp cùng [phần mở rộng](du_lieu_mau_mo_rong.json), bộ đầy đủ có **5 chi nhánh, 5 vị trí, 10 nhân viên, 49 minh chứng, 520 hàng lịch nền Chủ nhật, 16 ca, 5 khoảng nghỉ, 11 phân công và 5 đơn đổi ca**. Ba trạng thái đơn trong bộ đầy đủ là dữ liệu đã chuẩn bị để đối chiếu khi thử chức năng.

**Bản 0.5 ngày 27/11:** bổ sung mốc lần đầu làm thực phẩm, nguồn IfSG và minh chứng LMHV; kiểm nghỉ nội ca và cửa sổ 24 giờ. [Căn cứ, ca kiểm bổ sung và giới hạn](16_TIEP_NHAN_PHAN_HOI_PHAP_LY_M1_M3.md). Kết quả cũ bên dưới gắn với phiên bản và ngày đã ghi.

## Bộ cơ bản dùng khi trao đổi M2

| Dữ liệu | Cách đọc và tình huống cần xem |
|---|---|
| CN01, CN02 và BEP | Hai chi nhánh có nhu cầu xếp ca bếp. Hồ sơ NV01 thuộc CN01 và có thể nhận ca ở cả hai nơi. Dùng để trao đổi quyền liên chi nhánh và kiểm trùng lịch. |
| NV01–NV05 và minh chứng | BEP mẫu yêu cầu giấy bếp nội bộ hư cấu (GIAY_BEP), IfSG ban đầu (IFSG_DAU), hướng dẫn lại (IFSG_NHAC) và kiến thức vệ sinh thực phẩm (LMHV_SCHULUNG). NV02 có GIAY_BEP hết hạn 22/11/2026; NV03 thiếu IFSG_NHAC. NV01/NV05 đủ hồ sơ cho CA01. |
| CA01 và CA02 | Cả hai là ca nháp ngày 23/11. CA01 của CN01 cần 2 người và đang trống, làm từ 09:00 đến 17:30, nghỉ 12:00–12:30. CA02 của CN02 cần 1 người và trùng CA01 trong khoảng 12:00–16:00. |
| CA03 | Ca ngày 25/11 ở CN01, đã công bố với NV04 trong dữ liệu. Dùng mã phân công DEMO-CA03-NV04 cho tình huống đổi ca với CA01 sau khi CA01 được công bố. |
| CA04 và lịch nền Chủ nhật | CA04 là ca nháp Chủ nhật 29/11. Lịch nền của NV01 có 37 Chủ nhật làm ngoài các ca ứng dụng và 15 Chủ nhật nghỉ. Ngày 29/11 nằm trong 15 ngày nghỉ đó. Một hàng thiếu nghĩa là chưa biết tình trạng của ngày đó. |

## Chuẩn bị dữ liệu để thử

- Khi nghiệm thu trên máy của từng thành viên, cài bộ đầy đủ vào database mới theo [quy trình kiểm thử Windows](15_HUONG_DAN_KIEM_THU_WINDOWS.md). Khi cần riêng bộ cơ bản, dùng `-BasicDemo` trong [hướng dẫn nạp mẫu](../scripts/HUONG_DAN_IMPORT.md) hoặc lệnh bên dưới sau khi migrate và tạo tài khoản quản lý local. Nạp lại cùng bộ và tài khoản phải báo tạo thêm 0 bản ghi. `runserver` chỉ khởi tạo mẫu khi chưa có dữ liệu nghiệp vụ.
- Để thử quyền CN02 và lịch cá nhân, dùng bộ đầy đủ hoặc chuẩn bị thêm tài khoản quản lý CN02 và liên kết tài khoản nhân viên trong database thử. Đặt mật khẩu thử trên từng máy. Dùng hai tài khoản quản lý và tài khoản nhân viên có phạm vi tương ứng khi kiểm quyền.
- Bắt đầu từng ca thử từ bộ mẫu gốc, sau đó áp dụng phần chuẩn bị trong bảng. Dùng ngày đánh giá 20/11/2026 khi mô phỏng hoặc đồng bộ lại ngày ca, hạn và ngày hiệu lực hồ sơ, lịch nền và các mốc của đơn theo ngày demo. Hiển thị giờ theo Europe/Berlin.

```powershell
.\.venv\Scripts\python.exe manage.py seed_demo --manager TEN_DANG_NHAP_LOCAL
```

## Kết quả kiểm bộ dữ liệu

Ngày **20/11/2026**, chạy trên SQL Server local của Hiệp với mã ứng dụng tại commit `c2f5a99`. Hai lượt kiểm dùng database thử riêng được tạo mới và dọn sau khi chạy.

| Phần đã chạy | Kết quả thực tế |
|---|---|
| Bộ kiểm thử Django `lichca` | **16/16 đạt.** Đối chiếu số dòng bộ cơ bản, nạp lại hai bộ không sinh dòng trùng, kiểm NV02, NV03, CA01, CA03 và lịch nền NV01. Các ca xung đột kiểm tra rollback khi nạp. [Bộ test](../lichca/tests.py) |
| Import `auto_import.sql` | Kiểm đạt tạo schema và nạp bộ đầy đủ trên database trống, lịch sử migration khớp Django, chạy lại giữ số dòng, bù bản ghi mẫu thiếu, giữ dữ liệu riêng, rollback khi có xung đột, phát hiện ràng buộc bị vô hiệu và nâng từ bộ cơ bản mà giữ tài khoản quản lý. [Script kiểm import](../scripts/verify_sql_import.py) |

Các kết quả trên xác nhận khả năng khởi tạo và kiểm bộ mẫu trên môi trường Hiệp. T01–T15 bên dưới là ca nghiệm thu chức năng của phiên bản tối thiểu đang trình duyệt.

## Bài bổ sung ngày 27/11 cho Q3 và Q4

| Bài | Thao tác trên database mới | Dấu hiệu đạt |
|---|---|---|
| T07 · Vào làm giữa năm | HR đặt ngày vào làm của NV01 là 01/06/2026 và nhập lịch nền từ tháng 6. Chuẩn bị 9 Chủ nhật nghỉ dự kiến trước khi xếp CA04, gồm 29/11. | Chỉ cần 30 ngày nền trong kỳ. Xếp thử làm quỹ 9 xuống 8 thì bị chặn. Bảo đảm còn đủ 9 sau xếp rồi thử lại thì lưu được. |
| Q4 · Thay người | Quản lý công bố ca tương lai có đủ người. HR rút hạn một giấy bắt buộc qua ngày ca. Quản lý mở **Ca cần xử lý**, gỡ người mất điều kiện, chọn người đủ điều kiện và công bố cập nhật. | Người cũ chuyển sang thông báo không được làm, sau đó thấy đã gỡ. Người mới chỉ thấy ca được xác nhận sau khi công bố cập nhật. Lịch sử còn người cũ và người xử lý. |
| Q4 · Khôi phục | Làm lại bước rút hạn trên một ca tương lai rồi dùng HR lưu minh chứng hợp lệ trước khi quản lý gỡ. | Cảnh báo tự hết và phân công cũ được khôi phục. Biểu mẫu gỡ đã mở từ trước bị chặn. |
| Q4 · Giảm hoặc hủy | Thử hai ca riêng. Với ca thứ nhất, gỡ người, giảm định biên có lý do và công bố cập nhật. Với ca thứ hai, xác nhận hủy có lý do. | Lưu định biên cũ/mới hoặc lý do hủy. Người có ca hủy chỉ thấy thông báo, lịch làm xác nhận không còn ca. |
| T11 · Phân quyền mới | Thử cùng một đường dẫn sửa minh chứng, xử lý ca với HR, quản lý chi nhánh khác và điều phối có quyền chi nhánh. | HR chỉ sửa hồ sơ thuộc phạm vi. Quản lý và điều phối chỉ xử lý ca được giao. Điều phối và chi nhánh nhận người không nhận chi tiết minh chứng ngoài quyền. |

[Quy tắc và quyền của bản 0.6](17_CA_SAU_CONG_BO_VA_CHU_NHAT.md).

## Kịch bản và kết quả mong đợi

Các dòng T01–T15 mô tả kết quả dự kiến của sản phẩm theo [phương án Q1–Q6 đang trình duyệt](05_XAC_NHAN_M2.md). Ghi kết quả chạy thực tế khi chức năng đã được triển khai.

| Mã | Chuẩn bị và thao tác | Kết quả mong đợi |
|---|---|---|
| T01 | Quản lý CN01 thêm NV01 rồi NV05 vào CA01, tải lại sau mỗi lần. Công bố. | 0/2 → 1/2 → 2/2. Sau công bố, đúng hai người thấy CA01 trong tuần 23/11. |
| T02 | Thêm NV02 vào CA01. Sau khi bị chặn, bổ sung một minh chứng GIAY_BEP mới đã xác minh, có hiệu lực từ 20/11 đến hết 23/11. Giữ dòng hết hạn 22/11 và thử lại. | Lần đầu trả DOCUMENT_EXPIRED với ngày 22/11 và giữ 0/2. Lần hai dùng minh chứng có hiệu lực và lưu thành 1/2. |
| T03 | Chọn NV03 cho CA01. Bổ sung lần hướng dẫn lại đã xác minh, có hiệu lực bao phủ 23/11, rồi thử lại. | Lần đầu trả EVIDENCE_MISSING và chỉ rõ IFSG_NHAC. Lần sau lưu được 1/2 và giữ chứng nhận ban đầu. |
| T04 | Xếp NV01 vào CA01, quản lý CN02 thử xếp người đó vào CA02. | Chặn trùng 12:00–16:00, giữ CA02 trống. Thông báo cho CN02 chỉ nêu xung đột cần biết. |
| T05 | Tạo ca cho NV01 vào ngày 23/11 từ 18:00 đến 22:00. Ca sau vào ngày 24/11 làm 4 giờ, bắt đầu lần lượt lúc 08:59 và 09:00 trong hai lượt riêng. Lặp với thứ tự nhập đảo ngược trên dữ liệu sạch. | 10 giờ 59 phút bị chặn, đúng 11 giờ đạt. Kiểm tra cả ca đứng trước và sau. |
| T06 | CA01 có 510 phút hiện diện, nghỉ 30 phút. Tăng phút kết thúc thành 17:31. Ở lượt khác dùng hai ca 00:00–04:30 và 15:30–19:01 cùng ngày thường cho NV01, không có nghỉ nội ca. | 480 phút đạt. 481 phút bị chặn ở cả hai cách tạo lịch, kể cả khi hai ca cách nhau đúng 11 giờ. |
| T07 | Từ bộ mẫu gốc, thử gán NV01 vào CA04. Lượt hai khôi phục mẫu, đổi lịch nền ngày 04/01 từ làm thành nghỉ rồi thử. Lượt ba khôi phục mẫu, bỏ đúng hàng 04/01 của NV01 rồi thử. | 15 xuống 14 trả SUNDAY_QUOTA và giữ CA04 trống. 16 xuống 15 lưu được. Thiếu hàng 04/01 trả NEED_DATA với mã SUNDAY_DATA_MISSING và giữ CA04 trống. |
| T08 | Xếp NV01 vào CA01 nháp và xem lịch tuần 23/11 bằng tài khoản NV01. Sau đó xếp thêm NV05, công bố CA01 như T01 và xem lại cùng tuần. Đăng nhập NV02 rồi kiểm lịch cá nhân khi yêu cầu dữ liệu NV01. | Lần đầu ẩn CA01, sau công bố NV01 thấy ca. NV02 chỉ nhận được lịch của chính mình. |
| T09 | Hoàn tất T01. NV01 dùng mã phân công của mình và mã DEMO-CA03-NV04 để gửi đơn. Quản lý CN01 duyệt rồi lặp thao tác. | Khi chờ, lịch cũ vẫn có hiệu lực. Sau duyệt CA01 có NV04 và NV05, CA03 có NV01. Lần hai không đổi ngược, lịch sử có người và lúc duyệt. |
| T10 | Chuẩn bị CA01 đã công bố như T01. Tạo đơn NV01–NV04 như T09 và giữ PENDING. Trên database thử, chỉnh minh chứng GIAY_BEP duy nhất của NV04 hết hạn 22/11 rồi mới thử duyệt. Tiếp đó quản lý từ chối kèm lý do. | Duyệt thất bại, giữ cả hai lịch và trạng thái PENDING. Từ chối chuyển REJECTED và nhân viên thấy lý do. |
| T11 | Quản lý CN02 thử sửa hồ sơ NV01 thuộc CN01 hoặc công bố CA01 bằng đường dẫn trực tiếp. Ở CN01 ngừng hoạt động NV05 rồi thử xếp. | Hai thao tác sai phạm vi bị từ chối phía máy chủ. NV05 bị chặn vì trạng thái nhân viên. |
| T12 | Tạo ca có giờ kết thúc trước bắt đầu, có giờ nghỉ thiếu một đầu hoặc nhu cầu bằng 0. Công bố CA01 ở 1/2 người. Thử thêm người vào ca nháp đã đủ hai chỗ. | Dữ liệu ca sai bị trả về đúng trường. Ca thiếu người vẫn nháp, ca đủ chỗ giữ nguyên số phân công. |
| T13 | Trên mẫu gốc, rút hạn minh chứng GIAY_BEP duy nhất của NV01 đến hết 23/11. Tạo ca BEP nháp ở CN01 từ 23/11 22:00 đến 24/11 06:00, nghỉ 23:45–00:15 và thử xếp NV01. Gia hạn đến hết 24/11 rồi thử lại. Ở lượt riêng từ mẫu gốc, rút hạn đến hết 23/11, tạo ca 23/11 22:00–24/11 00:00 và thử xếp NV01. | Ca qua đêm bị chặn khi giấy chỉ phủ 23/11 và lưu được sau khi gia hạn. Phút làm thực là 105 vào ngày 23 và 345 vào ngày 24. Ca kết thúc đúng 00:00 lưu được với giấy hết hạn 23/11 vì ngày cuối thực sự làm là 23. |
| T14 | A. CA01 nháp đã có NV01. Trong hai phiên, thử đồng thời thêm NV04 và NV05 vào chỗ cuối. B. Khôi phục mẫu, gửi một đơn hợp lệ như T09 rồi hai phiên cùng duyệt. C. Trong kiểm thử giao dịch, mô phỏng lỗi sau lần ghi phân công thứ nhất. | A. Có đúng hai phân công sau commit, một thao tác bị chặn. B. Chỉ một lần đổi có hiệu lực. C. Cả hai chủ sở hữu và trạng thái đơn quay về trước thao tác lỗi. |
| T15 | **A.** Sau T01, NV01 thử gửi đơn bằng phân công của NV05 ở CA01 và NV04 ở CA03. Ở lượt riêng, NV01 dùng phân công của mình ở CA01 còn nháp để xin đổi với NV04 ở CA03. **B.** Sau T01, NV01 và NV05 gửi hai đơn khác cặp cùng xin đổi với NV04 ở CA03. Quản lý duyệt đơn của NV01 trước, sau đó thử duyệt đơn của NV05. | **A.** Chặn gửi sai chủ sở hữu hoặc ca nháp, không tạo đơn. **B.** Đơn thứ hai báo lịch đã thay đổi, giữ PENDING và giữ nguyên chủ sở hữu sau lần duyệt đầu. |

**Ghi nhận khi có sản phẩm.** Mỗi kết quả M5 gồm mã ca thử, Git commit, máy/phiên bản SQL Server, thời điểm thử, người chạy, kết quả thực tế, đạt/trượt và liên kết bằng chứng. Khi có lỗi, ghi bước tái hiện, người sửa, phiên bản sửa và kết quả chạy lại trên máy còn lại. Ưu tiên lỗi làm lộ hồ sơ, xếp người không đủ điều kiện, công bố sai hoặc chỉ đổi được một trong hai lịch.

## Ca hồi quy bổ sung sau rà soát M1–M3 ngày 26/11

Các ca sau bổ sung cho T hiện có. Chạy trên SQL Server thử bằng `manage.py test lichca.test_m1_m3`.

| Liên quan | Thao tác và kết quả cần giữ |
|---|---|
| T01, T11, T13 | Ngày vào làm 24/11 chặn NV01 vào CA01 ngày 23/11 bằng `EMPLOYEE_NOT_STARTED`; đúng ngày 23/11 đạt. Đổi hồ sơ sau phân công thì công bố kiểm lại và giữ nháp nếu sai. Ngày làm thực đầu tiên tính sau khoảng nghỉ qua nửa đêm. |
| T12, T14A | Hai form cùng mở nhu cầu 2: phiên A lưu 3, phiên B sửa giờ trên form cũ bị `SHIFT_EDIT_CONFLICT`; DB giữ nhu cầu 3. Hai phiên SQL dùng cùng trạng thái chỉ một lần lưu. Token thiếu, bị sửa hoặc thuộc ca khác đều bị chặn. |
| T07, CL04 | Sau khi đổi 04/01 thành nghỉ và xếp CA04 thành 1/1, khóa `demo_nv02` rồi mở lại web. Giữ lịch nền, phân công và trạng thái khóa; web vẫn nhận HTTP. Lệnh seed riêng vẫn báo xung đột. |
| T08, T11 | Tạo hồ sơ và tài khoản mới, gắn bằng `configure_account`, xếp và công bố. Người đó thấy CA01, người khác không xem được bằng sửa tham số. Chặn người cấp quyền sai vai trò và không giành liên kết hồ sơ đã có. |
| T07, T11 | Hồ sơ mới có 0 dòng Chủ nhật vẫn bị chặn. Quản lý chi nhánh chính nhập đủ các ngày đã xác nhận thì phân được. Năm sai, lựa chọn sai, POST thiếu trường, thiếu CSRF, form cũ và truy cập ngoài phạm vi đều không thay dữ liệu. |
| T13, CL05 | Ca 25/10/2026 từ 02:45 UTC+02:00 đến 02:15 UTC+01:00 hiện đúng độ lệch trên chi tiết, lịch chi nhánh và lịch cá nhân; thời lượng 30 phút. |
| YC03–YC05 | Ca PHUC_VU chặn NV01 khi thiếu AN_TOAN_LD và DAO_TAO_PCCC; bổ sung đủ minh chứng thì lưu 1/1. Bộ JSON gốc được giữ nguyên để các T cũ tái lập được. |

## Ca hồi quy biểu mẫu hồ sơ và minh chứng ngày 27/11

Chạy `manage.py test lichca.test_profile_conflicts` trên SQL Server thử riêng. Bộ này bổ sung 12 kiểm thử cho hai phát hiện của [lượt rà lại](13_RA_SOAT_LAI_M1_M3.md).

| Liên quan | Thao tác và kết quả cần giữ |
|---|---|
| YC02, T11 | Hai tab mở NV05 đang hoạt động. Tab A ngừng hoạt động; tab B sửa tên trên form cũ bị `EMPLOYEE_EDIT_CONFLICT`. NV05 vẫn ngừng hoạt động, tên giữ bản đã lưu và CA01 vẫn 0/2 khi thử phân công. Tải lại form mới thì sửa tên được mà không bật lại nhân viên. |
| YC02, T04, T11 | Tab A bỏ CN02 khỏi nơi nhận ca hoặc đổi ngày vào làm thành 24/11. Tab B sửa hồ sơ từ form cũ bị chặn; không phục hồi CN02 hoặc ngày cũ. Ca ngày 23/11 vẫn bị `EMPLOYEE_NOT_STARTED`. |
| YC03–YC04, T02/T03 | Hai quản lý mở cùng minh chứng. Tab A rút hạn giấy NV01 về 22/11; tab B sửa ngày cấp trên form cũ bị `EVIDENCE_EDIT_CONFLICT`. Hạn và người xác minh của phiên A giữ nguyên, NV01 vẫn bị `DOCUMENT_EXPIRED` khi vào CA01. Kiểm cả khi chỉ người xác minh thay đổi và minh chứng không yêu cầu ngày hết hạn. |
| YC01–YC04, T11 | Thiếu, sửa chữ ký hoặc dùng trạng thái của hồ sơ/minh chứng khác đều không ghi được qua POST lẫn dịch vụ. Thiếu CSRF bị chặn. POST nhập sai rồi gửi lại vẫn dùng trạng thái ban đầu, không tự vượt qua cập nhật của phiên khác. |
| CL02, T14A | Hai phiên SQL Server dùng cùng trạng thái để sửa hồ sơ; chỉ một lượt lưu, lượt kia bị xung đột và DB giữ đúng bản thắng. Thử độc lập tương tự cho minh chứng. |
