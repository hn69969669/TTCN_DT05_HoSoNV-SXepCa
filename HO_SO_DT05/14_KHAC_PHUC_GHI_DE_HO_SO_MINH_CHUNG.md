# Khắc phục ghi đè hồ sơ và minh chứng

**DT05 · Nhóm N01 · Kiểm tra ngày 27/11/2026**

Hai lỗi trong [báo cáo rà soát lại M1–M3](13_RA_SOAT_LAI_M1_M3.md) đã được khắc phục. Biểu mẫu cũ bị từ chối trước khi ghi, dữ liệu mới nhất được giữ nguyên và người dùng có liên kết **Tải lại dữ liệu mới nhất** để tiếp tục. Bộ kiểm SQL Server đạt **111/111**, gồm **12 kiểm thử hồi quy mới**; bộ kiểm import đạt **7/7**.

Phiên bản kiểm được phát triển trên commit nền `fe09b78`. Bản sửa gồm mã nguồn, kiểm thử và tài liệu trong lần cập nhật chứa báo cáo này. Khi nhận từ GitHub, ghi SHA của commit chứa bản sửa để bàn giao và đối chiếu kết quả; không dùng riêng commit nền làm bằng chứng cho kết quả bên dưới.

## Hành vi sau sửa

| Tình huống | Kết quả đã kiểm trên SQL Server |
|---|---|
| Hai tab mở NV05; tab A ngừng hoạt động, tab B sửa tên trên form cũ | Tab B nhận `EMPLOYEE_EDIT_CONFLICT`. Tải lại DB vẫn thấy NV05 ngừng hoạt động và giữ tên đã lưu; thử phân vào CA01 nhận `EMPLOYEE_INACTIVE`, ca vẫn 0/2. |
| Tab A bỏ nơi nhận ca CN02 hoặc đổi ngày vào làm; tab B lưu hồ sơ cũ | Không phục hồi CN02 hoặc ngày vào làm cũ. Với ngày vào làm 24/11, CA01 ngày 23/11 tiếp tục bị `EMPLOYEE_NOT_STARTED`. |
| Hai quản lý mở giấy bếp NV01; tab A rút hạn về 22/11, tab B sửa ngày cấp trên form cũ | Tab B nhận `EVIDENCE_EDIT_CONFLICT`. Hạn 22/11 và người xác minh của tab A giữ nguyên; CA01 tiếp tục bị `DOCUMENT_EXPIRED`. |
| Minh chứng chỉ thay người xác minh, không đổi các trường khác | Form mở trước lần xác minh đó vẫn bị chặn, không thay người xác minh hiện hành. |
| Người dùng chọn tải lại sau xung đột | GET lấy lại dữ liệu mới nhất; form mới lưu được. Form hồ sơ không tự bật lại nhân viên, form minh chứng không tự phục hồi hạn giấy. |

## Cách bảo vệ đường ghi

[EmployeeForm và EvidenceForm](../lichca/forms.py) gửi trạng thái có chữ ký từ lúc mở. [Các hàm trạng thái](../lichca/state_tokens.py) gắn dữ liệu đối chiếu với đúng hồ sơ hoặc minh chứng; hai loại biểu mẫu dùng chữ ký riêng. Hồ sơ đối chiếu cả chi nhánh chính, ngày vào làm, trạng thái hoạt động và toàn bộ nơi được nhận ca. Minh chứng đối chiếu cả loại, các ngày, mã chứng từ, hồ sơ sở hữu và người xác minh.

[save_employee và save_evidence](../lichca/services.py) lấy khóa `ScheduleGate`, đọc lại quyền và dữ liệu rồi mới so trạng thái, trước mọi thao tác ghi. Sửa bản ghi qua dịch vụ mà thiếu hoặc dùng trạng thái không hợp lệ cũng bị chặn. Tạo hồ sơ/thêm minh chứng mới tiếp tục hoạt động mà không cần trạng thái của một bản ghi cũ.

POST bị lỗi giữ trạng thái ban đầu, không tự cấp thông tin đối chiếu mới cho nội dung cũ. Trang sửa không được lưu trong bộ nhớ đệm và có liên kết tải lại bằng GET. Không thay model, migration hoặc ngưỡng nghiệp vụ.

## Kiểm thử đã thực hiện

| Kiểm tra | Kết quả |
|---|---|
| Hồ sơ, minh chứng và bộ hồi quy mới | **21/21 đạt**, 7,883 giây. |
| Toàn bộ bộ Django `test lichca` | **111/111 đạt**, 88,307 giây, database SQL Server thử riêng có tên ngẫu nhiên. |
| `scripts/verify_sql_import.py` | **7/7 đạt** trên database tạm riêng; cài mới, lịch sử migration, nạp lặp, phục hồi hàng thiếu/giữ dữ liệu riêng, rollback xung đột, phát hiện constraint bị tắt và nâng bộ mẫu nhỏ. |
| `manage.py check --database default` | Không báo lỗi. |
| Migration | 0001 và 0002 đã áp dụng; `makemigrations --check --dry-run` không phát sinh thay đổi. |
| Thư viện và diff | `pip check` và `git diff --check` đạt. |

[Bộ 12 kiểm thử mới](../lichca/test_profile_conflicts.py) kiểm các lỗi tái hiện, thiếu/sửa chữ ký, dùng trạng thái của bản ghi khác hoặc loại form khác, thiếu CSRF, sửa lại POST nhập sai, minh chứng không có hạn và lưu hợp lệ sau tải lại. Hai kiểm thử dùng hai kết nối SQL độc lập cùng lưu từ một trạng thái; mỗi loại bản ghi chỉ có một phiên thành công, DB giữ đúng dữ liệu của phiên đó.

Các kiểm thử cũ về tạo hồ sơ, thêm minh chứng, quyền chi nhánh, rollback, gia hạn giấy, công bố và bảo toàn dữ liệu khi khởi động vẫn đạt. Các database thử đã được xóa sau kiểm; dữ liệu ứng dụng và `.env` được giữ nguyên.

## Bước tiếp theo của nhóm

**Hiệp** chuẩn bị đúng bản mã đã sửa để bàn giao. **Chung** chạy lại hai tình huống hai tab cùng các ca T01–T03/T08/T11/T12 trên SQL Server máy mình, ghi phiên bản, tên máy, vai trò và kết quả. Cuối buổi, NV01/NV05 thấy CA01 đã công bố, NV02 không thấy; các biểu mẫu cũ không ghi đè được dữ liệu.

Minh chứng cá nhân M1, phản hồi Q1–Q6, xác nhận M2 và đánh giá M3 chính thức vẫn cần người thực hiện/người có thẩm quyền cung cấp. Lượt sửa kỹ thuật này không thay các xác nhận đó.
