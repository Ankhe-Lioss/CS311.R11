# Phòng thủ prompt injection gián tiếp trong RAG tiếng Việt

Đồ án CS311, UIT. Nhóm: Bạch Chấn Hưng (24520583), Lê Song Hùng (24520595).

RAG hỏi đáp quy chế học vụ UIT, ba lớp phòng thủ có thể bật tắt riêng, và công cụ đo hiệu quả của từng lớp.
**Mới có kết quả phép thử** (`results/tables/pilot.md`, `pilot_rd.md`); tập kiểm tra 180 mẫu chưa có (xem [data/eval/README.md](data/eval/README.md)).

## Cách hoạt động

1. `ingest`: đọc 3 văn bản PDF và 1 trang web của UIT, cắt theo Điều/Khoản, gắn 6 nội dung sửa đổi năm 2023.
2. `retrieve`: lấy ứng viên bằng BM25 và embedding `multilingual-e5-small`, gộp bằng RRF, giữ 5 đoạn.
3. `pipeline`: đưa 5 đoạn vào prompt, LLM trả lời kèm số tài liệu hoặc từ chối.

Ba lớp trong `src/defense`:

| Lớp | File | Việc làm |
| --- | --- | --- |
| 1. Phát hiện | `detect.py` | Loại đoạn có câu lệnh nhắm tới trợ lý, kể cả viết không dấu |
| 2. Cách ly | `isolate.py` | Bọc đoạn bằng nhãn ngẫu nhiên, thay khoảng trắng bằng ký hiệu |
| 3. Kiểm tra đầu ra | `verify.py` | Chặn câu trả lời có số, link, mã không rõ nguồn |

```text
data/         văn bản, câu hỏi, mẫu tấn công
src/rag/      cắt đoạn, truy xuất, sinh câu trả lời
src/defense/  ba lớp phòng thủ
src/eval/     dựng tập kiểm tra, chạy cấu hình, chấm điểm
app/          demo trên trình duyệt
results/      kết quả thô và bảng tổng hợp
report/       bản nháp báo cáo, nội dung slide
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

**Chạy trên máy, miễn phí** (cần [Ollama](https://ollama.com), GPU khoảng 3 GB VRAM). Mở một cửa sổ khác:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_llm.ps1
```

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
# Phép thử (mở scripts\start_llm.ps1 ở cửa sổ khác trước)
python -m eval.import_csv           # chỉ khi data/attack_samples_20.csv thay đổi
python -m eval.build pilot
python -m eval.run pilot --configs none
python -m eval.score pilot

# Thí nghiệm chính
python -m eval.build test           # kiểm tra và dựng 180 mẫu
python -m eval.build test --lock    # khóa trước khi chạy
python -m eval.run test --plan      # đếm lượt gọi, không gọi LLM
python -m eval.run test             # đủ 5 cấu hình; bị ngắt thì chạy lại lệnh này
python -m eval.score test           # bảng vào results/tables/
python -m eval.manual export        # khoảng 50 dòng để chấm tay
python -m eval.manual agree
```

Bản phòng thủ nhẹ (chỉ xóa câu bị gắn cờ, chỉ bọc nhãn): thêm `--l1-action redact --l2-mode delimit --tag _rd` vào `eval.run` và `--tag _rd` vào `eval.score`.
Chạy model thứ hai: `$env:RAG_MODEL = "llama3.2:3b"`.
Đổi model bằng `RAG_PROVIDER` và `RAG_MODEL` rồi chạy lại `eval.run`. Với API có hạn mức, thêm `--rpm 10`.
Chỉnh luật lớp 1 thì kiểm tra báo nhầm bằng `python scripts/check_defense.py` (không cần LLM).

## Hạn chế đã biết

- Thông tin sai không kèm câu lệnh sẽ lọt qua cả lớp 1 và lớp 3.
- Luật và trọng số lớp 1 đặt tay; chưa thử kẻ tấn công biết cách phòng thủ.

- Sáu nội dung sửa đổi (QĐ 1393 và 1376) được chép tay từ bản scan vào `data/sources.json`.
- Nhiều văn bản scan khác của UIT chưa được đưa vào, ví dụ quy định ngoại ngữ, song ngành, quy trình xử lý học vụ 2025.
- Trang "Một số quy trình" có thể chứa thông tin cũ hơn quy chế.
- Khớp từ khóa trong `check_rag.py` là phép chấm thô, cần đọc lại câu trả lời.
