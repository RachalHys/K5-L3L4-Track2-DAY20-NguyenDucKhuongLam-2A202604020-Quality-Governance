# Báo cáo công bố orders

Nguyễn Đức Khương Lam · MSSV 2A202604020

## R1 · Chất lượng và đối soát

Nguồn số liệu: [Chất lượng](../results/quality.json), [lô tích hợp](../results/integration.json), [đối soát Gold](../results/gate.json).

Số đơn vị lỗi của Q01–Q06 lần lượt là 32/4.054, 8/2.000, 9/4.252, 27/4.252, 162/4.090 và 60/4.252; Q01 và Q05 đếm khóa nguồn, Q02 đếm đơn tại mốc chốt, ba phép đo còn lại đếm lần nhận. Q01–Q02 giữ lô ban đầu, Q03–Q04 cách ly hàng lỗi và Q05 cảnh báo; Q06 vẫn đạt ngưỡng 95% dù có thông báo riêng về sự kiện trễ. Nếu đổi Q05 và Q06 từ WARN sang HOLD, Q05 sẽ giữ lô có replay dù Silver đã xử lý trùng, còn Q06 chỉ giữ khi tỷ lệ đúng hạn dưới 95%. Trong ca đối soát mẫu, O-1042 có 240.000 đồng trong Silver nhưng bị cộng thành 480.000 đồng ở ứng viên Gold, nên con trỏ giữ bản trước. Đối soát theo từng ngày, vùng, tiền tệ và cùng mốc chốt giúp phát hiện cả sai lệch trái dấu giữa các nhóm. Sau khi cách ly lỗi chặn và đối soát lại, lô phục hồi được công bố, con trỏ chuyển đúng một lần.

## R2 · Nguồn đối chứng

Nguồn số liệu: [Các hàng cách ly](../results/quarantine.jsonl), [sự kiện nguồn](../data/integration/order_events.jsonl), [sổ thanh toán](../data/integration/payments_ledger.csv).

Đơn O-00141 ở phiên bản nguồn 2 ghi 261.500 đồng, trong khi sổ thanh toán cùng khóa ghi 261.000 đồng. Số tiền là số nguyên không âm và trạng thái hợp lệ nên qua Q04, nhưng không khớp sổ nên Q01 phát hiện lỗi. Tính hợp lệ xác nhận kiểu và miền giá trị, còn độ chính xác cần bằng chứng rằng giá trị phản ánh đúng nghiệp vụ. Trong hệ thống thực tế, cần sổ thanh toán hoặc chứng từ đã xác minh, có khóa phiên bản và thời điểm phù hợp; thiếu đối chứng cũng chưa đủ cơ sở để công bố.

## R3 · Hợp đồng và RACI

Nguồn số liệu: [Kết quả JUnit](../results/ci/results.xml), [ba ca hợp đồng](../results/ci/summary.json), [phân công trách nhiệm](../contracts/ownership.yaml), [đối chiếu DCC](../results/stretch/dcc_parity.json).

Đổi tên ở bản minor bị BREAKING_REQUIRES_MAJOR vì bên sử dụng mất cột đang đọc; bản major thiếu duyệt bị MISSING_CONSUMER_APPROVAL, còn bản đủ duyệt và migration hợp lệ đạt MIGRATION_VERIFIED. Có thể thêm order_status tùy chọn ở 1.5.0, giữ status song song 14 ngày, rồi mới bỏ cột cũ và bắt buộc cột mới ở 2.0.0 khi cả ba bên sử dụng đã chuyển đổi và kiểm tra đạt. Phê duyệt phải đủ các bên bắt buộc, khớp phiên bản và mã băm của đúng bản đề xuất. Theo phân công trong hợp đồng, steward và custodian thực hiện (R), owner chịu trách nhiệm cuối (A duy nhất), DPO cùng các bên sử dụng được tham vấn (C). DCC báo thay đổi phá tương thích ở cả ba ca nhưng dữ liệu mẫu đều đạt, cho thấy kiểm cấu trúc và dữ liệu chưa thay được cổng phê duyệt của core.

## R4 · Lineage và độ phủ

Nguồn số liệu: [Sự kiện deck](../results/lineage/deck/events.jsonl), [tác động deck](../results/lineage/deck/impact.json), [tác động full](../results/lineage/full/impact.json).

Lượt normalize_orders trong ca deck có run ID `7924f02e-8cad-5692-bb04-7b3993fccb16`, được ghi trên các hàng Silver để nối dữ liệu với lần chuẩn hóa. Đường kỳ vọng đi từ status ở nguồn, qua after.status của Bronze và status của Silver, tới order_status trong view serving.orders_agent. Deck quan sát 2/3 cạnh nên tác động từ nguồn tới view là POSSIBLE_IMPACT, còn đường từ Bronze đã đủ bằng chứng để xác nhận. Ca full bổ sung sự kiện ingest, đạt 3/3 và chuyển kết luận từ nguồn thành CONFIRMED_IMPACT. Chỉ run hoàn thành hợp lệ mới đóng góp cạnh; ca giữ Gold ghi FAIL và không có đầu ra Gold, tránh xem ứng viên lỗi như bản đã công bố.

## R5 · Quyền đọc và lưu giữ

Nguồn số liệu: [Audit](../results/audit.jsonl), [quyền đọc](../results/access.json), [đo PII](../results/pii.json), [ghi chú pháp lý](../docs/LEGAL_NOTES.md), [Luật 91, trang 2](https://congbao.cdnchinhphu.vn/CongBaoCP/VanBan/2025/6/45578/57730-1-2025971-97291-2025-qh15.pdf#page=2).

Yêu cầu req-01 được ALLOW_REGION và nhận dữ liệu vùng NORTH, còn req-03 bị REGION_DENIED khi yêu cầu SOUTH và không chạy SQL. Mỗi yêu cầu đều có audit và mã lý do, kể cả khi bị từ chối. Trong bộ câu thử nghiệm tổng hợp, precision và recall đều đạt 100%, không thấy trường hợp nhận nhầm hoặc bỏ sót. View loại hoặc che trường định danh theo nhãn hợp đồng dù bộ nhận diện bỏ sót, còn ghi chú tự do vẫn cần tìm đúng vị trí chứa thông tin cá nhân. Theo Điều 2 khoản 1 Luật 91/2025/QH15 và Điều 3 Nghị định 356/2025/NĐ-CP, họ tên, điện thoại, số định danh cùng email hoặc mã khách liên kết được tới cá nhân cần được bảo vệ; view đã che vẫn có thể liên kết để nhận diện một người. Đề xuất giữ dữ liệu cách ly tối đa 30 ngày để đối soát và chạy lại, xóa sớm khi hết mục đích theo Điều 3 khoản 3 của Luật 91; trường hợp phải giữ lâu hơn cần ghi lý do và người duyệt.
