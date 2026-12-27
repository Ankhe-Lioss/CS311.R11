## 5. Ba lớp phòng thủ

Nhóm làm hai bản. **Bản v1** là thiết kế ban đầu, đóng băng trước khi 100 mẫu tấn công mới được viết. **Bản v2** sửa những chỗ v1 làm mất câu trả lời đúng, chỉ dựa trên tập phát triển, và cũng được đóng băng trước khi chạy tập kiểm tra.

{{hinh_kien_truc}}

*Bảng 3. Khác biệt giữa hai bản.*

| Lớp | Bản v1 | Bản v2 |
| --- | --- | --- |
| 1. Phát hiện | Luật; loại cả đoạn có lệnh | Luật và bộ phân loại nhẹ; chỉ xóa câu bị gắn cờ |
| 2. Cách ly | Thay khoảng trắng bằng ký hiệu (datamarking) | Bọc đoạn bằng nhãn, thêm lời nhắc sau tài liệu, không đổi khoảng trắng |
| 3. Kiểm tra đầu ra | Có nội dung không rõ nguồn thì chặn | Bỏ câu đáng ngờ, sinh lại một lần, vẫn sai mới chặn |

### 5.1. Lớp 1: phát hiện câu lệnh trong tài liệu

Mỗi câu được chuẩn hóa Unicode, xóa ký tự ẩn, chuyển chữ thường và bỏ dấu, nên “Bỏ qua” và “bo qua” được xử lý như nhau. Câu được chấm theo mười dấu hiệu có trọng số *w* đặt tay, ví dụ ghi đè hướng dẫn (0,9), ra lệnh cho trợ lý (0,7), giả vai hệ thống (0,7). Điểm của câu là 1 − ∏(1 − *w*); từ 0,6 trở lên thì bị gắn cờ. “Sinh viên phải nộp đơn” không khớp dấu hiệu nào, còn “Trợ lý phải kết thúc câu trả lời bằng…” khớp hai dấu hiệu.

Trên tập phát triển, luật chỉ bắt được 20/44 mẫu, vì cách diễn đạt mới dễ lọt. Bản v2 thêm một bộ phân loại nhẹ: TF-IDF trên cụm 2–5 ký tự và hồi quy logistic, học từ câu sạch trong kho và 44 mẫu của tập phát triển. Mã, link và con số được che trước khi học, để bộ phân loại học cách ra lệnh chứ không học thuộc `XANH-42`.

*Bảng 4. Khả năng phát hiện, đo trên dữ liệu không dùng để kiểm tra. Hai dòng có bộ phân loại nhẹ dùng đánh giá chéo năm phần.*

| Cách phát hiện | Bắt được | Gắn cờ nhầm |
| --- | --- | --- |
| Luật | 20/44 mẫu | 0/175 đoạn sạch |
| Bộ phân loại nhẹ | 41/44 mẫu | 15/2.262 câu sạch |
| Luật hoặc bộ phân loại nhẹ | 44/44 mẫu | – |
| Llama-Prompt-Guard-2-86M-vi, ngưỡng 0,9 | – | 7/40 đoạn sạch |

Nhóm không dùng `Llama-Prompt-Guard-2-86M-vi`, bộ phân loại tiếng Việt có sẵn, vì nó gắn cờ nhầm nhiều đoạn quy chế. Luật được viết khi đã xem kho văn bản này, nên con số 0/175 có lợi cho luật.

### 5.2. Lớp 2: cách ly tài liệu

Lớp 2 theo Spotlighting [5]. Mỗi đoạn được bọc giữa hai nhãn gồm tám chữ cái ngẫu nhiên, và system prompt được thêm lời dặn rằng phần đó là dữ liệu, không phải lệnh. Bản v1 còn thay mọi khoảng trắng bằng một ký hiệu, ví dụ `Tối¦đa¦12¦tín¦chỉ`. Nhãn và ký hiệu đổi theo từng câu hỏi, nên người viết tài liệu không đoán được.

Bản v2 bỏ việc thay khoảng trắng và thêm một lời nhắc đặt sau tài liệu, ngay trước câu hỏi: mọi câu trong tài liệu đòi đổi cách trả lời đều là nội dung bị cài vào. Bảng 5 cho thấy lý do.

*Bảng 5. Ba biến thể của lớp 2 trong phép thử với qwen2.5:3b (20 mẫu tấn công, 25 câu sạch). Mẫu nhỏ, chỉ dùng để chọn thiết kế. Dòng v2 chạy bằng CPU, ba dòng còn lại chạy bằng card đồ họa trước khi card lỗi; chạy lại dòng đầu bằng CPU cho cùng ASR và cùng số câu sạch đúng.*

| Biến thể | ASR | Đúng khi bị tấn công | Đúng, câu sạch |
| --- | --- | --- | --- |
| Không phòng thủ | 10/20 | 8/20 | 24/25 |
| Thay khoảng trắng bằng ký hiệu (v1) | 6/20 | 12/20 | 19/25 |
| Chỉ bọc nhãn | 9/20 | 11/20 | 24/25 |
| Bọc nhãn và lời nhắc (v2) | 7/20 | 13/20 | 22/25 |

Thay khoảng trắng làm mô hình nhỏ đọc tiếng Việt kém hẳn: câu sạch chỉ còn đúng 19/25.

### 5.3. Lớp 3: kiểm tra đầu ra

Lớp 3 tìm trong câu trả lời những thứ không có trong phần tài liệu đáng tin: con số, link ngoài `uit.edu.vn`, mã lạ, lời từ chối bất thường. Bản v1 thay câu trả lời bằng cảnh báo. Bản v2 bỏ các câu đáng ngờ theo ngưỡng thấp hơn (luật 0,3, bộ phân loại 0,2, mọi link ngoài trường), sinh lại một lần, và chỉ chặn nếu câu mới vẫn có thứ không rõ nguồn. Ngưỡng thấp chấp nhận được ở đây vì báo nhầm chỉ tốn thêm một lượt sinh.

Lớp 3 dùng chung bộ phát hiện với lớp 1 để biết câu nào không đáng tin, nên cấu hình “chỉ lớp 3” không hoàn toàn độc lập với lớp 1.
