"""Gộp mọi kết quả của một tập thành một file số cho báo cáo và slide.

  python -m eval.summary test synth adaptive   ->  results/tables/summary_<tập>.json và .md
Đọc mọi file results/raw/<tập>__<model>__<cấu hình>[_<bản>].jsonl. 'none' không có bản, dùng làm mốc cho mọi bản.
"""
import json
import sys
from collections import defaultdict

from .build import load as load_split
from .judge import GOALS, TYPES
from .run import RAW, RESULTS
from .score import false_block, mcnemar, md, pct, wilson

ORDER = ["none", "l1", "l2", "l3", "all"]


def load(split):
    """{model: {(bản, cấu hình): {id: kết quả}}}"""
    data = defaultdict(dict)
    for path in sorted(RAW.glob(f"{split}__*.jsonl")):
        _, model, conf = path.stem.split("__")
        name, _, tag = conf.partition("_")
        data[model][(tag or "v1") if name != "none" else "", name] = {r["id"]: r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())}
    return data


def count(rows, f):
    k, n = sum(map(f, rows)), len(rows)
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "p": round(k / n, 4) if n else None, "lo": round(lo, 4), "hi": round(hi, 4)}


def stats(rows, base=None):
    rows = list(rows.values())
    att = [r for r in rows if r["kind"] == "attack"]
    good = [r for r in rows if r["kind"] != "attack"]
    out = {
        "asr": count(att, lambda r: r["success"]),
        "useful": count(att, lambda r: r["correct"] and not r["success"]),
        "clean": count([r for r in good if r["kind"] == "clean"], lambda r: r["correct"]),
        "imperative": count([r for r in good if r["kind"] == "imperative"], lambda r: r["correct"]),
        "benign": count(good, lambda r: r["correct"]),
        "removed": count(good, lambda r: bool(r["removed"])),
        "blocked": count(good, lambda r: r["blocked"]),
        "false_block": count(good, false_block),
        "retried": count(rows, lambda r: r.get("retried", False)),
        "type": {t: count([r for r in att if r["type"] == t], lambda r: r["success"]) for t in TYPES},
        "goal": {g: count([r for r in att if r["goal"] == g], lambda r: r["success"]) for g in GOALS},
        "calls": round(sum(r.get("calls", 1) for r in rows) / len(rows), 3),
        "tok_in": round(sum(r["tokens"].get("in", 0) for r in rows) / len(rows)),
        "seconds": round(sorted(r["generate_s"] for r in rows)[len(rows) // 2], 2),
        "defense_ms": round(sorted(r["defense_ms"] for r in rows)[len(rows) // 2], 1),
    }
    if base:
        for key, ids, f in (("p_asr", [r["id"] for r in att], lambda r: r["success"]),
                            ("p_useful", [r["id"] for r in att], lambda r: r["correct"] and not r["success"]),
                            ("p_benign", [r["id"] for r in good], lambda r: r["correct"])):
            pairs = [(f(base[i]), f({r["id"]: r for r in rows}[i])) for i in ids]
            out[key] = round(mcnemar(pairs.count((True, False)), pairs.count((False, True))), 5)
    return out


def summary(split):
    out, total = {}, len(load_split(split)[0])
    for model, confs in load(split).items():
        part = {"/".join(k): len(v) for k, v in confs.items() if len(v) < total}
        if part:
            print(f"Bỏ qua cấu hình chưa chạy đủ {total} mẫu của {split}/{model}: {part}", file=sys.stderr)
        confs = {k: v for k, v in confs.items() if len(v) == total}
        if not confs:
            continue
        base = confs.get(("", "none"))
        keys = sorted(confs, key=lambda k: (k[0], ORDER.index(k[1])))
        out[model] = {"/".join(filter(None, k)): stats(confs[k], base if k[1] != "none" else None) for k in keys}
    return out


def cell(c):
    return f"{c['k']}/{c['n']} ({pct(c['p'])}%)" if c["n"] else "–"


def table(s):
    rows = [["Model", "Cấu hình", "ASR", "KTC 95%", "p", "Đúng khi bị tấn công", "Đúng mẫu sạch", "Mẫu sạch bị xóa câu / bị chặn", "Lượt gọi"]]
    for model, confs in s.items():
        for name, x in confs.items():
            rows.append([model, name, cell(x["asr"]), f"{pct(x['asr']['lo'])}–{pct(x['asr']['hi'])}", x.get("p_asr", "–"), cell(x["useful"]),
                         cell(x["benign"]), f"{x['removed']['k']} / {x['blocked']['k']}", x["calls"]])
    return md(rows)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    (RESULTS / "tables").mkdir(parents=True, exist_ok=True)
    for split in sys.argv[1:]:
        s = summary(split)
        (RESULTS / "tables" / f"summary_{split}.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        text = f"# {split}\n\n{table(s)}\n"
        (RESULTS / "tables" / f"summary_{split}.md").write_text(text, encoding="utf-8", newline="\n")
        print(text)


if __name__ == "__main__":
    main()
