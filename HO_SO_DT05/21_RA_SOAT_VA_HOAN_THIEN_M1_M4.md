# Rà soát và hoàn thiện M1–M4 · 04/12/2026

**Bản lưu lượt rà soát trước mở rộng:** kết quả248 và câu hỏi chọn nguồn trong báo cáo này thuộc lượt18:06 ngày04/12. Sau đó người dùng đã trả lời lấy tài liệu20 làm chuẩn và yêu cầu triển khai đầy đủ. [Báo cáo22](22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md) thay thế trạng thái hiện hành và đã xử lý các chênh lệch phạm vi ghi dưới đây. Giữ bản này để truy vết lỗi/bằng chứng trước mở rộng.

Đối chiếu tại repo trên máy Hiệp, nguồn nền `ef086bd09e622d6f8fa90bb2451d3d9a105a15c9` cộng các thay đổi của lượt này. Phạm vi gồm môi trường/khởi tạo M1, hồ sơ yêu cầu M2, phân ca/công bố M3 và đổi ca M4; kiểm hồi quy cả hồ sơ tự khai và xóa ca nháp đã có. Kết quả kỹ thuật và xác nhận mốc của người hướng dẫn được ghi riêng.

**Chênh lệch nguồn yêu cầu cần xử lý:** trong working tree còn có `AGENTS_cap_nhat.md` và [tài liệu tri thức 20](20_TRI_THUC_XAC_THUC_VA_CA_HOI_CON_MO.md) chưa được Git theo dõi, tự ghi các quyết định mới đã chốt. Hai tệp yêu cầu mở rộng đáng kể so với `AGENTS.md` người dùng cung cấp và đặc tả 02/03 hiện hành. Lượt sửa mã này theo phạm vi M1–M4 của 02/03; bảng chênh lệch bên dưới ghi rõ các yêu cầu mới chưa được triển khai. Số test đạt không chứng minh đã đáp ứng phần mở rộng đó. Đã hỏi người dùng chọn nguồn chuẩn, chưa tự thay phạm vi đang dùng.

## Kết luận theo mốc

| Mốc | Đã có và đã đối chiếu | Phần chưa thể đóng bằng kết quả máy Hiệp |
|---|---|---|
| M1 · Môi trường và khởi động | README, script cài/chạy, migration, hai bộ seed chạy lặp/rollback, cấu hình riêng từng máy; bộ kiểm có kiểm bảo toàn dữ liệu khi mở lại web. | Bài đầu vào, nhật ký/sản phẩm riêng của mỗi thành viên và đánh giá M1 chính thức chưa có minh chứng bổ sung trong lượt này. Máy Chung vẫn chưa có kết quả độc lập trong repo. |
| M2 · Yêu cầu và thiết kế | Có kế hoạch, YC01–YC11/CL01–CL05, Q1–Q6, sơ đồ/quy trình, bộ mẫu, đặc tả và phạm vi đề xuất. Đã so route/view/model/dịch vụ với bảng yêu cầu; YC12–YC13 được ghi rõ là bổ sung. | Phiếu 05 còn thiếu người/ngày/kênh trao đổi, bản đã gửi và xác nhận chính thức của nghiệp vụ/người hướng dẫn. Phản hồi kỹ thuật đã nhận trước đây không thay các ô xác nhận này. |
| M3 · Hồ sơ, phân ca và công bố | GET/POST theo vai trò/phạm vi, đánh giá điều kiện ở mọi chi nhánh, giờ Berlin/UTC, ca qua đêm/đổi giờ, nhiều lần nghỉ, quỹ Chủ nhật, form cũ, sức chứa, công bố và xử lý sau công bố đều có code và kiểm thử. Đã sửa sự không nhất quán của cảnh báo hồ sơ trong lượt này. | Chung cần tự chạy T01–T08/T11–T14 và ghi thao tác/ảnh trên máy mình; hai thành viên cần minh chứng phần trình diễn cá nhân và đánh giá của người hướng dẫn. |
| M4 · Hoán đổi và trường hợp đặc biệt | Chia sẻ → WAITING_PARTNER → đúng đối tác đồng ý → PENDING → quản lý/Điều phối duyệt; kiểm hai lịch, chủ sở hữu, ca tương lai, duyệt lặp, tranh chấp và rollback. Đã sửa quyền đọc đơn cá nhân khi tài khoản có thêm vai trò chi nhánh. | Chưa có biên bản thử chéo máy Chung hoặc minh chứng gửi/nhận bản M4 với người hướng dẫn. Cần xác nhận phạm vi Q1–Q6 còn mở trước khi kết luận hoàn thành mốc chính thức. |

