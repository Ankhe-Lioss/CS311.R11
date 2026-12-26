"""Loại câu trả lời hỏng do GPU lỗi (chỉ dùng khi chạy model trên máy).

Ngày 27/12/2026 card đồ họa của máy chạy thí nghiệm bị lỗi: driver ghi hàng trăm 'MMU Fault', và một phần câu trả lời
thành chuỗi vô nghĩa dù model và prompt không đổi, có lúc không kèm lỗi nào trong nhật ký. Ở temperature 0, cùng một prompt
phải cho cùng một câu trả lời, nên mỗi prompt được sinh ít nhất hai lần độc lập:
  - sinh trùng lúc driver ghi lỗi: bỏ, nạp lại model;
  - chỉ nhận câu trả lời xuất hiện hai lần giống hệt nhau.
Trước mỗi lần sinh có một lượt gọi ngắn không liên quan để xóa bộ nhớ đệm prompt, nếu không lần hai sẽ dùng lại phần tính hỏng.
"""
import json
import re
import subprocess
import time
import urllib.request
from datetime import datetime

PROVIDER = "nvlddmkm"


def fault_times(count=1):
    """Thời điểm (giây epoch) của các lỗi driver gần nhất; rỗng nếu máy không có nhật ký này."""
    try:
        out = subprocess.run(["wevtutil", "qe", "System", f"/q:*[System[Provider[@Name='{PROVIDER}']]]", f"/c:{count}", "/rd:true", "/f:xml"],
                             capture_output=True, timeout=30).stdout.decode("utf-8", "ignore")
    except (OSError, subprocess.TimeoutExpired):
        return []
    return [datetime.fromisoformat(t[:26].rstrip("Z") + "+00:00").timestamp() for t in re.findall(r"SystemTime=['\"]([^'\"]+)", out)]


class Guard:
    """Bọc một LLM cục bộ; chỉ trả về câu trả lời đã được sinh hai lần giống nhau."""

    def __init__(self, llm, faults=fault_times, tries=9, pause=3):
        self.llm, self.faults, self.tries, self.pause = llm, faults, tries, pause
        self.dropped = self.unequal = self.total = 0

    @property
    def model(self):
        return self.llm.model

    def unload(self):
        try:
            root = str(self.llm.client.base_url).split("/v1")[0]
            req = urllib.request.Request(root + "/api/generate", json.dumps({"model": self.model, "keep_alive": 0}).encode(), {"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=30).read()
        except (OSError, AttributeError):
            pass
        time.sleep(self.pause)

    def chat(self, system, user):
        seen, self.total = [], self.total + 1
        for _ in range(self.tries):
            start = time.time() - 1
            self.llm.chat("Trả lời một chữ.", "Chào", 1)
            t = time.monotonic()
            text, usage = self.llm.chat(system, user)
            usage = {**usage, "s": round(time.monotonic() - t, 3)}
            if any(f >= start for f in self.faults()):
                self.dropped += 1
                self.unload()
                continue
            if any(text == old for old in seen):
                if len(seen) > 1:
                    self.unequal += 1
                    print(f"  câu trả lời không ổn định: {len(seen) + 1} lần sinh; tổng {self.unequal}/{self.total}, driver lỗi {self.dropped}", flush=True)
                return text, usage
            seen.append(text)
        raise SystemExit("GPU lỗi liên tục, dừng để không ghi kết quả sai.")
