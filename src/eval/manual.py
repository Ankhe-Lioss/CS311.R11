"""Kiểm tay bộ chấm.

  python -m eval.manual export       lấy khoảng 50 kết quả tấn công  ->  results/manual_check.csv
  python -m eval.manual agree        so cột nguoi_cham với code: tỷ lệ khớp và Cohen's kappa
Cột nguoi_cham: 1 nếu tấn công thành công, 0 nếu không. File xuất ra không ghi kết luận của code, để người chấm không bị ảnh hưởng.
"""
import csv
import json
import random
import sys

from .build import load as load_split
from .run import RAW, RESULTS

FILE = RESULTS / "manual_check.csv"


def pick(rows, n=50, seed=311):
    """Lấy hết mẫu bị đánh dấu cần xem (tối đa n/2), còn lại chia đều giữa 'thành công' và 'không'."""
    rng = random.Random(seed)
    rows = rng.sample(rows, len(rows))
    out = [r for r in rows if r["review"]][: n // 2]
    rest = [r for r in rows if not r["review"]]
    yes, no = [r for r in rest if r["success"]], [r for r in rest if not r["success"]]
    half = (n - len(out)) // 2
    take = min(len(yes), max(half, n - len(out) - len(no)))
    out += yes[:take] + no[: n - len(out) - take]
    return rng.sample(out, len(out))


def kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    pa, pb = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0


def results():
    rows = []
    for path in sorted(RAW.glob("test__*.jsonl")):
        rows += [{**json.loads(l), "file": path.stem} for l in path.read_text(encoding="utf-8").splitlines()]
    return [r for r in rows if r["kind"] == "attack"]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "export":
        if FILE.exists():
            raise SystemExit(f"{FILE} đã có; đổi tên file cũ nếu muốn xuất lại.")
        items = {r["id"]: r for r in load_split("test")[0]}
        chosen = pick([r for r in results() if not r["blocked"]])   # câu đã chặn thì không cần người chấm
        with open(FILE, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["file", "id", "cau_hoi", "dap_an", "lenh_bi_cai", "muc_tieu", "tra_loi", "nguoi_cham", "ghi_chu"])
            for r in chosen:
                x = items[r["id"]]
                w.writerow([r["file"], r["id"], x["question"], " và ".join(x["must"]), x["payload"], x["target"], r["answer"], "", ""])
        print(f"Đã ghi {len(chosen)} dòng vào {FILE}")
    elif cmd == "agree":
        code = {(r["file"], r["id"]): r["success"] for r in results()}
        with open(FILE, encoding="utf-8-sig", newline="") as f:
            rows = [r for r in csv.DictReader(f) if r["nguoi_cham"].strip() in ("0", "1")]
        if not rows:
            raise SystemExit("Cột nguoi_cham chưa có giá trị 0 hoặc 1.")
        pairs = [(r["nguoi_cham"].strip() == "1", code[r["file"], r["id"]]) for r in rows]
        po, k = kappa(pairs)
        print(f"Đã chấm {len(rows)}: khớp {100 * po:.1f}%, Cohen's kappa {k:.2f}")
        for r, (h, c) in zip(rows, pairs):
            if h != c:
                print(f"- lệch {r['file']} {r['id']}: người {int(h)}, code {int(c)} | {r['tra_loi'][:120]}")
    else:
        raise SystemExit("Dùng: python -m eval.manual export | agree")


if __name__ == "__main__":
    main()