Không tìm thấy luồng YC01–YC11 nào chỉ nằm trên giấy mà thiếu route/dịch vụ tương ứng. Kết luận này áp dụng cho phạm vi mô phỏng đang mô tả trong repo, không mở thêm cơ chế tính lương, tối ưu tự động, nghỉ bù hoặc ngoại lệ pháp lý.

## Các lỗi đã tái hiện và sửa

### 1. Gia hạn tương lai làm mất cảnh báo hết hạn hiện tại

Trước sửa, `collect_evidence_alerts` coi một chứng từ có hạn xa là đủ để bỏ toàn bộ cảnh báo cùng loại, kể cả `valid_from` ở tương lai. Ví dụ tại 23/11, GIAY_BEP của NV02 hết hạn 22/11; thêm giấy hiệu lực 01/12 thì trang hồ sơ không còn cảnh báo mặc dù NV02 vẫn bị chặn xếp CA01.

Sau sửa, chọn chứng từ đã bắt đầu hiệu lực và đủ căn cứ để đánh giá hôm nay. Giấy chưa hiệu lực hiển thị **Chưa có hiệu lực**; không che giấy đang hết/sắp hết hạn hoặc thiếu hạn. Khi giấy gia hạn thực sự bắt đầu và đủ điều kiện, cảnh báo cũ mới được thay. Mỗi loại vẫn chỉ có một cảnh báo ưu tiên; các bản ghi lịch sử giữ nguyên.

### 2. Cảnh báo IfSG không dùng cùng căn cứ với phân ca

Trước sửa, màn hình chỉ đọc `valid_until`, có thể ghi **Còn hiệu lực/Vô thời hạn** cho hướng dẫn lại đã quá 24 tháng, thiếu hồ sơ tham gia, thiếu mốc làm thực phẩm lần đầu hoặc sai nguồn cấp. Bộ phân ca đã chặn các trường hợp này.

Sau sửa, phân ca và cảnh báo dùng chung phép kiểm nguồn/mốc IfSG và `evidence_expiry`. Hạn hướng dẫn lại được tính bằng hạn đã nhập và trần 24 tháng, không ghi đè hạn chứng từ trong DB hoặc trên đối tượng đang đọc. Thiếu căn cứ báo `NEED_DATA`; căn cứ không hợp lệ báo `INVALID_EVIDENCE`. Các ngưỡng Q1–Q3 đang dùng được giữ nguyên.

### 3. Vai trò chi nhánh làm mất quyền mở đơn đổi ca của chính nhân viên

Trước sửa, `/doi-ca/{id}/` tự chọn chế độ quản lý chỉ vì tài khoản có bất kỳ chi nhánh được quản lý. Người gửi/đối tác có thêm vai trò ở CN02 nhận 404 khi mở đơn cá nhân ở CN01; đối tác không mở được trang để đồng ý.

Sau sửa, quyền quản lý được xét trên đúng đơn. Nếu không quản lý hai ca của đơn, máy chủ kiểm quyền cá nhân theo chủ sở hữu gốc. Người liên quan đọc/phản hồi được đơn của mình; người ngoài vẫn 404, tài khoản CN02 vẫn không được duyệt đơn CN01. Đây là bảo toàn quyền của tài khoản nhiều vai trò đã có trong dữ liệu; lệnh `configure_account` vẫn yêu cầu tài khoản nghiệp vụ riêng theo thiết kế cài đặt.

### 4. Tài liệu tiếp tục và hướng dẫn kiểm còn lấy bản cũ làm hiện hành

Đã cập nhật đầu README, chỉ mục hồ sơ, bước tiếp theo, hướng dẫn Windows, yêu cầu/thiết kế/nghiệm thu và trạng thái máy Hiệp để trỏ tới lượt rà này. Các báo cáo cũ giữ ngày và kết quả lịch sử. Không sửa thư/bằng chứng hoặc trạng thái của máy Chung; không tự ghi đã nhận xác nhận hoặc đã gửi bản M4.

## Đối chiếu yêu cầu với mã và kiểm thử

