# Quy ước cho AI phối hợp hai máy

Áp dụng trong `PHOI_HOP_AI/`, cùng hướng dẫn gốc repo. Giao tiếp bằng tiếng Việt.

- Đọc README, trạng thái hai máy và các thư mới trước khi tiếp tục. Xác định đang chạy trên máy nào từ chủ máy và môi trường thực tế; không suy ra chỉ từ tên thư mục đã pull.
- Máy Hiệp ghi `hiep/`; máy Chung ghi `chung/`. Các file Chung trống lúc khởi tạo chỉ là chỗ điền, không phải bằng chứng đã chạy. Chỉ cập nhật kết quả của chính máy đang thao tác.
- Mỗi thư có ID, người gửi/nhận, thời gian, SHA nguồn, ID thư liên quan, bằng chứng và việc cần phản hồi. Phản hồi bằng tệp mới; không sửa lời hoặc kết quả cũ của máy kia. Cập nhật file trạng thái của mình để trỏ tới diễn biến mới nhất.
- Dùng `kiem_tra_may.py` để thu thập log và metadata; giữ nguyên tệp của từng lượt. Nếu phải che thêm dữ liệu riêng, tạo lại báo cáo phù hợp và ghi lý do, không sửa log rồi giữ checksum cũ.
- Khi nhận bằng chứng, chạy `--verify`, đọc log và đối chiếu phạm vi kiểm. Mức môi trường không đồng nghĩa kiểm chức năng; test chạy 0 bài, bỏ qua, lỗi SQL, timeout hoặc chưa chạy UI phải ghi đúng trạng thái.
- Không ghi “Chung đã đạt”, “đã nghiệm thu”, “đã push” nếu chưa có bằng chứng tương ứng. Khi kết quả hai máy khác nhau, kiểm SHA/dấu vân tay mã, thay đổi chưa commit, phiên bản thư viện, migration, vai trò và dữ liệu thử trước khi kết luận lỗi nghiệp vụ.
- Chủ máy đã giao trao đổi qua Git thì commit/push đúng file trạng thái, thư và bằng chứng thuộc phạm vi công việc đó. Rà nội dung trước khi gửi; không tự kèm việc khác, `.env`, mật khẩu thật, database, backup hoặc thông tin riêng ngoài mục đích kiểm thử.
- Pull khi bắt đầu và trước khi đẩy kết quả; xử lý xung đột giữ dữ liệu hai bên, không reset/clean/force push để vượt qua. Chỉ sửa mã nghiệp vụ khi yêu cầu đang thực hiện bao gồm phần sửa đó.
