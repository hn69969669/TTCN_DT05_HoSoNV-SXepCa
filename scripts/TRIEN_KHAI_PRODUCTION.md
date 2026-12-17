# Triển khai thử và vận hành DT05

**Đây là quy trình chuẩn bị và nghiệm thu, không phải biên bản đang chạy production.** Chỉ mở pilot sau khi máy đích đạt bảng kiểm bên dưới. Không dùng start_server.cmd, runserver, seed_demo hay bộ nạp SQL lịch sử trên máy phục vụ nhà hàng.

## 1. Chốt phiên bản và môi trường

1. Lấy đúng tag/SHA được duyệt. Chạy git rev-parse HEAD và ghi **SHA đầy đủ**, ngày giờ, người triển khai, môi trường và đường dẫn log đã che thông tin riêng. Xác minh không có sửa đổi chưa kiểm.
2. Cài Python 3.13, SQL Server, ODBC 17/18 và dùng môi trường ảo với lệnh python -m pip install -r requirements-production.txt. Tạo database riêng cho staging và production bằng công cụ quản trị. Không dùng DB demo hay cấu hình của máy phát triển.
3. Tách tài khoản chạy web (quyền dữ liệu cần thiết, không db_owner, không tạo DB, không sửa schema) khỏi tài khoản chạy migration theo từng đợt. Dùng TLS SQL có chứng chỉ hợp lệ. Khóa, mật khẩu được cấp qua kho bí mật hoặc cấu hình tiến trình của hệ điều hành; không đưa vào Git, log hay ảnh.
4. Cung cấp các **biến cho tiến trình**: DJANGO_SECRET_KEY riêng từng môi trường; DJANGO_ALLOWED_HOSTS gồm các DNS ứng dụng, cách nhau bằng dấu phẩy, không wildcard; DT05_SQL_HOST, DT05_SQL_DATABASE, DT05_SQL_DRIVER; cặp DT05_SQL_USER/DT05_SQL_PASSWORD nếu dùng SQL Authentication. Với Windows Authentication, cấp quyền theo tài khoản dịch vụ. Không đặt DT05_ENV_FILE; DJANGO_DEBUG tắt. Chỉ dùng DT05_SQL_ENCRYPT=yes và DT05_SQL_TRUST_CERTIFICATE=no.
5. DT05_STATIC_ROOT và DT05_PRIVATE_EVIDENCE_ROOT là hai thư mục tuyệt đối, nằm ngoài cây mã và không chứa nhau. Tạo trước thư mục minh chứng; tài khoản web được đọc/ghi khi cần, chỉ phục vụ thư mục static qua reverse proxy. Không công khai thư mục minh chứng.

## 2. Nâng cấp có chủ đích

Với lần nâng có gộp vai trò HR/OPERATIONS, rà danh sách phân quyền từng chi nhánh và giữ bản sao trước migration để có thể khôi phục nhãn cũ nếu cần. Các liên kết cũ trở thành quản lý tại đúng chi nhánh đó; không tự tăng phạm vi. Lệnh migration ngược không tự tái tạo nhãn cũ.

Staging kiểm cài mới và nâng từ mốc trước. Trước đổi schema trên production, chụp SQL Server, tệp minh chứng và SHA mã tại cùng mốc theo [hướng dẫn phục hồi](DIEN_TAP_PHUC_HOI.md). Dừng phục vụ trước migration. Chạy PowerShell từ gốc repo:

    .\.venv\Scripts\python.exe -m scripts.manage_production check
    .\.venv\Scripts\python.exe -m scripts.manage_production migrate --plan
    # Chỉ chạy khi đã xem kế hoạch và có backup nhất quán; dùng tài khoản migration riêng:
    .\.venv\Scripts\python.exe -m scripts.manage_production migrate --apply
    .\.venv\Scripts\python.exe -m scripts.manage_production migrate --check
    .\.venv\Scripts\python.exe -m scripts.manage_production collectstatic

