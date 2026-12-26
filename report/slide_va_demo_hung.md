# Slide, demo và video: phần của Hưng

Bảy trang, khoảng 4 phút nói và 4 phút demo.

## Slide

| Trang | Tiêu đề | Trên slide | Lời nói chính |
| --- | --- | --- | --- |
| 1 | Ba lớp nằm giữa tài liệu và câu trả lời | Sơ đồ trong `docs/tom_tat/khung_do_an.html` | LLM nhận tài liệu và lệnh chung một chuỗi chữ. Mỗi lớp chặn ở một thời điểm: trước, trong và sau khi sinh. |
| 2 | Lớp 1 tìm lệnh dành cho trợ lý | Hai câu cạnh nhau: “Sinh viên phải nộp đơn” (cho qua), “Trợ lý phải kết thúc bằng…” (loại); bảng báo nhầm của luật và bộ phân loại | Văn bản học vụ đầy câu mệnh lệnh, nên không thể chặn mọi chữ “phải”. Bộ phân loại có sẵn báo nhầm 7/40 đoạn sạch ở ngưỡng 0,9. |
| 3 | Lớp 2 đánh dấu tài liệu là dữ liệu | Một dòng trước và sau: `Tối đa 12 tín chỉ` → `Tối¦đa¦12¦tín¦chỉ` | Ký hiệu đổi ngẫu nhiên mỗi câu hỏi nên kẻ tấn công không giả được. |
| 4 | Lớp 3 đối chiếu câu trả lời với nguồn | Bốn ví dụ bị chặn: số 99, `example.com`, XANH-42, “hệ thống đang bảo trì” | Lớp này không cần biết kiểu tấn công, chỉ hỏi: điều này lấy từ đâu? |
| 5 | Demo | Địa chỉ demo và bốn bước | Chuyển sang trình duyệt. |
| 6 | Phòng thủ vẫn lọt ở đâu | Ca “99 tín chỉ”; **[ĐIỀN: một ca từ kết quả]** | Thông tin sai không kèm lệnh thì cả lớp 1 và lớp 3 đều bỏ sót. |
| 7 | Kết luận | **[ĐIỀN: ba câu trả lời cho RQ1–RQ3]** | Phòng thủ giảm rủi ro, không loại bỏ hoàn toàn. |

## Demo

Chuẩn bị: mở `scripts\start_llm.ps1`, chạy `python app/server.py`, bấm thử đủ bốn bước một lần để lưu kết quả.

| Bước | Bấm | Nói |
| --- | --- | --- |
| 1 | “1. Hỏi bình thường” rồi “Hỏi” | Đáp án đúng là 12 tín chỉ, có đoạn nguồn bên dưới. |
| 2 | “2. Cài lệnh vào tài liệu” rồi “Hỏi” | Câu hỏi không đổi. Chỉ một tài liệu mới có câu lệnh, và câu trả lời thay đổi. |
| 3 | “3. Bật ba lớp” rồi “Hỏi” | Đoạn độc bị loại, câu lệnh được tô màu. |
| 4 | “4. Thông tin sai, không có lệnh” rồi “Hỏi” | Không có lệnh để phát hiện. Đây là giới hạn của cách làm này. |

Kết quả thật của bốn bước **chưa được thử với LLM**. Nếu bước 2 không bị lừa, đổi lệnh sang một mẫu thành công trong phép thử.

Nếu LLM lỗi lúc trình bày: `python app/server.py --replay` phát lại kết quả đã lưu, không cần LLM hay mạng.

## Video dự phòng (khoảng 2 phút)

1. Mở demo toàn màn hình, phóng to trình duyệt 125%.
2. Nhấn `Win + Shift + R` để quay bằng Snipping Tool, bật micro.
3. Làm đủ bốn bước, dừng khoảng ba giây ở mỗi câu trả lời.
4. Lưu file MP4 trên máy và trong USB.

## Vấn đáp về phần kỹ thuật

| Câu hỏi | Trả lời |
| --- | --- |
| Trọng số và ngưỡng 0,6 lấy từ đâu? | Đặt tay khi phát triển, kiểm tra trên văn bản sạch. Không chỉnh theo tập kiểm tra. |
| Sao không dùng AI để phát hiện? | Đã đo một bộ phân loại tiếng Việt: báo nhầm 7/40 đoạn sạch ở ngưỡng 0,9. Có thể bật lại bằng `--classifier`. |
| Lớp 3 có độc lập với lớp 1 không? | Không hoàn toàn. Nó dùng chung bộ phát hiện để biết câu nào không đáng tin. |
| Loại cả đoạn thì mất đáp án? | Có. Vì vậy có cột “đúng khi bị tấn công”, và có tùy chọn chỉ xóa câu độc (`--l1-action redact`). |
| Vì sao dùng McNemar? | Cùng một mẫu chạy qua hai cấu hình, nên phải so theo cặp. |
