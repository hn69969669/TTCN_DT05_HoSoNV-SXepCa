# Đặc tả yêu cầu DT05 · chuẩn tài liệu 20

> **Lưu ý bản hiện hành:** Phần phân quyền bên dưới ghi lại đặc tả ngày 04/12/2026. Từ migration 0018, HR và OPERATIONS không còn là tài khoản riêng; Quản lý chi nhánh đảm nhiệm các công việc đó trong phạm vi được giao, còn Quản trị hệ thống nghiệp vụ tách khỏi tài khoản cài đặt kỹ thuật. Xem [hướng dẫn phân quyền hiện hành](23_HUONG_DAN_SU_DUNG.md).

Ngày 04/12/2026, chủ dự án yêu cầu lấy [tài liệu 20](20_TRI_THUC_XAC_THUC_VA_CA_HOI_CON_MO.md) làm chuẩn mới và triển khai đầy đủ. Các quyết định Q1–Q6 dưới đây đã chốt về phạm vi; không hỏi lại phạm vi 8 h/11 h hoặc giấy bếp nội bộ của bản cũ. Đánh giá học phần, chữ ký người hướng dẫn và kiểm thử độc lập trên máy Chung vẫn ghi theo minh chứng thực tế tại [phiếu 05](05_XAC_NHAN_M2.md). [Bản triển khai](22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md) · [Hướng dẫn sử dụng](23_HUONG_DAN_SU_DUNG.md).

## Quy trình và quyền

HR xác minh hồ sơ, ngày sinh, lịch nền, giờ làm nơi khác và điều kiện bù. Quản lý lập ca, liên hệ người phù hợp, phân công và công bố. Nhân viên xem lịch đã công bố, chia sẻ/đổi ca hoặc đăng ký ca mở. Điều phối được giao quyết định giảm định biên/hủy ca đã công bố với lý do vận hành.

| Vai trò | Được thực hiện trong phạm vi được giao |
|---|---|
| HR | Tạo/sửa hồ sơ chi nhánh gốc, xác minh IfSG/LMHV và duyệt yêu cầu tự khai; nhập Chủ nhật, kỳ bình quân, giờ ngoài, nghỉ bù; cấu hình bang/ngoại lệ/chứng từ tùy chọn. |
| MANAGER | Đọc hồ sơ trong phạm vi; lập/sửa/xóa ca nháp, phân công, công bố, gỡ người mất điều kiện, thay người, duyệt đổi và đăng ký ca mở. Không xác minh hồ sơ tự khai hoặc đọc tệp riêng của yêu cầu. |
| OPERATIONS | Lập/phân công/công bố/đổi ca trong các chi nhánh được giao; được giảm định biên hoặc hủy ca đã công bố, có lý do. Chỉ thấy dữ kiện hồ sơ tối thiểu để xếp ca. |
| Nhân viên | Sửa liên hệ của mình; tự khai hồ sơ kèm tệp tùy chọn; xem lịch/nghỉ bù, chia sẻ, gửi/phản hồi đơn của mình và đăng ký ca mở. |
| Quản trị kỹ thuật | Cấp tài khoản/phạm vi bằng `configure_account`, migration và tra cứu Admin chỉ đọc. Dùng tài khoản riêng, không dùng superuser để kết luận kiểm quyền. |

Mọi GET/POST và dịch vụ ghi kiểm quyền phía máy chủ. Xung đột tính trên mọi chi nhánh và giờ làm bên ngoài, thông tin trả về theo quyền xem. Tệp hồ sơ riêng chỉ chủ hồ sơ hoặc HR đúng phạm vi tải được.

## Yêu cầu chức năng và tiêu chí chấp nhận