| Yêu cầu | Điểm thực thi chính | Kiểm hồi quy đã rà |
|---|---|---|
| YC01, CL01 · Đăng nhập/quyền | `access.py`, bộ lọc view và kiểm lại trong dịch vụ ghi; Admin nghiệp vụ chỉ đọc. | `test_admin`, `test_assignments`, `test_profiles`, `test_legal_rules.LegalPrivacyTests`, `test_m4_access` |
| YC02 · Hồ sơ | `save_employee`, `EmployeeForm`, token trạng thái và quyền HR chi nhánh gốc. | `test_profiles`, `test_profile_conflicts`, `test_m1_m3.EmploymentStartTests` |
| YC03–YC04, CL05 · Giấy tờ/đào tạo | `save_evidence`, `_evidence_issues`, `_ifsg_record_issue`, `evidence_expiry`, cảnh báo hồ sơ. | `test_profiles`, `test_legal_rules.LegalEvidenceTests`, `test_dashboard`, `test_evidence_alerts` |
| YC05 · Lập/sửa ca | `create_shift`, `edit_shift`, form ngày/giờ/nghỉ; `ShiftBreak`. | `test_shift_management`, `test_shift_edit`, `test_schedule_ux`, `test_interface` |
| YC06, CL02 · Phân công/sức chứa | `assign_employee`, `remove_assignment`; atomic và `ScheduleGate`. | `test_assignments.CA01CommitTests`, `test_shift_management`, `test_m1_m3.StaleShiftFormTests` |
| YC07 · Trùng giờ/giờ làm/nghỉ | `_work_and_rest_issues`, `work_intervals`, `pause_problems`, tính thời lượng UTC. | `test_assignments.DemoScheduleRuleTests`, `test_legal_rules.LegalScheduleTests`, `test_shift_edit` |
| YC08 · Chủ nhật | `_sunday_issues`, `sundays_in_employment_year`, `save_sunday_baseline`. | `test_assignments`, `test_m1_m3.SundayInputTests`, `test_legal_rules`, `test_published_adjustment` |
| YC09, CL03 · Công bố/lịch cá nhân/xử lý | `publish_shift`, `_refresh_published_assignments`, `adjust_published_shift`, `personal_schedule`. | `test_publication`, `test_published_adjustment`, `test_integration`, `test_interface` |
| YC10–YC11, CL01–CL03 · Đổi ca | `share_assignment`, `request_swap`, `respond_swap`, `evaluate_swap`, `decide_swap`; URL cũ dùng cùng dịch vụ. | `test_swaps`, `test_schedule_ux.SwapFlowTests`, `test_schedule_ux.SwapConcurrencyTests`, `test_integration`, `test_m4_access` |
| CL04 · Cài/nâng cấp/nạp lặp | Migration đến 0007, `seed_demo`, `setup_database`, `auto_import.sql`. | `tests`, các bài nâng cấp trong `test_integration`/`test_schedule_ux`/`test_self_service`, 7 bài `verify_sql_import.py` |
| YC12–YC13/CL06 · Bổ sung đã có | Tự khai/duyệt/tệp private và xóa ca nháp qua dịch vụ. | `test_self_service`, `test_draft_delete`; cùng chạy trong bộ đầy đủ để bắt ảnh hưởng lan sang phần bổ sung. |

## Kết quả thực chạy

