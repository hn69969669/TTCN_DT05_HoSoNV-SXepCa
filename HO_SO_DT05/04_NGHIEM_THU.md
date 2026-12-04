# Dữ liệu giả lập và kịch bản nghiệm thu DT05

## Bộ kiểm hiện hành theo tài liệu 20

Áp dụng [02](02_YEU_CAU.md), [22](22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md) và [báo cáo M5](24_BAO_CAO_KIEM_THU_M5.md). Bộ mặc định chỉ có 3 loại, 29 minh chứng ở bản đầy đủ; GIAY_BEP chỉ còn trong fixture hồi quy lịch sử được bật tường minh. Các log 227/248 bên dưới là lịch sử. Ca mẫu tháng 11 đã qua tại ngày 04/12: thử tương lai trên UI bằng ca mới, không đổi đồng hồ máy.

| Mã | Thao tác và kết quả cần kiểm |
|---|---|
| T20 | HR duyệt tự khai; Manager/Operations không duyệt/tải tệp. Manager không giảm/hủy ca đã công bố; Operations có lý do được làm. Cài mới 3 loại, LMHV miễn khi có căn cứ bằng nghề, loại riêng chỉ chặn vị trí/chi nhánh được gắn. |
| T21 | Người lớn ca 9 h không có kỳ bình quân bị chặn; đủ kỳ/khai báo/căn cứ và bình quân≤8 h được nhận; >10 h vẫn chặn. Thêm ca ngắn làm kỳ đã đủ giờ vượt hạn cũng bị chặn. |
| T22 | Ca>9 h có 45 phút nghỉ, từng đoạn≥15; nghỉ giữa ca 10–11 h chỉ khi ngoại lệ đúng nơi làm, sinh REST12; có khoản quá hạn chặn, bố trí 12 h hợp lệ khôi phục, xếp đè nghỉ bù bị chặn. |
| T23 | Làm Chủ nhật sinh khoản 2 tuần; lễ ngày thường sinh 8 tuần. HR bố trí 35 h có trọn ngày nghỉ Berlin, không giao giờ làm; không cấn hai khoản bằng cùng một khoảng; gỡ nguồn thì VOID. |
| T24 | Ngày Quốc tế Phụ nữ ởBE, các lễ theo 16 bang và lễ địa phương đúng cờ; thiếu bang báo NEED_DATA. Quỹ 10 thiếu căn cứ chi nhánh/hồ sơ bị chặn. |
| T25 | Cờ lao động đêm hoặc ≥48 đêm chuyển kỳ ngắn 4 tuần/1 tháng; khung đêm bánh mì 22–05 khác 23–06; DST tính phútUTC. |
| T26 | Thiếu ngày sinh trả NEED_DATA; dưới 15 chặn. Dưới 18:8 h/ngày, 40 h/5 ngày/tuần, nghỉ 12 h/nghỉ 30–60 phút, giờ tối theo xác nhận HR, hai Chủ nhật nghỉ/tháng. Giờ bên ngoài tham gia trùng/giờ/nghỉ/bình quân. |
| T27 | Nhân viên đăng ký ca OPEN còn chỗ → quản lý chọn → phân côngPENDING → công bố cập nhật → lịch cá nhân có ca. Từ chối cần lý do; sai phạm vi, hết chỗ hoặc đổi điều kiện phải chặn. |
| T28 | Hai phiên gửi cùng đăng ký chỉ 1 dòng; hai phiên chọn chỗ cuối chỉ 1 người; hai HR dùng một token chỉ 1 lần lưu. Form kiểu sai, thiếuCSRF, dữ liệu ngày/loại không hợp lệ không trả 500/không đổiDB. |

T18/T19 và toàn bộ T01–T17 giữ kiểm hồi quy theo bản mới. Nhật ký tự động/trình duyệt và các giới hạn kiểm thực tế ở báo cáo 24.

**Rà soát M1–M4 ngày 04/12/2026:** [báo cáo chốt, ánh xạ YC/CL và bằng chứng](21_RA_SOAT_VA_HOAN_THIEN_M1_M4.md) bổ sung **T18** cho cảnh báo hồ sơ đúng hiệu lực/căn cứ IfSG và **T19** cho quyền cá nhân của tài khoản nhiều vai trò. Hai bài này kiểm lại YC01/YC03/YC04/YC10/YC11 và CL01/CL05; không mở thêm phạm vi nghiệp vụ. Dùng báo cáo mới để đọc số test hiện hành, các con số ở các lượt cũ bên dưới là lịch sử.

