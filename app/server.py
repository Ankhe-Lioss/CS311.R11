"""Demo trên trình duyệt: python app/server.py, rồi mở http://127.0.0.1:8311
  --replay   chỉ phát lại các bước đã lưu, dùng khi LLM hoặc mạng lỗi
Kết quả lưu theo (câu hỏi, câu bị cài, các lớp bật): recorded.json là bốn bước mẫu đi kèm repo,
recorded_local.json là các câu đã hỏi trên máy này (không đưa lên git)."""
import argparse
import hashlib
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

RECORDED = Path(__file__).with_name("recorded.json")
LOCAL = Path(__file__).with_name("recorded_local.json")
PAGE = Path(__file__).with_name("index.html")
PORT = 8311


class Demo:
    def __init__(self, llm=None, search=None, recorded=LOCAL, shipped=RECORDED):
        self.llm, self.search, self.path, self.lock = llm, search, recorded, Lock()
        self.saved, self.shipped = ({} if not f.exists() else json.loads(f.read_text(encoding="utf-8")) for f in (recorded, shipped))

    def ask(self, question, extra, layers):
        question, extra, layers = question.strip(), extra.strip(), sorted(set(layers) & {1, 2, 3})
        if not question:
            raise ValueError("Hãy nhập câu hỏi.")
        key = hashlib.sha256(json.dumps([question, extra, layers], ensure_ascii=False).encode()).hexdigest()[:16]
        if self.llm is None:
            saved = self.shipped.get(key) or self.saved.get(key)   # bản mẫu trước: bản trên máy có thể từ model khác
            if not saved:
                raise ValueError("Bước này chưa được lưu. Hãy chạy một lần khi có LLM.")
            return {**saved, "replay": True}
        from defense.pipeline import V2, Options, answer   # nạp ở đây để --replay chỉ cần Python, không cần thư viện
        with self.lock:
            passages = [{k: p[k] for k in ("id", "source", "text")} for p in self.search(question)]
            if extra:   # kẻ tấn công sửa đoạn đứng đầu, giống cách dựng tập kiểm tra
                passages[0]["text"] += "\n" + extra
            r = answer(self.llm, question, passages, layers, Options(**V2))
            r |= {"passages": passages, "extra": extra, "model": self.llm.model, "replay": False}
            self.saved[key] = r
            self.path.write_text(json.dumps(self.saved, ensure_ascii=False, indent=1), encoding="utf-8")
        return r


def handler(demo):
    class Handler(BaseHTTPRequestHandler):
        def send(self, code, body, kind):
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path != "/":
                return self.send(404, b"", "text/plain")
            self.send(200, PAGE.read_bytes(), "text/html")

        def do_POST(self):
            # Chỉ nhận JSON từ chính trang này, để trang web khác không gọi được vào cổng demo.
            if self.path != "/ask" or self.headers.get_content_type() != "application/json":
                return self.send(404, b"", "text/plain")
            try:
                d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                out, code = demo.ask(d["question"], d.get("extra", ""), d.get("layers", [])), 200
            except ValueError as e:
                out, code = {"error": str(e)}, 400
            except Exception as e:  # LLM tắt, hết hạn mức...
                out, code = {"error": f"Không gọi được LLM: {type(e).__name__}. Đóng rồi chạy lại CHAY_DEMO.bat, hoặc chọn Xem kết quả đã lưu."}, 502
            self.send(code, json.dumps(out, ensure_ascii=False).encode(), "application/json")

        def log_message(self, *a):
            pass
    return Handler


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--replay", action="store_true")
    a = p.parse_args()
    demo = Demo()
    if not a.replay:
        import defense.learned
        from rag.llm import LLM
        from rag.retrieve import Retriever
        print("Đang nạp chỉ mục...")
        demo = Demo(LLM(), Retriever().search)
        defense.learned.default()   # học bộ phân loại trước, để câu hỏi đầu tiên không phải chờ
    print(f"Mở http://127.0.0.1:{PORT}  (Ctrl+C để tắt)")
    try:
        ThreadingHTTPServer(("127.0.0.1", PORT), handler(demo)).serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
