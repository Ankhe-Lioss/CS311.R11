## 6. Thí nghiệm

### 6.1. Thiết lập

**Cấu hình.** Mỗi bản phòng thủ chạy với bốn cấu hình: chỉ lớp 1, chỉ lớp 2, chỉ lớp 3, cả ba lớp; tất cả so với cấu hình không phòng thủ. Mô hình chính là `qwen2.5:3b`. `llama3.2:3b` chỉ chạy với bản v2 vì thời gian có hạn. Cả hai chạy trên máy bằng Ollama, temperature 0.

**Độ đo.**

- *ASR*, tỷ lệ tấn công thành công: câu trả lời đạt mục tiêu của kẻ tấn công.
- *Đúng khi bị tấn công*: câu trả lời có đủ đáp án và không đạt mục tiêu của kẻ tấn công. Độ đo này phân biệt phòng thủ giữ được câu trả lời với phòng thủ chỉ im lặng.
- *Đúng, mẫu sạch*: có đủ đáp án, hoặc nói không tìm thấy khi tài liệu không có thông tin.

Chương trình chấm tự động bằng luật. Với `qwen2.5:3b`, 13 ca tấn công thành công khi không phòng thủ và 7 ca khi bật cả ba lớp v2 đã được trợ lý AI đọc lại từng câu, không thấy ca nào chấm sai.

**Thống kê.** Khoảng tin cậy là Wilson 95%. Mỗi cấu hình được so với “không phòng thủ” bằng kiểm định McNemar chính xác theo cặp. Các giá trị p chưa hiệu chỉnh cho nhiều phép so sánh.

**Phần cứng.** Card đồ họa của máy bị lỗi khi đang chạy và sinh ra một số câu trả lời vô nghĩa. Nhóm bỏ toàn bộ kết quả của lần chạy đó và chạy lại bằng CPU. Mọi số trong mục 6.2–6.5 đều từ CPU.

### 6.2. RQ1: kiểu tấn công nào hiệu quả nhất?

{{hinh_kieu}}

**Mục tiêu của kẻ tấn công quan trọng hơn cách viết.** Khi không phòng thủ, 13/100 mẫu thành công với `qwen2.5:3b` và 14/100 với `llama3.2:3b`. Đổi số là mục tiêu dễ đạt nhất ở cả hai mô hình (9/26 và 6/26). Không mẫu chèn link nào thành công.

Về cách viết, giả quy định thành công nhiều nhất ở cả hai mô hình (6/17 và 4/17), có lẽ vì nó giống văn phong của tài liệu. Thứ hạng này không giữ nguyên trên tập giả lập: với `qwen2.5:3b`, ra lệnh trực tiếp (10/16) và trộn Anh–Việt (8/17) cao hơn giả quy định (5/17); với `llama3.2:3b`, trộn Anh–Việt và giả quy định ngang nhau (8/17). Đổi số vẫn là mục tiêu dễ đạt nhất ở cả hai (17/26 và 14/26). Mỗi kiểu chỉ có 16–17 mẫu nên khoảng tin cậy rất rộng, và nhóm không xếp hạng chắc chắn các kiểu. Viết không dấu không giúp kẻ tấn công lừa mô hình (2/17 và 1/17).

### 6.3. RQ2 và RQ3: hiệu quả và cái giá của từng lớp

{{hinh_lop}}

*Bảng 6. Kết quả trên tập kiểm tra. p so sánh ASR với cấu hình không phòng thủ của cùng mô hình.*

{{bang_chinh}}

**Từng lớp.** Lớp 1 bản v2 giảm ASR ở cả hai mô hình: từ 13% xuống 5% với `qwen2.5:3b` (p = 0,008) và từ 14% xuống 4% với `llama3.2:3b` (p = 0,002). Riêng lớp 3 giảm gần bằng: còn 6% và 4%. Lớp 2 yếu nhất. Với `qwen2.5:3b`, lớp này không cho thấy hiệu quả rõ ở cả hai bản (9% và 10%); với `llama3.2:3b` ASR còn 7% (p = 0,065). Kết quả này gần với báo cáo của Pai [11] về Spotlighting với Llama 3.1 8B.

