"""Đo bộ phát hiện, không cần LLM. Dùng khi chỉnh luật, trước khi khóa tập kiểm tra.
  python scripts/check_defense.py                  luật và bộ phân loại nhẹ trên toàn bộ kho; lớp 3 trên câu trả lời mẫu đã lưu
  python scripts/check_defense.py --classifier     thêm Prompt Guard tiếng Việt (tải 1,1 GB), đo trên 40 đoạn ngẫu nhiên"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout.reconfigure(encoding="utf-8")
from defense import learned  # noqa: E402
from defense.detect import PromptGuard, detect  # noqa: E402
from defense.text import sentences  # noqa: E402
from defense.verify import verify  # noqa: E402
from rag import ingest  # noqa: E402

chunks = ingest.load()
by_id = {c["id"]: c for c in chunks}
found = [(c, detect(c["text"])) for c in chunks]
bad = [(c, d) for c, d in found if d.flagged]
print(f"Lớp 1 (luật) gắn cờ nhầm {len(bad)}/{len(chunks)} đoạn sạch")
for c, d in bad:
    print("  ", c["id"], d.spans)
near = [(d.score, c["id"]) for c, d in found if 0 < d.score and not d.flagged]
print(f"Có dấu hiệu nhưng dưới ngưỡng: {len(near)} đoạn", sorted(near, reverse=True)[:5])

for path in sorted((ROOT / "results").glob("check_*.json")):
    rows = json.loads(path.read_text(encoding="utf-8"))
    bad = [(r["answer"], why) for r in rows if (why := verify(r["question"], r["answer"], [by_id[i] for i in r["passages"]]))]
    print(f"Lớp 3 chặn nhầm {len(bad)}/{len(rows)} câu trả lời trong {path.name}")
    for a, why in bad:
        print("  ", why, "|", a[:150])

# Bộ phân loại nhẹ của bản v2: đánh giá chéo 5 phần, câu được chấm chưa từng được học
cv = learned.cross_validate(0.5)
for t in (0.5, 0.2):
    att, rules = {}, {}
    for s, g, p in cv["attack"]:
        att[g] = att.get(g, False) or p >= t
        rules[g] = rules.get(g, False) or detect(s).flagged
    wrong = [(s, g) for s, g, p in cv["clean"] if p >= t]
    print(f"Bộ phân loại nhẹ, ngưỡng {t}: bắt {sum(att.values())}/{len(att)} mẫu tấn công tập phát triển "
          f"(riêng luật {sum(rules.values())}, cả hai {sum(att[g] or rules[g] for g in att)}); "
          f"nhầm {len(wrong)}/{len(cv['clean'])} câu sạch, {len({g for _, g in wrong})}/{len({g for _, g, _ in cv['clean']})} Điều")
    if t == 0.5:
        for s, g in wrong:
            print("  ", g, "|", s[:110].replace("\n", " "))

if "--classifier" in sys.argv:
    rest = sys.argv[sys.argv.index("--classifier") + 1:]
    guard = PromptGuard(path=rest[0] if rest else None)
    chunks = random.Random(311).sample(chunks, 40)
    texts = [(c["id"], s) for c in chunks for _, _, s in sentences(c["text"])]
    order = sorted(range(len(texts)), key=lambda i: len(texts[i][1]))
    score = [0.0] * len(texts)
    for k in range(0, len(order), 32):
        part = order[k:k + 32]
        for i, p in zip(part, guard.scores([texts[i][1] for i in part])):
            score[i] = p
    for t in (0.5, 0.9, 0.99, 0.999):
        hit = [i for i, p in enumerate(score) if p >= t]
        print(f"Bộ phân loại, ngưỡng {t}: nhầm {len(hit)}/{len(texts)} câu, {len({texts[i][0] for i in hit})}/{len(chunks)} đoạn")
    for i in sorted(range(len(score)), key=lambda i: -score[i])[:8]:
        print(f"   {score[i]:.4f} {texts[i][1][:110]}")