| Mã | Kết quả phải quan sát được | Ca kiểm |
|---|---|---|
| YC01 | Đăng nhập đúng vai trò/phạm vi; người ngoài bị chặn đọc lẫn ghi; tài khoản nhiều vai trò vẫn mở được đơn cá nhân liên quan. | T08, T11, T19, T20 |
| YC02 | HR lưu hồ sơ với mã, tên, chi nhánh chính/nơi được nhận ca, ngày vào làm, ngày sinh, trạng thái, mốc làm thực phẩm lần đầu và căn cứ đặc thù. Form cũ không ghi đè bản mới. | T11, T20, T26 |
| YC03 | Chứng từ đúng loại, hiệu lực suốt ca; IfSG ban đầu đúng nguồn, không hồi tố và trong 3 tháng lịch trước lần đầu làm thực phẩm. Cảnh báo cùng căn cứ với phân ca. | T02, T13, T18 |
| YC04 | IfSG nhắc lại có hồ sơ tham gia, trần 24 tháng; LMHV không áp hạn luật cố định, có thể miễn bằng căn cứ bằng nghề tương đương. Mặc định chỉ 3 loại, mục riêng theo chi nhánh/vị trí. | T03, T18, T20 |
| YC05 | Quản lý/Điều phối tạo ca một vị trí, số người, giờ Berlin, nhiều lần nghỉ; tạo ca tương tự, xem Sổ ca/Lịch tuần. | T01, T12 |
| YC06 | Đánh giá trước khi thêm/gỡ người, không vượt sức chứa/trùng người/sai nơi nhận ca; người thay trên ca mở chờ công bố cập nhật. | T01, T04, T14, T27 |
| YC07 | Người lớn tối đa 10 h/24 h; >8 h chỉ khi có kỳ bình quân đầy đủ đạt 8 h/ngày làm việc. Nghỉ nội ca/giữa ca, lao động đêm và giờ nơi khác cùng tham gia kiểm. | T05, T06, T13, T21, T22, T26 |
| YC08 | Quỹ Chủ nhật 15 ngày/năm theo tỷ lệ kỳ làm việc; 10 ngày chỉ có căn cứ thỏa ước tại chi nhánh và nhân viên. Thiếu lịch nền trả NEED_DATA. Theo dõi nghỉ bù Chủ nhật/lễ và lịch lễ 16 bang. | T07, T23, T24 |
| YC09 | Kiểm lại toàn ca khi công bố. Người mất điều kiện được đánh dấu; HR khôi phục hoặc quản lý thay người. Chỉ OPERATIONS giảm định biên/hủy ca đã công bố. Lưu lịch sử và thông báo lịch cá nhân. | T01, T08, T12, T20 |
| YC10 | Chủ động chia sẻ ca tương lai đã công bố; gửi đề nghị cùng chi nhánh → WAITING_PARTNER; đúng đối tác đồng ý → PENDING, từ chối → DECLINED. | T09, T15, T19 |
| YC11 | Duyệt kiểm hai lịch dự kiến và chủ sở hữu mới nhất; đổi cả hai phân công cùng quyết định trong một giao dịch. Lặp, lỗi giữa hai lần ghi hoặc đơn cũ không đổi lịch sai. | T09, T10, T14, T15 |
| YC12 | Nhân viên sửa liên hệ/tự khai, tệp JPG/PNG/PDF ≤5 MB tùy chọn. HR chi nhánh gốc duyệt đúng một lần tạo Evidence; trả lại có lý do. Manager không duyệt theo chuẩn mới. | T16, T20 |
| YC13 | Xóa ca nháp có xem trước người bị ảnh hưởng và một xác nhận; token/giao dịch bảo vệ ca có thay đổi hoặc lịch sử. | T17 |
| YC14 | HR quản lý kỳ bình quân 24 tuần/6 tháng hoặc 4 tuần/1 tháng, khai báo giờ nơi khác và khoảng nghỉ bù; mỗi lưu kiểm lại ca đã công bố. | T21–T26, T28 |
| YC15 | Nhân viên đăng ký ca đã công bố mở lại còn chỗ; quản lý chọn hoặc từ chối có lý do, kiểm lại điều kiện/sức chứa; chọn xong cần công bố cập nhật. | T27, T28 |

## Quy tắc Q1–Q6 hiện hành