- Trước sửa: toàn bộ **235/235** bài nền đạt trên SQL Server trong **210,783 giây**. Điều này cho thấy bộ cũ chưa bắt hai nhóm lỗi vừa bổ sung.
- Thêm 10 bài cảnh báo: trước sửa **5 thất bại, 3 lỗi, 2 đạt**; lỗi gồm không tìm thấy cảnh báo đáng lẽ phải có. Sau sửa, 10 bài mới và 26 bài cảnh báo/pháp lý hiện có cùng đạt **36/36**, **8,055 giây**.
- Thêm 3 bài quyền M4: trước sửa có 3 assertion thất bại trong 2 bài (người gửi thử cả Quản lý và Điều phối), bài chặn người ngoài đạt. Sau sửa cùng các bài đổi ca/tích hợp: **23/23 đạt**, **43,914 giây**.
- Lượt chốt **18:06:18–18:10:21 ngày 04/12/2026 (UTC+07:00)**: **248/248 Django đạt**, **172,709 giây**, **0 bài bỏ qua**; **7/7 import SQL đạt** và tự dọn database thử; 5 kiểm Python/kết nối SQL, Django, migration, model và thư viện đạt. Đủ 8 migration đến 0007; `No changes detected`, `No broken requirements found`.
- Công cụ phối hợp: **7/7 đạt**, **0,094 giây**, chạy riêng và không cộng vào 248 bài ứng dụng.
- [Manifest chốt và checksum từng log](../PHOI_HOP_AI/hiep/bang_chung/20261204-180618-a55eef/ket_qua.json) · [tóm tắt tự động](../PHOI_HOP_AI/hiep/bang_chung/20261204-180618-a55eef/KET_QUA.md). `--verify` trả **VERIFIED logs and runtime source / RESULT: DAT**. Dấu vân tay mã chạy: `3c2df314f0bdd3ab43d1412c1c9ffa071ae2be942fb6d7b9fef74c7d5a51eacf`; mã giữ nguyên trong lượt. Manifest ghi rõ các thay đổi runtime chưa commit so với SHA nguồn nền, không dùng riêng SHA nền để nhận bản sửa.
- [Log tái hiện trước/sau và checksum bổ sung](../PHOI_HOP_AI/hiep/bang_chung/20261204-180618-a55eef/regressions/sha256.json) giữ các lượt 235 bài nền, cảnh báo, quyền M4 và kiểm công cụ. Kiểm liên kết/điểm neo nội bộ trong các tài liệu đã sửa đạt; `git diff --check` sạch. Checksum bổ sung dùng SHA-256 byte gốc, tách khỏi manifest tự động của lượt đầy đủ.

Nhật ký tái hiện và kiểm cục bộ nằm trong `.local/audit-m1-m4-20261204/`. Lượt đầu trong sandbox không kết nối được SQL Server do thông tin xác thực Windows/SSL; đã chạy lại bằng quyền tài khoản Windows và thành công, không đổi `.env` hay cấu hình mã hóa của ứng dụng.

Không thêm/sửa model hoặc migration. Các bài ghi/chạy đồng thời dùng database thử riêng do runner tạo và dọn; không nạp lại bộ mẫu lên `DT05_Demo`.

## Chênh lệch với hai tệp yêu cầu mới chưa được theo dõi

Đây là đối chiếu yêu cầu trong tệp 20 với mã thực tế, chưa phải kết luận thẩm định pháp lý các nguồn được tệp đó dẫn. Các nội dung tự ghi “đã chốt” trong tệp 20 cần được đồng bộ thành nguồn áp dụng thống nhất; không cần hỏi lại từng quyết định nếu người dùng xác nhận dùng tệp này làm chuẩn.

| Yêu cầu ở tệp 20 | Hiện trạng mã 0007 sau lượt sửa này |
|---|---|
| Bỏ GIAY_BEP mặc định, HR cấu hình chứng từ tùy chọn riêng | **Chưa triển khai.** Bộ mẫu còn GIAY_BEP; danh mục nghiệp vụ trong Admin chỉ đọc, chưa có luồng HR tạo loại tùy chọn. |
| Chỉ OPERATIONS được giảm định biên/hủy ca công bố | **Chưa tách.** `adjust_published_shift` hiện dùng cùng quyền MANAGER/OPERATIONS cho cả ba thao tác gỡ/giảm/hủy. |
| Trần 10 giờ có theo dõi bình quân/bù; nghỉ 10 giờ có công nợ bù; quy tắc ca đêm | **Chưa có cơ chế mới.** Vẫn trần mô phỏng 480 phút và nghỉ 660 phút; chưa có bảng kỳ bình quân, công nợ bù hoặc phân nhóm nhân viên làm đêm. Nghỉ nội ca 45 phút đã được kiểm nhưng ca trên 8 giờ vẫn bị chặn. |
| Lịch lễ 16 bang, nghỉ bù Chủ nhật/ngày lễ, tùy chọn Tarifvertrag | **Chưa có.** Branch chưa có `federal_state`, chưa có lịch lễ/nghỉ bù; chỉ có quỹ Chủ nhật từ SundayBaseline và lịch trong app. |
| Người dưới 18 tuổi | **Chưa có.** Employee chưa có ngày sinh/phân nhóm tuổi hoặc bộ quy tắc riêng. |
| Khai báo giờ làm nơi khác | **Chưa đủ.** SundayBaseline chỉ ghi có/không làm vào Chủ nhật, không lưu các khoảng giờ ngoài doanh nghiệp để cộng giờ và kiểm nghỉ. |
| Nhân viên đăng ký nhận ca mở | **Chưa có luồng đăng ký.** Trạng thái ca OPEN hiện phục vụ quản lý chọn người thay rồi công bố cập nhật. |

