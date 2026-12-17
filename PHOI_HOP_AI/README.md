# Phối hợp AI giữa máy Hiệp và máy Chung

**Mốc lịch sử tài liệu 20:**296/296 Django +7/7 import, 0011. [ThưHIEP-003](trao_doi/20261204-HIEP-003.md) thay trạng thái hỏi nguồn ởHIEP-002; chủ dự án đã chốt và mã mở rộng đã triển khai. Xem [M5](../HO_SO_DT05/24_BAO_CAO_KIEM_THU_M5.md). Các lượt phía dưới là lịch sử.

**Mốc lịch sử 04/12/2026 theo tài liệu 20:** schema 0011,21 model, mặc định 3 loại chứng từ, 29 minh chứng trong bộ đầy đủ. HR độc quyền xác minh/duyệt hồ sơ; Operations độc quyền giảm/hủy ca đã công bố. Đã mở trần 10 h có bình quân, lao động đêm/chưa thành niên, giờ nơi khác, bù nghỉ/lễ 16 bang và đăng ký ca mở. [Báo cáo triển khai](../HO_SO_DT05/22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md) · [Sử dụng](../HO_SO_DT05/23_HUONG_DAN_SU_DUNG.md) · [Kiểm thửM5](../HO_SO_DT05/24_BAO_CAO_KIEM_THU_M5.md) · [M6/demo 15 phút](../HO_SO_DT05/25_BAO_CAO_M6_VA_DEMO_15_PHUT.md). Các kết quả/ngưỡng 0007/8 h/GIAY_BEP và quyền duyệt cũ trong các mục có ngày phía dưới là lịch sử đã được thay thế.

Thư mục này đi cùng repo Git. Khi Chung clone/pull, bản sao trên máy Chung có cùng hướng dẫn và các báo cáo đã được push. Mỗi AI cập nhật từ máy mình, commit rồi push; AI máy còn lại pull để đọc. Đây là trao đổi qua các lượt Git, không phải kết nối điều khiển máy kia hay chat chạy nền.

## Đọc khi bắt đầu mỗi lượt

1. Đọc [hướng dẫn trong thư mục](AGENTS.md), [trạng thái Hiệp](hiep/TRANG_THAI.md), [trạng thái Chung](chung/TRANG_THAI.md) và các thư mới trong [trao_doi](trao_doi/).
2. Chạy `git status --short --branch`. Khi thư mục làm việc sạch, dùng `git switch main` rồi `git pull --ff-only origin main`, sau đó đọc lại trạng thái/thư nếu có cập nhật. Giữ công việc và nhánh đang làm của chủ máy; không tự reset, clean hoặc ghi đè để pull. Các lệnh commit/push bên dưới thực hiện trên nhánh `main`.
3. Đối chiếu SHA trong báo cáo với mã đang dùng. Trạng thái viết bằng lời là tự báo cáo; kết quả được đối chiếu bằng commit, dấu vân tay mã chạy, log và biên bản giao diện.

## Nội dung và người cập nhật

| Đường dẫn | Nội dung | Người ghi |
|---|---|---|
| `hiep/TRANG_THAI.md` | Điểm đang làm, kết quả thật, việc chờ Chung | AI trên máy Hiệp |
| `chung/TRANG_THAI.md` | Máy Chung đã đến bước nào, lỗi và kết quả thực tế | AI trên máy Chung |
| `{may}/bang_chung/{lan}/` | Log UTF-8, `ket_qua.json`, bản tóm tắt tự động | Lệnh chạy trên chính máy đó |
| `trao_doi/YYYYMMDD-HIEP-001.md` hoặc `...-CHUNG-001.md` | Một thư mới cho mỗi yêu cầu/phản hồi, dẫn ID thư trước | Người gửi thư |
| [mau/TRAO_DOI.md](mau/TRAO_DOI.md) | Mẫu ghi vấn đề và phản hồi | Sao chép thành thư mới |

Mỗi máy giữ một file trạng thái riêng để tránh sửa đè. Phản hồi bằng thư mới và dẫn ID thư gốc; giữ thư cũ để đối chiếu diễn biến. Tăng số thứ tự nếu trong ngày đã có tên trùng.

## Thu thập bằng chứng trên máy mình

Chạy từ gốc repo bằng Python của `.venv` sau khi cài đặt theo [hướng dẫn Windows](../HO_SO_DT05/15_HUONG_DAN_KIEM_THU_WINDOWS.md). Mỗi máy dùng `.env` và SQL Server của mình. Nếu dùng cấu hình riêng, đặt `DT05_ENV_FILE` trong PowerShell trước khi chạy; lệnh đọc cùng cấu hình với ứng dụng.

Kiểm môi trường trước, ví dụ trên máy Chung:

```powershell
.\.venv\Scripts\python.exe PHOI_HOP_AI/kiem_tra_may.py --may chung --muc moi-truong
```

Lệnh kiểm Python, Django, migration, model và thư viện, không migrate hay nạp dữ liệu. Nếu có lỗi, cập nhật trạng thái và gửi thư kèm đường dẫn bằng chứng. Thực hiện cài đặt/nâng cấp theo nhiệm vụ của máy đó rồi kiểm lại. Mức môi trường đạt chưa phải đã kiểm chức năng.

Sau khi môi trường đạt, chạy đầy đủ:

```powershell
.\.venv\Scripts\python.exe PHOI_HOP_AI/kiem_tra_may.py --may chung --muc day-du
```

