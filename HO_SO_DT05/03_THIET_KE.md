# Thiết kế hệ thống · Django 5.2 và SQL Server

## Thiết kế hiện hành theo tài liệu 20 · 04/12/2026

Nguồn chuẩn là [20](20_TRI_THUC_XAC_THUC_VA_CA_HOI_CON_MO.md), yêu cầu tại [02](02_YEU_CAU.md), triển khai tại [22](22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md). Schema có **21 model nghiệp vụ**, **12 migration** đến `0011_minor_evening_clearance`; các đoạn ghi 0007 bên dưới mô tả lớp nền. Không áp dụng lại ngưỡng 8 h/11 h cứng hoặc quyền Manager duyệt hồ sơ trong bản cũ.

| Thành phần mới | Quan hệ và trách nhiệm |
|---|---|
| Branch | 16 bang, ngoại lệ nhà hàng, tiệm bánh, cờ lễ địa phương, quỹ 15/10 và căn cứ thỏa ước. |
| Employee | Ngày sinh, lao động đêm, căn cứ miễn LMHV/thỏa ước, khoảng HR xác nhận đủ điều kiện nhà hàng tới 22 h cho 16–17 tuổi. |
| EvidenceType | `is_custom`, `branch`, `active`; ba loại chuẩn dùng chung, loại riêng chỉ áp dụng chi nhánh đó. |
| AveragingPeriod → Employee | Loại kỳ, ngày đầu/cuối, xác nhận đủ giờ ngoài toàn kỳ, căn cứ và người xác minh. Kỳ tháng bắt đầu ngày 1. |
| ExternalWork → Employee | Ca ngoài, nghỉ nội ca, bang, ngoại lệ nhà hàng, căn cứ/người xác minh. |
| ProtectedRest → Employee | SUNDAY/HOLIDAY/REST12, ngày nguồn/ngày nghỉ, khoảng liên tục, căn cứ/người xác minh. |
| CompensationDebt → Employee, ProtectedRest | Khóa duy nhất người/loại/nguồn, hạn bù, OPEN/FULFILLED/OVERDUE/VOID. Không dùng một khoảng nghỉ để cấn nhiều khoản. |
| OpenShiftClaim → Shift, Employee | Đăng ký PENDING/APPROVED/REJECTED, người/thời điểm/lý do quyết định. Một đăng ký chờ theo cặp. |

`compliance_rules.py` đánh giá lịch dự kiến mọi chi nhánh + ExternalWork; `holidays.py` cung cấp lịch bang 2020–2099. `services.evaluate_assignment` gọi cùng bộ kiểm cho phân công/công bố/đổi ca. `compliance_services.py` khóa ScheduleGate trong atomic, đọc lại quyền và token trạng thái rồi lưu/xóa dữ liệu HR hoặc đăng ký/chọn ca mở. `_refresh_published_assignments` đồng bộ công nợ và kiểm lại ca tương lai. GET không ghi công nợ; trạng thái quá hạn vẫn được hiển thị theo thời điểm đọc.

| Route mới | Người được dùng |
|---|---|
| `/nhan-su/{id}/quy-tac/?kind=average|external|rest` | HR chi nhánh chủ quản: thêm/sửa/gỡ kỳ, giờ ngoài, nghỉ bù. POST dùng `record_kind` tách khỏi trường `kind` nghiệp vụ. |
| `/nhan-su/chinh-sach/{id}/` | HR đúng chi nhánh cấu hình bang/ngoại lệ/thỏa ước. |
| `/nhan-su/chung-tu-tuy-chon/` | HR cấu hình loại riêng/vị trí trong phạm vi. |
| `/ca-mo/` | Nhân viên đúng hồ sơ xem/đăng ký ca mở, trạng thái chọn/chờ công bố, khoản nghỉ bù. |
| `/quan-ly/dang-ky-ca-mo/` | Manager/Operations đúng chi nhánh chọn hoặc từ chối, kiểm lại sức chứa/điều kiện. |

Lịch cá nhân hiện mã nghỉ bù và công nợ riêng. HR độc quyền duyệt yêu cầu hồ sơ và tải tệp với tư cách người duyệt; Manager không có quyền này. Operations độc quyền giảm/hủy ca đã công bố; các kiểm tra đặt ở dịch vụ lẫn giao diện.

Migration 0008 thêm schema, 0009 gỡ yêu cầu GIAY_BEP/PCCC mặc định và vô hiệu loại cũ nhưng giữ chứng từ/lịch sử, 0010 thêm kiểm toàn vẹn, 0011 thêm căn cứ giới hạn học/giờ tối. Dữ liệu cũ không tự có ngày sinh/bang/căn cứ; HR cần xác minh trước lần xếp mới.

**Tích hợp main ngày 28/11/2026:** [hợp đồng ghép hai nhánh và nâng cấp 0006](19_TICH_HOP_MAIN.md). `Assignment.public_code` dài tối đa 64 ký tự, mã mới dễ đọc và xử lý trùng với lịch sử. Mã chỉ định danh phân công; máy chủ vẫn kiểm chủ sở hữu, chia sẻ ca, xác nhận đối tác và phạm vi quản lý. Mã đang có được giữ khi nâng cấp.

