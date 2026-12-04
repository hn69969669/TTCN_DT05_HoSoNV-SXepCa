# Tri thức nghiệp vụ đã xác thực & Quy chuẩn phát triển DT05 (Đã chốt)

**Đã áp dụng trong phiên04/12/2026:** chủ dự án yêu cầu trực tiếp dùng tài liệu này làm chuẩn, cập nhậtAGENTS và triển khai đầy đủ. [Báo cáo22](22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md) ghi model/route/quy tắc hiện có; [23](23_HUONG_DAN_SU_DUNG.md), [M5](24_BAO_CAO_KIEM_THU_M5.md), [M6/demo](25_BAO_CAO_M6_VA_DEMO_15_PHUT.md) là bộ bàn giao. Số192 và commit tại mục3 là **mốc xuất phát lịch sử**, không phải kết quả hiện hành. Không dùng số kiểm máyHiệp làm minh chứng kiểm độc lập máyChung.

**Ngày chốt:** 04/12/2026 · **Nhóm:** N01 (Nguyễn Hữu Hiệp & Lê Thành Chung) · **Trạng thái:** **Đã chốt 100% — Không còn câu hỏi mở.**

> **Chỉ thị cho các model AI và thành viên khi làm việc trong repo:** Toàn bộ các quyết định nghiệp vụ, ranh giới pháp lý, danh mục chứng từ và phân quyền dưới đây đã được chủ dự án xác nhận chính thức dựa trên luật Đức và chuẩn thực tế ngành nhà hàng Đức. **Không cần hỏi lại người dùng hay người hướng dẫn về các mục này** — dùng trực tiếp tài liệu này làm nguồn chuẩn để triển khai, nâng cấp mã nguồn `lichca`, dữ liệu mẫu và kiểm thử.

---

## 1. Bốn quyết định cốt lõi đã chốt chính thức

