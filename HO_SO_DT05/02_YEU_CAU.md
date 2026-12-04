# Đặc tả yêu cầu DT05 · phiên bản xin duyệt

**Đối chiếu mã nguồn ngày 03/12/2026, bản tích hợp đến migration `0007_employee_contact_email_employee_phone_and_more`.** Các bảng và quy trình bên dưới mô tả hành vi hiện hành về quyền HR/Điều phối, nhiều lần nghỉ, quỹ Chủ nhật năm vào làm, xử lý sau công bố và xác nhận đối tác. Các lựa chọn kỹ thuật đã được người dùng chốt; xác nhận chính thức của nghiệp vụ và người hướng dẫn tiếp tục ghi tại [phiếu M2](05_XAC_NHAN_M2.md). Ngoài phạm vi M2 gốc, bản 03/12 bổ sung luồng nhân viên tự khai hồ sơ và xóa ca nháp tại YC12–YC13; hai luồng này chưa thay đổi phạm vi đã trình duyệt.

**Mục tiêu M2 gốc.** Đề nghị duyệt một ứng dụng web với Nhân sự (HR), Quản lý chi nhánh, Điều phối vận hành và Nhân viên. HR xác minh hồ sơ; quản lý và điều phối chuẩn bị nhu cầu, chọn người trong phạm vi được giao; hệ thống kiểm tra trước khi lưu hoặc công bố. Nhân viên xem lịch cá nhân và đề nghị hoán đổi hai ca. M3 trình diễn đến bước xem lịch. M4 bổ sung duyệt đổi và hoàn thiện các trường hợp đặc biệt. Xếp ca tối ưu tự động, chấm công, tính lương, ứng dụng di động riêng và triển khai Internet tiếp tục ngoài phạm vi. Kế hoạch được người dùng duyệt ngày 03/12 mở thêm tệp ảnh/PDF tùy chọn cho yêu cầu tự khai tại YC12. [Đề bài DT05](https://docs.google.com/spreadsheets/d/1NY6msgE6lJuXRuEuBP4bVPVmSU7FKnFBtdhE9q2dKEU/edit?gid=97601406#gid=97601406&range=A9:H9)

### Quy trình đề xuất để nghiệp vụ đối chiếu

```mermaid
flowchart TD
  subgraph HR["Nhân sự"]
    A["Nhập và xác minh hồ sơ theo phạm vi"]
  end
  A --> B
  subgraph QL["Quản lý chi nhánh hoặc Điều phối được giao"]
    B["Tạo ca, vị trí và số người cần"]
    B --> C["Chọn nhân viên"]
    D["Đọc lý do, nhờ HR bổ sung hoặc chọn lại"] --> C
    E["Xem số chỗ còn thiếu"] -->|Còn thiếu| C
    E -->|Đủ số người| F["Yêu cầu công bố"]
    X["Sửa dữ liệu hoặc bỏ phân công lỗi"] --> E
    J["Mở đề nghị và quyết định"] -->|Duyệt| K["Kiểm tra lịch dự kiến của hai người"]
    J -->|Từ chối| N["Ghi lý do và giữ lịch"]
  end
  subgraph HT["Ứng dụng"]
    C --> G{"Đủ điều kiện?"}
    G -->|Vi phạm hoặc thiếu căn cứ| D
    G -->|Có| E
    F --> H{"Kiểm tra lại cả ca"}
    H -->|Chưa đạt và giữ ca nháp| X
    K --> L{"Cả hai đủ điều kiện?"}
    L -->|Có| M["Đổi hai phân công cùng lúc"]
    L -->|Chưa đạt| P["Giữ đơn chờ, trả lý do cho quản lý"]
    M -->|Lỗi ghi và hoàn tác| P
  end
  subgraph NV["Nhân viên"]
    H -->|Đạt| I["Xem lịch đã công bố"]
    I --> R["Chia sẻ ca và gửi đề nghị đổi hai ca"] --> V{"Đối tác đồng ý?"}
    V -->|Có| J
    V -->|Không| W["Ghi đối tác từ chối, giữ lịch"] --> S
    N --> S["Xem trạng thái và lịch cá nhân"]
    M -->|Ghi thành công| S
  end
```

**Đối tượng và quyền.** HR tạo/sửa hồ sơ, minh chứng và lịch nền Chủ nhật trong chi nhánh chủ quản được giao. Quản lý đọc hồ sơ thuộc phạm vi nhưng không sửa; quản lý và điều phối lập ca, phân công, công bố, xử lý ca và duyệt đổi trong chi nhánh được giao. Điều phối và quản lý nơi nhận nhân viên liên chi nhánh chỉ nhận thông tin đủ để xử lý lịch, không đọc minh chứng ngoài quyền. Hệ thống xét xung đột trên toàn bộ lịch của người đó. Nhân viên chỉ xem lịch của mình, chia sẻ ca của mình, gửi đề nghị và phản hồi với tư cách đối tác đúng chủ sở hữu. Quản trị kỹ thuật tạo tài khoản, phân vai bằng lệnh cài đặt và tra cứu các bảng nghiệp vụ ở chế độ đọc trong Django Admin.

### Yêu cầu chức năng và tiêu chí chấp nhận

| Mã | Thao tác và kết quả phải quan sát được | Mốc | Kiểm thử |
|---|---|---|---|
| YC01 | Đăng nhập nhận đúng vai trò HR, Quản lý, Điều phối hoặc Nhân viên. Kiểm tra quyền trên máy chủ cho cả đọc và ghi; từ chối thao tác ngoài chi nhánh và vai trò được giao. | M3 | T08, T11 |
| YC02 | HR tạo/sửa hồ sơ có mã duy nhất, tên hiển thị, trạng thái làm việc, ngày bắt đầu, chi nhánh chính và nơi được phép nhận ca. Quản lý chỉ đọc hồ sơ trong phạm vi. Nhân viên ngừng hoạt động bị chặn khi phân mới. | M3 | T11 |
| YC03 | HR xác minh loại giấy, nguồn, ngày cấp, hiệu lực và ngày hết hạn theo loại. Với công việc bếp, hệ thống tìm hồ sơ đúng loại, còn hiệu lực suốt ca. Phản hồi cho người phân ca theo quyền xem hồ sơ. | M3 | T02, T13 |
| YC04 | HR lưu căn cứ hướng dẫn ban đầu và lần hướng dẫn lại theo loại riêng, kèm ngày thực hiện và hồ sơ tham gia. Người phân ca thấy lý do thiếu điều kiện theo phạm vi được xem. | M3 | T03 |
| YC05 | Quản lý hoặc Điều phối nhập chi nhánh, vị trí, ngày/giờ, nhiều lần nghỉ và số người cần; có thể tạo ca tương tự. Một ca đại diện cho một vị trí. Danh sách tuần hiển thị đã xếp/cần. | M3 | T01, T12 |
| YC06 | Hiển thị điều kiện ứng viên trước khi thêm hoặc bỏ người ở ca nháp. Ca mở lại nhận người thay ở trạng thái chờ công bố cập nhật. Ngăn trùng người, trùng giờ, vượt số chỗ hoặc sai chi nhánh; tải lại vẫn thấy đúng dữ liệu. | M3 | T01, T04, T14 |
| YC07 | Khi xếp ca, kiểm tổng giờ và khoảng nghỉ với ca ở cả hai phía, dùng mọi chi nhánh. Nêu số thực tế và ngưỡng khi bị chặn. | M3 | T05, T06, T13 |
| YC08 | Với thay đổi ảnh hưởng Chủ nhật, kiểm quỹ ngày nghỉ trong năm từ dữ liệu giả lập đủ kỳ. Phân biệt số ngày dưới ngưỡng và kỳ chưa đủ dữ liệu. | M3 | T07 |
| YC09 | Công bố khi đủ người và mọi phân công đạt quy tắc lúc kiểm lại. Ca tương lai có người mất điều kiện được đánh dấu; HR khôi phục điều kiện hoặc quản lý/điều phối gỡ, thay người, giảm định biên, hủy theo Q4. Lịch cá nhân phân biệt lịch đã xác nhận và thông báo cần xử lý. | M3 | T01, T08, T12 |
| YC10 | Nhân viên chia sẻ ca tương lai của mình đã công bố, chọn ca được đối tác chủ động chia sẻ trong cùng chi nhánh và gửi đề nghị. Đối tác đồng ý mới chuyển từ WAITING_PARTNER sang PENDING; từ chối chuyển DECLINED và giữ lịch. | M4 | T09, T15 |
| YC11 | Quản lý hoặc Điều phối được giao kiểm lại hai chủ sở hữu, xác nhận đối tác và lịch mới nhất. Nếu đạt, đổi cả hai lịch trong một giao dịch; duyệt lặp không đổi lần hai. Từ chối lưu lý do và người quyết định. Hai bên thấy kết quả. | M4 | T09, T10, T14, T15 |
| YC12 | Nhân viên đăng nhập sửa số điện thoại/email liên hệ; gửi yêu cầu giấy tờ hoặc đào tạo bằng dữ liệu tự nhập, tệp tùy chọn và theo dõi trạng thái Chờ xác nhận/Đã xác nhận/Đã trả lại. Quản lý chi nhánh gốc hoặc HR đúng phạm vi duyệt một lần; trả lại phải có lý do. Chỉ dữ liệu đã duyệt mới tạo `Evidence` và ảnh hưởng xếp ca; tệp riêng không có URL công khai. | Bổ sung sau M4 | T16 |
| YC13 | Từ chi tiết ca nháp, người quản lý ca xem trước mã ca, chi nhánh, giờ, số người và danh sách bị gỡ; quay lại giữ nguyên. Xác nhận xóa ca, phân công nháp và khoảng nghỉ trong một giao dịch; token chặn dữ liệu cũ. Ca đã công bố hoặc có lịch sử được bảo vệ thì giữ nguyên toàn bộ. | Bổ sung sau M4 | T17 |

**Bổ sung ngày 03/12/2026.** YC12–YC13 là phạm vi triển khai kỹ thuật ngoài M2 gốc, đã có trong bản chạy ngày 03/12. YC12 không thay quyền HR sửa `Evidence` hiện hành và không tự xác nhận dữ liệu nhân viên khai; YC13 không mở đường xóa ca đã công bố. Kết quả thực tế ở [nghiệm thu](04_NGHIEM_THU.md#kết-quả-bổ-sung-ngày-03122026) và [báo cáo tích hợp](19_TICH_HOP_MAIN.md#bổ-sung-hồ-sơ-tự-khai-và-xóa-ca-nháp-ngày-03122026).

Quyền bổ sung: nhân viên chỉ sửa liên hệ và tự khai cho hồ sơ gắn với tài khoản của mình. Quản lý hoặc HR thuộc chi nhánh gốc được xác nhận một yêu cầu; không cần hai người cùng duyệt. Quyền duyệt này tách khỏi quyền HR sửa trực tiếp hồ sơ, lịch nền và minh chứng đang có. Đây là quyết định đã được người dùng duyệt trong [kế hoạch 03/12](KE_HOACH_AI_CA_NHAP_HO_SO_GIAO_DIEN.md); xác nhận mốc chính thức với người hướng dẫn vẫn ghi riêng tại phiếu M2.

### Quy tắc dùng cho bản mô phỏng

Ngày 27/11 đã nhận phần trả lời pháp lý, đối chiếu và cập nhật kỹ thuật theo [bản 0.5](16_TIEP_NHAN_PHAN_HOI_PHAP_LY_M1_M3.md). Phạm vi, quy trình nội bộ và các ngoại lệ còn chờ xác nhận trong [biên bản M2](05_XAC_NHAN_M2.md). Các ví dụ dùng hồ sơ hư cấu; trạng thái đạt của M3 chỉ áp dụng cho quy tắc mô phỏng đã nêu.

| Quyết định | Phương án nhóm dùng để ước tính | Ví dụ hoặc ranh giới |
|---|---|---|
| Q1 · Điều kiện hồ sơ | Nhân viên hoạt động, đúng chi nhánh, đủ minh chứng đến hết ngày làm thực cuối. IfSG kiểm nguồn cấp, ngày cấp không hồi tố; ban đầu đối chiếu 3 tháng lịch với `first_food_activity_on`; hướng dẫn lại có hồ sơ tham gia và tối đa 24 tháng. | Ngày làm thực phẩm lần đầu có thể ở doanh nghiệp trước; thiếu thì trả `NEED_DATA`. BEP mẫu bổ sung `LMHV_SCHULUNG` không có hạn cố định. `GIAY_BEP` là giấy nội bộ hư cấu. |
| Q2 · Ngày làm và nghỉ | Tối đa 480 phút làm thực/ca và trong các cửa sổ 24 giờ từ đầu ca liên quan ở mọi chi nhánh; nghỉ giữa hai ca ít nhất 660 phút. Cộng toàn bộ các khoảng nghỉ; kiểm tối thiểu 30 phút khi làm trên 6 giờ, 45 phút khi trên 9 giờ, mỗi đoạn ít nhất 15 phút và không làm liên tục quá 6 giờ. | Giới hạn 24 giờ là quy tắc mô phỏng. Chưa mở 10 giờ, bình quân, ca gãy hoặc nghỉ 10 giờ có bù. `ShiftBreak` lưu nhiều lần nghỉ, hai trường nghỉ cũ giữ để tương thích. |
| Q3 · Chủ nhật | Quy tắc DT05 lấy `ceil(15 × S_kỳ / S_năm)`, trong đó S_kỳ là số Chủ nhật từ ngày vào làm đến hết năm và S_năm là số Chủ nhật cả năm. Chỉ yêu cầu lịch nền trong kỳ; thiếu hàng trả `NEED_DATA` với mã `SUNDAY_DATA_MISSING`. | Vào làm 01/06/2026 có 30/52 Chủ nhật, cần ít nhất 9 ngày nghỉ; đủ năm cần 15. Không tự tính ngày trước khi vào làm là nghỉ. Nghỉ bù, ngày lễ và ngoại lệ còn ngoài phạm vi tự kiểm; công thức mô phỏng cần được đơn vị xác nhận. |
| Q4 · Công bố | Công bố khi đủ người và điều kiện. Với ca tương lai đã công bố, người mất điều kiện chuyển `ACTION_REQUIRED`; HR có thể khôi phục trước khi bị gỡ. Quản lý/Điều phối được giao gỡ người, thêm người thay, giảm định biên hoặc hủy có lý do; thay người chỉ xác nhận sau công bố cập nhật. | Giữ lịch sử bằng `ShiftEvent`, token chặn biểu mẫu cũ. Giờ, vị trí của ca đã công bố không sửa bằng form ca nháp. Người có ca bị khóa/gỡ/hủy thấy thông báo trong lịch cá nhân. |
| Q5 · Hoán đổi | Chủ ca bật Sẵn sàng đổi; một người gửi, đối tác xác nhận rồi quản lý/Điều phối duyệt. Hai ca khác nhau, cùng chi nhánh, còn tương lai và đã công bố. Các URL cũ gọi cùng dịch vụ, không bỏ qua bước xác nhận. | `WAITING_PARTNER` chưa đổi lịch; đồng ý sang `PENDING`, đối tác từ chối sang `DECLINED`. Khi duyệt kiểm lại chủ sở hữu và điều kiện cả hai; lỗi giữ lịch và đơn chờ, duyệt lặp giữ quyết định đã ghi. |
| Q6 · Phạm vi quản lý | HR ghi hồ sơ/minh chứng/lịch nền; quản lý đọc hồ sơ trong phạm vi; quản lý và Điều phối được giao ghi lịch và quyết định đổi. Nhân viên chỉ thao tác ca của mình và đơn có liên quan. | Nhân viên có thể nhận ca nhiều chi nhánh. Điều phối và quản lý ngoài chi nhánh chủ quản nhận lý do tối thiểu, không nhận chi tiết minh chứng. Superuser cài đặt tách khỏi tài khoản kiểm thử nghiệp vụ. |

**Căn cứ để người phụ trách đối chiếu.** ArbZG §§3–5 có điều kiện về thời lượng, nghỉ giữa giờ và nghỉ sau ngày làm việc. §§10–12 đề cập làm Chủ nhật, nghỉ bù và ngoại lệ. IfSG §43 phân biệt chứng nhận ban đầu và hướng dẫn định kỳ của người sử dụng lao động. Đề xuất ở Q1–Q3 giản lược các nội dung này cho bài thực tập. Trong cuộc họp, ghi rõ phạm vi nào được chấp nhận và ai xác minh ngày hiệu lực hồ sơ. [ArbZG](https://www.gesetze-im-internet.de/arbzg/ArbZG.pdf) · [IfSG §43](https://www.gesetze-im-internet.de/ifsg/__43.html)

### Yêu cầu chất lượng

| Mã | Điều cần bảo đảm | Cách nghiệm thu đề xuất |
|---|---|---|
| CL01 | Tài khoản nhân viên chỉ đọc được lịch phù hợp. Thông báo lỗi liên chi nhánh chỉ tiết lộ thông tin cần thiết. | Chạy T08, T11 với hai tài khoản và hai chi nhánh. |
| CL02 | Một thao tác duyệt có hiệu lực tối đa một lần. Hai yêu cầu đến đồng thời vẫn giữ đúng sức chứa và người nhận ca. | Chạy T14 trên hai phiên SQL Server độc lập và xem lại dữ liệu sau giao dịch. |
| CL03 | Lưu được ai công bố, ai duyệt/từ chối, lúc nào và phân công nào đã đổi. | Theo một đơn từ trước khi gửi đến sau khi xử lý ở T09/T10. |
| CL04 | Cài đặt lặp lại được từ repo, migration và dữ liệu giả lập trên hai máy. | M5 đối chiếu số nhân viên, số chi nhánh và kết quả T01/T02 trên cả hai máy. |
| CL05 | Người dùng biết vì sao bị chặn và bước tiếp theo. Lịch hiển thị giờ Đức, ngày qua đêm và số chỗ còn thiếu bằng chữ/số. | Chung đưa T02, T07, T13 cho người thử. Họ chỉ ra được trường nào cần sửa và ca nào chưa công bố. |
| CL06 | Tệp minh chứng nằm ngoài vùng public; mỗi lần tải kiểm người sở hữu hoặc phạm vi duyệt. Chỉ nhận JPG, PNG, PDF tối đa 5 MB và kiểm chữ ký tệp phía máy chủ. | Kiểm T16 và `test_self_service`; thử tải tệp bằng tài khoản ngoài chi nhánh. |
