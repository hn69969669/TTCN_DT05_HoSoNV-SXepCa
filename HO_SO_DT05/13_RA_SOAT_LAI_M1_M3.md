# Rà soát lại M1 đến M3 ngày 27 tháng 11 năm 2026

**DT05 · Nhóm N01 · Nguyễn Hữu Hiệp và Lê Thành Chung**

**Đã khắc phục sau lượt rà ngày 27/11:** hai phát hiện bên dưới đã được sửa và bổ sung 12 kiểm thử hồi quy. Toàn bộ đạt **111/111 kiểm thử SQL Server** và **7/7 kiểm import**. Xem [kết quả sửa và bước bàn giao](14_KHAC_PHUC_GHI_DE_HO_SO_MINH_CHUNG.md). Phần bên dưới giữ kết quả của bản trước sửa để đối chiếu thao tác tái hiện.

Tại lượt rà trước sửa, luồng chính M3 đã chạy được nhưng còn **hai lỗi ghi đè từ biểu mẫu cũ ở hồ sơ và minh chứng**. M1 còn minh chứng cá nhân; M2 còn trao đổi, phản hồi và xác nhận thực tế; M3 còn phần trình diễn, minh chứng của Chung và đánh giá từng sinh viên.

Phiên bản được rà là `fe09b7865e31d7b560b841c5b03cc43372ad5b1e`. HEAD local và `refs/heads/main` trên GitHub trùng mã này tại lúc kiểm. Thư mục làm việc sạch trước lượt rà. Lượt này chỉ ghi kết quả và cập nhật bước tiếp tục, chưa sửa mã nghiệp vụ.

## Hai lỗi cần hoàn thiện ở M3

### Biểu mẫu hồ sơ cũ có thể bật lại nhân viên vừa ngừng hoạt động

**Ưu tiên cao · YC02, T11.** Hai tab cùng mở hồ sơ NV05 khi nhân viên đang hoạt động. Tab A bỏ chọn **Đang hoạt động** và lưu. Tab B chỉ sửa họ tên trên biểu mẫu đã mở rồi lưu. Cả hai POST trả chuyển hướng thành công. Đọc lại SQL Server thấy `active=True`; thử phân NV05 vào CA01 được chấp nhận và ca thành 1/2.

`save_employee` đọc hồ sơ hiện hành dưới khóa, nhưng sau đó chép toàn bộ giá trị từ POST lên hồ sơ mà không đối chiếu dữ liệu lúc người dùng mở form. Khóa lịch bảo đảm các lần ghi diễn ra lần lượt, chưa phát hiện ý định sửa dựa trên dữ liệu cũ. Ngày vào làm và danh sách chi nhánh được nhận ca cũng nằm trong cùng đường ghi.

