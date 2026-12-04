# Phản tư kỹ thuật

| Nội dung | Ghi nhận |
|---|---|
| Một quyết định kỹ thuật đã đổi sau phép kiểm. Ghi tên phép kiểm và thay đổi. | Khi chạy `opa test policy/`, tên biến nội bộ ban đầu trùng tên dữ liệu trong bộ test và gây xung đột ở năm ca. Các biến nhận principal và request được đổi sang tên riêng; sau đó cả sáu policy test đạt và các quyết định được đối chiếu thêm với PDP Python. |
| Một giới hạn còn lại và tình huống ảnh hưởng đến kết quả. | Detector chỉ kiểm các mẫu email, điện thoại và số định danh của lab, nên tên người hoặc cách viết khác có thể chưa được nhận ra trong ghi chú tự do. Dữ liệu kiểm tra đều là tổng hợp và sự kiện Airflow được mô phỏng. Marquez nhận đủ sự kiện, nhưng truy vấn đồ thị theo namespace URN còn lỗi; quan hệ được đối chiếu qua API từng job. |
| Mức dùng AI theo RULES, công cụ và phần đã dùng nếu có, cùng cách tự kiểm. | Sử dụng Codex (OpenAI) để giải thích yêu cầu, trao đổi cách xử lý replay, semver, lineage và PII; hỗ trợ sinh, rà soát SQL/Python/Rego và biên tập báo cáo. Việc kiểm chứng gồm test công khai, đối chiếu sổ thanh toán và trạng thái Gold, so quyết định Python với OPA, kiểm schema lineage và tái tạo kết quả từ bản sạch; log được giữ từ các lần chạy thực tế. |
