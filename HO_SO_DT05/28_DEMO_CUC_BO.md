# DT05 • Chạy thử nhà hàng trên máy cá nhân

**Chỉ muốn xem giao diện?** Mở theo mục 1. Không nạp lại dữ liệu, không đổi cấu hình dùng chung. Bản này sử dụng **một CSDL mẫu cục bộ** đã kiểm tra và đánh dấu: `DT05_Demo`. Không dùng quy trình này với dữ liệu thật, production hoặc staging.

## 1. Mở và kiểm tra theo từng vai trò

Từ thư mục có `manage.py`, chạy PowerShell. Thay tên máy chủ SQL bằng đúng instance trên máy:

```powershell
.\scripts\start_local_demo.ps1 -Server 'localhost\HIEP' -Database 'DT05_Demo' -Port 8082 -Python '.\.venv\Scripts\python.exe'
```

Nếu chạy trong thư mục làm việc phụ dưới `.local` dùng môi trường Python của thư mục gốc, thay đối số cuối bằng `'..\..\.venv\Scripts\python.exe'`. Đợi thông báo máy chủ đã lắng nghe rồi mở **http://127.0.0.1:8082/**. Dừng bằng Ctrl+C. Khởi động lại không nạp thêm mẫu hay đặt lại mật khẩu. Đăng nhập lại sau khi khởi động vì khóa phiên chỉ dùng trong một lần chạy.

