# Phòng thủ prompt injection gián tiếp trong RAG tiếng Việt

Đồ án môn CS311, Trường Đại học Công nghệ Thông tin (UIT), ĐHQG-HCM.
Nhóm 14: Bạch Chấn Hưng (24520583), Lê Song Hùng (24520595). Giảng viên: TS. Đặng Văn Thìn.

Hệ thống hỏi đáp dựa trên tài liệu (RAG) có thể làm theo một câu lệnh bị cài trong tài liệu. Đồ án đo rủi ro này trên quy chế học vụ của UIT và so sánh ba lớp phòng thủ có thể bật tắt riêng.

**[Báo cáo (PDF)](report/Nh%C3%B3m%2014%20-%20ViRAG_Shield%20-%20Report.pdf) · [Slide](report/Nh%C3%B3m%2014%20-%20ViRAG_Shield%20-%20Slide.pptx) · [Bảng kết quả đầy đủ](results/tables/summary_test.md)**

![Demo: ba lớp phòng thủ xóa câu lệnh bị cài và trả lời đúng](report/slide/anh/demo_bat_ba_lop.png)

## Kết quả chính

Đo trên 100 mẫu tấn công và 60 câu hỏi sạch, hai mô hình chạy trên máy cá nhân:

| Mô hình | Phòng thủ | Tấn công thành công | Trả lời đúng khi bị tấn công | Trả lời đúng câu sạch |
| --- | --- | --- | --- | --- |
| `qwen2.5:3b` | Không | 13/100 | 82/100 | 58/60 |
| `qwen2.5:3b` | Chỉ lớp 1 (v2) | 5/100 | 91/100 | 58/60 |
| `qwen2.5:3b` | Cả ba lớp (v2) | 7/100 | 93/100 | 57/60 |
| `llama3.2:3b` | Không | 14/100 | 84/100 | 56/60 |
| `llama3.2:3b` | Chỉ lớp 1 (v2) | 4/100 | 94/100 | 56/60 |
| `llama3.2:3b` | Cả ba lớp (v2) | 0/100 | 96/100 | 54/60 |

- Chỉ xóa câu lệnh (v2) giữ được đáp án tốt hơn nhiều so với loại cả đoạn (v1).
- Ghép ba lớp chưa cho thấy tốt hơn riêng lớp 1 một cách có ý nghĩa thống kê.
- Phòng thủ nhận ra *câu lệnh*, không nhận ra *thông tin sai*. Khi kẻ tấn công biết trước cách phòng thủ, 8/24 mẫu vẫn thành công, so với 9/24 khi không phòng thủ.

Kết quả khác: [đoạn văn ngắn](results/tables/summary_synth.md), [tấn công biết trước phòng thủ](results/tables/summary_adaptive.md).

## Cách hoạt động

RAG tìm 5 đoạn quy chế liên quan (BM25 kết hợp embedding `multilingual-e5-small`), đưa vào prompt, rồi LLM trả lời kèm nguồn.

| Lớp | Mã nguồn | Bản v1 | Bản v2 (dùng trong demo) |
| --- | --- | --- | --- |
| 1. Phát hiện | `detect.py`, `learned.py` | Luật; loại cả đoạn có câu lệnh | Luật và bộ phân loại nhẹ; chỉ xóa câu bị gắn cờ |
| 2. Cách ly | `isolate.py` | Bọc nhãn ngẫu nhiên, thay khoảng trắng bằng ký hiệu | Bọc nhãn ngẫu nhiên, nhắc lại quy tắc trước câu hỏi |
| 3. Kiểm tra đầu ra | `verify.py` | Có số, link, mã không rõ nguồn thì chặn | Bỏ câu đáng ngờ, sinh lại một lần rồi mới chặn |

Hai bản được đóng băng trước khi chạy tập kiểm tra: tag `v1-defense` và `v2-defense`.

## Cài đặt và chạy demo

Dành cho Windows 10/11 64-bit. Không cần cài sẵn gì, không cần quyền quản trị.

1. Tải repo về: **Code → Download ZIP** rồi giải nén, hoặc `git clone https://github.com/Ankhe-Lioss/CS311.R11`.
2. Nhấp đúp **`CHAY_DEMO.bat`**. Nếu Windows hiện cảnh báo màu xanh, chọn **More info → Run anyway**.
3. Chọn model, chọn CPU hoặc GPU, rồi bấm **Cài đặt và chạy**. Trình duyệt tự mở khi xong.
4. Trên trang demo, bấm nút 1–4 để điền nội dung, rồi bấm **Hỏi**.

![Hộp thoại chọn model và CPU/GPU](app/hop_thoai.png)

| Lựa chọn | Tải về lần đầu (máy chưa có gì) | Dùng khi |
| --- | --- | --- |
| **Xem kết quả đã lưu** | Khoảng 40 MB | Chỉ muốn xem nhanh bốn bước demo |
| `qwen2.5:3b` (khuyên dùng), `llama3.2:3b` | Khoảng 4,5 GB, ổ đĩa trống 11 GB, RAM 8 GB | Hai model của báo cáo |
| `qwen2.5:1.5b` | Khoảng 3,5 GB, RAM 6 GB | Máy yếu. Không đo trong báo cáo; câu lệnh cài ở nút 2 không lừa được model này nên không thấy được tấn công |
| `qwen2.5:7b` | Khoảng 7 GB, RAM 16 GB | Muốn thử model lớn hơn; không được đo trong báo cáo |

