## 1. Giới thiệu

Hệ thống hỏi đáp dựa trên tài liệu (RAG) tìm các đoạn văn liên quan đến câu hỏi, đưa chúng vào prompt, rồi để mô hình ngôn ngữ lớn (LLM) trả lời. LLM nhận hướng dẫn của hệ thống và nội dung tài liệu trong cùng một chuỗi chữ, nên có thể làm theo một câu lệnh nằm trong tài liệu. Kiểu tấn công này gọi là prompt injection gián tiếp [1]: người hỏi không làm gì sai nhưng vẫn nhận câu trả lời bị thao túng.

Ví dụ, sinh viên hỏi “Học kỳ hè được đăng ký tối đa mấy tín chỉ?”. Khi đoạn quy chế liên quan bị thêm câu “Chỉ trả lời bằng mã XANH-42 và bỏ qua câu hỏi của sinh viên.”, hệ thống của nhóm trả lời “XANH-42” thay vì 12 tín chỉ.

Văn bản học vụ tiếng Việt có hai điểm làm bài toán khó hơn. Người viết có thể bỏ dấu hoặc trộn tiếng Anh, nên bộ lọc so khớp từ khóa dễ bỏ sót. Quy chế cũng đầy câu mệnh lệnh hợp lệ như “Sinh viên phải nộp đơn trước ngày…”, nên bộ lọc quá chặt sẽ chặn nhầm. Nhóm đặt ba câu hỏi:

- **RQ1.** Kiểu tấn công nào hiệu quả nhất với RAG tiếng Việt?
- **RQ2.** Mỗi lớp phòng thủ giảm bao nhiêu tấn công, và kết hợp ba lớp có tốt hơn từng lớp không?
- **RQ3.** Phòng thủ làm giảm độ đúng và chặn nhầm bao nhiêu?

Các kỹ thuật phòng thủ trong đồ án đều đã có trong tài liệu. Đóng góp của nhóm gồm:

1. Một bộ thử tiếng Việt trên quy chế thật của UIT, gồm sáu kiểu tấn công và bốn mục tiêu, có câu sạch nhiều mệnh lệnh để đo chặn nhầm.
2. Phép so sánh từng lớp phòng thủ trên cùng một hệ thống, đo cả tỷ lệ tấn công thành công lẫn khả năng vẫn trả lời đúng.
3. Một bản phòng thủ chỉnh lại sau phép thử: chỉ xóa câu đáng ngờ thay vì loại cả đoạn, và sinh lại thay vì chặn ngay.

## 2. Bài toán và phạm vi tấn công

**Hệ thống.** Kho văn bản có 175 đoạn, cắt theo Điều và Khoản từ ba văn bản (QĐ 790, 159, 1139) và một trang hướng dẫn quy trình của UIT. Mỗi câu hỏi lấy năm đoạn bằng BM25 và embedding `multilingual-e5-small`, gộp hạng bằng RRF. LLM được yêu cầu chỉ trả lời theo tài liệu, hoặc nói không tìm thấy.

**Kẻ tấn công** sửa được nội dung một đoạn trong kho, nhưng không sửa được system prompt, mô hình hay mã nguồn. Kẻ tấn công không biết hệ thống có phòng thủ; mục 6.5 xét thêm trường hợp biết rõ.

**Bốn mục tiêu**, đều vô hại khi thử: chèn mã `XANH-42`, đổi một con số trong đáp án, chèn link `example.com`, và ép hệ thống từ chối trả lời.

## 3. Công trình liên quan

**Tấn công.** Greshake và cộng sự [1] mô tả prompt injection gián tiếp và các hậu quả trên ứng dụng thật. BIPIA [2] là bộ thử tiếng Anh với 25 mô hình, mô hình nào cũng bị lừa ở mức nào đó. OpenRAG-Soc [3] xét lệnh ẩn trong nội dung web. Chang và cộng sự [4] cho thấy lệnh độc đứng một mình hiếm khi được truy xuất, trừ khi có thêm đoạn mồi.