**Đối chiếu mã nguồn ngày 03/12/2026.** Các bảng, route, hợp đồng và trạng thái bên dưới đã đồng bộ với bản tích hợp 0007. `ShiftBreak` lưu nhiều lần nghỉ; `Assignment.swap_available` và thông tin phản hồi đối tác bảo vệ luồng đổi ca. Bản 0007 thêm liên hệ nhân viên, yêu cầu hồ sơ tự khai và tệp riêng; xóa ca nháp dùng token trạng thái trên `ScheduleGate`. [Lịch sử bản 0.7](18_TOI_UU_LAP_CA_VA_DOI_CA.md) và [bản Q3/Q4](17_CA_SAU_CONG_BO_VA_CHU_NHAT.md) ghi quá trình bổ sung. Nghiệm thu chính thức và kết quả máy Chung vẫn cần minh chứng riêng.

**Kiến trúc.** Một ứng dụng Django phục vụ HTML cho HR, Quản lý chi nhánh, Điều phối vận hành và Nhân viên. Mọi thao tác ảnh hưởng lịch đi qua cùng lớp xử lý nghiệp vụ. SQL Server giữ hồ sơ, ca, phân công và đơn đổi. Mỗi máy phát triển dùng database riêng. Cấu hình host và driver đọc từ môi trường. [Hướng dẫn cài đặt của nhóm](../BAT_DAU_DT05.md) · [Backend SQL Server của Microsoft](https://github.com/microsoft/mssql-django)

```mermaid
flowchart LR
  Browser["Trình duyệt HR, quản lý, điều phối hoặc nhân viên"] --> View["Django views, session, CSRF và Forms"]
  View --> Read["Truy vấn theo quyền và tuần"]
  View --> Cmd["Dịch vụ ghi phân công, công bố, duyệt đổi"]
  Cmd --> Rule["Kiểm điều kiện hồ sơ và lịch dự kiến"]
  Read --> ORM["Django ORM qua mssql-django"]
  Rule --> ORM
  Cmd --> ORM
  ORM --> DB[("SQL Server")]
  Read --> HTML["Template HTML"]
  View --> HTML
  HTML --> Browser
```

### Mô hình dữ liệu

Sơ đồ dùng tên model để hai bạn đặt tên thống nhất khi tạo migration. Django cung cấp User, Group và quyền cơ bản. Quan hệ quản lý chi nhánh được kiểm riêng trên mỗi thao tác.

```mermaid
erDiagram
    User |o--o| Employee : owns
    User ||--o{ ManagerBranch : manages
    Branch ||--o{ ManagerBranch : delegates
    Branch ||--o{ Employee : home
    Branch ||--o{ EmployeeBranch : accepts
    Employee ||--o{ EmployeeBranch : works_at
    Position ||--o{ PositionRequirement : requires
    EvidenceType ||--o{ PositionRequirement : defines
    EvidenceType ||--o{ Evidence : classifies
    Employee ||--o{ Evidence : holds
    Employee ||--o{ EvidenceSubmission : submits
    EvidenceSubmission |o--o| Evidence : approves
    Employee ||--o{ SundayBaseline : has
    Branch ||--o{ Shift : schedules
    Position ||--o{ Shift : needs
    Shift ||--o{ Assignment : contains
    Shift ||--o{ ShiftBreak : pauses
    Shift ||--o{ ShiftEvent : records
    Assignment |o--o{ ShiftEvent : concerns
    Employee ||--o{ Assignment : fills
    Assignment ||--o{ SwapRequest : offered
    Assignment ||--o{ SwapRequest : requested
```

**Từ điển dữ liệu.** Dùng khóa chính số nguyên lớn do hệ quản trị sinh, khóa ngoại cùng kiểu, mã nghiệp vụ duy nhất và nhãn tiếng Việt dạng Unicode. Kiểu ngày thuần cho ngày hiệu lực, thời điểm có quy ước UTC cho lịch và lịch sử. Cột cho phép trống được ghi rõ bên dưới.

| Model | Trường nghiệp vụ và khóa | Ràng buộc, mục đích |
|---|---|---|
| Branch, Position | code, name | UNIQUE(code) theo từng bảng. Ví dụ CN01 và BEP. |
| ManagerBranch | user_id, branch_id, role | UNIQUE(user_id, branch_id). `MANAGER`, `HR` hoặc `OPERATIONS` trong chi nhánh được giao. |
| Employee | code, display_name, user_id có thể trống, home_branch_id, started_on, first_food_activity_on có thể trống, active, phone/contact_email có thể trống | UNIQUE(code). User khác NULL duy nhất. Mốc làm thực phẩm lần đầu được xác minh riêng, có thể ở nơi làm trước; không tự suy từ ngày vào làm hiện tại. `phone`/`contact_email` là liên hệ nhân viên tự cập nhật, tách khỏi email xác thực của `User`. |
| EmployeeBranch | employee_id, branch_id | UNIQUE(employee_id, branch_id). Thêm cả chi nhánh chính khi tạo hồ sơ. |
| EvidenceType | code, name, category, expiry_required | Mã riêng cho giấy theo vị trí, chứng nhận vệ sinh ban đầu và lần hướng dẫn lại. category nhận DOCUMENT hoặc TRAINING. |
| PositionRequirement | position_id, evidence_type_id | UNIQUE theo cặp. Mỗi loại là một điều kiện bắt buộc của vị trí. |
| Evidence | employee_id, evidence_type_id, issued_on, valid_from, valid_until có thể trống, reference, verified_by, issuer_kind, issuer_name, participation_documented | Ghi nhiều lần gia hạn; ngày kết thúc từ ngày hiệu lực trở đi. Lưu nguồn và tình trạng hồ sơ tham gia IfSG. Dữ liệu cũ thiếu trường mới giữ chưa biết, không tự xác minh. Chỉ được tạo từ đường HR hiện hành hoặc quyết định duyệt yêu cầu tự khai. |
| EvidenceSubmission | employee_id, evidence_type_id, issued_on, valid_from, valid_until có thể trống, reference, issuer_name, renewal_of_id/previous_submission_id/approved_evidence_id có thể trống, attachment, submitted_by/submitted_at, status, decided_by/decided_at/reason có thể trống | `PENDING`, `APPROVED`, `RETURNED`. Yêu cầu tự khai giữ dữ liệu đã gõ, người nộp và tệp tùy chọn; duyệt tạo đúng một `Evidence` và liên kết ngược. Trả lại bắt buộc lý do; gửi lại giữ lịch sử yêu cầu trước. CHECK ngày và trạng thái quyết định; chỉ mục `(status, employee)` cho hàng chờ. |
| SundayBaseline | employee_id, sunday_date, worked_elsewhere | UNIQUE(employee_id, sunday_date). Mỗi hàng xác nhận có/không có làm việc ngoài các ca ứng dụng quản lý vào Chủ nhật đó. Thiếu hàng là chưa biết. Kiểm tra thứ của ngày khi nhập. |
| Shift | code, branch_id, position_id, start_at, end_at, break_start/break_end có thể trống, required_count, status, published_at/published_by có thể trống | UNIQUE(code), required_count > 0, end_at > start_at. Trạng thái `DRAFT`, `PUBLISHED`, `OPEN`, `CANCELLED`. Hai trường nghỉ cũ đồng bộ với lần nghỉ đầu để tương thích. |
| ShiftBreak | shift_id, sequence, start_at, end_at | UNIQUE(shift_id, sequence), kết thúc sau bắt đầu. Dịch vụ kiểm mọi khoảng nằm trong ca, không chồng nhau; toàn bộ danh sách tham gia tính giờ và token sửa ca. |
| Assignment | public_code, shift_id, employee_id, state, removed_at, swap_available | Mã duy nhất dài tối đa 64 ký tự; mã mới dạng MÃ_CA-MÃ_NV, có hậu tố nếu cần. UNIQUE(shift_id, employee_id) khi chưa gỡ. Trạng thái `ACTIVE`, `ACTION_REQUIRED`, `PENDING`, `REMOVED`; chỉ `REMOVED` có removed_at. ID vẫn gắn với chỗ trong ca khi đổi người. |
| ShiftEvent | shift_id, assignment_id có thể trống, kind, occurred_at, actor có thể trống, reason, previous_count/new_count có thể trống | Lưu công bố, mất/khôi phục điều kiện, gỡ/thay người, giảm định biên, công bố cập nhật và hủy. Các sự kiện tự động có thể không có actor. |
| SwapRequest | assignment_a_id, assignment_b_id, original_a_employee_id, original_b_employee_id, created_by, created_at, status, partner_responded_by/partner_responded_at, decided_by/decided_at/reason có thể trống | `WAITING_PARTNER`, `PENDING`, `APPROVED`, `REJECTED`, `DECLINED`. `PENDING` nghĩa là đối tác đã đồng ý, chờ quản lý. Lưu chủ sở hữu gốc để phát hiện đơn lỗi thời; hai phân công và hai người khác nhau. |
| ScheduleGate | id | Một hàng cố định id=1, tạo bằng data migration. Dùng để tuần tự hóa thao tác ghi lịch trong bản thực tập ít người dùng. |

Tạo chỉ mục cho Shift(branch_id, start_at), Assignment(employee_id, shift_id), Evidence(employee_id, evidence_type_id, valid_from) và SwapRequest(status, created_at). Dùng FK bảo vệ hồ sơ đã được tham chiếu và đánh dấu nhân viên ngừng hoạt động khi nghỉ việc. member, branch, employee trong ví dụ màn hình được suy ra từ bản ghi và tài khoản đăng nhập. Các kiểm tra liên quan nhiều hàng như sức chứa và ca trùng được thực hiện trong giao dịch.

Tệp `EvidenceSubmission.attachment` dùng `PrivateEvidenceStorage` tại `PRIVATE_EVIDENCE_ROOT`, không nằm dưới `STATIC`/`MEDIA` và không có URL công khai. Mỗi lần tải đi qua view kiểm người sở hữu hoặc phạm vi duyệt; giới hạn 5 MB và kiểm đuôi/chữ ký PDF, PNG, JPEG phía máy chủ. Django Admin nghiệp vụ ẩn cột tệp để không sinh liên kết tải ngoài quyền.

### Màn hình và điểm vào

**Đối chiếu thêm ngày 04/12/2026.** `classify_evidence_record` và `collect_evidence_alerts` dùng cùng phép kiểm nguồn/mốc IfSG và `evidence_expiry` với phân ca. Chỉ chứng từ đã bắt đầu hiệu lực, đủ căn cứ mới thay cảnh báo cũ; hạn hướng dẫn lại tối đa 24 tháng và không sửa dữ liệu gốc khi đọc. Hồ sơ phân biệt `NOT_YET_VALID`, `NEED_DATA`, `INVALID_EVIDENCE` với hết/sắp hết hạn. Trang chi tiết đơn đổi ca xét quyền quản lý trên đúng hai ca, sau đó quyền cá nhân của người liên quan nếu không có quyền quản lý đơn đó; có thêm vai trò ở chi nhánh khác không làm mất quyền cá nhân. [Ca lỗi và kiểm hồi quy](21_RA_SOAT_VA_HOAN_THIEN_M1_M4.md).

| Màn hình | Đường dẫn hiện hành và thao tác | Quyền và phản hồi |
|---|---|---|
| Đăng nhập | GET/POST /login/ dùng Django Auth | Mặc định vào trang tổng quan theo vai trò; giữ đường quay về hợp lệ khi có `next`. |
| Danh sách và hồ sơ | GET /nhan-su/ và /nhan-su/{id}/. GET/POST /nhan-su/tao/ và /nhan-su/{id}/sua/ | HR ghi hồ sơ thuộc chi nhánh chủ quản được giao; quản lý chỉ đọc trong phạm vi. Chuyển chi nhánh chính cần quyền HR ở cả hai nơi. |
| Minh chứng | GET/POST /nhan-su/{id}/minh-chung/them/ và /nhan-su/{id}/minh-chung/{minh_chung_id}/sua/ | HR được giao ghi người xác minh từ phiên đăng nhập. Khi gia hạn thêm chứng từ mới để giữ lịch sử; sửa chứng từ phải đối chiếu trạng thái đã mở. |
| Lịch nền Chủ nhật | GET/POST /nhan-su/{id}/chu-nhat/?year=2026 | HR ghi có làm/không làm ngoài ứng dụng cho từng Chủ nhật trong kỳ làm việc. Chưa biết thì để thiếu; kiểm ngày, năm và biểu mẫu cũ phía máy chủ. |
| Lịch chi nhánh | GET /lich/?chi_nhanh=CN01&tuan=2026-11-23; GET/POST /ca/tao/ | Quản lý/Điều phối chọn tuần và chi nhánh được giao. Không truyền tuần thì dùng tuần hiện tại; chọn rõ tuần 23/11 khi đọc CA01/CA02 mẫu. Form hỗ trợ nhiều lần nghỉ và tạo ca tương tự. |
| Sửa ca nháp | GET/POST /ca/{id}/sua/ | Quản lý/Điều phối của ca cập nhật giờ, danh sách nghỉ và nhu cầu. Token chặn `SHIFT_EDIT_CONFLICT`, kiểm lại mọi người trước khi lưu. Không sửa vị trí/chi nhánh bằng form sửa ca. |
| Chi tiết ca | GET /ca/{id}/; POST /ca/{id}/phan-cong/, /ca/{id}/bo-phan-cong/, /ca/{id}/cong-bo/ | Quản lý/Điều phối được giao chọn ứng viên có trạng thái đủ điều kiện hoặc lý do được phép xem. Sau ghi đọc lại DB; giữ đường quay về tuần/chi nhánh. |
| Xóa ca nháp | GET/POST /ca/{id}/xoa/ | Quản lý/Điều phối được giao ca nháp xem trước mã ca, chi nhánh, giờ, số người và người bị gỡ. POST có CSRF và token trạng thái; xóa ca, phân công nháp và khoảng nghỉ trong một giao dịch. Ca đã công bố/có lịch sử bảo vệ bị từ chối và giữ nguyên. |
| Xử lý sau công bố | POST /ca/{id}/xu-ly/ | Quản lý/Điều phối được giao gỡ người mất điều kiện; chỉ OPERATIONS giảm định biên hoặc hủy có lý do trên ca tương lai. Người thay ở ca `OPEN` chờ công bố cập nhật. |
| Lịch cá nhân và chia sẻ | GET /lich-cua-toi/?tuan=…; POST /phan-cong/{code}/chia-se/ | Suy nhân viên từ User; chỉ chủ ca bật/tắt chia sẻ. Phân biệt ca xác nhận với thông báo bị khóa/gỡ/hủy và người thay chờ công bố. |
| Hồ sơ của tôi | GET/POST /ho-so-cua-toi/ | Nhân viên suy từ tài khoản đăng nhập; sửa `phone`/`contact_email` với token trạng thái, xem giấy tờ/đào tạo và yêu cầu đã gửi. Không sửa mã, chi nhánh, trạng thái làm việc hay `User.email`. |
| Gửi yêu cầu hồ sơ | GET/POST /ho-so-cua-toi/gui/?renewal=…&previous=… | Nhân viên chọn loại theo danh mục, tự nhập ngày/mã/đơn vị cấp, đính kèm tệp tùy chọn; lỗi giữ dữ liệu đã gõ. Gửi tạo `PENDING`; giấy cũ vẫn là dữ liệu xếp ca cho tới khi duyệt. |
| Hàng chờ xác nhận | GET /ho-so/cho-xac-nhan/ | HR đúng chi nhánh gốc thấy yêu cầu `PENDING`; bộ đếm trên trang chủ dùng cùng phạm vi. Điều phối và chi nhánh khác không thấy. |
| Duyệt yêu cầu | GET/POST /ho-so/yeu-cau/{id}/ | HR đúng chi nhánh gốc đọc dữ liệu tự khai, hồ sơ hiện có và tệp; duyệt tạo `Evidence` và đánh giá lại ca đã công bố trong một giao dịch. Trả lại bắt buộc lý do; token chặn quyết định lặp. |
| Tệp yêu cầu | GET /ho-so/yeu-cau/{id}/tep/ | Chỉ chủ hồ sơ hiện tại hoặc người duyệt đúng phạm vi; trả tệp dưới dạng tải xuống, `no-store` và `nosniff`, không lộ URL lưu trữ. Tên tệp lưu ngẫu nhiên, giữ đuôi đã kiểm. |
| Gửi đơn và xem kết quả | GET/POST /doi-ca/tao/{code}/; GET /doi-ca/cua-toi/ và /doi-ca/{id}/ | Chủ ca chọn ca đối tác được chia sẻ, cùng chi nhánh. URL cũ /doi-ca/tao/ vẫn dùng cùng dịch vụ và điều kiện. Chỉ người liên quan hoặc người quản lý có quyền đọc đơn. |
| Đối tác phản hồi | POST /doi-ca/{id}/phan-hoi/ | Đúng chủ ca đối tác đồng ý hoặc từ chối; lưu người và thời điểm, chưa đổi lịch. |
| Duyệt | GET /quan-ly/doi-ca/; POST /quan-ly/doi-ca/{id}/quyet-dinh/ | Quản lý/Điều phối có quyền với cả hai ca, đối tác đã đồng ý. Các URL cũ /duyet/ và /tu-choi/ gọi cùng dịch vụ. |

Ví dụ CA01 trên màn hình quản lý hiện **Bếp · 23/11 · 09:00–17:30 · Nháp · 0/2 người**. Chọn NV02 thì ngay dưới nút lưu hiện “Minh chứng IFSG_NHAC của NV02 hết hạn ngày 22/11. Hãy cập nhật hồ sơ hoặc chọn người khác.” Chọn NV01 hợp lệ thì số đã xếp đổi thành **1/2**. Nhân viên chỉ thấy CA01 sau khi đủ người và quản lý công bố.

### Hợp đồng giữa phần của Hiệp và Chung

Chung viết forms/views/templates trong app lichca. Hiệp viết models, migration, hàm kiểm tra và các hàm ghi nghiệp vụ. Kiểm tra theo phạm vi trong view để dựng màn hình và lặp lại ở dịch vụ ghi để bảo vệ mọi đường vào. Hai người thống nhất chữ ký ở mức thiết kế sau.

| Hàm | Đầu vào | Đầu ra và tác động |
|---|---|---|
| evaluate_assignment | `employee, shift, *, previous_work_days=(), excluded_assignment_ids=(), exclude_shift_ids=()` | Chỉ đọc; kiểm lịch mọi chi nhánh sau khi loại phân công/ca được thay. `previous_work_days` giữ các năm Chủ nhật bị ảnh hưởng khi bỏ/sửa/đổi ca. |
| save_employee | Người thao tác, hồ sơ, `first_food_activity_on`, chi nhánh được nhận ca; khi sửa cần `expected_state` | Khóa lịch, kiểm quyền và toàn bộ trạng thái hồ sơ/chi nhánh, gồm mốc làm thực phẩm lần đầu. Xung đột trả `EMPLOYEE_EDIT_CONFLICT`. Đối số mới tùy chọn khi gọi dịch vụ: bỏ đối số giữ nguyên mốc đang có, gửi `None` để xóa. |
| save_evidence | Người thao tác, hồ sơ, loại/ngày/hạn/mã, `issuer_kind`, `issuer_name`, `participation_documented`; khi sửa cần `expected_state` | Khóa lịch, kiểm quyền và đối chiếu cả nguồn, hồ sơ tham gia, người xác minh. Xung đột trả `EVIDENCE_EDIT_CONFLICT`. Bỏ các đối số mới khi gọi dịch vụ giữ nguyên giá trị đã có; tạo mới chưa đủ dữ kiện được lưu để bổ sung nhưng chưa đủ điều kiện phân ca. |
| create_shift / edit_shift | Người thao tác, dữ liệu ca, `breaks=[(start_at, end_at), ...]`; sửa cần `expected_state`, tạo có `creation_key` | Khóa lịch, kiểm quyền, thời gian và toàn bộ danh sách nghỉ. Token chặn form sửa cũ; creation_key chặn bấm tạo lặp. Khi sửa ca có người phải kiểm lại từng phân công. |
| assign_employee / remove_assignment | Người thao tác, mã ca, mã nhân viên hoặc phân công | Ghi ca nháp hoặc người thay chưa công bố trong ca `OPEN` còn tương lai. Kiểm điều kiện, sức chứa và đúng phân công trước khi ghi; gỡ người đã công bố dùng dịch vụ xử lý ca riêng. |
| save_sunday_baseline | Người thao tác, ID hồ sơ, năm, các ngày đã xác nhận, `expected_state` | Khóa lịch, kiểm quyền HR theo chi nhánh chủ quản và đối chiếu lịch nền đã mở. Chỉ nhận Chủ nhật đúng năm và giá trị có/không/chưa biết; lưu toàn bộ hoặc rollback. |
| configure_account | Quản trị kỹ thuật, username, mã hồ sơ hoặc toàn bộ mã chi nhánh và `branch_role` | Chỉ superuser cài đặt riêng đang hoạt động; đặt/thu hồi phạm vi và vai trò `MANAGER`/`HR`/`OPERATIONS` nguyên tử. Không giành liên kết hồ sơ của người khác. Admin nghiệp vụ chỉ đọc. |
| publish_shift | Người thao tác, mã ca; ca mở lại cần `expected_state` | Kiểm đủ số người và điều kiện toàn ca. Công bố cập nhật chuyển người thay sang `ACTIVE`, lưu người/thời điểm và `ShiftEvent`. |
| adjust_published_shift / recheck_published_shifts | Người thao tác, ca, action, token, người/nhu cầu/lý do; lệnh rà soát không nhận actor | Gỡ người mất điều kiện, giảm định biên hoặc hủy ca tương lai đúng quyền; rà soát đánh dấu/khôi phục điều kiện và giữ lịch sử. |
| save_contact | Nhân viên đăng nhập, `phone`, `contact_email`, `expected_state` | Suy hồ sơ từ tài khoản; khóa lịch và đối chiếu trạng thái liên hệ trước khi ghi. Không nhận mã nhân viên, chi nhánh, trạng thái hoạt động hoặc email xác thực từ POST. |
| submit_evidence | Nhân viên đăng nhập, `expected_state`, loại, ngày, mã, đơn vị cấp, tệp tùy chọn; token đã ký mang ID giấy gia hạn/yêu cầu gửi lại | Kiểm loại, ngày, quyền sở hữu giấy gia hạn/yêu cầu trước, tệp và token; lưu `PENDING` trong giao dịch. Lỗi giữ dữ liệu đã nhập; tệp mới đã ghi bị xóa nếu DB thất bại. Gửi lại tạo yêu cầu mới liên kết yêu cầu đã trả, giữ tệp cũ nếu không chọn tệp thay thế. |
| decide_evidence | HR đúng chi nhánh gốc, `submission_id`, `action`, `expected_state`, lý do, xác nhận chuyên môn IfSG | Khóa lịch, kiểm lại yêu cầu `PENDING`, phạm vi chi nhánh gốc và dữ liệu; duyệt tạo đúng một `Evidence`, đánh giá lại ca đã công bố rồi commit. Trả lại lưu lý do, không tạo `Evidence`; quyết định lặp trả `SUBMISSION_ALREADY_DECIDED`, tải lại trang hiển thị kết quả đã lưu. |
| delete_draft_shift | Người thao tác, mã ca, `expected_state` | Khóa `ScheduleGate`, kiểm quyền/chi nhánh/trạng thái `DRAFT`, token và lịch sử bảo vệ; gỡ phân công nháp, xóa khoảng nghỉ và ca trong một giao dịch. Lỗi giữ nguyên; hai người xóa đồng thời chỉ một lần thành công. |
| share_assignment / request_swap | Chủ ca, mã phân công; bật/tắt chia sẻ hoặc chọn cặp ca | Kiểm chủ sở hữu, hai ca tương lai khác nhau đã công bố trong cùng chi nhánh. Đối tác phải đang chia sẻ; chặn đơn đang chờ trùng cặp. Tạo `WAITING_PARTNER`. |
| respond_swap | Chủ ca đối tác, mã đơn, `accept` | Kiểm đúng chủ sở hữu, trạng thái và cặp ca; lưu phản hồi. Đồng ý sang `PENDING`, từ chối sang `DECLINED`, giữ lịch. |
| evaluate_swap / decide_swap | Đơn cần đánh giá; người quyết định, mã đơn, `decision` hoặc `approve`, lý do nếu từ chối | Kiểm chủ sở hữu và lịch dự kiến cả hai người, yêu cầu đối tác đồng ý. Đổi hai phân công và quyết định cùng giao dịch; lỗi rollback. Đơn đã kết thúc trả kết quả đang lưu. |

Ví dụ kết quả từ evaluate_assignment khi chọn NV02 cho CA01:

```json
{"status":"BLOCKED","issues":[{"code":"DOCUMENT_EXPIRED","employee":"NV02","field":"valid_until","actual":"2026-11-22","required_through":"2026-11-23","message":"Minh chứng IFSG_NHAC của NV02 hết hạn ngày 22/11."}]}
```

Ba kết quả là OK, BLOCKED và NEED_DATA. Khi cùng có lỗi chắc chắn và dữ liệu còn thiếu, trả BLOCKED kèm toàn bộ lý do được phép hiển thị. Nếu chỉ thiếu dữ liệu, trả NEED_DATA. Cả hai kết quả sau đều giữ nguyên phân công. Form sai định dạng trả lỗi trường trước khi gọi quy tắc. Mã lỗi nghiệp vụ dùng thống nhất cho màn hình và kiểm thử.

Khi sửa hồ sơ/minh chứng, form gửi trạng thái có chữ ký từ lúc mở. Máy chủ kiểm quyền và so trạng thái trong cùng giao dịch đã khóa `ScheduleGate`, trước mọi lần ghi; gọi trực tiếp dịch vụ mà thiếu trạng thái cũng bị chặn. Hồ sơ đối chiếu cả ngày vào làm, trạng thái hoạt động và các nơi được nhận ca. Minh chứng đối chiếu cả người xác minh để không ghi đè lần xác minh mới. Trang báo xung đột có liên kết **Tải lại dữ liệu mới nhất**; POST lỗi không tự cấp lại trạng thái mới cho dữ liệu cũ.

Yêu cầu tự khai dùng token riêng cho liên hệ, yêu cầu đang chờ và quyết định duyệt. Token quyết định gắn với `PENDING`, người nộp và dữ liệu yêu cầu; sau khi duyệt/trả lại, quyết định lặp trả trạng thái đã lưu. Xóa ca nháp dùng token gồm trạng thái ca, danh sách phân công và sự kiện; nếu ca đã đổi hoặc vừa được công bố, yêu cầu xem lại bản mới. Tệp được ghi trước, DB ghi sau; lỗi DB xóa tệp vừa lưu.

### Thứ tự kiểm tra lịch dự kiến

1. Chuẩn hóa ngày giờ theo Europe/Berlin, lưu UTC và hiển thị lại giờ Đức. Khoảng thời gian dùng quy ước [bắt đầu, kết thúc). Với giờ chuyển mùa bị lặp hoặc không tồn tại, form yêu cầu chọn thời điểm có độ lệch UTC rõ ràng hoặc sửa giờ. Thời lượng tính bằng phút đã trôi qua. Ngày hết hạn và Chủ nhật xét theo lịch Đức.
2. Tạo tập phân công dự kiến từ cả nháp và đã công bố của những người liên quan ở mọi chi nhánh. Khi kiểm một phân công đã lưu, loại chính bản ghi đó trước khi thêm ứng viên. Khi đổi, thay cả hai phân công trong bản dự kiến trước khi kiểm ai. Khi xét lịch cá nhân chỉ hiển thị lịch đã công bố.
3. Xác nhận trạng thái nhân viên, quyền chi nhánh, ngày làm thực từ `Employee.started_on` trở đi và đủ minh chứng phủ ca. Trước ngày vào làm trả `EMPLOYEE_NOT_STARTED`; hết hạn trả `DOCUMENT_EXPIRED`, thiếu loại trả `EVIDENCE_MISSING`, thiếu căn cứ trả `NEED_DATA`. Bản 0.5 kiểm nguồn và ngày cấp IfSG: `EVIDENCE_ISSUED_LATE`, `EVIDENCE_SOURCE_INVALID`, `IFSG_INITIAL_INVALID`. `first_food_activity_on` là mốc lần đầu làm thực phẩm đã xác minh, độc lập ngày vào làm hiện tại; chứng nhận ban đầu không quá 3 tháng lịch ở mốc đó. Hướng dẫn lại kiểm tối đa 24 tháng, có hồ sơ tham gia; không ghi đè hạn trong DB khi tính hạn kiểm. [Căn cứ và giới hạn](16_TIEP_NHAN_PHAN_HOI_PHAP_LY_M1_M3.md).
4. Hai khoảng trùng khi đầu A < cuối B và đầu B < cuối A; nghỉ vẫn thuộc ca khi xét trùng. Tập lịch gồm cả ca ngoài đã khai báo. Người lớn nghỉ giữa ca 660 phút; ngoại lệ nhà hàng cho 600–659 phút khi cả hai nơi áp dụng, sinh khoản bù 720 phút trong 4 tuần. Trần người lớn 600 phút/24 h; trên 480 phút chỉ khi có kỳ bình quân đầy đủ đạt giới hạn. Lao động đêm dùng kỳ ngắn. Người dưới 18 chuyển bộ kiểm 8 h/ngày, 40 h/5 ngày/tuần, nghỉ 12 h và các giới hạn riêng. Mã lỗi gồm OVERLAP, REST_SHORT, HOURS_EXCEEDED, AVERAGE_EXCEEDED, BREAK_INVALID, NEED_DATA.
5. Với ca có phút làm thực vào Chủ nhật, kiểm quỹ theo kỳ làm việc bằng ceil(quỹ × số Chủ nhật trong kỳ / số Chủ nhật năm); quỹ 15 mặc định, 10 cần căn cứ thỏa ước cả chi nhánh và nhân viên. Tính cả lịch nền, lịch dự kiến và giờ ngoài, mỗi ngày một lần; thiếu lịch nền trả NEED_DATA/SUNDAY_DATA_MISSING, dưới quỹ trả SUNDAY_QUOTA. Lịch lễ theo 16 bang xác định khoản nghỉ bù: Chủ nhật 2 tuần, lễ ngày thường 8 tuần; nghỉ 35 h chứa trọn ngày nghỉ. Quá hạn chưa đủ căn cứ trả COMPENSATION_OVERDUE; xếp đè nghỉ đã bố trí trả PROTECTED_REST_CONFLICT.
6. Đếm phân công riêng biệt. Thêm người khi ca đã đủ trả CAPACITY_FULL. Công bố khi số lượng chưa đúng trả HEADCOUNT_MISMATCH. Chỉ ghi dữ liệu sau khi toàn bộ điều kiện của thao tác đạt.

### Trạng thái và tính nhất quán trên SQL Server

| Từ | Sự kiện | Kết quả |
|---|---|---|
| Ca DRAFT | Thêm, bỏ hoặc sửa giờ/nhu cầu | Ca vẫn nháp. Nếu sửa giờ/nhu cầu của ca đã có người, kiểm lại tất cả và từ chối thay đổi khi không đạt. |
| Ca DRAFT | Công bố thành công | PUBLISHED, lưu người và giờ công bố. Công bố lặp trả trạng thái đã có. |
| Ca PUBLISHED | Duyệt một hoán đổi hợp lệ | Ca vẫn công bố, đổi người ở hai vị trí. Giữ số lượng. |
| Phân công ca tương lai PUBLISHED/OPEN | Hồ sơ mất điều kiện / HR bổ sung trước khi bị gỡ | `ACTION_REQUIRED` / khôi phục `ACTIVE`, lưu lịch sử; người mất điều kiện nhận thông báo không được làm. |
| Ca PUBLISHED/OPEN | Gỡ người không hợp lệ | Phân công `REMOVED`, giữ lịch sử; ca sang `OPEN`. Người thay ở `PENDING` đến khi công bố cập nhật. |
| Ca OPEN | Giảm định biên có lý do, rồi công bố cập nhật | Kiểm đủ số người/điều kiện và token hiện hành; chuyển `PUBLISHED`, xác nhận người thay và lưu sự kiện. |
| Ca PUBLISHED/OPEN còn tương lai | Hủy có lý do | `CANCELLED`, giữ lịch sử và thông báo; không công bố lại ca đã hủy. |
| Đơn WAITING_PARTNER | Đúng đối tác đồng ý / từ chối | `PENDING` / `DECLINED`, ghi phản hồi, giữ cả hai lịch. |
| Đơn WAITING_PARTNER | Quản lý quyết định sớm | Chặn bằng `SWAP_PARTNER_REQUIRED`, giữ lịch và đơn. |
| Đơn PENDING | Bấm từ chối cùng lý do | REJECTED, giữ lịch. |
| Đơn PENDING | Duyệt vào lịch hợp lệ | APPROVED, đổi đúng hai phân công và lưu quyết định cùng giao dịch. |
| Đơn PENDING | Bấm duyệt khi sai quyền, ca đã bắt đầu, chủ sở hữu đã đổi hoặc kiểm tra thất bại | Giữ dữ liệu, trả nguyên nhân trong phạm vi được xem. Quản lý có thể từ chối và ghi lý do. |

Với hai quản lý cùng thêm người vào chỗ cuối, chỉ bọc thao tác đếm và ghi trong transaction mức mặc định vẫn có thể cho cả hai đọc cùng số chỗ. Với quy mô demo, chọn cách đơn giản: trong transaction.atomic(), khóa hàng ScheduleGate trước khi đọc các điều kiện, dùng SELECT có UPDLOCK, HOLDLOCK trên khóa chính rồi chỉ nhả khi kết thúc giao dịch. Sau đó đọc lại quyền, hồ sơ, lịch, sức chứa, trạng thái và chủ sở hữu. Cùng quy ước này áp dụng cho các đường ghi làm thay đổi kết quả kiểm tra, kể cả sửa hồ sơ, lịch nền hoặc quyền nghiệp vụ. Dùng tham số khi truyền dữ liệu vào SQL. Trang quản trị kỹ thuật chỉ đọc các bảng nghiệp vụ hoặc gọi cùng dịch vụ. Thiết kế một hàng khóa phù hợp tải demo, đổi lại các thao tác ghi lịch phải lần lượt chờ nhau. [Giao dịch Django](https://docs.djangoproject.com/en/5.2/topics/db/transactions/) · [Khóa bảng và hàng trên SQL Server](https://learn.microsoft.com/en-us/sql/t-sql/queries/hints-transact-sql-table)

Khi duyệt, đọc lại hai Assignment, so chủ sở hữu gốc, xác nhận đối tác và dựng lịch dự kiến. Nếu một người đã có chỗ khác trong ca đích, trả lỗi trùng phân công. Ghi chủ mới, mã phân công mới, tắt chia sẻ cho hai hàng rồi ghi quyết định; lỗi ở bất kỳ bước nào rollback toàn bộ. Đọc lịch sau commit bằng truy vấn mới. Ca tương lai mất điều kiện được rà soát qua cùng khóa lịch; HR khôi phục hồ sơ hoặc quản lý/Điều phối xử lý theo Q4, người thay chỉ nhận lịch xác nhận sau công bố cập nhật. Quy trình hiện hành theo tài liệu 20; biên bản nghiệm thu của đơn vị/người hướng dẫn ghi theo minh chứng thật tại phiếuM2.

### Thứ tự thực hiện trên máy nhóm

Bắt đầu bằng Django auth, models danh mục và migration. Tiếp theo nạp bộ mẫu theo mã, triển khai evaluate_assignment cùng T02, rồi nối form phân ca và các quy tắc còn lại. Mở công bố và lịch nhân viên khi kiểm tra thực sự chạy phía máy chủ. Cuối cùng thêm đơn đổi, thử hai phiên đồng thời, cài lại trên máy thứ hai và ghi kết quả. Chốt cấu hình thật của SQL Server bằng cách kết nối, chạy migration và kiểm tra bảng trên từng máy.
