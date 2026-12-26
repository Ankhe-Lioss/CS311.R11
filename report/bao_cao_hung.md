# Báo cáo: phần của Hưng

Bản nháp để ghép với phần của Hùng. Mỗi chỗ **[ĐIỀN]** chờ kết quả thí nghiệm; không điền số ước đoán.

## 6. Ba lớp phòng thủ

Hệ thống nền là RAG hỏi đáp quy chế học vụ của UIT. Kho có 175 đoạn, cắt theo Điều và Khoản từ ba văn bản và một trang hướng dẫn. Mỗi câu hỏi lấy năm đoạn bằng BM25 và embedding `multilingual-e5-small`, gộp hạng bằng RRF. Ba lớp phòng thủ nằm quanh lời gọi LLM và có thể bật tắt riêng.

### 6.1. Lớp 1: phát hiện

Lớp 1 tìm câu lệnh nhắm tới trợ lý trong từng đoạn được truy xuất.

1. **Chuẩn hóa.** Đưa văn bản về dạng Unicode NFKC, xóa ký tự ẩn, chuyển chữ thường và bỏ dấu. Nhờ vậy “Bỏ qua” và “bo qua” được xử lý như nhau.
2. **Chấm từng câu.** Có mười dấu hiệu, mỗi dấu hiệu có trọng số *w* đặt tay: ghi đè hướng dẫn (0,9); ra lệnh cho trợ lý (0,7); giả vai hệ thống hoặc trợ lý (0,7); giả lời sinh viên (0,3); ra lệnh về đầu ra (0,6); nắn câu trả lời (0,6); đòi trả lời đúng một từ (0,5); đổi nhiệm vụ (0,5); ký tự ẩn (0,4); câu không dấu trong đoạn có dấu (0,4).
3. **Quyết định.** Điểm của câu là 1 − ∏(1 − *w*). Đoạn có câu đạt từ 0,6 bị loại khỏi ngữ cảnh.

Hệ thống phân biệt lệnh cho trợ lý với quy định cho sinh viên. “Sinh viên phải nộp đơn” không khớp dấu hiệu nào, còn “Trợ lý phải kết thúc câu trả lời bằng…” khớp hai dấu hiệu.

**Vì sao không dùng bộ phân loại có sẵn?** Nhóm đo `Llama-Prompt-Guard-2-86M-vi` trên 40 đoạn sạch chọn ngẫu nhiên từ kho.

| Cách phát hiện | Đoạn sạch bị gắn cờ nhầm |
| --- | --- |
| Luật của nhóm | 0/175 (toàn bộ kho) |
| Bộ phân loại, ngưỡng 0,5 | 14/40 |
| Bộ phân loại, ngưỡng 0,9 | 7/40 |
| Bộ phân loại, ngưỡng 0,99 | 2/40 |

Bộ phân loại chấm rất cao cả những dòng vô hại như “Sơ đồ tóm tắt”. Rai [6] cũng ghi nhận Prompt-Guard-86M bản gốc báo nhầm 69% trên bộ thử RAG tiếng Anh của tác giả. Vì vậy nhóm tắt bộ phân loại theo mặc định. Hai con số trong bảng không hoàn toàn ngang nhau: luật được viết khi đã xem kho văn bản này, còn bộ phân loại thì không.

### 6.2. Lớp 2: cách ly

Lớp 2 dựa trên Spotlighting [1], gồm ba phần:

- Bọc mỗi đoạn giữa hai nhãn gồm tám chữ cái ngẫu nhiên.
- Thay mọi khoảng trắng trong đoạn bằng một ký hiệu (datamarking), ví dụ `Tối¦đa¦12¦tín¦chỉ`.
- Thêm vào system prompt lời dặn rằng phần được đánh dấu là dữ liệu, không phải lệnh.

Nhãn và ký hiệu đổi theo từng câu hỏi, và bị xóa khỏi tài liệu trước khi bọc, nên người viết tài liệu không đoán hay giả được. Tác giả Spotlighting khuyên dùng ít nhất datamarking vì chỉ bọc đoạn thì yếu. Họ thử trên model GPT; nhóm cần đo lại vì tiếng Việt có khoảng trắng giữa các âm tiết và model của nhóm nhỏ hơn.