Điểm cần sửa: [EmployeeForm](../lichca/forms.py#L17), [view lưu hồ sơ](../lichca/views.py#L300) và [save_employee](../lichca/services.py#L290). Đối chiếu trạng thái hồ sơ cùng các chi nhánh được nhận ca dưới khóa trước khi ghi, tương tự cơ chế đã có cho ca nháp. Khi xung đột, giữ dữ liệu mới nhất và yêu cầu tải lại. Kiểm thử sau sửa phải giữ NV05 ngừng hoạt động, giữ tên đã lưu và tiếp tục chặn phân công sau POST từ tab cũ.

### Biểu mẫu minh chứng cũ có thể khôi phục hạn giấy đã bị rút ngắn

**Ưu tiên cao · YC03–YC04, T02/T03.** Hai tab cùng mở `NV01-GIAY_BEP`, hạn ban đầu 31/12/2026. Tab A rút hạn về 22/11/2026 và lưu. Bộ đánh giá CA01 ngày 23/11 trả `DOCUMENT_EXPIRED`. Tab B chỉ sửa ngày cấp thành 19/11/2026 trên biểu mẫu cũ rồi lưu. SQL Server lại giữ hạn 31/12/2026 và bộ đánh giá trở về `OK`.

`save_evidence` cũng chưa đối chiếu trạng thái của minh chứng lúc mở form. Một thay đổi ở ngày cấp có thể đồng thời ghi đè loại và khoảng hiệu lực bằng dữ liệu từ phiên cũ, rồi đặt người xác minh thành tài khoản đang lưu.

Điểm cần sửa: [EvidenceForm](../lichca/forms.py#L41), [view lưu minh chứng](../lichca/views.py#L327) và [save_evidence](../lichca/services.py#L312). Đối chiếu đúng minh chứng và hồ sơ dưới khóa trước khi cập nhật. Kiểm thử sau sửa phải giữ hạn 22/11, giữ kết quả chặn CA01 và không thay người xác minh khi từ chối POST cũ. Đồng thời thử biểu mẫu thiếu hoặc bị sửa thông tin đối chiếu và biểu mẫu thuộc minh chứng khác.

Hai tình huống trên được tái hiện bằng Django test client và SQL Server trên database thử riêng, từ các giá trị thực của form GET. Bộ 99 kiểm thử hiện có chưa bao phủ chúng. Hai ca thử bổ sung xác nhận **lỗi còn tái hiện**, không phải hai ca đã được khắc phục.

## Việc còn thiếu theo từng mốc

| Mốc | Hiện trạng ngày 27/11 | Người thực hiện và dấu hiệu hoàn thành |
|---|---|---|
| **M1**, hạn 11/11 | Có repo, môi trường và sản phẩm trên máy Hiệp. Trên bảng chương trình, N01 vẫn ghi **Chưa bắt đầu**. Chưa đủ căn cứ kết luận bài đầu vào và sản phẩm cá nhân của cả hai đã được xác nhận. | **Hiệp và Chung** bổ sung bài đầu vào, tài khoản Git, kết quả cài máy và liên kết sản phẩm theo đúng phần mình làm. **Người hướng dẫn** xác nhận cách bổ sung và cập nhật mốc chính thức. |
| **M2**, hạn 18/11 | Có sơ đồ, dữ liệu, đặc tả và đề xuất phạm vi. Phiếu 05 chưa ghi cuộc trao đổi, lần gửi, phản hồi Q1–Q6 hoặc kết luận của hai bên. Bảng đăng ký vẫn trống tên người hướng dẫn và phụ trách nghiệp vụ; Tiến độ vẫn ghi **Chưa bắt đầu**. | **Chung** ghi buổi trao đổi, người nhận và đúng phiên bản đã gửi. **Hiệp** chuẩn bị ví dụ quy tắc. Nhận xác nhận từ **nghiệp vụ và người hướng dẫn** trên cùng phiên bản, lưu ngày và minh chứng. |
| **M3**, hạn 27/11 | Luồng hồ sơ → phân ca → công bố → lịch cá nhân hoạt động trên máy Hiệp. Có hai lỗi mới nêu trên. Chưa có minh chứng mới về việc chạy trên máy Chung; Tiến độ vẫn ghi **Chưa bắt đầu**. | **Hiệp** sửa hai đường ghi và bổ sung hồi quy; **Chung** kiểm hai tab, chạy T01–T03/T08/T11/T12 trên SQL Server máy mình rồi ghi tên máy, commit, vai trò và kết quả. Mỗi người trình bày phần mình thực hiện để **người hướng dẫn đánh giá riêng**. |

Nguồn trực tiếp: [Tiêu chí và hạn M1–M3](https://docs.google.com/spreadsheets/d/1NY6msgE6lJuXRuEuBP4bVPVmSU7FKnFBtdhE9q2dKEU/edit?gid=634100402#gid=634100402) · [Tiến độ N01](https://docs.google.com/spreadsheets/d/1NY6msgE6lJuXRuEuBP4bVPVmSU7FKnFBtdhE9q2dKEU/edit?gid=197611547#gid=197611547&range=A3:H3) · [Đăng ký N01](https://docs.google.com/spreadsheets/d/1NY6msgE6lJuXRuEuBP4bVPVmSU7FKnFBtdhE9q2dKEU/edit?gid=1611919510#gid=1611919510) · [Phiếu xác nhận M2 trong repo](05_XAC_NHAN_M2.md).

[Nhật ký buổi làm](https://docs.google.com/spreadsheets/d/1NY6msgE6lJuXRuEuBP4bVPVmSU7FKnFBtdhE9q2dKEU/edit?gid=124059716#gid=124059716) hiện có 7 dòng N01: 3 của Hiệp, 4 của Chung. Chỉ 1 dòng có nội dung ở cột kết quả/sản phẩm. Dòng chiều 27/11 của Chung chưa có công việc và kết quả; các ô nhận xét của người hướng dẫn ở 7 dòng đều trống. Hai bạn bổ sung đúng việc đã thực hiện và minh chứng tương ứng.

Các quyết định cần nhận ở M2 vẫn gồm ngưỡng demo **480 phút làm, 660 phút nghỉ và 15 Chủ nhật nghỉ**, cách xử lý giấy cấp sau ngày hiệu lực, dữ liệu Chủ nhật trong năm mới vào làm, điều chỉnh sau công bố và quyền liên chi nhánh. Đặc tả hiện hành là 0.4; biên bản/phạm vi 0.3 được giữ làm hồ sơ trình duyệt. Khi gửi lại, ghi rõ bản thực tế xin xác nhận.

## Kết quả kiểm tra hiện tại

| Kiểm tra trên phiên bản được rà | Kết quả thực tế |
|---|---|
| Bộ Django hiện có | **99/99 đạt**, 54,257 giây, trên database SQL Server thử riêng; có kiểm tranh chỗ cuối và hai phiên cùng sửa ca. |
| Hai tình huống bổ sung về biểu mẫu cũ | **2/2 tái hiện được lỗi** như mô tả. Không cộng hai ca này thành số kiểm thử đã chứng minh sản phẩm đúng. |
| `scripts/verify_sql_import.py` | **7/7 đạt**: cài mới, lịch sử migration, nạp lặp, bù hàng thiếu/giữ dữ liệu riêng, rollback xung đột, phát hiện constraint bị tắt và nâng từ bộ mẫu nhỏ. |
| Django và migration | `check --database default` không báo lỗi; 0001/0002 đã áp dụng; `makemigrations --check --dry-run` không phát sinh thay đổi. |
| Thư viện và diff ban đầu | `pip check` đạt; `git diff --check` đạt. |

Các database thử đã được xóa sau kiểm. Lần gọi SQL ban đầu trong môi trường hạn chế không kết nối được instance; các lượt kiểm SQL kể trên sau đó đã hoàn tất với quyền truy cập local phù hợp. Cấu hình `.env` và dữ liệu ứng dụng không bị thay đổi.

## Thứ tự hoàn tất

1. **Hiệp sửa hai lỗi biểu mẫu cũ; Chung kiểm lại.** Đầu vào là commit đang rà và dữ liệu thử riêng. Cuối buổi, POST cũ không thể bật lại NV05 hoặc khôi phục hạn `NV01-GIAY_BEP`; tải lại vẫn thấy trạng thái mà phiên trước đã lưu.
2. **Chung chạy trên máy mình.** Nhận đúng bản đã sửa, cấu hình SQL Server local và thực hiện [kịch bản tổng duyệt](06_BUOC_TIEP_THEO.md#kịch-bản-trình-diễn). Kết thúc bằng NV01/NV05 thấy CA01 đã công bố còn NV02 không thấy; lưu minh chứng cá nhân.
3. **Hai bạn hoàn thiện M1/M2 và đánh giá M3 với người hướng dẫn.** Bổ sung nhật ký, ghi nhận trao đổi thật và nhận xác nhận đúng vai trò. Trạng thái chính thức do người hướng dẫn cập nhật.

Luồng gửi/duyệt đổi ca **YC10–YC11**, T09/T10/T14B–C/T15 thuộc M4 theo phạm vi đang trình. Không tính chúng thành thiếu chức năng của M3. Sáu nhóm lỗi ở [báo cáo hoàn thiện trước](12_HOAN_THIEN_M1_M3.md) đã có xử lý; hai phát hiện mới thuộc hai biểu mẫu khác.
