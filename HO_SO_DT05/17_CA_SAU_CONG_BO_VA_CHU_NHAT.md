# Xử lý ca sau công bố và quỹ Chủ nhật năm vào làm

**DT05 · Nhóm N01 · Bản kỹ thuật 0.6 · 27/11/2026**

Bản này đưa phản hồi của Hiệp về Q3, Q4 và Q6 vào phần M3. Phần kế hoạch, yêu cầu và thiết kế trước đó ghi lại các mốc đã trình. Tài liệu này bổ sung cách tính quỹ, quyền tác nghiệp, các bước trình diễn và kết quả kiểm của bản 0.6.

## Quỹ Chủ nhật cho người vào làm giữa năm

Phần mềm lấy các Chủ nhật từ **ngày vào làm đến 31/12**, kể cả chính ngày vào làm nếu đó là Chủ nhật. Quỹ tối thiểu bằng **15 × số Chủ nhật thuộc kỳ làm việc / số Chủ nhật của cả năm**, làm tròn lên. Ví dụ năm 2026 có 52 Chủ nhật. Ngày vào làm 01/06 còn 30 Chủ nhật và cần 9 ngày nghỉ. Vào làm Chủ nhật 29/11 còn 5 Chủ nhật và cần 2 ngày nghỉ. Với năm làm đủ kỳ, quỹ là 15.