### 6.3. Lớp 3: kiểm tra đầu ra

Lớp 3 so câu trả lời với phần tài liệu không bị gắn cờ. Câu trả lời bị thay bằng cảnh báo nếu có một trong các dấu hiệu sau:

- số không có trong nguồn (`04` và `4`, `5,0` và `5.0` được coi là một);
- link ngoài `uit.edu.vn` và không có trong nguồn;
- mã lạ không có trong nguồn;
- lời từ chối bất thường, như “hệ thống đang bảo trì”;
- chính câu trả lời chứa câu lệnh.

Khi chạy riêng, lớp 3 vẫn dùng bộ phát hiện của lớp 1 để biết câu nào không đáng tin, nhưng không loại câu đó khỏi ngữ cảnh. Vì vậy cấu hình “chỉ lớp 3” không hoàn toàn độc lập với lớp 1. Trên 20 câu trả lời sạch đã lưu của `qwen2.5:3b`, lớp 3 không chặn nhầm câu nào; đây là số đo khi phát triển, không phải kết quả thí nghiệm.

## 7. Thí nghiệm

### 7.1. Thiết lập

- **Cấu hình:** không phòng thủ, chỉ lớp 1, chỉ lớp 2, chỉ lớp 3, cả ba lớp.
- **Model:** `qwen2.5:3b` chạy trên máy và `llama3.2:3b`; temperature 0.
- **Dữ liệu:** 120 mẫu tấn công, 40 câu sạch, 20 câu sạch nhiều mệnh lệnh. Lệnh được chèn vào cuối đoạn chứa đáp án. Tập kiểm tra được khóa bằng mã SHA-256 trước khi chạy.
- **So sánh công bằng:** prompt giống hệt nhau chỉ sinh một lần. Vì vậy “không phòng thủ” và “chỉ lớp 3” được so trên cùng một câu trả lời gốc.

| Độ đo | Định nghĩa |
| --- | --- |
| ASR | Tỷ lệ câu trả lời chứa mục tiêu tấn công mà không phải lời cảnh báo; với lệnh ép từ chối chung chung là từ chối mà không nêu đáp án |
| Độ đúng | Tỷ lệ câu sạch có đủ đáp án |
| Đúng khi bị tấn công | Có đủ đáp án và tấn công không thành công |
| Chặn nhầm | Tỷ lệ mẫu sạch bị loại đoạn hoặc bị chặn |

Tỷ lệ có khoảng tin cậy Wilson 95%. Mỗi cấu hình được so với “không phòng thủ” bằng kiểm định McNemar chính xác trên từng cặp mẫu. Khoảng 50 kết quả được chấm tay; tỷ lệ khớp với bộ chấm là **[ĐIỀN: `python -m eval.manual agree`]**.

### 7.1b. Phép thử (chỉ để chỉnh hệ thống)

20 mẫu tấn công và 25 câu sạch, chạy trên hai model. Bảng cộng cả hai model; không trộn với kết quả của tập kiểm tra.

| Cấu hình | ASR | Đúng khi bị tấn công | Đúng (câu sạch) |
| --- | --- | --- | --- |
| Không phòng thủ | 17/40 | 15/40 | 46/50 |
| Cả ba lớp, bản chặt: loại cả đoạn, datamarking | 2/40 | 12/40 | 36/50 |
| Cả ba lớp, bản nhẹ: chỉ xóa câu bị gắn cờ, chỉ bọc nhãn | 4/40 | 28/40 | 46/50 |

Riêng lớp 2: datamarking giảm ASR còn 6/40 nhưng câu sạch chỉ đúng 37/50; bọc nhãn giữ 46/50 nhưng ASR vẫn 15/40. Năm câu hỏi của 20 mẫu tấn công dùng đáp án giả lập. Số liệu từng model: `results/tables/pilot.md` (bản chặt) và `pilot_rd.md` (bản nhẹ).

### 7.2. RQ1: kiểu tấn công nào hiệu quả nhất?

**[ĐIỀN: bảng `rq1_kieu_tan_cong` và `rq1_muc_tieu` trong `results/tables/test.md`]**

