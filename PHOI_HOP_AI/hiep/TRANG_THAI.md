# Trạng thái máy Hiệp

| Mục | Thông tin đã ghi nhận |
|---|---|
| Người phụ trách | Nguyễn Hữu Hiệp; AI thao tác trên máy `hiepnh` |
| Lượt kiểm chốt | 2026-12-03T15:17:07+07:00 → 2026-12-03T15:22:11+07:00 |
| Trạng thái | Sẵn sàng Chung kiểm độc lập; đã có bằng chứng tự động chia sẻ theo commit |
| Bản mã ứng dụng đã kiểm | `22c7cb1b9769e0b5f2aff2fcd714dc2b5e6e71e4`; mã chạy không có thay đổi local và giữ nguyên trong lượt |
| Bản cần pull | `main` mới nhất có commit trên cùng các cập nhật bằng chứng/trạng thái; các commit chỉ bổ sung bằng chứng không thay mã ứng dụng |
| Kết quả ứng dụng mới nhất | **192/192 Django**, 228,949 giây; **7/7 import SQL**; 5 kiểm môi trường đều đạt |
| Kiểm ngày tương lai trước khi xuất bản | 2/2 test đã sửa đạt khi mô phỏng ngày hiện tại 12/04/2027; xem báo cáo hoàn thiện phần Hiệp |
| Database local | DT05_Demo đủ migration đến 0006; giữ số bản ghi và mã phân công cũ |
| Môi trường | Python 3.13.5, Django 5.2.19, ODBC 17, SQL Server 16.0.1000.6 Developer; chi tiết trong log `python.txt` |
| Công cụ phối hợp | 7/7 kiểm thử công cụ đạt; log và mã chạy của lượt đầy đủ đã được đối chiếu bằng `--verify` |
| Bằng chứng chia sẻ | [ket_qua.json](bang_chung/20261203-151706-ed5a1d/ket_qua.json) và [bản tóm tắt](bang_chung/20261203-151706-ed5a1d/KET_QUA.md) |
| Dấu vân tay mã chạy | `2883e8f86e35bc68e687a963ca58439e22611947678d658b3642d877d4516081` |
| Phạm vi lượt mới | Kiểm tự động; UI và biên bản nghiệm thu được ghi riêng, chưa có kết quả mới từ Chung |
| Thư mới nhất gửi Chung | [20261203-HIEP-002](../trao_doi/20261203-HIEP-002.md), bổ sung bằng chứng cho thư 001 |
| Phản hồi mới nhất của Chung | Chưa nhận |

Phần đã làm và kết quả trước khi xuất bản được ghi trong [báo cáo Hiệp](../../HO_SO_DT05/19_TICH_HOP_MAIN.md#kiểm-lại-phần-hiệp-ngày-03122026). Chưa ghi thay kết quả máy Chung hoặc xác nhận mốc của người hướng dẫn.

Việc đang chờ: Chung pull bản đã push, tự cài/kiểm theo [hướng dẫn Windows](../../HO_SO_DT05/15_HUONG_DAN_KIEM_THU_WINDOWS.md), gửi bằng chứng và nêu lỗi cụ thể trong thư phản hồi.