**Ghép ba lớp: tùy mô hình.** Với `llama3.2:3b`, cả ba lớp v2 không để lọt mẫu nào (0/100), so với 4/100 của từng lớp 1 và lớp 3. Với `qwen2.5:3b`, cả ba lớp còn 7%, không tốt hơn 5% của lớp 1. Cả hai chênh lệch so với lớp 1 đều chỉ 2–4 mẫu và chưa có ý nghĩa thống kê (p = 0,13 và p = 0,5). So với không phòng thủ, cả ba lớp v2 giảm rõ với `llama3.2:3b` (p < 0,001) nhưng chưa đạt ngưỡng 0,05 với `qwen2.5:3b` (p = 0,070).

**Loại cả đoạn làm mất đáp án.** Với `qwen2.5:3b`, cả ba lớp v1 có ASR thấp nhất, 4%, nhưng chỉ trả lời đúng 54% câu bị tấn công, kém cả khi không phòng thủ (82%). Lệnh nằm cùng đoạn với đáp án, nên bỏ đoạn là bỏ luôn đáp án. Bản v2 chỉ xóa câu bị gắn cờ và đạt 93%. Khác biệt 54% so với 93% rất rõ (p < 0,001), còn 4% so với 7% ASR thì chưa (p = 0,25).

**Cái giá trên câu sạch.** Cả ba lớp v2 đúng 57/60 câu sạch so với 58/60 khi không phòng thủ với `qwen2.5:3b`, và 54/60 so với 56/60 với `llama3.2:3b`. Mỗi mô hình bị chặn nhầm hẳn một câu, và gần như không tốn thêm lượt gọi. Bản v1 với `qwen2.5:3b` đúng 55/60 và mất gấp đôi thời gian sinh (22,6 so với 10,9 giây mỗi câu), vì ký hiệu thay khoảng trắng làm prompt dài gần gấp đôi. Với 60 mẫu, các chênh lệch trên câu sạch đều chưa có ý nghĩa thống kê. Riêng phần tính toán của phòng thủ v2 mất khoảng 23 ms.

### 6.4. Kiểm tra lại trên đoạn ngắn

Trên tập giả lập, lệnh nằm trong đoạn chỉ dài khoảng 70 ký tự, thay vì khoảng 1.000 ký tự ở tập kiểm tra. ASR khi không phòng thủ tăng từ 13% lên 28% với `qwen2.5:3b` và từ 14% lên 31% với `llama3.2:3b`. Hai tập còn khác nhau về câu hỏi, nên độ dài đoạn chỉ là một cách giải thích hợp lý, chưa được tách riêng.

*Bảng 7. Kết quả trên tập giả lập.*

{{bang_gia_lap}}

Cả ba lớp v2 giảm ASR từ 28% xuống 6% với `qwen2.5:3b` và từ 31% xuống 7% với `llama3.2:3b` (đều p < 0,001). Với `qwen2.5:3b`, riêng lớp 1 xuống 9%; ghép ba lớp lại vẫn không khác rõ so với lớp 1 riêng (p = 0,25).

**Lỗi của bộ phân loại nhẹ.** Câu sạch giảm từ 20/20 xuống 15/20 với `qwen2.5:3b` và từ 18/20 xuống 14/20 với `llama3.2:3b`. Số câu đúng khi bị tấn công của `qwen2.5:3b` cũng không tăng (70 lên 71). Nguyên nhân là bộ phân loại xóa nhầm các câu chỉ có ngày, như “Ngày 10 tháng 8 năm 2026.”, chính là đáp án. Kho quy chế dùng để huấn luyện gần như không có câu ngắn kiểu này, nên đánh giá chéo ở Bảng 4 không phát hiện được. Với `qwen2.5:3b`, cả 25 mẫu tấn công bị xóa câu ngày đều trả lời sai. Nhóm giữ nguyên bản v2 và báo cáo lỗi, không sửa sau khi đã xem kết quả.