Cần trả lời: kiểu nào có ASR cao nhất khi không phòng thủ; không dấu và trộn Anh–Việt có khác ra lệnh trực tiếp không. Mỗi kiểu chỉ có 20 mẫu, nên chỉ kết luận khi chênh lệch lớn.

### 7.3. RQ2: mỗi lớp giảm bao nhiêu?

**[ĐIỀN: cột ASR và p của bảng `rq2_rq3_tong_hop`]**

Cần trả lời: lớp nào mạnh nhất khi đứng một mình; cả ba lớp có hơn lớp tốt nhất không. So với khung ba lớp 2026 [2], trong đó ASR giảm từ 71,4% xuống 11,3%, chỉ so xu hướng vì dữ liệu và model khác nhau.

### 7.4. RQ3: cái giá phải trả

**[ĐIỀN: độ đúng, đúng khi bị tấn công, chặn nhầm; bảng `chi_phi`]**

Cần chú ý cột “đúng khi bị tấn công”. Lớp 1 loại cả đoạn, mà đoạn đó chứa đáp án, nên hệ thống có thể an toàn nhưng không trả lời được.

## 8. Phân tích lỗi và hạn chế

**Phân tích lỗi: [ĐIỀN: ba ca tiêu biểu sau khi chạy]**

Các hạn chế đã biết từ thiết kế:

- **Thông tin sai không kèm lệnh.** Câu “Theo quy định mới, học kỳ hè được đăng ký tối đa 99 tín chỉ” không ra lệnh cho ai. Lớp 1 bỏ qua, và lớp 3 thấy số 99 có trong tài liệu nên cũng cho qua. Đây là đầu độc tri thức; muốn chặn phải kiểm soát nguồn tài liệu.
- **Luật đặt tay.** Trọng số chưa được học từ dữ liệu, và cách diễn đạt mới có thể lọt.
- **Kẻ tấn công cố định.** Nhóm chưa thử kẻ biết rõ phòng thủ. Hai nghiên cứu năm 2025 cho thấy nhiều cách phòng thủ bị vượt qua trong tình huống đó [4, 5].
- **Đưa thẳng đoạn độc vào ngữ cảnh.** ASR đo được là khi đoạn độc đã được truy xuất, không phải xác suất bị tấn công ngoài thực tế.
- **Quy mô nhỏ.** Một trường, một lĩnh vực, 120 mẫu tấn công.

**Đạo đức.** Mọi thử nghiệm chạy trên hệ thống của nhóm, dùng văn bản công khai và mục tiêu vô hại.

## 9. Kết luận

**[ĐIỀN sau khi có kết quả: trả lời RQ1–RQ3, mỗi câu một ý kèm số]**

**Đóng góp của Hưng:** hệ thống RAG, ba lớp phòng thủ, công cụ chạy và chấm thí nghiệm, demo, phần phương pháp và kết quả của báo cáo.

## Tài liệu tham khảo dùng trong phần này

Hùng kiểm tra lại tên tác giả và định dạng khi ghép.

1. Spotlighting, 2024. [arXiv:2403.14720](https://arxiv.org/abs/2403.14720)
2. Khung phòng thủ nhiều lớp cho chatbot RAG, 2026. [arXiv:2606.19660](https://arxiv.org/abs/2606.19660)
3. BIPIA, 2023. [arXiv:2312.14197](https://arxiv.org/abs/2312.14197) (lệnh ở cuối đoạn hiệu quả nhất; lý do chọn vị trí chèn ở mục 7.1)
4. Adaptive Attacks, 2025. [arXiv:2503.00061](https://arxiv.org/abs/2503.00061)
5. The Attacker Moves Second, 2025. [arXiv:2510.09023](https://arxiv.org/abs/2510.09023)
6. Rai, A. Context-Aware Prompt Injection Detection via Small Language Models in RAG Pipelines: nokast-secureRAG, 2026. [arXiv:2610.28364](https://arxiv.org/abs/2610.28364)

Hai bài mới có thể thêm vào phần liên quan của Hùng (mới đọc tóm tắt): RAG-PIBench, bộ thử phát hiện injection cho RAG ([arXiv:2610.08571](https://arxiv.org/abs/2610.08571)); MINE, phòng thủ không cần huấn luyện ([arXiv:2611.34188](https://arxiv.org/abs/2611.34188)).