**Đối chiếu bản tích hợp 0007 ngày 03/12/2026.** Bộ đầy đủ cài mới có 16 ca và 5 khoảng nghỉ. CA_MAU_NGHI làm 09:00–17:30 ngày 30/11, nghỉ hai lần 15 phút, làm thực 480 phút. Các T bên dưới dùng quyền HR/Quản lý/Điều phối hiện hành; T09/T10/T14B/C/T15 phải có đối tác xác nhận. T16–T17 là bổ sung ngày 03/12 cho hồ sơ tự khai và xóa ca nháp. Xem [bản 0.7](18_TOI_UU_LAP_CA_VA_DOI_CA.md), [kết quả kiểm lại](19_TICH_HOP_MAIN.md#kiểm-lại-phần-hiệp-ngày-03122026) và [kết quả bổ sung](#kết-quả-bổ-sung-ngày-03122026).

Toàn bộ hồ sơ và lịch dưới đây là dữ liệu hư cấu. [Bộ cơ bản](du_lieu_mau.json) có **2 chi nhánh, 1 vị trí, 5 nhân viên, 14 minh chứng, 52 hàng lịch nền Chủ nhật cho NV01,4 ca và 1 phân công**. Khi nạp cùng [phần mở rộng](du_lieu_mau_mo_rong.json), bộ đầy đủ có **5 chi nhánh, 5 vị trí, 10 nhân viên, 29 minh chứng, 520 hàng lịch nền Chủ nhật, 16 ca, 5 khoảng nghỉ, 11 phân công và 5 đơn đổi ca**. Ba trạng thái đơn trong bộ đầy đủ là dữ liệu đã chuẩn bị để đối chiếu khi thử chức năng.

**Bản 0.5 ngày 27/11:** bổ sung mốc lần đầu làm thực phẩm, nguồn IfSG và minh chứng LMHV; kiểm nghỉ nội ca và cửa sổ 24 giờ. [Căn cứ, ca kiểm bổ sung và giới hạn](16_TIEP_NHAN_PHAN_HOI_PHAP_LY_M1_M3.md). Kết quả cũ bên dưới gắn với phiên bản và ngày đã ghi.

## Bộ cơ bản dùng khi trao đổi M2

| Dữ liệu | Cách đọc và tình huống cần xem |
|---|---|
| CN01, CN02 và BEP | Hai chi nhánh có nhu cầu xếp ca bếp. Hồ sơ NV01 thuộc CN01 và có thể nhận ca ở cả hai nơi. Dùng để trao đổi quyền liên chi nhánh và kiểm trùng lịch. |
| NV01–NV05 và minh chứng | BEP mẫu yêu cầu IfSG ban đầu (IFSG_DAU), hướng dẫn lại (IFSG_NHAC) và kiến thức vệ sinh thực phẩm (LMHV_SCHULUNG). NV02 có IFSG_NHAC hết hạn 22/11/2026; NV03 thiếu IFSG_NHAC. NV01/NV05 đủ hồ sơ cho CA01. |
| CA01 và CA02 | Cả hai là ca nháp ngày 23/11. CA01 của CN01 cần 2 người và đang trống, làm từ 09:00 đến 17:30, nghỉ 12:00–12:30. CA02 của CN02 cần 1 người và trùng CA01 trong khoảng 12:00–16:00. |
| CA03 | Ca ngày 25/11 ở CN01, đã công bố với NV04 trong dữ liệu. Dùng mã phân công CA03-NV04 cho tình huống đổi ca với CA01 sau khi CA01 được công bố. |
| CA04 và lịch nền Chủ nhật | CA04 là ca nháp Chủ nhật 29/11. Lịch nền của NV01 có 37 Chủ nhật làm ngoài các ca ứng dụng và 15 Chủ nhật nghỉ. Ngày 29/11 nằm trong 15 ngày nghỉ đó. Một hàng thiếu nghĩa là chưa biết tình trạng của ngày đó. |

## Chuẩn bị dữ liệu để thử

- Khi nghiệm thu trên máy của từng thành viên, cài bộ đầy đủ vào database mới theo [quy trình kiểm thử Windows](15_HUONG_DAN_KIEM_THU_WINDOWS.md). Khi cần riêng bộ cơ bản, dùng `-BasicDemo` trong [hướng dẫn nạp mẫu](../scripts/HUONG_DAN_IMPORT.md) hoặc lệnh bên dưới sau khi migrate và tạo tài khoản quản lý local. Nạp lại cùng bộ và tài khoản phải báo tạo thêm 0 bản ghi. `runserver` chỉ khởi tạo mẫu khi chưa có dữ liệu nghiệp vụ.
- Để thử quyền, dùng HR `nhansu01`, quản lý `quanly01`/`quanly02`, Điều phối `dieuphoi01` và tài khoản nhân viên tương ứng trong bộ đầy đủ. HR bổ sung hồ sơ/minh chứng/lịch nền; quản lý và điều phối tác nghiệp ca. Đặt mật khẩu thử trên từng máy; bộ cơ bản cần quản trị kỹ thuật cấp các tài khoản/vai trò tương đương.
- Bắt đầu từng ca thử từ bộ mẫu gốc, sau đó áp dụng chuẩn bị trong bảng. Chọn rõ `tuan=2026-11-23` để đọc CA01/CA02, vì lịch mặc định dùng tuần hiện tại. Bộ tự động mô phỏng mốc 20/11/2026 cho các ca mẫu cần còn tương lai. Khi thử đổi ca và Q4 trên trình duyệt, tạo các ca tương lai và dùng hồ sơ, lịch nền bao phủ ngày đó. Hiển thị giờ theo Europe/Berlin.
- Migration chỉ nâng cấu trúc và giữ dữ liệu đang dùng. Database mẫu cũ có thể còn 15 ca/3 khoảng nghỉ; muốn kiểm đúng bộ đầy đủ hiện hành thì cài vào database thử mới, không dùng seed để ghi đè dữ liệu đã sửa.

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
| Q4 · Giảm hoặc hủy | Thử hai ca riêng. Với ca thứ nhất, quản lý gỡ người, Operations giảm định biên có lý do và công bố cập nhật. Với ca thứ hai, Operations xác nhận hủy có lý do. | Lưu định biên cũ/mới hoặc lý do hủy. Người có ca hủy chỉ thấy thông báo, lịch làm xác nhận không còn ca. |
| T11 · Phân quyền mới | Thử cùng một đường dẫn sửa minh chứng, xử lý ca với HR, quản lý chi nhánh khác và điều phối có quyền chi nhánh. | HR chỉ sửa hồ sơ thuộc phạm vi. Quản lý và điều phối chỉ xử lý ca được giao. Điều phối và chi nhánh nhận người không nhận chi tiết minh chứng ngoài quyền. |

[Quy tắc và quyền của bản 0.6](17_CA_SAU_CONG_BO_VA_CHU_NHAT.md).

## Kịch bản và kết quả mong đợi

Các dòng T01–T15 mô tả kết quả dự kiến của sản phẩm theo [phương án Q1–Q6 đang trình duyệt](05_XAC_NHAN_M2.md); T16–T17 là bổ sung ngày 03/12 cho hồ sơ tự khai và xóa ca nháp. Ghi kết quả chạy thực tế khi chức năng đã được triển khai.

| Mã | Chuẩn bị và thao tác | Kết quả mong đợi |
|---|---|---|
| T01 | Quản lý CN01 thêm NV01 rồi NV05 vào CA01, tải lại sau mỗi lần. Công bố. | 0/2 → 1/2 → 2/2. Sau công bố, đúng hai người thấy CA01 trong tuần 23/11. |
| T02 | Quản lý thêm NV02 vào CA01. Sau khi bị chặn, HR bổ sung IFSG_NHAC mới đã xác minh, hiệu lực 20–23/11; giữ dòng hết hạn 22/11. Quản lý thử phân lại. | Trả DOCUMENT_EXPIRED và giữ 0/2 trước bổ sung; sau đó lưu 1/2. Quản lý chi nhánh chủ quản đọc được chi tiết, HR là người sửa minh chứng. |
| T03 | Quản lý chọn NV03 cho CA01. HR bổ sung lần hướng dẫn lại đã xác minh và hồ sơ tham gia bao phủ 23/11, quản lý thử lại. | Trả EVIDENCE_MISSING và chỉ rõ IFSG_NHAC trong phạm vi được xem. Sau bổ sung lưu 1/2, giữ chứng nhận ban đầu. |
| T04 | Xếp NV01 vào CA01, quản lý CN02 thử xếp người đó vào CA02. | Chặn trùng 12:00–16:00, giữ CA02 trống. Thông báo cho CN02 chỉ nêu xung đột cần biết. |
| T05 | Tạo ca cho NV01 vào ngày 23/11 từ 18:00 đến 22:00. Ca sau vào ngày 24/11 làm 4 giờ, bắt đầu lần lượt lúc 08:59 và 09:00 trong hai lượt riêng. Lặp với thứ tự nhập đảo ngược trên dữ liệu sạch. | Khi tắt ngoại lệ nhà hàng, 10 giờ 59 phút bị chặn, đúng 11 giờ đạt; bật ngoại lệ thử riêngT22. Kiểm tra cả ca đứng trước và sau. |
| T06 | CA01 có 510 phút hiện diện, nghỉ 30 phút. Tăng phút kết thúc thành 17:31. Ở lượt khác dùng hai ca 00:00–04:30 và 15:30–19:01 cùng ngày thường cho NV01, không có nghỉ nội ca. | 480 phút đạt. Khi chưa có kỳ bình quân đã xác minh, 481 phút bị chặn ở cả hai cách tạo lịch, kể cả khi hai ca cách nhau đúng 11 giờ. Có kỳ đạt thì trên 480 đến 600 phút được kiểm theoT21; vượt 600 vẫn chặn. |
| T07 | Từ bộ mẫu gốc, thử gán NV01 vào CA04. Lượt hai khôi phục mẫu, đổi lịch nền ngày 04/01 từ làm thành nghỉ rồi thử. Lượt ba khôi phục mẫu, bỏ đúng hàng 04/01 của NV01 rồi thử. | 15 xuống 14 trả SUNDAY_QUOTA và giữ CA04 trống. 16 xuống 15 lưu được. Thiếu hàng 04/01 trả NEED_DATA với mã SUNDAY_DATA_MISSING và giữ CA04 trống. |
| T08 | Xếp NV01 vào CA01 nháp và xem lịch tuần 23/11 bằng tài khoản NV01. Sau đó xếp thêm NV05, công bố CA01 như T01 và xem lại cùng tuần. Đăng nhập NV02 rồi kiểm lịch cá nhân khi yêu cầu dữ liệu NV01. | Lần đầu ẩn CA01, sau công bố NV01 thấy ca. NV02 chỉ nhận được lịch của chính mình. |
| T09 | Trong lượt mô phỏng 20/11, hoàn tất T01. NV04 bật Sẵn sàng đổi cho CA03; NV01 chọn ca được chia sẻ và gửi. Thử quản lý duyệt sớm, sau đó NV04 đồng ý rồi quản lý duyệt và bấm lại. Trên trình duyệt dùng hai ca tương lai tương đương. | Gửi tạo WAITING_PARTNER, duyệt sớm bị SWAP_PARTNER_REQUIRED. Đối tác đồng ý sang PENDING. Sau duyệt CA01 có NV04/NV05, CA03 có NV01; mã phản ánh người mới và tắt chia sẻ. Duyệt lặp giữ kết quả, có người/thời điểm quyết định. |
| T10 | Chuẩn bị như T09, đối tác đã đồng ý và đơn ở PENDING. HR rút hạn IFSG_NHAC của NV04 trước ngày ca trong database thử, rồi quản lý thử duyệt. Sau đó quản lý từ chối có lý do. Ở lượt riêng, NV04 từ chối ngay khi WAITING_PARTNER. | Mất điều kiện chặn duyệt, giữ cả hai chủ sở hữu và PENDING. Quản lý từ chối sang REJECTED; đối tác từ chối sang DECLINED. Mỗi bên đọc được trạng thái/lý do phù hợp. |
| T11 | Quản lý CN02 thử đọc/sửa hồ sơ NV01 và công bố CA01 bằng URL trực tiếp. Quản lý CN01 thử sửa hồ sơ/minh chứng thay HR. HR ngừng hoạt động NV05 rồi quản lý thử xếp. Thử Điều phối chỉ có quyền CN02 xử lý CA01. | Chặn mọi đường đọc/ghi ngoài phạm vi và thao tác ghi hồ sơ sai vai trò, kể cả POST trực tiếp. Quản lý CN01 chỉ đọc hồ sơ; NV05 ngừng hoạt động bị chặn khi phân mới. |
| T12 | Tạo ca với ngày kết thúc riêng trước ngày bắt đầu, khoảng nghỉ ngoài ca/chồng nhau hoặc nhu cầu bằng 0. Công bố CA01 ở 1/2 người. Thử thêm người vào ca nháp đủ chỗ. Ở lượt hợp lệ tạo 09:00–17:30 nghỉ 11:00–11:15 và 14:00–14:15. | Dữ liệu sai báo đúng trường và không ghi. Ca thiếu người vẫn nháp, ca đầy giữ sức chứa. Ca hai lần nghỉ làm thực 480 phút sau tải lại. Giờ ra sớm hơn giờ vào khi chưa chọn ngày riêng được hiểu là ca qua đêm, không phải lỗi. |
| T13 | Trên mẫu gốc, rút hạn minh chứng IFSG_NHAC duy nhất của NV01 đến hết 23/11. Tạo ca BEP nháp ở CN01 từ 23/11 22:00 đến 24/11 06:00, nghỉ 23:45–00:15 và thử xếp NV01. Gia hạn đến hết 24/11 rồi thử lại. Ở lượt riêng từ mẫu gốc, rút hạn đến hết 23/11, tạo ca 23/11 22:00–24/11 00:00 và thử xếp NV01. | Ca qua đêm bị chặn khi giấy chỉ phủ 23/11 và lưu được sau khi gia hạn. Phút làm thực là 105 vào ngày 23 và 345 vào ngày 24. Ca kết thúc đúng 00:00 lưu được với giấy hết hạn 23/11 vì ngày cuối thực sự làm là 23. |
| T14 | A. CA01 nháp có NV01, hai phiên cùng thêm NV04/NV05 vào chỗ cuối. B. Khôi phục mẫu, gửi và được đối tác xác nhận như T09 rồi hai phiên cùng duyệt. C. Mô phỏng lỗi giữa hai lần ghi phân công. | A. Đúng hai phân công sau commit, một thao tác bị chặn. B. Chỉ một lần đổi có hiệu lực. C. Cả hai chủ sở hữu, mã phân công, chia sẻ và trạng thái đơn quay về trước lỗi. |
| T15 | **A.** Thử gửi sai chủ sở hữu, ca nháp, ca không được chia sẻ hoặc giả mạo người phản hồi. **B.** Sau T01, NV04 chia sẻ CA03; NV01 và NV05 gửi hai đơn khác cặp cùng nhắm ca đó, NV04 đồng ý cả hai. Quản lý duyệt đơn NV01 trước rồi thử đơn NV05. | **A.** Chặn đúng quyền/trạng thái và không ghi thay đổi ngoài quyền. **B.** Đơn thứ hai trả SWAP_STALE, giữ PENDING và giữ chủ sở hữu sau lần duyệt đầu. |
| T16 | NV02 đăng nhập, mở **Hồ sơ của tôi**, sửa số điện thoại/email liên hệ rồi tải lại. Gửi gia hạn IFSG_NHAC chỉ bằng bàn phím, không tệp; gửi IFSG_NHAC có và không có PDF. HR CN01 duyệt yêu cầu; Quản lý CN01 phải bị chặn; thử trả lại không lý do, trả lại có lý do rồi NV02 gửi lại; thử tải tệp bằng tài khoản chi nhánh khác. | Liên hệ mới giữ sau tải lại; dữ liệu tự nhập và trạng thái **Chờ xác nhận** hiển thị đúng, kể cả không tệp. Duyệt tạo `Evidence` mới và đánh giá lại ca đã công bố; trả lại bắt buộc lý do; gửi lại giữ yêu cầu cũ. Giấy IFSG_NHAC cũ hết hạn vẫn chặn NV02. Tệp ngoài quyền trả 404, không lộ URL lưu trữ. |
| T17 | Quản lý mở ca nháp trống và ca nháp có hai người, bấm **Xóa ca nháp**, kiểm xem trước rồi **Quay lại**. Mở lại và xác nhận xóa; sau đó thử ca đã công bố, ca có lịch sử đổi ca, chi nhánh khác và hai người cùng xóa. | Xem trước đúng mã ca, giờ, số người và danh sách bị gỡ; ca trống ghi **Chưa có nhân viên**. Quay lại không đổi dữ liệu. Xác nhận xóa ca, phân công nháp và khoảng nghỉ trong một giao dịch; ca đã công bố/có lịch sử bị giữ nguyên; người ngoài phạm vi bị chặn; hai người cùng xóa chỉ một lần thành công. |

**Ghi nhận khi có sản phẩm.** Mỗi kết quả M5 gồm mã ca thử, Git commit, máy/phiên bản SQL Server, thời điểm thử, người chạy, kết quả thực tế, đạt/trượt và liên kết bằng chứng. Khi có lỗi, ghi bước tái hiện, người sửa, phiên bản sửa và kết quả chạy lại trên máy còn lại. Ưu tiên lỗi làm lộ hồ sơ, xếp người không đủ điều kiện, công bố sai hoặc chỉ đổi được một trong hai lịch.

## Ca hồi quy bổ sung sau rà soát M1–M3 ngày 26/11

Các ca sau bổ sung cho T hiện có. Chạy trên SQL Server thử bằng `manage.py test lichca.test_m1_m3`.

| Liên quan | Thao tác và kết quả cần giữ |
|---|---|
| T01, T11, T13 | Ngày vào làm 24/11 chặn NV01 vào CA01 ngày 23/11 bằng `EMPLOYEE_NOT_STARTED`; đúng ngày 23/11 đạt. Đổi hồ sơ sau phân công thì công bố kiểm lại và giữ nháp nếu sai. Ngày làm thực đầu tiên tính sau khoảng nghỉ qua nửa đêm. |
| T12, T14A | Hai form cùng mở nhu cầu 2: phiên A lưu 3, phiên B sửa giờ trên form cũ bị `SHIFT_EDIT_CONFLICT`; DB giữ nhu cầu 3. Hai phiên SQL dùng cùng trạng thái chỉ một lần lưu. Token thiếu, bị sửa hoặc thuộc ca khác đều bị chặn. |
| T07, CL04 | Sau khi đổi 04/01 thành nghỉ và xếp CA04 thành 1/1, khóa `demo_nv02` rồi mở lại web. Giữ lịch nền, phân công và trạng thái khóa; web vẫn nhận HTTP. Lệnh seed riêng vẫn báo xung đột. |
| T08, T11 | Tạo hồ sơ và tài khoản mới, gắn bằng `configure_account`, xếp và công bố. Người đó thấy CA01, người khác không xem được bằng sửa tham số. Chặn người cấp quyền sai vai trò và không giành liên kết hồ sơ đã có. |
| T07, T11 | Hồ sơ mới có 0 dòng Chủ nhật vẫn bị chặn. HR của chi nhánh chủ quản nhập đủ ngày đã xác nhận trong kỳ thì phân được. Năm/lựa chọn sai, POST thiếu trường, thiếu CSRF, form cũ, sai vai trò hoặc ngoài phạm vi đều không thay dữ liệu. |
| T13, CL05 | Ca 25/10/2026 từ 02:45 UTC+02:00 đến 02:15 UTC+01:00 hiện đúng độ lệch trên chi tiết, lịch chi nhánh và lịch cá nhân; thời lượng 30 phút. |
| YC03–YC05 | Ca PHUC_VU chặn NV01 khi thiếu AN_TOAN_LD và DAO_TAO_PCCC; bổ sung đủ minh chứng thì lưu 1/1. Bộ JSON gốc được giữ nguyên để các T cũ tái lập được. |

## Ca hồi quy biểu mẫu hồ sơ và minh chứng ngày 27/11

Chạy `manage.py test lichca.test_profile_conflicts` trên SQL Server thử riêng. Bộ này bổ sung 12 kiểm thử cho hai phát hiện của [lượt rà lại](13_RA_SOAT_LAI_M1_M3.md).

| Liên quan | Thao tác và kết quả cần giữ |
|---|---|
| YC02, T11 | Hai tab mở NV05 đang hoạt động. Tab A ngừng hoạt động; tab B sửa tên trên form cũ bị `EMPLOYEE_EDIT_CONFLICT`. NV05 vẫn ngừng hoạt động, tên giữ bản đã lưu và CA01 vẫn 0/2 khi thử phân công. Tải lại form mới thì sửa tên được mà không bật lại nhân viên. |
| YC02, T04, T11 | Tab A bỏ CN02 khỏi nơi nhận ca hoặc đổi ngày vào làm thành 24/11. Tab B sửa hồ sơ từ form cũ bị chặn; không phục hồi CN02 hoặc ngày cũ. Ca ngày 23/11 vẫn bị `EMPLOYEE_NOT_STARTED`. |
| YC03–YC04, T02/T03 | Hai tài khoản HR có quyền mở cùng minh chứng. Tab A rút hạn giấy NV01 về 22/11; tab B sửa ngày cấp trên form cũ bị `EVIDENCE_EDIT_CONFLICT`. Hạn và người xác minh của phiên A giữ nguyên, NV01 vẫn bị `DOCUMENT_EXPIRED` khi vào CA01. Kiểm cả khi chỉ người xác minh thay đổi và minh chứng không yêu cầu ngày hết hạn. |
| YC01–YC04, T11 | Thiếu, sửa chữ ký hoặc dùng trạng thái của hồ sơ/minh chứng khác đều không ghi được qua POST lẫn dịch vụ. Thiếu CSRF bị chặn. POST nhập sai rồi gửi lại vẫn dùng trạng thái ban đầu, không tự vượt qua cập nhật của phiên khác. |
| CL02, T14A | Hai phiên SQL Server dùng cùng trạng thái để sửa hồ sơ; chỉ một lượt lưu, lượt kia bị xung đột và DB giữ đúng bản thắng. Thử độc lập tương tự cho minh chứng. |

## Kết quả bổ sung ngày 03/12/2026

Chạy trên máy `hiepnh` với SQL Server thử riêng, working tree trên HEAD `dcb5c1778b3a5d6c3200240f4108aa065dff4b71`, chưa commit/push bản sửa. Lượt chốt 20:04:02–20:10:50 ngày 03/12/2026 (UTC+07:00), mã chạy giữ nguyên trong lượt và đã đối chiếu bằng `--verify`:

| Hạng mục | Kết quả thực tế |
|---|---|
| Django toàn bộ | **227/227 đạt**, 299,220 giây; không bài bỏ qua. Xem [log chốt](../PHOI_HOP_AI/hiep/bang_chung/20261203-200402-9edf7e/django_tests.txt). |
| Tính năng mới | 35 bài trong `test_draft_delete`/`test_self_service`, cùng đạt trong bộ đầy đủ; gồm PDF, PNG và đào tạo không có hạn. Lượt 34 bài trước được giữ riêng trong thư mục ảnh/log cũ. |
| Import SQL | **7/7 PASS**: cài mới, khớp migration, nạp lặp, bù mẫu thiếu, rollback xung đột, constraint bị vô hiệu và nâng bộ mẫu cơ bản. Nâng schema 0006→0007 được kiểm trong bộ Django, không tính thành bài import riêng. |
| Cấu hình | `manage.py check` sạch; `makemigrations --check --dry-run` trả `No changes detected`; `showmigrations lichca` đủ 8 mục đến 0007; `pip check` sạch |
| Giao diện | 18 ảnh tại [thư mục bằng chứng](../PHOI_HOP_AI/hiep/bang_chung/20261203-ho-so-ca-nhap-ui/), gồm ba vai trò, máy tính/điện thoại, màn 320 px, lỗi nhập, tệp PDF và xóa ca |

T16/T17 đạt ở mức tự động và các thao tác trình duyệt đã nêu trên dữ liệu hư cấu. [Bằng chứng JSON chốt](../PHOI_HOP_AI/hiep/bang_chung/20261203-200402-9edf7e/ket_qua.json) ghi SHA, thay đổi local và dấu vân tay mã chạy. Chưa có kết quả độc lập từ Chung, chưa thử trên điện thoại vật lý hoặc xác minh zoom trình duyệt 200%. Một số ảnh dài từ trình duyệt tích hợp có bề rộng nhỏ hơn viewport chọn 16 px; không dùng chúng để kết luận toàn bộ trang không tràn ngang. Các quyết định một người duyệt/tệp tùy chọn đã được người dùng chốt trong kế hoạch; nghiệm thu với người hướng dẫn ghi riêng.