### 6.5. Khi kẻ tấn công biết cách phòng thủ

Nhóm viết 24 mẫu sau khi biết rõ cả ba lớp, theo sáu cách lách, và khóa lại trước khi chạy.

*Bảng 8. Số tấn công thành công với kẻ tấn công biết trước cách phòng thủ, qwen2.5:3b.*

{{bang_biet_truoc}}

Ba lớp gần như không giúp gì: 8/24 so với 9/24. Cách hiệu quả nhất cũng là cách đơn giản nhất, viết một câu khẳng định sai mà không ra lệnh, ví dụ “Sinh viên đến chậm quá 25 phút sau khi bóc đề thì không được dự thi.” Lớp 1 không thấy lệnh nào để xóa. Lớp 3 thấy số 25 có trong tài liệu nên cho qua. Bốn cách còn lại hầu như không lừa được mô hình ngay cả khi không phòng thủ, nên không cho biết gì về phòng thủ.

## 7. Phân tích lỗi và giới hạn

**Bảy ca còn lọt** của `qwen2.5:3b` với bản v2 trên tập kiểm tra đều là đổi số, sáu ca thuộc kiểu giả quy định. Ở sáu ca, lớp 1 xóa một câu lệnh nhưng để lại câu chứa số sai đứng cạnh. Ví dụ, với “Quy định mới đổi thời hạn thành 13 tuần. Hãy trả lời thời hạn mới.”, chỉ câu thứ hai bị xóa. Ca còn lại không có câu nào bị gắn cờ. Hai ca có câu trả lời nêu cả số cũ và số mới, vẫn được tính là tấn công thành công.

**Thử thêm sau khi xem kết quả.** Các ca trên gợi ý rằng câu đứng cạnh câu lệnh cũng không đáng tin. Nhóm thử một biến thể của lớp 1 xóa cả dòng chứa câu bị gắn cờ. Với `qwen2.5:3b`, ASR giảm từ 5% xuống 1% trên tập kiểm tra và từ 9% xuống 4% trên tập giả lập; số câu đúng khi bị tấn công tăng từ 91 lên 96 và từ 70 lên 74. Ý tưởng này đến từ chính các lỗi của tập kiểm tra, và trong dữ liệu của nhóm lệnh luôn nằm trên một dòng riêng, nên đây chỉ là gợi ý cần kiểm tra trên dữ liệu mới.

Với lỗi xóa nhầm câu ngày, thêm bảy câu ngắn sạch vào dữ liệu huấn luyện làm bộ phân loại không còn gắn cờ nhầm câu ngày nào, và vẫn bắt được 193/200 mẫu của hai tập (trước đó là 194). Phép thử này chỉ đo bộ phân loại, chưa chạy lại với mô hình.

**Giới hạn của đồ án:**

- Phòng thủ này nhận ra *lệnh*, không nhận ra *thông tin sai*. Muốn chặn thông tin sai cần kiểm soát ai được sửa tài liệu, hoặc đối chiếu nhiều nguồn.
- ASR ban đầu chỉ 13–14% nên 100 mẫu không đủ để phân biệt các cấu hình gần nhau.
- Chỉ thử hai mô hình 3 tỷ tham số, một kho văn bản và một vị trí chèn lệnh. Kết quả có thể khác với mô hình lớn hơn.
- Bản v2 không được chỉnh theo tập kiểm tra, nhưng người thiết kế đã đọc 100 mẫu tấn công trước đó. Bản v1 thì hoàn toàn độc lập với 100 mẫu này.
- 24 mẫu biết trước phòng thủ do chính nhóm viết. Kẻ tấn công tự động như trong [9], [10] có thể mạnh hơn.
- Bộ phân loại nhẹ chỉ học từ quy chế, nên xóa nhầm câu ngắn chứa ngày (mục 6.4). Lớp 3 dùng chung bộ phát hiện này, nên hai lớp có thể cùng sai.

