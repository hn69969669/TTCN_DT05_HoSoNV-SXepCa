# Tích hợp lập ca và đổi ca vào main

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