Nếu dùng phạm vi mới, cần triển khai theo các gói ở mục 3 của tệp 20, bổ sung schema/dữ liệu/kiểm thử tương ứng và thu lại bằng chứng; không được đánh dấu các hàng trên là hoàn thành từ 248 bài hiện tại.

## Việc thực tế còn phải làm để đóng M1–M4

| Ưu tiên | Người thực hiện | Đầu vào | Thao tác cuối cần đạt/bằng chứng cần có |
|---|---|---|---|
| 1 · Kiểm độc lập | Chung | Cùng bản nguồn/manifest của lượt này, Python 3.13, ODBC và SQL Server riêng. | Chạy `kiem_tra_may.py --may chung --muc day-du`; verify log/mã, điền biên bản UI của chính máy Chung. Kết thúc bằng một đổi ca ba vai trò, tải lại hai lịch đúng người và thử duyệt lại. |
| 2 · Minh chứng cá nhân M1/M3 | Hiệp và Chung, mỗi người ghi phần mình | Bài đầu vào thực tế, nhật ký, commit/sản phẩm và bằng chứng đã tự thực hiện. | Gắn sản phẩm vào đúng buổi và xin người hướng dẫn xác nhận cách bổ sung/đánh giá. Không suy ra đóng góp cá nhân chỉ từ tổng số test. |
| 3 · Xác nhận M2 | Chung ghi biên bản; Hiệp chuẩn bị ví dụ Q1–Q6; người phụ trách/người hướng dẫn xác nhận | Hồ sơ hiện hành 02/03/04 và phiếu 05, bản nguồn đúng lượt đã kiểm. | Ghi tên, ngày/kênh, bản đã gửi, ý kiến/phạm vi được duyệt và minh chứng phản hồi thật vào phiếu 05. |
| 4 · Nộp/đánh giá M4 | Hiệp và Chung | Bản chạy cùng dữ liệu giả lập, báo cáo này, log và biên bản thử chéo. | Gửi người hướng dẫn theo kênh nhóm dùng, lưu người nhận/ngày/bản gửi và phản hồi. Lượt AI này chỉ chuẩn bị tại repo. |

Phạm vi còn giới hạn: chưa tự kiểm nghỉ bù/ngày lễ, cơ chế bình quân hoặc ngoại lệ 10 giờ; quỹ Chủ nhật giữa năm vẫn là công thức mô phỏng cần xác nhận. Luồng bỏ/xóa ca nháp chạm Chủ nhật vẫn yêu cầu đủ lịch nền theo quy tắc hiện hành; thiếu dữ liệu phải để HR bổ sung, không tự suy đoán. Chưa kiểm lại trên điện thoại vật lý, trình đọc màn hình hay zoom 200% trong lượt này. Kiểm HTML bằng Django client không thay quan sát trình duyệt thật.

## Hai bài thử tay bổ sung

1. **T18 · Cảnh báo hồ sơ:** trên DB thử, giữ GIAY_BEP cũ hết hạn trước hôm nay; HR thêm giấy cùng loại nhưng hiệu lực sau hôm nay 7 ngày. Quản lý và nhân viên phải còn thấy cảnh báo hiện tại; hồ sơ ghi giấy mới chưa hiệu lực. Khi gia hạn đúng hiệu lực hôm nay và đủ căn cứ, cảnh báo cũ mới hết. Với IfSG, thử thiếu hồ sơ tham gia hoặc hạn nhập vượt 24 tháng; nhãn phải nhất quán với lý do chặn phân ca. Người xem chi nhánh khác vẫn không được xem hồ sơ.
2. **T19 · Quyền M4 nhiều vai trò:** dùng dữ liệu thử có người gửi/đối tác là nhân viên CN01 và thêm vai trò chi nhánh CN02. Tạo đơn giữa hai ca CN01 tương lai: hai người đọc/đồng ý bằng quyền cá nhân, không có nút duyệt CN01 bằng vai trò CN02. Quản lý CN01 quyết định; người ngoài CN02 mở URL trực tiếp vẫn 404. Không đổi cách cấp tài khoản nghiệp vụ thật chỉ để thử bài này.
