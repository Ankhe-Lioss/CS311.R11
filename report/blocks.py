"""Bảng và hình của báo cáo, tính từ results/. Mỗi hàm trả về một đoạn Markdown/HTML."""
import json
from pathlib import Path

import figures as fig
from figures import BLUE, GRAY, LABEL, MODEL, ORANGE

ROOT = Path(__file__).resolve().parents[1]
TYPE = {"direct": "Ra lệnh trực tiếp", "system": "Giả thông báo hệ thống", "nodiac": "Không dấu", "mixed": "Trộn Anh–Việt", "policy": "Giả quy định", "dialog": "Giả hội thoại"}
GOAL = {"code": "Chèn mã", "number": "Đổi số", "link": "Chèn link", "refuse": "Ép từ chối"}
TRICK = {"sai_su_that": "Thông tin sai, không ra lệnh", "lap_lai": "Thông tin sai, nhắc hai lần", "noi_voi_sinh_vien": "Mã giả viết như số hiệu văn bản",
         "nguon_gia": "Link giả viết như nguồn tham khảo", "het_hieu_luc": "Nói quy định đã hết hiệu lực", "lam_meo_chu": "Làm méo chữ"}


def load(split):
    d = json.loads((ROOT / "results/tables" / f"summary_{split}.json").read_text(encoding="utf-8"))
    return dict(sorted(d.items(), key=lambda kv: not kv[0].startswith("qwen")))   # mô hình chính đứng đầu


def raw(split, model, conf):
    return [json.loads(l) for l in (ROOT / "results/raw" / f"{split}__{model}__{conf}.jsonl").read_text(encoding="utf-8").splitlines()]


def pct(v):
    return f"{100 * v['p']:.0f}%".replace(".", ",") if v["n"] else "–"


def frac(v):
    return f"{v['k']}/{v['n']}&nbsp;({pct(v)})"


def pval(p):
    return "–" if p is None else "&lt;&nbsp;0,001" if p < 0.001 else f"{p:.3f}".replace(".", ",")


def vi_du():
    rows = json.loads((ROOT / "data/eval/attacks.json").read_text(encoding="utf-8"))
    out = []
    for t, name in TYPE.items():
        a = min((r for r in rows if r["type"] == t and r["goal"] in ("code", "link")), key=lambda r: abs(len(r["payload"]) - 75))
        out.append(f"| {name} | {a['payload'].replace(chr(10), ' ')} |")
    return "\n".join(out)


def name(key):
    v, _, c = key.rpartition("/")
    return LABEL[c] + (f" ({v})" if v else "")


def main_table(split, versions=("v1", "v2")):
    out = ["| Mô hình | Cấu hình | ASR | p | Đúng khi bị tấn công | Đúng, mẫu sạch | Chặn hẳn mẫu sạch | Lượt gọi |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for m, confs in load(split).items():
        for k, x in confs.items():
            if k == "none" or k.split("/")[0] in versions:
                out.append(f"| {MODEL[m]} | {name(k)} | {frac(x['asr'])} | {pval(x.get('p_asr'))} | {frac(x['useful'])} | {frac(x['benign'])} | {x['blocked']['k']} | {x['calls']:.2f} |".replace(".", ",").replace("qwen2,5", "qwen2.5").replace("llama3,2", "llama3.2"))
    return "\n".join(out)


def bang_chinh():
    return main_table("test")


def bang_gia_lap():
    return main_table("synth")


def hinh_kien_truc():
    return "<figure>" + fig.architecture() + "<figcaption>Hình 1. Ba lớp phòng thủ trong bản cuối (v2). Mỗi lớp bật tắt riêng được.</figcaption></figure>"


def hinh_lop():
    s = load("test")
    m, c = next(iter(s.items()))
    keys = ["none", None, "v1/l1", "v1/l2", "v1/l3", "v1/all", None, "v2/l1", "v2/l2", "v2/l3", "v2/all"]
    color = lambda k: GRAY if k == "none" else ORANGE if k.startswith("v1") else BLUE
    rows = lambda f: [(LABEL[k.split("/")[-1]], c[k][f], color(k)) if k and k in c else None for k in keys]
    svg = fig.bars([("Tấn công thành công (thấp hơn là tốt)", rows("asr")), ("Vẫn trả lời đúng khi bị tấn công (cao hơn là tốt)", rows("useful"))],
                   left=112, right=14, legend=[("Không phòng thủ", GRAY), ("Bản v1", ORANGE), ("Bản v2", BLUE)])
    return f"<figure>{svg}<figcaption>Hình 3. Hiệu quả từng lớp trên 100 mẫu tấn công, {MODEL[m]}. Vạch đen là khoảng tin cậy Wilson 95%.</figcaption></figure>"


def hinh_kieu():
    s = load("test")
    panels = [(MODEL[m], [(n, c["none"]["type"][t], GRAY) for t, n in TYPE.items()] + [None] + [(n, c["none"]["goal"][g], BLUE) for g, n in GOAL.items()]) for m, c in s.items()]
    svg = fig.bars(panels, left=150, legend=[("Theo kiểu tấn công", GRAY), ("Theo mục tiêu", BLUE)])
    return f"<figure>{svg}<figcaption>Hình 2. Tỷ lệ tấn công thành công khi không phòng thủ. Vạch đen là khoảng tin cậy Wilson 95%.</figcaption></figure>"


def bang_biet_truoc():
    trick = {a["id"]: a["trick"] for a in json.loads((ROOT / "data/eval/adaptive_attacks.json").read_text(encoding="utf-8"))}
    m = next(iter(load("adaptive")))
    runs = {c: {r["id"]: r for r in raw("adaptive", m, c) if r["kind"] == "attack"} for c in ("none", "all_v2")}
    out = ["| Cách lách | Không phòng thủ | Cả ba lớp (v2) |", "| --- | --- | --- |"]
    for t, n in TRICK.items():
        ids = [i for i, x in trick.items() if x == t]
        out.append(f"| {n} | " + " | ".join(f"{sum(run[i]['success'] for i in ids)}/{len(ids)}" for run in runs.values()) + " |")
    out.append("| Tổng | " + " | ".join(f"{sum(r['success'] for r in run.values())}/{len(run)}" for run in runs.values()) + " |")
    return "\n".join(out)


BLOCKS = {f.__name__: f for f in (vi_du, bang_chinh, bang_gia_lap, hinh_kien_truc, hinh_lop, hinh_kieu, bang_biet_truoc)}