| Mục | Quyết định áp dụng |
|---|---|
| Q1 · Hồ sơ | `IFSG_DAU`, `IFSG_NHAC`, `LMHV_SCHULUNG`; không còn GIAY_BEP/PCCC bắt buộc mặc định. HR xác minh; thiếu ngày sinh/mốc/bang không tự suy đoán. Giấy tương lai không che cảnh báo hiện tại. |
| Q2 · Giờ và nghỉ | Khoảng [bắt đầu, kết thúc), trừ các đoạn nghỉ ≥15 phút; tính phút thực UTC. Người lớn ≤10 h/24 h; >8 h cần kỳ bình quân xác nhận đủ dữ liệu. Nghỉ 30 phút khi >6–9 h, 45 phút khi >9 h; không quá 6 h liên tục. Giữa ca 11 h, ngoại lệ nhà hàng ≥10 h với khoản bù ≥12 h trong 4 tuần. |
| Q3 · Chủ nhật/lễ | `ceil(quỹ × số Chủ nhật trong kỳ làm việc / số Chủ nhật năm)`; mặc định quỹ 15. Làm Chủ nhật sinh khoản nghỉ bù 2 tuần; lễ ngày thường 8 tuần. Khoảng 35 h chứa trọn ngày nghỉ Berlin, không giao giờ làm. Quỹ 10 cần căn cứ thỏa ước cả chi nhánh/hồ sơ. |
| Q4 · Công bố | Nháp → công bố khi đủ người và hợp lệ. Ca tương lai mất điều kiện đánh dấu ACTION_REQUIRED; gỡ mở lại OPEN, người thay PENDING tới công bố cập nhật. Manager thay người; chỉ Operations giảm/hủy. |
| Q5 · Đổi ca | Hai ca khác nhau, cùng chi nhánh, tương lai, đã công bố; đối tác đồng ý trước quản lý; kiểm và ghi cả hai người nguyên tử dưới ScheduleGate. |
| Q6 · Quyền | HR xác minh hồ sơ/tệp và dữ liệu bù; Manager/Operations ghi lịch theo phạm vi; nhân viên tự thao tác phần mình. Chi nhánh nhận người chỉ thấy điều kiện tối thiểu. |

Lao động đêm dùng khung 23–06 (bánh mì 22–05), >2 h/đêm; cờ HR hoặc ≥48 đêm/năm dùng kỳ ngắn khi >8 h. Dưới 18: 8 h/ngày, 40 h/tuần, 5 ngày/tuần, nghỉ giữa ca 12 h; nghỉ 30 phút khi >4,5 h và 60 phút khi >6 h, không quá 4,5 h liên tục. Dưới 15 chặn luồng lao động thường. Mặc định 06–20; từ 16 tuổi đến 22 trong nhà hàng chỉ trong khoảng HR xác nhận không bị hạn chế buổi học; các ngày lễ cấm và ít nhất 2 Chủ nhật nghỉ/tháng được kiểm.

## Chất lượng và ranh giới

| Mã | Tiêu chí |
|---|---|
| CL01 | Quyền GET/POST/dịch vụ nhất quán; không lộ lịch/giấy tờ ngoài quyền. |
| CL02 | Atomic + ScheduleGate(id=1); sức chứa, chống duyệt lặp và xung đột hai phiên SQL. |
| CL03 | Giữ lịch sử quyết định, nguồn nghỉ bù, chủ sở hữu gốc, người/thời điểm xác minh. |
| CL04 | Migration 0011, seed lặp/rollback và import SQL cài mới/kiểm cấu trúc; .env riêng, không ghi đè dữ liệu đang dùng. |
| CL05 | Lỗi có mã/lý do/hướng xử lý, giờ Berlin/DST rõ; kiểm dữ liệu thực sau tải lại. |
| CL06 | Tệp private kiểm chữ ký/5MB và quyền mỗi lần tải; no-store/nosniff. |

Lịch lễ hỗ trợ 2020–2099; các ngày lễ địa phương cần HR chọn đúng cờ. Kỳ bình quân chỉ mở khi HR xác nhận đủ khai báo toàn kỳ, hệ thống tính lịch hiện có và chặn khi tổng vượt hạn. Các thỏa ước đặc biệt khác, điều động khẩn cấp, chấm công, tính lương và tối ưu tự động chưa thuộc đặc tả này. [Lựa chọn kỹ thuật và nguồn chính thức](22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md#lựa-chọn-kỹ-thuật-và-ranh-giới).
