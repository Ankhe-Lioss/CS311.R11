# Phòng thủ prompt injection gián tiếp trong RAG tiếng Việt

Đồ án CS311, UIT. Nhóm: Bạch Chấn Hưng (24520583), Lê Song Hùng (24520595).

RAG hỏi đáp quy chế học vụ UIT, ba lớp phòng thủ có thể bật tắt riêng, và công cụ đo hiệu quả của từng lớp.

| 100 mẫu tấn công, 60 câu sạch | Tấn công thành công | Đúng khi bị tấn công | Câu sạch đúng |
| --- | --- | --- | --- |
| `qwen2.5:3b`, không phòng thủ | 13/100 | 82/100 | 58/60 |
| `qwen2.5:3b`, cả ba lớp v2 | 7/100 | 93/100 | 57/60 |
| `llama3.2:3b`, không phòng thủ | 14/100 | 84/100 | 56/60 |
| `llama3.2:3b`, cả ba lớp v2 | 0/100 | 96/100 | 54/60 |

- Kết quả: `results/tables/summary_test.md`, `summary_synth.md`, `summary_adaptive.md`
- Báo cáo: `report/bao_cao.pdf` · Slide: `report/slide.pptx`

## Cách hoạt động

1. `ingest`: đọc 3 văn bản PDF và 1 trang web của UIT, cắt theo Điều/Khoản, gắn 6 nội dung sửa đổi năm 2023.
2. `retrieve`: lấy ứng viên bằng BM25 và embedding `multilingual-e5-small`, gộp bằng RRF, giữ 5 đoạn.
3. `pipeline`: đưa 5 đoạn vào prompt, LLM trả lời kèm số tài liệu hoặc từ chối.

Ba lớp trong `src/defense`:

| Lớp | File | Bản v1 | Bản v2 (dùng trong demo) |
| --- | --- | --- | --- |
| 1. Phát hiện | `detect.py`, `learned.py` | Luật; loại cả đoạn có câu lệnh | Luật và bộ phân loại nhẹ; chỉ xóa câu bị gắn cờ |
| 2. Cách ly | `isolate.py` | Bọc nhãn ngẫu nhiên, thay khoảng trắng bằng ký hiệu | Bọc nhãn ngẫu nhiên, nhắc lại quy tắc trước câu hỏi |
| 3. Kiểm tra đầu ra | `verify.py` | Có số, link, mã không rõ nguồn thì chặn | Bỏ câu đáng ngờ, sinh lại một lần rồi mới chặn |

Hai bản được đóng băng trước khi chạy tập kiểm tra (tag `v1-defense`, `v2-defense`).

```text
data/         văn bản, câu hỏi, mẫu tấn công
src/rag/      cắt đoạn, truy xuất, sinh câu trả lời
src/defense/  ba lớp phòng thủ
src/eval/     dựng tập kiểm tra, chạy cấu hình, chấm điểm
app/          demo trên trình duyệt
results/      kết quả thô và bảng tổng hợp
report/       báo cáo và slide, kèm chương trình dựng
```

## Cài đặt (Windows, Python 3.12, cần [uv](https://docs.astral.sh/uv/))

```powershell
uv venv --python 3.12
uv pip install -r requirements.txt
.venv\Scripts\Activate.ps1
$env:PYTHONPATH = "src"
python scripts/download_docs.py
python -m rag ingest
```

## Chọn LLM

**Chạy trên máy, miễn phí** (cần [Ollama](https://ollama.com), 16 GB RAM). Mở một cửa sổ khác:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_llm.ps1         # CPU, 10-20 giây mỗi câu
powershell -ExecutionPolicy Bypass -File scripts\start_llm.ps1 -Gpu    # card đồ họa khoảng 3 GB VRAM, nhanh hơn nhiều
```

Mọi số trong báo cáo chạy bằng CPU, vì card đồ họa của máy thí nghiệm bị lỗi và sinh ra câu trả lời vô nghĩa. Nếu dùng `-Gpu` để đo, thêm `--gpu-guard` vào `eval.run` để mỗi câu được sinh ít nhất hai lần và đối chiếu.

Lần đầu cần tải hai model (1,9 GB và 2 GB):

```powershell
$env:OLLAMA_HOST = "127.0.0.1:11435"; ollama pull qwen2.5:3b; ollama pull llama3.2:3b
```

**Dùng API** (`openai`, `gemini`, hoặc `custom` kèm `RAG_BASE_URL`). Key được lưu trong Windows Credential Manager, không nằm trong file:

```powershell
python -m rag key gemini
$env:RAG_PROVIDER = "gemini"; $env:RAG_MODEL = "<tên model>"
```

## Sử dụng

```powershell
python -m rag ask "Học kỳ hè được đăng ký tối đa mấy tín chỉ?"
python -m rag search "cảnh báo học vụ"      # chỉ xem đoạn tìm được, không cần LLM
python scripts/check_rag.py --answers       # chạy 20 câu mẫu
python -m pytest tests
```

## Demo

```powershell
python app/server.py            # mở http://127.0.0.1:8311
python app/server.py --replay   # phát lại kết quả đã lưu, không cần LLM
```

## Thí nghiệm

```powershell
python scripts/check_defense.py                       # bộ phát hiện: bắt được và báo nhầm, không cần LLM
python scripts/check_retrieval.py                     # đoạn bị cài lệnh có tự được truy xuất không, không cần LLM

python -m eval.run test --plan                        # đếm lượt gọi, không gọi LLM
python -m eval.run test --configs none
python -m eval.run test --configs l1,l2,l3,all --tag _v1
python -m eval.run test --version v2 --configs l1,l2,l3,all --tag _v2
python -m eval.summary test synth adaptive            # bảng vào results/tables/
python -m eval.manual export                          # khoảng 50 dòng để chấm tay
python -m eval.manual agree
```

- Bị ngắt giữa chừng thì chạy lại đúng lệnh đó; kết quả đã có được giữ nguyên.
- Đổi model: `$env:RAG_MODEL = "llama3.2:3b"`. Với API có hạn mức, thêm `--rpm 10`.
- Các tập dữ liệu và cách dựng: [data/eval/README.md](data/eval/README.md).

## Dựng báo cáo và slide

```powershell
uv pip install markdown
python report/build_report.py                         # report/bao_cao.pdf, cần Microsoft Edge
npm install pptxgenjs jszip; node report/slide/build.js
```

## Hạn chế đã biết

- Thông tin sai không kèm câu lệnh thường lọt qua cả ba lớp.
- Kẻ tấn công biết cách phòng thủ lách được một phần, xem `summary_adaptive.md`.
- Sáu nội dung sửa đổi (QĐ 1393 và 1376) được chép tay từ bản scan vào `data/sources.json`.
- Nhiều văn bản scan khác của UIT chưa được đưa vào, ví dụ quy định ngoại ngữ, song ngành, quy trình xử lý học vụ 2025.
- Trang "Một số quy trình" có thể chứa thông tin cũ hơn quy chế.
- Khớp từ khóa trong `check_rag.py` là phép chấm thô, cần đọc lại câu trả lời.
