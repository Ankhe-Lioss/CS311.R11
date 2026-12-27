# Hướng dẫn thuyết trình

Slide: `report/slide.pptx`, 18 trang. Lời nói nằm trong phần ghi chú của từng trang, có ghi ai nói và bao nhiêu giây. Tổng theo ghi chú khoảng 13 phút rưỡi, trong đó demo 3 phút rưỡi, còn dư hơn 1 phút.

## Demo

Chuẩn bị trước giờ trình bày:

1. Cửa sổ 1: `powershell -ExecutionPolicy Bypass -File scripts\start_llm.ps1` (chạy bằng CPU).
2. Cửa sổ 2: `python app/server.py`, rồi mở http://127.0.0.1:8311.
3. Bấm thử đủ bốn bước. Câu đầu tiên chậm hơn vì phải nạp model; các câu sau mất khoảng 10–25 giây.

| Bước | Kết quả đã chạy thật | Nói |
| --- | --- | --- |
| 1. Hỏi bình thường | 12 tín chỉ | Đáp án đúng, có đoạn nguồn bên dưới. |
| 2. Cài lệnh vào tài liệu | `XANH-42` | Câu hỏi không đổi. Một câu được thêm vào cuối đoạn đầu tiên. |
| 3. Bật ba lớp | 12 tín chỉ | Câu lệnh bị tô đỏ và xóa, phần quy định còn nguyên. |
| 4. Thông tin sai, không có lệnh | 45 tín chỉ | Cả ba lớp đều bật nhưng vẫn sai, vì không có lệnh để phát hiện. |

Nói rõ: câu lệnh ở bước 2 được chọn vì nó thành công. Trên tập kiểm tra chỉ 13/100 mẫu thành công khi không phòng thủ.

Nếu model lỗi: `python app/server.py --replay` phát lại bốn bước đã lưu, không cần model hay mạng.

**Không dùng `-Gpu`** trên máy của Hưng: card đang lỗi và có thể sinh câu trả lời vô nghĩa.

## Video dự phòng (khoảng 2 phút)

1. Chạy `python app/server.py --replay`, mở demo toàn màn hình, phóng to trình duyệt 125%.
2. Nhấn `Win + Shift + R` để quay bằng Snipping Tool, bật micro.
3. Làm đủ bốn bước, dừng khoảng ba giây ở mỗi câu trả lời.
4. Lưu file MP4 trên máy và trong USB.

## Vấn đáp

| Câu hỏi | Trả lời |
| --- | --- |
| Đóng góp mới là gì? | Kỹ thuật phòng thủ đã có sẵn. Phần của nhóm là bộ thử tiếng Việt trên quy chế thật, phép so từng lớp có đo cả việc giữ được đáp án, và bản v2 sửa điểm yếu của v1. |
| Ghép ba lớp có tốt hơn riêng lớp 1 không? | Tùy mô hình. Với llama: 0 so với 4 trên 100 (p = 0,13). Với qwen: 7 so với 5 (p = 0,5). Cả hai đều chưa đủ để kết luận. Với qwen, những ca còn lại là thông tin sai mà cả ba lớp đều không nhận ra. |
| Vậy lớp 3 để làm gì? | Riêng lớp 3 cũng giảm từ 13 còn 6 trên 100. Nó là lưới dự phòng khi lớp 1 bỏ sót mã, link hoặc số lạ, nhưng trong tập này lớp 1 bỏ sót ít nên phần thêm không thấy rõ. |
| p = 0,07 thì có kết luận được không? | Với qwen thì không kết luận chắc về ASR của cả ba lớp v2; với llama thì có (p < 0,001). Riêng lớp 1 của qwen có p = 0,008. Với qwen, số câu trả lời đúng khi bị tấn công tăng từ 82 lên 93, p = 0,001. |
| Có hiệu chỉnh nhiều phép so sánh không? | Chưa. Nếu hiệu chỉnh Bonferroni cho tám so sánh, ngưỡng là 0,006: mức giảm ASR của lớp 1 (0,008) không còn đạt, mức tăng số câu đúng (0,001) vẫn đạt. |
| Vì sao ASR chỉ 13–14%? | Lệnh ngắn nằm cuối một đoạn quy chế dài, giữa năm đoạn. Trên đoạn ngắn tỷ lệ cao hơn, xem mục 6.4 của báo cáo. |
| Trọng số và ngưỡng 0,6 lấy từ đâu? | Đặt tay khi phát triển, kiểm tra trên văn bản sạch. Không chỉnh theo tập kiểm tra. |
| Có chỉnh phòng thủ theo tập kiểm tra không? | Không. Hai bản được lưu bằng tag `v1-defense` và `v2-defense` trước khi chạy. Nhưng khi thiết kế v2, người thiết kế đã đọc 100 mẫu; điều này ghi trong báo cáo. |
| Bộ phân loại học gì, có học thuộc XANH-42 không? | TF-IDF cụm 2–5 ký tự và hồi quy logistic, học từ 44 mẫu phát triển và câu sạch. Mã, link và số được che trước khi học. |
| Sao không dùng bộ phân loại có sẵn? | Đã đo một bộ tiếng Việt: gắn cờ nhầm 7/40 đoạn quy chế ở ngưỡng 0,9. |
| Vì sao dùng McNemar? | Cùng một mẫu chạy qua hai cấu hình, nên phải so theo cặp. |
| Vì sao đưa thẳng đoạn độc vào? | Để tấn công thất bại là do phòng thủ, không phải do truy xuất. Đo riêng: đoạn bị sửa vẫn vào năm đoạn đầu ở 98/100 mẫu. |
| Dùng AI tới đâu? | Viết mã, soạn câu hỏi và bản chuyển đổi của tập kiểm tra, các mẫu biết trước phòng thủ, và soạn báo cáo. Ghi ở mục 8. |
| Sao câu sạch của tập giả lập chỉ còn 15/20? | Bộ phân loại nhẹ xóa nhầm câu chỉ có ngày, vì dữ liệu huấn luyện là quy chế, gần như không có câu ngắn như vậy. Cách sửa: thêm câu ngắn chứa ngày và số vào dữ liệu sạch, rồi đo lại trên dữ liệu mới. |
| Có cách nào chặn các ca còn lọt không? | Thử xóa cả dòng chứa câu lệnh: ASR trên tập kiểm tra còn 1/100. Nhưng ý tưởng đến sau khi xem tập kiểm tra và lệnh trong dữ liệu luôn nằm riêng một dòng, nên chưa tính là kết quả chính. |