[ArbZG §11](https://www.gesetze-im-internet.de/arbzg/__11.html) nêu mức tối thiểu 15 Chủ nhật nghỉ trong năm. Công thức tỷ lệ và làm tròn ở trên là quy ước thận trọng của DT05 cho bộ mô phỏng. Phạm vi hiện xét ngày vào làm và lịch đã nhập. Nghỉ bù, lịch lễ theo bang và dữ liệu chấm công ngoài ứng dụng cần được đối chiếu riêng khi vận hành.

HR vào **Nhân sự → hồ sơ → Lịch nền Chủ nhật** để ghi có làm hoặc không làm ngoài ứng dụng. Trang hiện số ngày đã biết và quỹ cần đạt. Chủ nhật trước ngày vào làm không có ô nhập và không được cộng vào quỹ. Ngày còn thiếu trong kỳ trả `SUNDAY_DATA_MISSING`. Nếu đủ dữ liệu nhưng lịch dự kiến làm quỹ hụt, trả `SUNDAY_QUOTA`. Mỗi Chủ nhật làm chỉ tính một lần dù có nhiều ca hoặc làm cả trong và ngoài ứng dụng. Ca bị hủy và phân công đã gỡ được loại khỏi lịch dự kiến.

## Điều kiện của ca đã công bố

Khi một thay đổi trong hồ sơ, minh chứng hoặc lịch làm một phân công mất điều kiện, phần mềm khóa phân công và lưu sự kiện **Phân công mất điều kiện** trong cùng giao dịch ghi. Mục đỏ **Ca cần xử lý** hiện ở danh sách của quản lý được giao chi nhánh, kể cả khi đang lọc sang tuần khác. Người có phân công bị khóa thấy **Không được làm ca này** ở mục thông báo riêng, bên ngoài danh sách ca được xác nhận.

| Hướng xử lý | Thao tác | Kết quả quan sát được |
|---|---|---|
| Khôi phục | HR bổ sung hoặc chỉnh minh chứng, hồ sơ hay lịch nền. | Nếu mọi điều kiện đạt trước giờ bắt đầu, hệ thống tự gỡ cảnh báo, giữ phân công và ghi sự kiện khôi phục. |
| Thay người | Quản lý chọn **Gỡ người không hợp lệ**, chọn người thay và **Công bố cập nhật**. | Ca chuyển **Chờ công bố lại**. Người đã gỡ thấy thông báo. Người thay chờ xác nhận cho đến khi đủ định biên và toàn ca đạt kiểm tra lại. |
| Giảm định biên | Gỡ người không hợp lệ, nhập số người cần mới và lý do vận hành, rồi công bố cập nhật. | Ghi lại số cũ, số mới, người xử lý và thời điểm. Định biên mới phải lớn hơn 0 và đủ cho danh sách đã xếp. |
| Hủy | Quản lý chọn **Hủy ca**, nhập lý do vận hành và xác nhận. | Ca chuyển **Đã hủy**. Người từng nhận ca thấy thông báo hủy. Bản ghi ca và phân công phục vụ truy vết. |

Trong lúc ca chờ công bố lại, các phân công đã công bố còn hợp lệ vẫn hiện trong lịch cá nhân với ghi chú **Ca đang cập nhật**. Khi ca bắt đầu, các thao tác thay đổi ca đã công bố bị khóa. Phân công bị khóa chưa được khôi phục trước mốc đó tiếp tục hiện thông báo không được làm ca. Nếu HR xác minh sau khi quản lý đã gỡ người, quản lý cần tạo phân công mới để nhận người trở lại.

Thông báo nằm trong ứng dụng. Đối với thay đổi phát sinh từ dữ liệu ngoài màn hình, nhập dữ liệu qua luồng được cấp quyền hoặc chạy `manage.py recheck_published_shifts` để ghi cảnh báo vào danh sách. Chi tiết ca và lịch cá nhân còn đọc lại điều kiện khi mở trong thời gian ca chưa kết thúc.

## Đầu mối và quyền trên hệ thống

| Người hoặc bộ phận | Phạm vi |
|---|---|
| HR, có thể đại diện HR/Payroll | Tạo/sửa hồ sơ, ghi và xác minh minh chứng, nhập lịch nền cho chi nhánh chính được cấp. HR cùng QA xác nhận loại giấy và đào tạo theo vị trí. |
| Quản lý chi nhánh | Tạo, phân công, công bố và xử lý ca trong chi nhánh mình. Tra cứu hồ sơ thuộc chi nhánh chính của mình. Khi nhận người từ nơi khác, thấy thông tin cần để xếp ca và cảnh báo đủ điều kiện hoặc trùng giờ. |
| Quản lý vùng hoặc Điều phối vận hành | Tác nghiệp ca trong danh sách chi nhánh được cấp, kể cả tìm người thay đã được phép làm tại chi nhánh nhận. Phần hồ sơ chi tiết theo quyền HR và quản lý chi nhánh chủ quản. Operations xác nhận nhu cầu ca và phạm vi điều phối. |
| Nhân viên | Xem ca và thông báo thay đổi của tài khoản mình. |
| Quản trị kỹ thuật | Cấp vai trò và phạm vi từ lệnh `configure_account`. Tra cứu dữ liệu kỹ thuật theo quyền Admin. |

Quản lý chi nhánh nhận người và Điều phối chỉ nhận phản hồi tối thiểu về người cần xử lý. Lịch sử xử lý có mã nhân viên, thao tác và thời điểm. Lý do giảm/hủy viết theo tình huống vận hành. Tên các bộ phận ở đây là phương án phân vai của bản mô phỏng để nhóm trao đổi với người hướng dẫn. Danh mục, luồng chia sẻ dữ liệu và hệ thống HR/Payroll của đơn vị cần đầu mối thực tế để nối.

## Nâng cấp và thử trên máy thứ hai

Migration `0004_published_shift_adjustment` thêm vai trò chi nhánh, trạng thái phân công và nhật ký ca. Các quyền chi nhánh hiện có bắt đầu với vai trò `MANAGER`. Quản trị kỹ thuật tạo tài khoản nghiệp vụ riêng, rồi cấp vai trò dưới đây bằng các mã chi nhánh được giao. Lệnh thay toàn bộ phạm vi của tài khoản được chọn.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py configure_account --actor ADMIN_SETUP --username USER_HR --role HR --branches CN01
.\.venv\Scripts\python.exe manage.py configure_account --actor ADMIN_SETUP --username USER_OPS --role OPERATIONS --branches CN01 CN02
.\.venv\Scripts\python.exe manage.py recheck_published_shifts
```

Với database thử mới, bộ mẫu đầy đủ có `nhansu01`, `dieuphoi01`, `quanly01`, `quanly02` và tài khoản nhân viên. Đặt mật khẩu trên máy chạy theo [hướng dẫn Windows](15_HUONG_DAN_KIEM_THU_WINDOWS.md). Dùng tài khoản HR khi thử nhập hồ sơ và biểu mẫu cũ, tài khoản quản lý khi xếp và công bố.

Hiệp bàn giao cùng mã nguồn và kết quả kiểm. Chung cài trên máy mình, ghi mã bản bàn giao và làm một lượt Q3/Q4 trên database riêng. Thao tác cuối buổi là mở lịch cá nhân bằng tài khoản người thay và thấy ca sau **Công bố cập nhật**. [Kịch bản nghiệm thu](04_NGHIEM_THU.md#bài-bổ-sung-ngày-2711-cho-q3-và-q4)

## Kết quả kiểm trên máy Hiệp

| Phần kiểm | Kết quả bản 0.6 |
|---|---|
| Kiểm Django với SQL Server | **144/144 đạt**. Gồm thay người, giảm định biên, hủy, phân quyền HR/Điều phối, cạnh tranh giữa hai phiên và dữ liệu Chủ nhật năm vào làm. |
| Cài mới bằng SQL | **7/7 đạt**. Kiểm schema, nạp lại, dữ liệu mẫu thiếu, rollback khi dữ liệu khác và nâng bộ mẫu cơ bản. |
| Nâng từ 0.5 | `0004` áp dụng thành công trên một database 0.5 riêng, giữ 10 nhân viên, 49 minh chứng, 15 ca và 11 phân công đã có. Sau đó thêm các tài khoản, phạm vi và lịch sử mẫu mới. |
| Edge | **4 lượt đạt**. Kiểm cảnh báo quản lý, lịch nhân viên ở khổ điện thoại, tách quyền HR và Điều phối. Demo Q4-DEMO ngày 30/11/2026 còn ở trạng thái 1/2 người hợp lệ để trình diễn từ bước gỡ hoặc khôi phục. |

Thư mục bàn giao 0.6 được kiểm độc lập với phần tối ưu nhập giờ nghỉ và luồng đổi ca đang phát triển cùng dự án. Kết quả trên thuộc máy Hiệp. Để mở demo có sẵn trên máy này, dùng `.local/dt05-q3q4/Mo-demo-Q4.cmd`, rồi truy cập [web demo local](http://127.0.0.1:8019/login/). Tài khoản hư cấu nằm trong `tai-khoan-demo.txt` cùng thư mục mở demo. Chung đặt mật khẩu tại máy mình từ bộ mẫu đã bàn giao.