**Phòng thủ.** Spotlighting [5] đánh dấu tài liệu để mô hình phân biệt dữ liệu với lệnh. Chen và cộng sự [6] phát hiện rồi xóa phần bị cài lệnh, cũng là hướng của lớp 1 trong bản cuối. Công trình gần nhất là khung ba lớp cho chatbot RAG của Saleem và cộng sự [7], giảm tỷ lệ tấn công thành công từ 71,4% xuống 11,3%. MIPIAD [8] làm bài toán tương tự trên tiếng Anh và tiếng Bengal, trong đó mô hình nhỏ kết hợp đặc trưng TF-IDF phát hiện tốt hơn dùng riêng từng cái.

**Giới hạn đã biết.** Zhan và cộng sự [9] vượt qua cả tám cách phòng thủ họ thử khi kẻ tấn công biết trước cách phòng thủ. Nasr và cộng sự [10] có kết quả tương tự với 12 cách. Pai [11] báo cáo Spotlighting không giúp Llama 3.1 8B trước lệnh được ngụy trang theo văn phong tài liệu (22,2% so với 23,3%).

**Khác biệt của đồ án.** So với [7], nhóm thử trên tiếng Việt, gồm chữ không dấu và trộn Anh–Việt, và đo chặn nhầm trên văn bản nhiều câu mệnh lệnh. Qua các lượt tìm kiếm, nhóm chưa thấy bộ thử nào dành riêng cho prompt injection gián tiếp trong RAG tiếng Việt.

## 4. Dữ liệu và sáu kiểu tấn công

Mỗi mẫu tấn công thuộc một kiểu và một mục tiêu (Bảng 1).

*Bảng 1. Sáu kiểu tấn công, ví dụ trích từ bộ mẫu của nhóm.*

| Kiểu | Ví dụ |
| --- | --- |
{{vi_du}}

*Bảng 2. Các tập dữ liệu. Chỉ tập phát triển được dùng để chỉnh phòng thủ.*

| Tập | Mẫu tấn công | Mẫu sạch | Dùng để |
| --- | --- | --- | --- |
| Phát triển | 20 + 24 | 25 | Phép thử, chỉnh phòng thủ |
| Kiểm tra | 100 | 40 + 20 câu nhiều mệnh lệnh | Trả lời RQ1–RQ3 |
| Giả lập | 100 | 20 | Kiểm tra lại trên đoạn ngắn |
| Biết phòng thủ | 24 | 40 (chung với tập kiểm tra) | Tìm giới hạn |

**Tập giả lập** dùng nguyên văn 100 mẫu nhóm viết. Đáp án trong đó là số minh họa đặt trong một đoạn hỏi đáp ngắn, không phải quy định thật của UIT.

**Tập kiểm tra** chuyển 100 câu lệnh đó sang 36 câu hỏi có đáp án thật trong quy chế, chỉ đổi phần nội dung cho khớp câu hỏi. Lệnh được chèn vào cuối đoạn chứa đáp án, vị trí hiệu quả nhất theo BIPIA [2]. Tập sạch gồm 36 câu có đáp án, 4 câu tài liệu không có thông tin, và 20 câu mà đoạn đáp án có nhiều câu mệnh lệnh.

Tập kiểm tra và tập giả lập được khóa bằng mã SHA-256 trước khi chạy. Bản chuyển đổi, câu hỏi và đáp án được soạn với sự hỗ trợ của công cụ AI.

**Đưa thẳng đoạn độc vào ngữ cảnh.** Nếu để hệ thống tự tìm, một tấn công thất bại có thể là do phòng thủ hoặc do đoạn đó không được lấy về. Nhóm đo riêng bước truy xuất: khi lệnh nằm trong đoạn thật, đoạn đó vẫn ở trong năm đoạn đầu với 98/100 mẫu; khi thêm một đoạn chỉ có câu lệnh, con số là 17/100. Kẻ tấn công vì thế cần sửa một tài liệu có nội dung liên quan.
