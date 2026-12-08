# Hồ sơ trình duyệt M2 DT05

**M6 hiện hành:** [bộ tài liệu và báo cáo thực tập Word/PDF](M6_BAN_GIAO/README.md), gồm vận hành, bàn giao và mẫu nhật ký. Slide tạm dừng theo yêu cầu mới nhất; kịch bản chữ để chuẩn bị cho giai đoạn sau.

**Điểm đọc M4/M5 ngày 08/12:** [chốt phạm vi M4](27_CHOT_PHAM_VI_M4.md), [M5 hiện hành](24_BAO_CAO_KIEM_THU_M5.md), [bộ bàn giao](M5_BAN_GIAO/README.md).

**Bản hiện hành 04/12/2026 theo tài liệu 20:** schema 0011, 21 model, mặc định 3 loại chứng từ, 29 minh chứng trong bộ đầy đủ. HR độc quyền xác minh/duyệt hồ sơ; Operations độc quyền giảm/hủy ca đã công bố. Đã mở trần 10 h có bình quân, lao động đêm/chưa thành niên, giờ nơi khác, bù nghỉ/lễ 16 bang và đăng ký ca mở. [Báo cáo triển khai](22_TRIEN_KHAI_DAY_DU_TAI_LIEU_20.md) · [Sử dụng](23_HUONG_DAN_SU_DUNG.md) · [Kiểm thửM5](24_BAO_CAO_KIEM_THU_M5.md) · [M6/demo 15 phút](25_BAO_CAO_M6_VA_DEMO_15_PHUT.md). Các kết quả/ngưỡng 0007/8 h/GIAY_BEP và quyền duyệt cũ trong các mục có ngày phía dưới là lịch sử đã được thay thế.

**Điểm đọc hiện hành ngày 04/12/2026:** [rà soát và hoàn thiện M1–M4](21_RA_SOAT_VA_HOAN_THIEN_M1_M4.md), [yêu cầu](02_YEU_CAU.md), [thiết kế](03_THIET_KE.md), [nghiệm thu](04_NGHIEM_THU.md) và [bước tiếp theo](06_BUOC_TIEP_THEO.md). Báo cáo 21 ghi các lỗi đã sửa, kiểm thử chốt và điều kiện thực tế còn thiếu để đóng từng mốc. Số 227/235 và trạng thái working tree trong các đoạn ngày trước bên dưới chỉ áp dụng cho đúng lượt lịch sử được dẫn.

