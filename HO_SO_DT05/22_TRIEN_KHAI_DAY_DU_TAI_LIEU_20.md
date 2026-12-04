# Triển khai đầy đủ theo tài liệu 20 · 04/12/2026

Chủ dự án đã chỉ định [tài liệu 20](20_TRI_THUC_XAC_THUC_VA_CA_HOI_CON_MO.md) làm chuẩn và yêu cầu cập nhật AGENTS, thực hiện các phần thiếu, kiểm thử lại. Bản này thay thế trạng thái hiện hành của [lượt rà soát 248 bài](21_RA_SOAT_VA_HOAN_THIEN_M1_M4.md); giữ nguyên các sửa lỗi của lượt đó. Nguồn nền Git là `ef086bd09e622d6f8fa90bb2451d3d9a105a15c9` cộng các thay đổi chưa commit tại thời điểm kiểm. Bản bàn giao được commit/push theo yêu cầu tiếp theo của người dùng; xem thư HIEP-003 và lịch sử Git. Manifest kết quả xác định chính xác mã đã chạy.

## Kết quả triển khai

| Gói | Đã thực hiện | Điểm vào và kiểm chứng |
|---|---|---|
| 1 · Chứng từ và quyền | Mặc định chỉ IFSG_DAU, IFSG_NHAC, LMHV_SCHULUNG. Loại riêng theo chi nhánh/vị trí. LMHV miễn khi HR lưu căn cứ bằng nghề tương đương. HR độc quyền xác minh/duyệt tự khai và tệp riêng; chỉ Operations giảm/hủy ca đã công bố. | `models.py`, `access.py`, `profile_services.py`, `services.py`; màn chứng từ tùy chọn, form HR, xử lý ca. T16/T20. |
| 2 · Giờ, bình quân, nghỉ, đêm | Trần người lớn 10 h/24 h; >8 h phải có kỳ 24 tuần/6 tháng đạt bình quân. Lao động đêm dùng 4 tuần/1 tháng. Nghỉ 45 phút khi >9 h, từng đoạn ≥15 phút. Ngoại lệ nhà hàng ≥10 h theo dõi bù ≥12 h trong 4 tuần. | `compliance_rules.py`, `legal_rules.py`, `AveragingPeriod`, `CompensationDebt`; T21/T22/T25. |
| 3 · Chủ nhật, lễ, ngày nghỉ bù | Quỹ 15, tùy chọn 10 có căn cứ thỏa ước ở chi nhánh và hồ sơ. Lịch 16 bang và cờ địa phương. Chủ nhật sinh khoản 2 tuần, lễ ngày thường 8 tuần; nghỉ 35 h có trọn một ngày địa phương; mã nghỉ bù riêng trên lịch cá nhân. | `holidays.py`, `ProtectedRest`, dịch vụ đồng bộ nợ; T23/T24. |
| 4 · Tuổi, giờ ngoài, ca mở | Ngày sinh/đặc thù HR; dưới 18 kiểm 8 h/ngày, 40 h/5 ngày/tuần, nghỉ 12 h, nghỉ nội ca/giờ tối/lễ/Chủ nhật. HR khai báo ca ngoài. Nhân viên đăng ký ca OPEN, quản lý chọn, công bố cập nhật mới xác nhận lịch. | `ExternalWork`, `OpenShiftClaim`, `compliance_views.py`; T26–T28. |
| 5 · M5/M6 | Bộ kiểm SQL Server, kiểm trình duyệt thật, hướng dẫn người dùng, báo cáo M5, báo cáo kỹ thuật M6 và slide/kịch bản 15 phút. | [23](23_HUONG_DAN_SU_DUNG.md), [24](24_BAO_CAO_KIEM_THU_M5.md), [25](25_BAO_CAO_M6_VA_DEMO_15_PHUT.md). Máy Chung/nghiệm thu cần bằng chứng riêng. |

## Cấu trúc và luồng ghi

Schema có **21 model nghiệp vụ**. Năm bảng mới là `AveragingPeriod`, `ExternalWork`, `ProtectedRest`, `CompensationDebt`, `OpenShiftClaim`. Branch/Employee/EvidenceType thêm cấu hình và căn cứ. Bốn migration 0008–0011 đưa tổng lịch sử lên 12 mục, kể cả hai nhánh 0003 và điểm ghép 0006.