| Tài khoản | Cách thử |
|---|---|
| Nhân viên đang làm việc | Nhập tên đăng nhập mẫu vào cả hai ô. Vào lịch cá nhân và hồ sơ để đối chiếu người, vị trí và ca sắp tới. |
| Quản lý chi nhánh | Cũng nhập tên tài khoản mẫu vào cả hai ô. So sánh hai quản lý khác chi nhánh: lịch và hàng chờ phải đúng phạm vi. |
| Admin nghiệp vụ | Dùng tên tài khoản mẫu cho cả hai ô. Xem các chi nhánh và quản lý tài khoản ở ứng dụng, không dùng quyền kỹ thuật Django. |
| Quản trị kỹ thuật | Vào **/admin/** bằng mật khẩu kỹ thuật riêng đang có. Không dùng tên làm mật khẩu. |
| Tài khoản ngừng hoạt động, nhân viên đã nghỉ không có vai trò khác, người không có phạm vi hoặc có quyền kỹ thuật | Không cấp mật khẩu dễ đoán. Không bật lại tài khoản để làm đẹp số liệu. |

Các tên tài khoản đã đổi được giữ nguyên. Xem danh sách thực tế ở **Tài khoản** bằng Admin nghiệp vụ. Không chia sẻ danh sách đăng nhập, đường hầm, proxy hay cổng này qua LAN. Dừng bản cũ trước khi dùng bản mới. Dùng `scripts/start_local_demo.ps1` thay cho lệnh `runserver` thông thường: cấu hình thường sẽ từ chối mở CSDL đã đánh dấu.

## 2. Chuyển đổi một lần, chỉ dành cho người vận hành đã được phép

**Không thực hiện lại trên bản bàn giao.** Chỉ chuyển đổi nếu đã kiểm tra mọi tài khoản, chi nhánh và hồ sơ là dữ liệu hư cấu, đã sao lưu riêng có thể khôi phục, đã đóng các tiến trình đang dùng CSDL và được phép thay mật khẩu mẫu. Giữ tệp sao lưu, thông tin kỹ thuật ngoài Git. Một bản clone mã nguồn không mang theo dữ liệu hay khóa đăng nhập.

Dùng SQL Server trên cùng máy, xác thực Windows, ODBC 17 hoặc 18. Tên CSDL phải khớp cả `DB_NAME()` và thuộc tính cấp CSDL `DT05_DEMO_DATABASE` do người vận hành đặt sau khi xác minh. Không gắn nhãn cho một CSDL bất kỳ để vượt qua kiểm tra. Lệnh không đọc `.env` của môi trường khác, không tự thêm dấu xác nhận và không tự tạo CSDL.

Mở **cửa sổ PowerShell mới** không mang biến kết nối dịch vụ khác, từ thư mục có `manage.py`:

```powershell
$py = '.\.venv\Scripts\python.exe'
$env:DJANGO_SETTINGS_MODULE = 'config.settings_demo'
$env:DJANGO_DEBUG = 'false'
$env:DT05_SQL_HOST = 'localhost\HIEP'
$env:DT05_SQL_DATABASE = 'DT05_Demo'
& $py -X utf8 manage.py check
& $py -X utf8 manage.py seed_restaurant_scenarios --append
```

Hai lệnh trên kiểm cấu hình và in kế hoạch, **chưa chứng minh** dữ liệu hiện hữu đủ điều kiện để ghi. Quy trình nối thêm dùng bộ gốc CN01 đến CN05, NV01 đến NV10, các vị trí và ba loại giấy tờ chuẩn đã cấu hình, có ca cũ và chưa có định biên tối thiểu. Nếu không khớp, dừng để đối chiếu; không xóa bản ghi cũ để lệnh chạy. Đối chiếu đủ Admin nghiệp vụ, quản lý từng chi nhánh và quản trị kỹ thuật tách biệt.

Chạy **từng dòng**, kiểm tra kết quả và chỉ đi tiếp nếu lệnh trước thành công:

```powershell
& $py -X utf8 manage.py seed_restaurant_scenarios --append --apply
& $py -X utf8 manage.py demo_passwords --replace-existing
```

- `--append` thiết kế để bổ sung 16 nhân viên mỗi chi nhánh, tổng 80 người mới, đồng thời thêm hoạt động cho các hồ sơ cũ đủ điều kiện. Đối chiếu cảnh báo hồ sơ bị bỏ qua. Toàn bộ dữ liệu thêm vào là giả lập, kể cả nhãn SELF trong nguyện vọng, quyền được gán, người duyệt và thời điểm quyết định. Không coi đây là lời khai hoặc giao dịch của người thật.
- Mốc nạp là **hôm nay tại Berlin**. Khi kiểm lặp hôm sau, dùng lại đúng ngày nạp với `--as-of YYYY-MM-DD`, cùng `--append --apply`. Lệnh chỉ xác nhận không nạp trùng nếu dữ liệu còn khớp. Sau khi người dùng tự sửa dữ liệu thì không ép chạy lại.
- `--scale demo` và `--scale load` không kèm `--append` là cách nạp **bộ khung trống riêng** (tối thiểu 16 hoặc 64 nhân viên hoạt động mỗi chi nhánh, tương ứng 3 hoặc 16 tuần lịch sử). Không dùng hai chế độ này cho CSDL gốc, không tạo thêm CSDL chỉ để chạy bản đã bàn giao.
- `PREVIEW` là xem trước. `new`: tài khoản mẫu chưa kích hoạt; `replaced`: số mật khẩu hiện hữu sẽ bị thay; `unchanged`: số đã khớp; `excluded`: ngoài phạm vi. Đối chiếu số lượng trước khi xác nhận. Không chia sẻ mã `confirm`. Nếu số lượng hoặc phạm vi khác dự tính, dừng lại.

Chỉ khi chấp nhận thay các mật khẩu hiện hữu của **tài khoản nghiệp vụ mẫu đủ điều kiện** mới nhập giá trị sau `confirm=`:

```powershell
$receipt = Read-Host 'Mã xác nhận từ lần xem trước'
& $py -X utf8 manage.py demo_passwords --replace-existing --apply --confirm $receipt
& $py -X utf8 manage.py demo_passwords
```

Kết quả ghi là `APPLIED`. Xem lại cần `new=0` và `replaced=0` khi không có thay đổi khác. Một số mật khẩu cố tình vô hiệu hóa không được bật lại; nếu gặp thông báo thông tin khác dự kiến, kiểm tra bằng chế độ xem trước tương ứng thay vì ép ghi. Kiểm từng mã băm có thể mất thời gian; không chạy nhiều bản cùng lúc.

Lệnh thông thường `demo_passwords --apply` chỉ kích hoạt tài khoản mẫu chưa đặt mật khẩu. Cờ `--replace-existing` dành riêng cho lần chuyển đổi CSDL tên chính xác `DT05_Demo`; mã xác nhận cũ không hợp lệ khi tài khoản, mật khẩu cũ hoặc phạm vi thay đổi. Mỗi tài khoản mẫu dùng mã băm PBKDF2 riêng. Cấu hình thường và production không nhận kiểu mã băm này. Đổi tên, mất phạm vi hoặc được nâng lên quyền kỹ thuật làm mất quyền dùng mật khẩu mẫu; không tự coi tên mới là mật khẩu mới. Đổi mật khẩu bằng giao diện vẫn áp dụng quy định mật khẩu mạnh.

## 3. Kiểm chứng trước khi trình bày

Trong cửa sổ ở mục 2, ngay sau khi nạp và trước khi thay dữ liệu:

```powershell
& $py -X utf8 manage.py benchmark_restaurant_demo --samples 20
```

Đo 20 đến 100 lượt mỗi trang, bỏ một lượt làm nóng. Kiểm tra phạm vi quản lý, hai nhân viên ở hai chi nhánh và lịch tương lai. Báo thời gian trung vị (p50), phân vị 95 (p95) và số truy vấn SELECT trên trang chính quản trị Django, danh sách ca quản trị, trang chủ, tài khoản nghiệp vụ, sổ ca quản lý và lịch cá nhân. Đây là **GET tuần tự bằng Django Client**, không gồm trình duyệt, mạng, đăng nhập thực hay tải đồng thời. Không dùng kết quả này để cam kết hệ thống chịu được bao nhiêu người.

Đóng cửa sổ lệnh vận hành để bỏ các biến phiên tạm. Mở lại theo mục 1. Đăng nhập từng vai trò, mở một đơn cần xử lý, đổi bộ lọc và kiểm tra không thấy dữ liệu trái quyền.

**Khi gặp lỗi:** HTTP 403 cả ở trang đăng nhập: dùng đúng 127.0.0.1 trực tiếp. HTTP 503: kiểm tra SQL Server, tên CSDL và dấu xác nhận nguồn gốc; không tắt kiểm tra. Nếu cần hoàn tác, dừng máy chủ và để người quản trị kiểm tra bản sao lưu trước khi phục hồi. Không xóa dấu xác nhận đơn lẻ rồi dùng lại bản có mật khẩu mẫu như môi trường thật.