**Bản triển khai hiện hành, đối chiếu ngày 03/12/2026.** Dùng [yêu cầu chi tiết](02_YEU_CAU.md), [thiết kế](03_THIET_KE.md), [kịch bản nghiệm thu](04_NGHIEM_THU.md) và [hướng dẫn Windows](15_HUONG_DAN_KIEM_THU_WINDOWS.md) đã đồng bộ với bản tích hợp 0007. Phần Hiệp đạt **227/227 kiểm Django**, gồm 35 bài mới cho hồ sơ tự khai/xóa ca nháp, và **7/7 kiểm import**; [kết quả, nâng cấp database và việc còn chờ](19_TICH_HOP_MAIN.md#bổ-sung-hồ-sơ-tự-khai-và-xóa-ca-nháp-ngày-03122026). Kế hoạch và quyết định triển khai ở [bản bàn giao](KE_HOACH_AI_CA_NHAP_HO_SO_GIAO_DIEN.md).

Các mốc 0.3–0.7 dưới đây ghi lịch sử hồ sơ và phản hồi. Bản đặc tả rút gọn Word/PDF cùng bộ sơ đồ xuất trước đó là bản lưu của đợt soạn tương ứng; dùng các tài liệu hiện hành ở đoạn trên để kiểm bản tích hợp. Việc đã chuẩn bị hồ sơ không thay cho xác nhận M2 hay minh chứng máy Chung.

**Lập ca và đổi ca 0.7.** Hướng dẫn thao tác, nâng cấp, hợp đồng và ca kiểm ở [bản 0.7](18_TOI_UU_LAP_CA_VA_DOI_CA.md).

**Hồ sơ nhân viên và xếp ca · Nhóm N01 · Bản 0.3 ngày 20/11/2026**

**Bổ sung kỹ thuật Q3/Q4 ngày 27/11.** Xem [quỹ Chủ nhật năm vào làm, phân quyền HR và xử lý ca đã công bố](17_CA_SAU_CONG_BO_VA_CHU_NHAT.md). Phụ lục này đi cùng đặc tả 0.5.

**Cập nhật hiện hành 0.5 ngày 27/11:** đã tiếp nhận câu trả lời pháp lý một phần, bổ sung kiểm IfSG/LMHV, nghỉ nội ca, cửa sổ 24 giờ và giảm thông tin hồ sơ liên chi nhánh. [Báo cáo và giới hạn](16_TIEP_NHAN_PHAN_HOI_PHAP_LY_M1_M3.md) · [Biên bản cập nhật](05_XAC_NHAN_M2.md). Đặc tả Markdown/Word/PDF được cập nhật cùng bản 0.5; các mốc duyệt và kết quả máy Chung vẫn chờ minh chứng thực tế.

**Cập nhật kỹ thuật ngày 26/11:** đặc tả Markdown/Word/PDF được đối chiếu ở bản **0.4**, phản ánh đúng phạm vi M3 sau sửa lỗi. Biên bản và phạm vi trình duyệt 0.3 bên dưới vẫn chờ xác nhận; không tự coi bản 0.4 là đã được duyệt. [Kết quả hoàn thiện M1–M3 và việc còn chờ](12_HOAN_THIEN_M1_M3.md).

**Khắc phục tiếp ngày 27/11:** hai lỗi ghi đè từ biểu mẫu hồ sơ/minh chứng cũ đã được sửa; toàn bộ đạt **111/111 kiểm thử SQL Server** và **7/7 kiểm import**. Xem [kết quả sửa](14_KHAC_PHUC_GHI_DE_HO_SO_MINH_CHUNG.md) và [lượt rà trước sửa cùng việc còn thiếu M1–M3](13_RA_SOAT_LAI_M1_M3.md).

Nguyễn Hữu Hiệp và Lê Thành Chung đề nghị người hướng dẫn và người phụ trách nghiệp vụ rà quy trình, trả lời Q1–Q6 và xác nhận phạm vi tối thiểu. Hạn M2 trong bảng chương trình là **18/11/2026**. Hồ sơ hiện ở trạng thái **Trình duyệt**. [Bảng Mốc, dòng M2](https://docs.google.com/spreadsheets/d/1NY6msgE6lJuXRuEuBP4bVPVmSU7FKnFBtdhE9q2dKEU/edit?gid=634100402#gid=634100402&range=A8:F8) · [Đề bài DT05](https://docs.google.com/spreadsheets/d/1NY6msgE6lJuXRuEuBP4bVPVmSU7FKnFBtdhE9q2dKEU/edit?gid=97601406#gid=97601406&range=A9:H9)

## Năm đầu ra M2

| Đầu ra | Tài liệu | Trạng thái bản 0.3 |
|---|---|---|
| Biên bản trao đổi với người phụ trách nghiệp vụ | [Biên bản và phiếu xác nhận M2](05_XAC_NHAN_M2.md) | Có sẵn mẫu ghi hiện trạng, tình huống và nơi lưu ý kiến. Nhóm chưa có trao đổi hoặc phản hồi thực tế để điền kết luận Q1–Q6. |
| Sơ đồ quy trình | [Sơ đồ và thuyết minh](07_SO_DO_QUY_TRINH_BAO_CAO.md) | Có ba sơ đồ đề xuất gồm tổng quan, phân công và công bố, gửi và duyệt đổi ca. Mỗi sơ đồ có tình huống cần đối chiếu với nghiệp vụ. |
| Bộ dữ liệu giả lập | [Bộ cơ bản](du_lieu_mau.json), [phần mở rộng](du_lieu_mau_mo_rong.json), [hướng dẫn đọc và kịch bản](04_NGHIEM_THU.md) | Dùng bộ cơ bản khi trao đổi. Phần mở rộng bổ sung chi nhánh, tài khoản và ảnh chụp dữ liệu đổi ca để thử trên SQL Server. |
| Tài liệu đặc tả yêu cầu rút gọn | [Bản nguồn](08_DAC_TA_YEU_CAU_RUT_GON.md), [Word](DAC_TA_YEU_CAU_RUT_GON_DT05.docx), [PDF](DAC_TA_YEU_CAU_RUT_GON_DT05.pdf) | Bản 0.3 trình duyệt gồm YC01–YC11, CL01–CL05, phương án Q1–Q6 và kết quả mong đợi của T01–T15. |
| Phạm vi phiên bản tối thiểu được duyệt | [Phạm vi tối thiểu trình duyệt](09_PHAM_VI_TOI_THIEU_M2.md) | Đã nêu chức năng, tiêu chí và mốc đề xuất. Chờ người hướng dẫn và người phụ trách nghiệp vụ xác nhận cùng phiên bản. |

## Cách ghi nhận phản hồi

1. Khi gửi bộ hồ sơ, Chung ghi phiên bản, người nhận, ngày gửi và đường dẫn đúng bản gửi vào biên bản. Hiệp dùng các tình huống mẫu để người duyệt đối chiếu quy trình và kết quả dự kiến.
2. Chung ghi lại cách đơn vị đang làm, các điểm đã thống nhất và mục còn mở. Với mỗi ý kiến, ghi người trả lời, thời điểm và nơi lưu minh chứng. Hai vai trò có cột phản hồi riêng cho từng Q1–Q6.
3. Hiệp và Chung cập nhật phần bị ảnh hưởng trong sơ đồ, dữ liệu, đặc tả, phạm vi và ca nghiệm thu. Dùng biên bản thực tế và phản hồi của cả hai vai trò trên cùng phiên bản để đề nghị người hướng dẫn cập nhật mốc M2 ở trang Tiến độ. [Hướng dẫn chương trình](https://docs.google.com/spreadsheets/d/1NY6msgE6lJuXRuEuBP4bVPVmSU7FKnFBtdhE9q2dKEU/edit?gid=448416432#gid=448416432&range=A7:B10)

## Nội dung gửi duyệt

> Em chào anh/chị,
>
> Nhóm N01 gồm Nguyễn Hữu Hiệp và Lê Thành Chung xin gửi bộ hồ sơ M2 DT05 bản 0.3. Hồ sơ kèm sơ đồ quy trình, dữ liệu giả lập, đặc tả rút gọn, phạm vi đề xuất và phiếu trao đổi Q1–Q6.
>
> Nhóm xin lịch trao đổi với người phụ trách nghiệp vụ để đối chiếu quy trình đang dùng và xác nhận quy tắc xếp ca. Sau buổi trao đổi, nhóm sẽ gửi lại biên bản để xác nhận. Nhóm nhờ người hướng dẫn cho ý kiến về phạm vi tối thiểu và tiêu chí trình diễn M3/M4, đồng thời hướng dẫn cách nộp bổ sung M2.
>
> Em cảm ơn anh/chị.

## Tài liệu triển khai

- [Yêu cầu chi tiết](02_YEU_CAU.md) và [thiết kế hệ thống](03_THIET_KE.md).
- [Kế hoạch nhóm](01_KE_HOACH.md), [bước tiếp theo](06_BUOC_TIEP_THEO.md) và [lộ trình](../LO_TRINH_DT05.md).
- [Bộ sơ đồ báo cáo](diagram_bao_cao/README.md) và [hướng dẫn nạp mẫu SQL Server](../scripts/HUONG_DAN_IMPORT.md).
- [Giao diện Sổ ca, Lịch tuần và cách kiểm chứng bản thiết kế mới](20_THIET_KE_LAI_GIAO_DIEN.md).