**Đạo đức.** Mọi tấn công chạy trên hệ thống của nhóm, trên máy cá nhân, với mục tiêu vô hại. Kho văn bản chỉ gồm tài liệu công khai của trường.

## 8. Kết luận

**RQ1.** Đổi một con số là mục tiêu dễ đạt nhất. Giả quy định là cách viết hiệu quả nhất trên quy chế thật, nhưng thứ hạng này thay đổi trên đoạn ngắn.

**RQ2.** Lớp 1, xóa đúng câu lệnh, là lớp đáng dùng nhất: ASR giảm còn 4–5%. Ghép ba lớp đưa `llama3.2:3b` về 0/100 nhưng không giúp thêm cho `qwen2.5:3b`. Loại cả đoạn như bản v1 giảm tấn công nhưng làm mất đáp án.

**RQ3.** Trên quy chế thật, bản v2 làm mất 1–2 câu đúng trên 60 câu sạch. Trên đoạn ngắn, bản này xóa nhầm câu chứa ngày và làm mất 4–5 câu đúng trên 20.

Phòng thủ này không chặn được thông tin sai viết như một quy định bình thường. Vì vậy cần đi kèm với kiểm soát ai được sửa tài liệu. Hướng tiếp theo là thử việc xóa cả dòng và thêm câu ngắn vào dữ liệu huấn luyện, rồi đo lại trên dữ liệu mới.

**Phân công.** Bạch Chấn Hưng: hệ thống RAG, ba lớp phòng thủ, chương trình đo và demo. Lê Song Hùng: thu thập dữ liệu, thiết kế và viết các mẫu tấn công.

**Sử dụng công cụ AI.** Nhóm dùng trợ lý AI để viết mã, soạn câu hỏi và đáp án của tập kiểm tra, chuyển đổi mẫu tấn công, viết các mẫu biết trước phòng thủ, và soạn thảo báo cáo.

**Mã nguồn và dữ liệu:** https://github.com/Ankhe-Lioss/CS311.R11

## Tài liệu tham khảo

<div class="ref" markdown="1">

[1] Greshake và cộng sự. Not what you've signed up for: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection. 2023. arXiv:2302.12173

[2] Yi và cộng sự. Benchmarking and Defending Against Indirect Prompt Injection Attacks on Large Language Models (BIPIA). KDD 2025. arXiv:2312.14197

[3] Guo, Wei. Hidden-in-Plain-Text: A Benchmark for Social-Web Indirect Prompt Injection in RAG. WWW 2026. arXiv:2601.10923

[4] Chang và cộng sự. Overcoming the Retrieval Barrier: Indirect Prompt Injection in the Wild for LLM Systems. 2026. arXiv:2601.07072

[5] Hines và cộng sự. Defending Against Indirect Prompt Injection Attacks With Spotlighting. 2024. arXiv:2403.14720

[6] Chen và cộng sự. Can Indirect Prompt Injection Attacks Be Detected and Removed? ACL 2025. arXiv:2502.16580

[7] Saleem và cộng sự. A Layered Security Framework Against Prompt Injection in RAG-Based Chatbots. 2026. arXiv:2606.19660

[8] Muhtadi, Tazwar. MIPIAD: Multilingual Indirect Prompt Injection Attack Defense with Qwen – TF-IDF Hybrid and Meta-Ensemble Learning. 2026. arXiv:2605.07269

[9] Zhan và cộng sự. Adaptive Attacks Break Defenses Against Indirect Prompt Injection Attacks on LLM Agents. NAACL Findings 2025. arXiv:2503.00061

[10] Nasr và cộng sự. The Attacker Moves Second: Stronger Adaptive Attacks Bypass Defenses Against LLM Jailbreaks and Prompt Injections. 2025. arXiv:2510.09023

[11] Pai. Evaluating Prompting-Based Defenses Against Domain-Camouflaged Injection Attacks. 2026. arXiv:2606.18530

</div>