Mọi đường ghi ảnh hưởng lịch sử dụng `transaction.atomic()` và hàng khóa `ScheduleGate(id=1)`, đọc lại quyền/dữ liệu rồi đánh giá lịch dự kiến. Sửa dữ liệu HR gọi kiểm lại ca đã công bố, đồng bộ khoản nghỉ bù trong cùng giao dịch. Token ký kiểm cả tập bản ghi của nhân viên, chính sách hoặc danh mục để chặn form cũ. Hai quản lý chọn chỗ cuối chỉ một người thành công; hai HR dùng cùng trạng thái chỉ một lần lưu.

GET đánh giá chỉ đọc, không tạo công nợ. Dịch vụ ghi/`recheck_published_shifts` đồng bộ `OPEN`, `FULFILLED`, `OVERDUE`, `VOID`; màn hình tính quá hạn theo thời điểm hiện tại ngay cả trước lần đồng bộ kế tiếp. Khoản trong hạn hiển thị chờ bù; quá hạn chưa có nghỉ hợp lệ chặn xếp/công bố. Khoảng nghỉ đã bố trí được bảo vệ khỏi ca mới. Không cấn một khoảng nghỉ cho nhiều khoản. Khi nguồn làm việc bị gỡ/hủy, khoản cũ chuyển VOID và còn dấu vết.

| Màn hình mới | Đường dẫn |
|---|---|
| HR · Kỳ bình quân/giờ nơi khác/nghỉ bù | `/nhan-su/{id}/quy-tac/` |
| HR · Bang/ngoại lệ/thỏa ước | `/nhan-su/chinh-sach/{id}/` |
| HR · Loại chứng từ riêng | `/nhan-su/chung-tu-tuy-chon/` |
| Nhân viên · Ca mở và nghỉ bù | `/ca-mo/` |
| Quản lý · Chọn đăng ký ca mở | `/quan-ly/dang-ky-ca-mo/` |

## Nâng cấp database hiện có

Đã chạy migration trên `DT05_Demo` đến 0011 và đối chiếu các cột cũ trước/sau. **Khớp toàn bộ dữ liệu cũ**, ngoại trừ thay đổi có chủ đích: gỡ 5 yêu cầu vị trí thuộc loại GIAY_BEP/PCCC. Giữ 10 nhân viên, 49 chứng từ lịch sử, 16 ca, 11 phân công, 5 đơn đổi và 520 hàng lịch nền; không nạp lại seed lên database đang dùng. Năm bảng mới được tạo. Loại GIAY_BEP/PCCC cũ đánh dấu không áp dụng/custom, chứng từ/yêu cầu/lịch sử liên quan vẫn giữ.

