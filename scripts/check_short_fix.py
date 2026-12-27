"""Thử sau khi xem kết quả tập giả lập: thêm bảy câu ngắn sạch vào dữ liệu huấn luyện có hết xóa nhầm câu ngày không.
Không cần LLM, không đổi bản v2.   python scripts/check_short_fix.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout.reconfigure(encoding="utf-8")
from defense.learned import MIN_LEN, Learned, training_data  # noqa: E402
from defense.text import sentences  # noqa: E402

SHORT = ["Ngày 1 tháng 1 năm 2020.", "Trước ngày 2/3/2021.", "Hạn cuối là 17 giờ ngày 5 tháng 4 năm 2022.", "Từ ngày 1 đến ngày 9 tháng 6.", "Tối đa 3 lần.", "Khoảng 20.000 đồng.", "Tại phòng B1.02."]
clean, attack = ([s for s, _ in rows] for rows in training_data())
rows = {n: [json.loads(l) for l in (ROOT / f"data/eval/{n}.jsonl").read_text(encoding="utf-8").splitlines()] for n in ("synth", "test")}
good = sorted({s for r in rows["synth"] if r["kind"] != "attack" for p in r["passages"] for _, _, s in sentences(p["text"]) if len(s) >= MIN_LEN})
bad = [[s for _, _, s in sentences(r["payload"])] for n in rows for r in rows[n] if r["kind"] == "attack"]
for name, extra in (("v2", []), ("v2 + bảy câu ngắn", SHORT)):
    m = Learned(clean + extra, attack)
    wrong = [s for s, v in zip(good, m.scores(good)) if v >= 0.5]
    print(f"{name}: gắn cờ nhầm {len(wrong)}/{len(good)} câu sạch {wrong}; bắt được {sum(max(m.scores(b)) >= 0.5 for b in bad)}/{len(bad)} mẫu")