1. **Bỏ qua cảnh báo trễ mốc trên Google Sheet:** Trạng thái `0% / Chưa bắt đầu` của M1–M3 trên bảng Google Sheet đã được xác nhận là do lỗi/chưa đồng bộ trang Sheet, **không ảnh hưởng đến tiến độ hay đánh giá nhóm**. Các phiên AI không nhắc lại, không coi đây là vướng mắc hay rủi ro.
2. **Mở rộng đầy đủ quy tắc thời giờ làm việc theo luật Đức (không giới hạn ở 8h/11h):** Không khóa cứng ứng dụng ở mức mô phỏng 8 giờ/ngày và 11 giờ nghỉ giữa ca. Hệ thống cần mở rộng bao quát đầy đủ các quy định của [ArbZG](https://www.gesetze-im-internet.de/arbzg/BJNR117100994.html) và [JArbSchG](https://www.gastromatic.com/de/blog/gesetzliche-pausenzeiten/) (bù giờ 10h/24 tuần, ca đêm bù 4 tuần, ngoại lệ nhà hàng nghỉ 10h bù 12h trong 4 tuần, ngày nghỉ bù Chủ nhật 2 tuần / lễ 8 tuần nối 35h, lịch lễ 16 bang, lao động vị thành niên và khai báo giờ làm nhiều nơi).
3. **Bỏ giấy tờ nội bộ mặc định (`GIAY_BEP`), chỉ giữ đúng chuẩn luật & thực tế Đức + mục tùy chọn riêng:** Bộ chứng từ bắt buộc mặc định chỉ gồm **IfSG § 43 ban đầu**, **IfSG § 43 nhắc lại 24 tháng** và **LMHV § 4**. Xóa `GIAY_BEP` khỏi cấu hình/dữ liệu mẫu mặc định; cung cấp cơ chế **mục tùy chọn riêng (`optional/custom evidence`)** để doanh nghiệp tự thêm nếu có nhu cầu đặc thù.
4. **Phân quyền, xử lý ca sau công bố và đổi ca bám theo chuẩn thực tế ngành nhà hàng Đức:** Áp dụng đúng mô hình thực tế từ các hệ thống uy tín tại Đức ([e2n](https://hilfe.e2n.de/dokumentenverwaltung), [Papershift](https://help.papershift.com/de/schichtplanung/305), [Shiftbase](https://www.shiftbase.com/de/lexikon/schichttausch), [gastromatic](https://www.gastromatic.com/de/blog/gesetzliche-pausenzeiten/), [Gastamo](https://gastamo-job.de/blog/arbeitsrecht-gastronomie/)).

---

## 2. Đặc tả quy tắc pháp lý đầy đủ cần triển khai trong `lichca`

### 2.1. Thời giờ làm việc, nghỉ nội ca, nghỉ giữa ca & ca đêm (ArbZG § 2–§ 6, JArbSchG)

| Quy tắc | Chuẩn pháp lý & thực tế Đức | Yêu cầu kỹ thuật cần có trong hệ thống |
| :--- | :--- | :--- |
| **Giờ làm thực & trần 8h/10h ([ArbZG § 2, § 3](https://www.gesetze-im-internet.de/arbzg/__3.html))** | Giờ làm (`Arbeitszeit`) = thời lượng ca đã trừ nghỉ nội ca, cộng dồn mọi ca trong khung 24 giờ (kể cả ca gãy và đa chi nhánh). Chuẩn **8h/ngày**; được phép kéo dài tới tối đa **10h/ngày (600 phút)** nếu trung bình trong **6 tháng lịch hoặc 24 tuần** không vượt **8h/ngày làm việc** (48h/tuần theo tuần 6 ngày làm việc Thứ 2–Thứ 7). Tuyệt đối chặn >10h/ngày. | Nâng cấp `legal_rules.py` từ trần cứng 480 phút lên **cơ chế 2 tầng**: (a) chặn cứng >600 phút/24h, (b) cho phép >480–600 phút khi và chỉ khi bộ theo dõi kỳ bù `Ausgleichszeitraum` (24 tuần / 6 tháng lịch) xác nhận bình quân vẫn ≤8h/ngày làm việc (hoặc ghi nhận rõ công nợ giờ cần bù trong kỳ). |
| **Nghỉ nội ca ([ArbZG § 4](https://www.gesetze-im-internet.de/arbzg/ArbZG.pdf))** | Làm ≤6h: 0 phút; >6–9h: ≥**30 phút**; >9h: ≥**45 phút**. Không làm liên tục >6h không nghỉ. Chia nhiều đoạn thì **mỗi đoạn ≥15 phút** (nghỉ <15 phút như hút thuốc không tính là `Ruhepause`), phải ấn định trước. | Giữ nguyên và tái sử dụng `ShiftBreak` đã cài đặt hoàn chỉnh; bổ sung kiểm tra tự động ngưỡng **45 phút** khi mở trần >9h đến 10h. |
| **Nghỉ giữa 2 ca & ngoại lệ nhà hàng ([ArbZG § 5](https://www.gesetze-im-internet.de/arbzg/__5.html))** | Mặc định **≥11 giờ liên tục (660 phút)**. Riêng nhà hàng/lưu trú (`Gaststätten`, § 5 Abs. 2) được rút ngắn tối đa 1 giờ xuống **≥10 giờ (600 phút)** với điều kiện bắt buộc: **mỗi lần rút ngắn phải được bù bằng một khoảng nghỉ ≥12 giờ (720 phút) trong vòng 1 tháng lịch hoặc 4 tuần** ([PayeMesHeures](https://www.payemesheures.fr/de/blog/ruhezeit-11-stunden-arbzg), [Gastamo](https://gastamo-job.de/blog/arbeitsrecht-gastronomie/)). | Thêm cờ bật ngoại lệ `Gaststätten` theo chi nhánh + bảng theo dõi **công nợ bù nghỉ 12h (`RestCompensation`)**. Cho phép nghỉ 600–659 phút khi có cơ chế theo dõi bù trong 4 tuần/1 tháng lịch; cảnh báo/chặn nếu quá hạn bù chưa có khoảng nghỉ ≥720 phút. |
| **Ca đêm & DST `Europe/Berlin` ([ArbZG § 2, § 6](https://www.gesetze-im-internet.de/arbzg/ArbZG.pdf))** | Khung đêm: **23:00–06:00** (tiệm bánh **22:00–05:00**). Ca có **>2 giờ** trong khung đêm là `Nachtarbeit`. `Nachtarbeitnehmer` (luân phiên ca đêm hoặc ≥48 đêm/năm) khi làm quá 8h đến 10h phải bù trung bình 8h trong kỳ rút ngắn **1 tháng lịch hoặc 4 tuần** ([IHK Hannover](https://www.ihk.de/hannover/hauptnavigation/recht/aktuell3/auswirkungen-der-zeitumstellung-auf-arbeitszeit-und-verguetung2-7201368)). Đêm đổi giờ DST (25h tháng 10 / 23h tháng 3) tính theo **giờ thực tế UTC** ([ZeitFabrik](https://www.zeitfabrik.de/ratgeber/zeitumstellung-nachtschicht/)). | Giữ cơ chế lưu UTC và hiển thị độ lệch UTC cho giờ lặp Berlin. Bổ sung nhận diện `Nachtarbeit` / `Nachtarbeitnehmer` để tự động chuyển kỳ bù bình quân từ 24 tuần xuống **4 tuần / 1 tháng lịch**. |
| **Lao động vị thành niên ([JArbSchG](https://www.gastromatic.com/de/blog/gesetzliche-pausenzeiten/))** | Dưới 18 tuổi: tối đa **8h/ngày**, **40h/tuần**; nghỉ nội ca ≥**30 phút** khi làm >4,5–6h và ≥**60 phút** khi làm >6h (đoạn làm liên tục đầu tối đa 4,5h); cấm làm đêm và hạn chế Chủ nhật theo luật ([Gastamo](https://gastamo-job.de/blog/arbeitsrecht-gastronomie/)). | Thêm thuộc tính phân nhóm độ tuổi (`is_minor` hoặc `date_of_birth`) trên `Employee` để `legal_rules.py` tự động chuyển sang bộ kiểm tra `JArbSchG` cho nhân viên <18 tuổi. |
| **Làm việc nhiều nơi ([ArbZG § 2 Abs. 1](https://www.gesetze-im-internet.de/arbzg/ArbZG.pdf))** | Cộng dồn giờ làm và 11h nghỉ trên tất cả hợp đồng lao động của cùng một người; dựa trên nghĩa vụ khai báo của nhân viên (`Anzeigepflicht`) ([Zeit Digital](https://arbeitszeiterfassung-digital.de/blog/nebenjob-arbeitszeit-mehrfachbeschaeftigung/)). | Thêm bảng/mục cho **HR nhập lịch làm việc ngoài doanh nghiệp** do nhân viên khai báo để `evaluate_assignment` cộng dồn vào cửa sổ 24h và kiểm tra 11h nghỉ giữa ca. |

### 2.2. Chủ nhật, ngày nghỉ bù (`Ersatzruhetag`) & ngày lễ theo bang (ArbZG § 9–§ 12)

* **Quỹ Chủ nhật nghỉ ([ArbZG § 11 Abs. 1](https://www.gesetze-im-internet.de/arbzg/__11.html)):** Tối thiểu **15 Chủ nhật không làm việc/năm** (Chủ nhật nghỉ phép/ốm vẫn được tính là không làm việc theo [Schichtplanfibel](https://www.schichtplanfibel.de/dat/Schichtplan-Fibel%20Das%20Buch%20Auflage%204.pdf)). Với nhân viên vào giữa năm, giữ công thức tỷ lệ làm tròn lên `⌈15 × số Chủ nhật từ ngày vào làm đến 31/12 / tổng số Chủ nhật năm⌉` và chặn `NEED_DATA` khi thiếu lịch nền ngoài app (`SundayBaseline`). Hỗ trợ cấu hình hạ mức tối thiểu xuống **10 Chủ nhật/năm** chỉ khi chi nhánh/hợp đồng bật cờ có thỏa ước tập thể (`Tarifvertrag`, § 12).
* **Ngày nghỉ bù (`Ersatzruhetag`, [ArbZG § 11 Abs. 3–4](https://www.gesetze-im-internet.de/arbzg/__11.html)):**
  * Làm vào **Chủ nhật**: bắt buộc theo dõi cấp 1 ngày nghỉ bù (`Ersatzruhetag So`) trong vòng **2 tuần** kể từ Chủ nhật đó.
  * Làm vào **ngày lễ rơi vào ngày thường**: bắt buộc theo dõi cấp 1 ngày nghỉ bù (`ERT-FT`) trong vòng **8 tuần**.
  * Ngày nghỉ bù (24h) phải nối liền trực tiếp với 11h nghỉ (§ 5) thành **35 giờ liên tục không làm việc** (trừ lý do kỹ thuật/tổ chức đặc biệt).
  * Trên lịch ca phải gắn **mã ngày nghỉ bù riêng biệt**, không gộp chung với ngày nghỉ thường ([Gastamo](https://gastamo-job.de/blog/arbeitsrecht-gastronomie/)).
* **Lịch ngày lễ theo bang (`Bundesland`):** Gắn trường `federal_state` (16 bang của Đức) cho từng `Branch` để hệ thống xác định đúng ngày lễ của bang đó khi áp dụng quy tắc lễ và hạn nghỉ bù 8 tuần.

### 2.3. Danh mục giấy tờ & đào tạo bắt buộc (IfSG § 43 & LMHV § 4)

* **Mặc định chỉ có 3 loại chứng từ chuẩn luật & thực tế Đức:**
  1. `IFSG_DAU` (**Erstbelehrung — [IfSG § 43 Abs. 1](https://www.gesetze-im-internet.de/ifsg/__43.html)**): Sở Y tế (`Gesundheitsamt`) hoặc bác sĩ được ủy quyền cấp trước khi vào ngành; chứng nhận **không cũ quá 3 tháng** tính đến ngày làm thực phẩm lần đầu (`first_food_activity_on`), **không hợp thức hóa hồi tố**; sau khi nhận việc đúng hạn có **giá trị trọn đời** kể cả khi đổi chủ ([gastromatic](https://www.gastromatic.com/de/blog/gesundheitszeugnis-oder-ifsg-belehrung/), [Bundesportal](https://verwaltung.bund.de/leistungsverzeichnis/DE/leistung/99003002022000/herausgeber/HH-S1000020010000000159/region/020000000000)).
  2. `IFSG_NHAC` (**Folgebelehrung — [IfSG § 43 Abs. 4–5](https://www.gesetze-im-internet.de/ifsg/__43.html)**): Chủ sử dụng tổ chức khi nhận việc và nhắc lại định kỳ **24 tháng**, bắt buộc có xác nhận hồ sơ tham gia (`participation_documented`) và lưu sẵn sàng xuất trình tại cơ sở ([infektionsschutzbelehrung-online.de](https://infektionsschutzbelehrung-online.de/infektionsschutzbelehrung-im-betrieb-wer-ist-verantwortlich-fuer-wiederholungsschulungen/)).
  3. `LMHV_SCHULUNG` (**Hygieneschulung — [LMHV § 4](https://www.gesetze-im-internet.de/lmhv_2007/__4.html)**): Đào tạo vệ sinh cho vị trí tiếp xúc thực phẩm dễ hỏng/không đóng gói (không áp cứng chu kỳ theo luật; miễn nếu có bằng nghề/đào tạo tương ứng theo § 4 Abs. 2).
* **Loại bỏ `GIAY_BEP` khỏi mặc định:** Xóa `GIAY_BEP` khỏi seed/dữ liệu mẫu mặc định và các tài liệu yêu cầu bắt buộc.
* **Mục tùy chọn riêng (`is_optional` / `is_custom`):** Cho phép HR/Quản trị cấu hình thêm loại giấy tờ/đào tạo tùy chọn riêng (gắn theo vị trí nếu doanh nghiệp muốn theo dõi thêm, mặc định không có trong bộ chuẩn).

### 2.4. Phân quyền, xử lý ca sau công bố & đổi ca theo chuẩn thực tế Đức

| Vai trò | Thẩm quyền chuẩn thực tế | Căn cứ chuẩn ngành |
| :--- | :--- | :--- |
| **HR** | Quản lý hồ sơ nhân viên, xác minh chứng từ IfSG/LMHV (tài liệu mật), cấu hình loại giấy tờ tùy chọn, nhập lịch nền Chủ nhật và khai báo giờ làm ngoài doanh nghiệp. | Mô hình `Personalakte` & tài liệu mật của [e2n](https://hilfe.e2n.de/dokumentenverwaltung) theo DSGVO Art. 5(1)(c), BDSG § 26. |
| **Quản lý chi nhánh (`MANAGER`)** | Lập ca, phân công, công bố lịch, khôi phục/thay người trên ca mất điều kiện và duyệt đổi ca **trong chi nhánh mình**; khi nhận nhân sự từ chi nhánh khác chỉ thấy trạng thái đạt/chưa đạt, trùng giờ và đầu mối liên hệ (ẩn chi tiết chứng từ/hồ sơ). | Chuẩn phân quyền chi nhánh của [Papershift](https://help.papershift.com/de/schichtplanung/320) & DSGVO. |
| **Điều phối vùng (`OPERATIONS`)** | Tác nghiệp điều phối nhân sự liên chi nhánh trong phạm vi được giao và giữ thẩm quyền **giảm định biên** hoặc **hủy ca đã công bố** (bắt buộc nhập lý do vận hành để lưu vết). Với đơn vị nhỏ không có cấp vùng riêng, có thể cấp bổ sung vai trò qua `configure_account`. | Thực tế quản trị chuỗi nhà hàng Đức (tách quyền thay người tại chỗ với quyền cắt giảm định biên/hủy ca). |
| **Nhân viên (`Employee`)** | Xem lịch cá nhân, xem thông báo thay đổi, chia sẻ ca đã công bố, gửi/xác nhận đề nghị đổi ca (`WAITING_PARTNER` → `PENDING` → `APPROVED` trong cùng chi nhánh) và đăng ký nhận **Ca mở (`Offene Schicht`)** khi mở rộng. | Quy trình `Schichttausch` & `Offene Schicht` của [Shiftbase](https://www.shiftbase.com/de/lexikon/schichttausch) và [Papershift](https://help.papershift.com/de/schichtplanung/305) (§ 106 GewO). |

---

## 3. Thứ tự ưu tiên triển khai nâng cấp tiếp theo cho các model AI

Khi được yêu cầu tiếp tục phát triển hoặc hoàn thiện mã nguồn từ commit nền `22c7cb1b9769e0b5f2aff2fcd714dc2b5e6e71e4` (đang đạt **192/192** test Django SQL Server + **7/7** import SQL), thực hiện lần lượt theo 5 gói gọn, mỗi gói đều phải có migration sạch và test SQL Server xanh:

1. **Gói 1 — Làm sạch danh mục chứng từ & phân quyền thực tế:** Bỏ `GIAY_BEP` khỏi seed mặc định, thêm cơ chế chứng từ tùy chọn riêng (`is_custom`/quản trị thêm mới), và tách chặt quyền giảm định biên/hủy ca đã công bố cho `OPERATIONS` (có cấu hình rõ trong `configure_account`).
2. **Gói 2 — Mở rộng ArbZG § 3, § 5 Abs. 2 & § 6 (Bù giờ & bù nghỉ):** Mở trần 600 phút/24h kèm theo dõi bình quân `Ausgleichszeitraum` (24 tuần / 6 tháng thường; 4 tuần / 1 tháng cho `Nachtarbeitnehmer`), kiểm 45 phút nghỉ khi >9h, và bật ngoại lệ nhà hàng 10h nghỉ kèm sổ công nợ bù 12h trong 4 tuần.
3. **Gói 3 — Mở rộng ArbZG § 9–§ 12 (Nghỉ bù `Ersatzruhetag` & lễ 16 bang):** Gắn `federal_state` cho `Branch`, thêm lịch lễ theo bang, theo dõi mã ngày nghỉ bù 2 tuần sau Chủ nhật (`Ersatzruhetag So`) và 8 tuần sau lễ (`ERT-FT`) gắn liền 35h nghỉ, cộng tùy chọn quỹ 10 Chủ nhật theo `Tarifvertrag`.
4. **Gói 4 — Bao quát nhóm đặc thù & tính năng thực tế:** Thêm phân nhóm tuổi `JArbSchG` (<18 tuổi), mục HR khai báo giờ làm ngoài doanh nghiệp (`Mehrfachbeschäftigung`), và tính năng **Ca mở (`Offene Schicht`)** khi ca đã công bố thiếu người.
5. **Gói 5 — Kiểm thử độc lập, UAT M5 & Bàn giao M6:** Chạy lại toàn bộ test trên cả máy Hiệp và máy Chung, xuất Báo cáo kiểm thử M5 + Hướng dẫn sử dụng người dùng cuối, dựng slide demo 15 phút và Báo cáo thực tập M6.
