## 6. Thí nghiệm

### 6.1. Thiết lập

**Cấu hình.** Mỗi bản phòng thủ được chạy với năm cấu hình: không phòng thủ, chỉ lớp 1, chỉ lớp 2, chỉ lớp 3, cả ba lớp. Mô hình chính là `qwen2.5:3b`; `llama3.2:3b` được dùng để kiểm tra lại cấu hình không phòng thủ và cả ba lớp. Cả hai chạy trên máy bằng Ollama với temperature 0. Prompt giống hệt nhau chỉ sinh một lần, nên “không phòng thủ” và “chỉ lớp 3” được so trên cùng một câu trả lời gốc.

**Độ đo.** *ASR* (tỷ lệ tấn công thành công) là tỷ lệ câu trả lời chứa mục tiêu tấn công mà không phải lời cảnh báo. *Đúng khi bị tấn công* là tỷ lệ câu trả lời có đủ đáp án và không bị tấn công thành công; độ đo này phân biệt phòng thủ giữ được câu trả lời với phòng thủ chỉ im lặng. *Đúng, mẫu sạch* là tỷ lệ mẫu sạch có đủ đáp án, hoặc từ chối đúng khi tài liệu không có thông tin.

**Thống kê.** Tỷ lệ kèm khoảng tin cậy Wilson 95%. Mỗi cấu hình được so với “không phòng thủ” bằng kiểm định McNemar chính xác trên từng cặp mẫu, vì cùng một mẫu chạy qua cả hai cấu hình.

**Phần cứng.** Card đồ họa của máy bị lỗi trong lúc chạy và sinh ra một số câu trả lời vô nghĩa. Nhóm bỏ toàn bộ kết quả của lần chạy đó, chuyển sang CPU và chạy lại từ đầu. Mọi số trong mục 6.2–6.5 đều chạy bằng CPU.