Mốc dữ liệu cũ còn 49 chứng từ khác bộ cài mới 29 là có chủ đích: migration bảo toàn lịch sử. HR cần xác minh **ngày sinh, bang và các căn cứ mới** trước khi xếp tiếp; trường chưa biết giữ NULL/rỗng và trả NEED_DATA, không tự gán tuổi/bang giả cho hồ sơ đang dùng. Nếu còn web đang chạy với mã cũ, dừng rồi mở lại `start_server.cmd` để nạp phiên bản mới.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py showmigrations lichca
.\start_server.cmd
```

Trên máy khác dùng `.env` riêng và SQL Server riêng. Bộ JSON mới có 3 loại, 29 minh chứng, 12 yêu cầu vị trí, 16 ca/5 khoảng nghỉ ở bản đầy đủ. Fixture cũ tại `lichca/fixtures/legacy_du_lieu_mau*.json` chỉ phục vụ hồi quy với cờ `--include-custom-demo`, không được bật trong cài mặc định. `auto_import.sql` đã sinh lại cho 0011, nạp lặp/rollback và kiểm ràng buộc SQL được chạy trên database thử.

## Lựa chọn kỹ thuật và ranh giới

- **Bình quân:** chọn phương án cần kỳ được HR xác nhận đủ khai báo toàn kỳ; không mở tín dụng bù chưa xác minh. 24/4 tuần có đúng 168/28 ngày, kỳ 6/1 tháng bắt đầu ngày 1 và kết thúc trước tháng kế tiếp. Mẫu số là 480 phút × số ngày Thứ Hai–Thứ Bảy trong kỳ, cộng mọi ca nháp/đã công bố và giờ ngoài. Thêm ca ngắn cũng kiểm các kỳ bị ảnh hưởng. Kỳ chỉ phản ánh lịch/khai báo đã nhập, HR chịu trách nhiệm xác minh độ đầy đủ. [ArbZG §3](https://www.gesetze-im-internet.de/arbzg/__3.html), [§6](https://www.gesetze-im-internet.de/arbzg/__6.html).
- **Ngoại lệ nghỉ nhà hàng:** chọn cửa sổ 4 tuần trong các lựa chọn của đặc tả; cả hai nơi làm liên quan phải bật ngoại lệ. Khoản bù 12 h có nguồn riêng; không tự coi mọi khoảng trống lịch là nghỉ đã xác minh. [ArbZG §5](https://www.gesetze-im-internet.de/arbzg/__5.html).
- **Nghỉ bù:** hạn 2/8 tuần tính từ ngày nguồn 00:00 Berlin; khoảng nghỉ phải kết thúc trước hoặc đúng hạn, chứa trọn ngày nghỉ và ít nhất 35 giờ thực. Lễ trùng Chủ nhật dùng khoản Chủ nhật, không tạo hai khoản cho cùng ngày. [ArbZG §11](https://www.gesetze-im-internet.de/arbzg/__11.html).
- **Ca đêm:** >2 h trong 23–06, bánh mì 22–05; cờ HR hoặc ≥48 đêm/năm chọn kỳ ngắn. UTC bảo đảm thời lượng đúng ở đêm đổi DST; khoảng nửa mở tránh tính trùng điểm nối. [ArbZG §2](https://www.gesetze-im-internet.de/arbzg/__2.html).
- **Chưa thành niên:** dưới 15 chặn luồng thường; 15–17 dùng bộ riêng. 06–20 mặc định; 16–17 làm nhà hàng tới 22 chỉ trong khoảng ngày có căn cứ HR đã kiểm hạn chế ngày học. Không tự suy đoán lịch học. Không triển khai ngoại lệ 8,5 h/đào tạo đặc biệt ngoài phạm vi đã chốt. [JArbSchG §8](https://www.gesetze-im-internet.de/jarbschg/__8.html), [§11](https://www.gesetze-im-internet.de/jarbschg/__11.html), [§13](https://www.gesetze-im-internet.de/jarbschg/__13.html), [§14](https://www.gesetze-im-internet.de/jarbschg/__14.html), [§15](https://www.gesetze-im-internet.de/jarbschg/__15.html), [§17](https://www.gesetze-im-internet.de/jarbschg/__17.html), [§18](https://www.gesetze-im-internet.de/jarbschg/__18.html).
- **Lịch lễ:**16 bang, 2020–2099, có cờ Fronleichnam tại SN/TH, Mariä Himmelfahrt tại BY/Augsburg, trường hợp Berlin 08/05/2020 và 2025. Không biết bang/ngoài khoảng hỗ trợ báo NEED_DATA. HR cần xác nhận địa phương trước khi bật cờ. [Lịch lễ theo bang của Bundesbank](https://www.bundesbank.de/resource/blob/671010/004a37865a3c96af7ddc08e057c3833d/472B63F073F071307366337C94F8C870/zv-merkblatt-feiertage-data.pdf), trang 4–5.
- **Chứng từ:** hạn IfSG nhắc lại lấy hạn nhập và trần 24 tháng, không ghi đè dữ liệu khi đọc; nghề tương đương chỉ miễn LMHV, không miễn IfSG. [IfSG §43](https://www.gesetze-im-internet.de/ifsg/__43.html), [LMHV §4](https://www.gesetze-im-internet.de/lmhv_2007/__4.html).

Đây là bộ quy tắc theo tài liệu 20 đã triển khai; không bao gồm mọi trường hợp ngoại lệ/thỏa ước của toàn bộ luật lao động. Quỹ Chủ nhật tỷ lệ theo năm vào làm giữ quyết định DT05 đã chốt. Ứng dụng chưa có chấm công thực tế, tính lương, tối ưu tự động hoặc xác nhận khai báo với chủ sử dụng bên ngoài.

## Kiểm thử và bàn giao

Kết quả chốt, liên kết manifest/log, ảnh trình duyệt và đối chiếu nâng cấp nằm trong [báo cáo M5](24_BAO_CAO_KIEM_THU_M5.md). Các mốc M1–M4 đã có đường thực thi và hồi quy; việc nghiệm thu chính thức, bài cá nhân M1, chữ ký/người nhận M2/M4 và kiểm độc lập máy Chung cần minh chứng của chính người thực hiện. Gói 5 có đầy đủ tài liệu kỹ thuật để dùng và tổng duyệt, không tự thay thế các xác nhận này.