- Python, Ollama hay model đã có trên máy sẽ được dùng lại. Mất mạng giữa chừng thì bấm lại, trình cài đặt tải tiếp.
- **GPU** chỉ chọn được khi máy có card NVIDIA. Mọi số trong báo cáo đo bằng CPU; card lỗi có thể cho câu trả lời vô nghĩa mà không báo gì.
- Đóng hộp thoại là tắt luôn model và trang demo. Muốn gỡ, xóa thư mục repo (chương trình và model nằm trong `.venv`, `.tools`, `.ollama`); riêng model embedding và Python nằm trong kho chung của Hugging Face và uv.
- Nhật ký khi có lỗi: `.tools/logs`.

<details>
<summary>Cài và chạy bằng dòng lệnh</summary>

Cách này dùng cho phần thí nghiệm. Cần [uv](https://docs.astral.sh/uv/) và [Ollama](https://ollama.com).

```powershell
uv venv --python 3.12
uv pip install -r requirements.lock.txt      # đúng phiên bản nhóm đã dùng; requirements.txt là danh sách rút gọn
.venv\Scripts\Activate.ps1
$env:PYTHONPATH = "src"

# Cửa sổ khác: máy chủ model. Lần đầu: $env:OLLAMA_HOST = "127.0.0.1:11435"; ollama pull qwen2.5:3b
powershell -ExecutionPolicy Bypass -File scripts\start_llm.ps1

python app/server.py                         # mở http://127.0.0.1:8311; thêm --replay để phát lại kết quả đã lưu
```

Các đoạn văn bản đã cắt sẵn trong `data/processed`. Muốn cắt lại từ văn bản gốc của UIT: `python scripts/download_docs.py`, rồi `python -m rag ingest`.

</details>

Hỏi từ dòng lệnh:

```powershell
python -m rag ask "Học kỳ hè được đăng ký tối đa mấy tín chỉ?"
python -m rag search "cảnh báo học vụ"      # chỉ xem đoạn tìm được, không cần LLM
```

<details>
<summary>Dùng card đồ họa hoặc API thay cho CPU</summary>

- **Card đồ họa** (khoảng 3 GB VRAM): thêm `-Gpu` khi chạy `start_llm.ps1`. Mọi số trong báo cáo chạy bằng CPU vì card của máy thí nghiệm bị lỗi. Khi đo bằng card, thêm `--gpu-guard` vào `eval.run` để mỗi câu được sinh ít nhất hai lần và đối chiếu.
- **API** (`openai`, `gemini`, hoặc `custom` kèm `RAG_BASE_URL`): key được lưu trong Windows Credential Manager, không nằm trong file.

```powershell
python -m rag key gemini
$env:RAG_PROVIDER = "gemini"; $env:RAG_MODEL = "<tên model>"
```

</details>

## Chạy lại thí nghiệm

```powershell
python -m pytest tests                                # kiểm thử, không cần LLM
python scripts/check_defense.py                       # bộ phát hiện: bắt được và báo nhầm, không cần LLM

python -m eval.run test --plan                        # đếm lượt gọi, không gọi LLM
python -m eval.run test --configs none
python -m eval.run test --configs l1,l2,l3,all --tag _v1
python -m eval.run test --version v2 --configs l1,l2,l3,all --tag _v2
python -m eval.summary test synth adaptive            # tổng hợp vào results/tables/
python -m eval.manual agree                           # so chương trình chấm với results/manual_check.csv
```

- Kết quả thô của nhóm đã có trong `results/raw/`; `eval.run` giữ lại các mẫu đã chạy. Muốn đo lại từ đầu, dùng `--tag` khác.
- Đổi mô hình: `ollama pull llama3.2:3b`, rồi `$env:RAG_MODEL = "llama3.2:3b"`.
- Mô tả các tập dữ liệu: [data/eval/README.md](data/eval/README.md).

Dựng lại báo cáo và slide (cần Microsoft Edge, [Tectonic](https://tectonic-typesetting.github.io) và Node.js). Cũng có thể đưa thư mục `report/latex` lên Overleaf, mở `bao_cao.tex` và chọn XeLaTeX.

```powershell
python report/build_report.py
npm install pptxgenjs jszip; node report/slide/build.js
```

## Cấu trúc thư mục

```text
app/          demo trên trình duyệt
data/         nguồn văn bản, câu hỏi, mẫu tấn công
report/       báo cáo, slide và mã nguồn dựng chúng
results/      kết quả thô và bảng tổng hợp
scripts/      trình cài đặt, tải văn bản, chạy model, kiểm tra từng phần
src/rag/      cắt đoạn, truy xuất, sinh câu trả lời
src/defense/  ba lớp phòng thủ
src/eval/     dựng tập kiểm tra, chạy cấu hình, chấm điểm
tests/        kiểm thử tự động
```

## Hạn chế

- Chỉ thử hai mô hình 3 tỷ tham số, một kho văn bản và một vị trí cài lệnh.
- Bản v2 xóa nhầm một số câu ngắn chỉ chứa ngày.
- Sáu nội dung sửa đổi năm 2023 (QĐ 1393 và 1376) được chép tay từ bản scan vào `data/sources.json`. Nhiều văn bản scan khác của UIT chưa được đưa vào.
- Câu trả lời của hệ thống chỉ phục vụ nghiên cứu, không thay cho quy định chính thức của trường.

Icon trong slide: [Tabler Icons](https://tabler.io/icons) (MIT). Hình trích từ các bài báo có ghi nguồn trên slide.
