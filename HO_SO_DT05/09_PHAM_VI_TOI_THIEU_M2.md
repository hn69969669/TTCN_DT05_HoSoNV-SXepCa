# Phạm vi phiên bản tối thiểu DT05

**Cập nhật ngày 27/11:** đã tiếp nhận phần trả lời pháp lý và cập nhật kỹ thuật theo [bản 0.5](16_TIEP_NHAN_PHAN_HOI_PHAP_LY_M1_M3.md). Quy trình nội bộ, ngoại lệ có bù và xác nhận phạm vi vẫn chờ người hướng dẫn/doanh nghiệp; không suy ra đã duyệt M2 từ phần trả lời này.

**Nhóm N01 · Bản trình duyệt 0.3 ngày 20/11/2026 · Chờ hai bên xác nhận**

Nhóm đề nghị một ứng dụng web dùng dữ liệu giả lập cho quản lý chi nhánh và nhân viên nhà hàng. Quản lý nhập hồ sơ và nhu cầu, chọn người cho ca, xem kết quả kiểm tra và công bố lịch. Nhân viên xem lịch cá nhân đã công bố và đề nghị đổi ca. Quản trị kỹ thuật chuẩn bị tài khoản và phạm vi chi nhánh cho hai vai trò. [Đề bài DT05](https://docs.google.com/spreadsheets/d/1NY6msgE6lJuXRuEuBP4bVPVmSU7FKnFBtdhE9q2dKEU/edit?gid=97601406#gid=97601406&range=A9:H9)

## Chức năng đề nghị đưa vào phiên bản tối thiểu

| Mốc đề xuất | Chức năng | Kết quả quan sát được |
|---|---|---|
| M3 | Đăng nhập, hồ sơ nhân viên và quyền chi nhánh. **YC01–YC02** | Quản lý xem và sửa hồ sơ thuộc quyền. Nhân viên ngừng hoạt động bị chặn khi phân mới. Người dùng chỉ đọc và ghi trong phạm vi được cấp. **T08, T11** |
| M3 | Giấy tờ và đào tạo bắt buộc theo vị trí. **YC03–YC04** | Với CA01, giải thích giấy nào của NV02 hết hạn và loại hướng dẫn nào của NV03 còn thiếu. Sau khi bổ sung dữ liệu hợp lệ, có thể phân công. **T02, T03, T13** |
| M3 | Nhu cầu, lịch tuần, ca nháp và phân công thủ công. **YC05–YC06** | Quản lý tạo ca theo chi nhánh, vị trí, giờ và số người cần. CA01 lưu từ 0/2 lên 1/2 rồi 2/2. Chặn trùng ca hoặc vượt sức chứa và giữ số người đúng sau tải lại. **T01, T04, T12, T14 phần A** |
| M3 | Kiểm tra thời gian làm, nghỉ giữa ca và quỹ Chủ nhật. **YC07–YC08** | Thông báo nguyên nhân và số thực tế khi vi phạm. Phân biệt dữ liệu Chủ nhật thiếu với quỹ dưới ngưỡng. **T05, T06, T07, T13** |
| M3 | Công bố ca và xem lịch cá nhân. **YC09** | CA01 chỉ công bố khi đủ người và kiểm tra lại đạt. Nhân viên có phân công thấy ca trong lịch tuần của mình sau công bố. **T01, T08, T12** |
| M4 | Gửi, duyệt hoặc từ chối hoán đổi nội bộ cùng chi nhánh. **YC10–YC11** | Đơn chờ giữ nguyên lịch. Duyệt hợp lệ cập nhật cả hai phân công một lần và lưu người quyết định. Khi duyệt thất bại, cả hai lịch giữ nguyên. **T09, T10, T14 phần B và C, T15** |

Các yêu cầu chất lượng giữ theo [đặc tả 0.3](08_DAC_TA_YEU_CAU_RUT_GON.md) gồm quyền truy cập, tính nhất quán của giao dịch, dấu vết quyết định, khả năng cài lại và thông báo. [Kịch bản T01–T15](04_NGHIEM_THU.md) ghi thao tác và kết quả dự kiến.

## Các quyết định ảnh hưởng phạm vi

- **Q1–Q3** xác định điều kiện giấy tờ, giờ làm, nghỉ giữa ca, quỹ Chủ nhật và cách xử lý thiếu dữ liệu. Các ngưỡng trong bộ mẫu là đề xuất mô phỏng.
- **Q4–Q6** xác định quy trình sau công bố, có cần xác nhận của đối tác khi đổi ca và quyền liên chi nhánh. Phần xử lý khẩn cấp, đổi ca xuyên chi nhánh, ca gãy, bù bình quân, nghỉ bù và ngoại lệ ngành cần quyết định riêng trước khi bổ sung.
- Nhóm đề nghị để xếp ca tối ưu tự động, chấm công, tính lương, ứng dụng di động riêng, tệp scan hồ sơ và triển khai Internet ngoài phạm vi kỳ này.

## Mốc kiểm tra

- **M3 ngày 27/11/2026.** Nhóm đề nghị trình diễn CA01 có một lượt bị chặn, một lượt lưu thành công, công bố và xem lịch bằng tài khoản nhân viên. Người hướng dẫn đánh giá giữa kỳ từng sinh viên theo phần việc và kết quả thực tế.
- **M4 ngày 09/12/2026.** Nhóm hoàn thiện phiên bản tối thiểu đã được duyệt, gồm luồng đổi ca và các trường hợp đặc biệt đã thống nhất. Dùng cùng bộ mẫu và mã T để đối chiếu khi chạy thử.

Ngày và yêu cầu chung của từng mốc lấy từ [bảng Mốc](https://docs.google.com/spreadsheets/d/1NY6msgE6lJuXRuEuBP4bVPVmSU7FKnFBtdhE9q2dKEU/edit?gid=634100402#gid=634100402&range=A9:F10).

## Xác nhận cần nhận

Người phụ trách nghiệp vụ xác nhận quy trình, dữ liệu cần để vận hành và các điều kiện xếp ca. Người hướng dẫn xác nhận phạm vi, tiêu chí và mốc thực hiện. Dùng [biên bản và phiếu xác nhận M2](05_XAC_NHAN_M2.md) để lưu phản hồi Q1–Q6 và quyết định cuối theo phiên bản. Ghi rõ ngoại lệ nào được duyệt để triển khai, ngoại lệ nào được thống nhất hoãn và điều kiện còn phải đáp ứng. Cả hai xác nhận đang chờ ghi nhận.