Không truyền --apply thì lệnh migrate chỉ hiển thị kế hoạch (hoặc kiểm nếu có --check). Đối chiếu migration của đúng SHA đang cài, không dùng số đếm cố định. Lệnh check chạy các kiểm tra triển khai của Django. HSTS chỉ áp dụng hostname ứng dụng, không tự bật cho tên miền con hoặc preload. Xem từng cảnh báo trước pilot, không coi mã thoát 0 là đủ bằng chứng.

## 3. Chạy bằng tài khoản web hạn chế

    .\.venv\Scripts\python.exe -m scripts.start_production --port 8020

Waitress chỉ lắng nghe tại 127.0.0.1:8020, không tạo DB, chạy migration hay nạp mẫu. Dùng reverse proxy HTTPS trên cùng máy; chỉ phục vụ hostname đã duyệt, ghi đè X-Forwarded-Proto theo TLS thực và bỏ giá trị client gửi. Chỉ reverse proxy được công bố cổng ra mạng; không mở cổng 8020. Không cho người không đáng tin chạy tiến trình cục bộ trên máy này.

Chỉ cho giám sát nội bộ truy cập /-/ready/ qua HTTPS. Cấu hình triển khai không đưa bản mới vào phục vụ trước khi nhận HTTP 200 với status ready. SQL không truy cập được hoặc schema thiếu migration trả 503 với status not_ready, không lộ database, cấu trúc hay bí mật. Endpoint không lưu cache, không sửa dữ liệu.

Tham khảo: [Django deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/), [Waitress reverse proxy](https://docs.pylonsproject.org/projects/waitress/en/stable/reverse-proxy.html).

## 4. Bằng chứng tối thiểu trước bàn giao

Khi đạt các cổng kỹ thuật, dùng [bảng kiểm pilot một chi nhánh và mẫu biên bản RPO/RTO](PILOT_CHI_NHANH.md). Buổi đầu chạy song song để đối chiếu, chưa là nguồn lịch chính.

| Cổng | Bằng chứng cần lưu |
|---|---|
| Đúng mã | SHA đầy đủ (kèm tag nếu có), máy/instance staging, thời điểm và người xác nhận, log các kiểm tra thuộc đúng SHA. |
| Cài mới / nâng cấp | Trên SQL Server thử, cài schema trống, nâng dữ liệu mốc cũ, chạy lại không trùng và không còn migration chờ. Chạy python scripts/run_release_sql_checks.py --server '.\SQLEXPRESS' với dữ liệu giả lập; không thay cửa kiểm tại máy đích. |
| Phân quyền vận hành | Tài khoản web không có quyền DDL nhưng dùng được chức năng, tạo phiên và đọc/ghi minh chứng đúng quyền; tài khoản migration riêng chạy xong trước khi khởi động. Không tự thêm mẫu. |
| HTTPS và sẵn sàng | HTTP chuyển HTTPS; cookie session/CSRF Secure/HttpOnly; endpoint 200 khi DB tốt và 503 khi SQL dừng/schema thiếu. Proxy bỏ giá trị header giả và không phục vụ minh chứng trực tiếp. |
| Chạy thử nghiệp vụ | Đại diện nhà hàng xem lịch, thử sửa lịch và xin nghỉ bằng đúng vai trò. Người ngoài chi nhánh không đọc minh chứng. Ghi người thử, ngày và lỗi còn mở. |
| Phục hồi và bàn giao | Ghi người chịu trách nhiệm, thời gian phục hồi, bản DB+tệp đồng bộ, mã tương thích và giới hạn RPO/RTO đã thoả thuận. Không thay bằng số liệu của SHA khác. |

Nếu cổng quan trọng chưa có bằng chứng, ghi **chưa nghiệm thu production**. Nếu triển khai lỗi, ngừng nhận request, giữ log và phục hồi bằng phiên bản mã, DB và tệp tương thích; không chạy seed hay sửa bảng migration để chữa lỗi.