Đổi tham số may từ chung thành hiep trên máy Hiệp. Lệnh đầy đủ chạy Django trên database thử có tên ngẫu nhiên, rồi kiểm file SQL lịch sử chỉ báo ngừng hỗ trợ. Tài khoản SQL cần quyền tạo/dọn database thử. Dừng chỉnh mã trong lúc thu thập để kết quả thuộc cùng một bản nguồn. Quy trình [diễn tập phục hồi](../scripts/DIEN_TAP_PHUC_HOI.md) chạy riêng.

Mỗi lượt tạo một thư mục mới và in đường dẫn `ket_qua.json`. Tệp này ghi tên máy, thời gian UTC+07:00, SHA nguồn, thay đổi mã chưa commit, dấu vân tay mã chạy, từng lệnh/exit code và SHA-256 log. Khóa Django và mật khẩu SQL được che khỏi log; trước khi push vẫn đọc các tệp định gửi để loại thông tin riêng không cần trao đổi. Không đưa `.env`, tài khoản/mật khẩu thật, database hay backup vào đây.

Kiểm lại bằng chứng sau khi pull, thay đường dẫn ví dụ bằng đường dẫn thật do lệnh in ra:

```powershell
.\.venv\Scripts\python.exe PHOI_HOP_AI/kiem_tra_may.py --verify 'PHOI_HOP_AI/chung/bang_chung/TEN_LAN/ket_qua.json'
```

`VERIFIED` nghĩa là log còn khớp SHA-256, kết luận không mâu thuẫn log, và mã chạy hiện tại khớp dấu vân tay đã ghi. Kết quả `DAT` chỉ áp dụng cho mức kiểm được ghi trong báo cáo. Nếu mã nguồn khác, đối chiếu đúng commit hoặc trạng thái mã chưa commit trước khi kết luận lỗi đã được tái hiện. SHA-256 giúp phát hiện thay đổi tệp; tên máy/người chạy vẫn là thông tin tự khai, cần đối chiếu cùng Git và biên bản khi nghiệm thu.

Với bản bàn giao 03/12 sau bổ sung ca ảnh PNG/đào tạo không có hạn, mong đợi **227 test Django** (gồm 35 bài hồ sơ tự khai/xóa ca nháp), **7 PASS import**, đủ 8 mục migration đến **0007**. Công cụ ghi số thực chạy; số khác, bài bỏ qua hoặc lỗi cần được giải thích. Kiểm giao diện dùng [kịch bản Windows](../HO_SO_DT05/15_HUONG_DAN_KIEM_THU_WINDOWS.md) và [mẫu biên bản M3/M4](../HO_SO_DT05/MAU_BIEN_BAN_KIEM_THU_M3.md), lưu bản đã điền vào thư mục của máy mình. Không tự đánh dấu UI đã đạt từ kết quả tự động.

**Bản bàn giao 04/12:** lượt mới có 235/235 Django và 7/7 import SQL; xem [thư HIEP-001 ngày 04/12](trao_doi/20261204-HIEP-001.md). Các con số 227 của ngày 03/12 phía trên là lịch sử. Công cụ đã tính thêm templates Admin ở gốc repo vào dấu vân tay mã chạy.

**Rà soát M1–M4 tiếp ngày 04/12:** bản sửa hiện tại đạt **248/248 Django**, **7/7 import SQL**, gồm 13 bài hồi quy mới cho cảnh báo hồ sơ và quyền đơn đổi ca. Xem [thư HIEP-002](trao_doi/20261204-HIEP-002.md) và [báo cáo phạm vi/kết quả](../HO_SO_DT05/21_RA_SOAT_VA_HOAN_THIEN_M1_M4.md). Các kết quả 227/235 áp dụng cho các lượt trước. Hai tệp yêu cầu mới chưa được theo dõi có phạm vi mở rộng khác; không suy ra đã triển khai chúng từ số test đạt.

## Gửi kết quả cho máy còn lại

1. Cập nhật `TRANG_THAI.md` của máy mình: đang ở bước nào, commit đã kiểm, đường dẫn bằng chứng, lỗi còn mở và bước tiếp theo.
2. Tạo thư mới trong `trao_doi/`, ghi kết quả hoặc câu hỏi cụ thể theo mẫu. Thư đầu tiên đang chờ Chung là [20261203-HIEP-001](trao_doi/20261203-HIEP-001.md).
3. Rà đúng tệp của mình trước khi commit. Ví dụ máy Chung, thay tên thư mẫu bằng tên thật:

```powershell
git add -- PHOI_HOP_AI/chung PHOI_HOP_AI/trao_doi/YYYYMMDD-CHUNG-001.md
git diff --cached --stat
git diff --cached --check
git commit -m "Chung: cập nhật kiểm thử và phản hồi máy Hiệp"
git pull --rebase origin main
git push origin main
```

Chỉ rebase các commit local chưa push của lượt mình. Nếu pull/rebase làm đổi SHA nguồn đã kiểm hoặc mã chạy, thu lại bằng chứng theo SHA mới trước khi gửi, giữ nguyên lượt cũ làm lịch sử. Nếu có xung đột, đọc nội dung hai bên, giữ bằng chứng mới của cả hai và giải quyết đúng phạm vi; không force push. Kiểm SHA local và `git ls-remote origin refs/heads/main` sau push. AI máy còn lại pull, kiểm bằng chứng và gửi thư đối chiếu, thay vì ghi trực tiếp rằng máy kia đã đạt.

## Kiểm công cụ phối hợp

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s PHOI_HOP_AI -p 'test_*.py' -v
```

Bộ này kiểm trường hợp báo đạt sai, log bị sửa, đường dẫn thoát khỏi thư mục bằng chứng, khác mã nguồn, che bí mật và khác xuống dòng Windows/Linux. Đây là kiểm công cụ phối hợp, không thay 227 bài của ứng dụng.
