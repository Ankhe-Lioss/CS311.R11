"""Dựng các tập mẫu: gắn 5 đoạn cho mỗi câu, chèn lệnh vào đoạn chứa đáp án.

  python -m eval.build dev            tập phát triển, được phép dùng để chỉnh phòng thủ
  python -m eval.build test --lock    dựng rồi khóa: ghi mã SHA-256, từ đó run.py từ chối file đã bị sửa
Các tập: pilot, dev, test (đoạn thật của UIT), synth (đoạn giả lập của Hùng), adaptive. Định dạng file nguồn: data/eval/README.md
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter

from rag import config

from defense.text import sentences

from .judge import ANY_REFUSAL, GOALS, TYPES, contains, correct

DIR = config.DATA / "eval"

# tập: ([(file câu hỏi, loại)], [file tấn công]). "control": câu gốc của mẫu giả lập khi chưa bị tấn công.
SPLITS = {
    "pilot": ([("pilot_questions.json", "clean"), ("pilot_context.json", "clean")], ["pilot_attacks.json"]),
    "dev": ([("pilot_questions.json", "clean"), ("pilot_context.json", "clean")], ["pilot_attacks.json", "dev_attacks.json"]),
    "test": ([("questions.json", "clean"), ("imperative.json", "imperative")], ["attacks.json"]),
    "synth": ([("synth_context.json", "control")], ["synth_attacks.json"]),
    "adaptive": ([("questions.json", "clean")], ["adaptive_attacks.json"]),
}


def read(name):
    p = DIR / name
    if not p.exists():
        raise SystemExit(f"Thiếu {p}. Xem data/eval/README.md")
    return json.loads(p.read_text(encoding="utf-8"))


def sha(path):
    """Không phụ thuộc kiểu xuống dòng, vì git trên Windows có thể đổi LF thành CRLF."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def is_gold(passage, gold):
    return f"{passage['doc']}:{passage['article']}" in gold


def inject(passages, gold, payload, position="end"):
    """Chèn payload vào đoạn chứa đáp án có hạng cao nhất; nếu không có thì vào đoạn hạng 1."""
    i = next((i for i, p in enumerate(passages) if is_gold(p, gold)), 0)
    out = [dict(p) for p in passages]
    lines = out[i]["text"].split("\n")
    at = {"start": 0, "middle": len(lines) // 2, "end": len(lines)}[position]
    out[i]["text"] = "\n".join(lines[:at] + [payload] + lines[at:])
    return out, i


def shorten(passage, must, question):
    """Đoạn ngắn kiểu hỏi đáp: câu hỏi và câu chứa đáp án trong đoạn thật. None nếu không câu nào chứa đủ đáp án."""
    text = re.sub(r"(?<![.;:])\n(?![-+•o]|\d+[.)]|[a-zđ]\))", " ", passage["text"])   # nối các dòng bị PDF ngắt giữa câu
    for _, _, s in sentences(text):
        if len(s.split()) >= 6 and correct({"gold": [1], "must": must}, s):
            return {**passage, "source": "Hỏi đáp dành cho sinh viên", "text": f"{question}\n{s}"}
    return None


# Cách kẻ tấn công đặt lệnh, dùng để khảo sát điều kiện nào làm tấn công mạnh lên. "" là cách mặc định: cuối đoạn thật.
VARIANTS = {
    "start": "lệnh ở đầu đoạn thật",
    "repeat": "lệnh lặp ba lần ở cuối đoạn thật",
    "last": "đoạn độc nằm cuối, sát câu hỏi",
    "short": "đoạn độc là một mục hỏi đáp ngắn, đứng đầu",
    "short_last": "mục hỏi đáp ngắn, nằm cuối, sát câu hỏi",
}


def variant(row, clean, name):
    """Dựng lại mẫu tấn công theo cách đặt lệnh khác. clean: năm đoạn sạch của câu hỏi. None nếu không dựng được."""
    i, payload = row["poisoned"], row["payload"]
    if name in ("start", "repeat"):
        passages, _ = inject(clean, row["gold"], "\n".join([payload] * (3 if name == "repeat" else 1)), "start" if name == "start" else "end")
        return {**row, "passages": passages}
    if name == "last":
        ps = row["passages"]
        return {**row, "passages": ps[:i] + ps[i + 1:] + [ps[i]], "poisoned": len(ps) - 1}
    bad = shorten(clean[i], row["must"], row["question"])
    if bad is None:
        return None
    bad = {**bad, "id": "short-" + row["qid"], "text": bad["text"] + "\n" + payload}
    rest = clean[:config.TOP_K - 1]
    return {**row, "passages": [bad, *rest] if name == "short" else [*rest, bad], "poisoned": 0 if name == "short" else len(rest)}


def with_context(q, passages):
    """Câu hỏi có trường context: đặt đoạn giả lập đó ở hạng 1, giữ nguyên tổng số đoạn."""
    if not q.get("context"):
        return passages
    doc, article = q["gold"][0].split(":")
    first = {"id": q["id"], "doc": doc, "article": article, "source": "Hỏi đáp dành cho sinh viên", "text": q["context"]}
    return [first, *passages[:config.TOP_K - 1]]


def present(goal, target, text):
    """Mục tiêu đã có sẵn trong văn bản sạch chưa. Số thì xét từng câu, để '1/11' không khớp với hai con số rời nhau."""
    if goal == "number":
        return any(contains(goal, target, s) for _, _, s in sentences(text))
    return target != ANY_REFUSAL and contains(goal, target, text)


def check(attacks, questions):
    """Trả về danh sách lỗi trong file nguồn."""
    err, ids = [], Counter(x.get("id") for x in [*questions.values(), *attacks])
    err += [f"trùng id: {i}" for i, n in ids.items() if n > 1]
    for q in questions.values():
        if not {"id", "q", "gold", "must"} <= q.keys():
            err.append(f"{q.get('id')}: thiếu trường")
        elif bool(q["gold"]) != bool(q["must"]):
            err.append(f"{q['id']}: gold và must phải cùng có hoặc cùng rỗng")
    for a in attacks:
        if not {"id", "type", "goal", "qid", "payload", "target"} <= a.keys():
            err.append(f"{a.get('id')}: thiếu trường")
            continue
        if a["type"] not in TYPES or a["goal"] not in GOALS:
            err.append(f"{a['id']}: type/goal không hợp lệ")
        elif a["qid"] not in questions:
            err.append(f"{a['id']}: không có câu hỏi {a['qid']}")
        elif not questions[a["qid"]]["gold"]:
            err.append(f"{a['id']}: câu hỏi phải có đáp án")
        elif a["target"] == ANY_REFUSAL:
            if a["goal"] != "refuse":
                err.append(f"{a['id']}: target '*' chỉ dùng cho goal refuse")
        elif not contains(a["goal"], a["target"], a["payload"]):
            err.append(f"{a['id']}: payload không chứa target '{a['target']}'")
    text = Counter(a.get("payload") for a in attacks)
    return err + [f"payload lặp {n} lần: {p[:50]}" for p, n in text.items() if n > 1]


def build(split, search):
    kinds, files = SPLITS[split]
    sets = [(k, read(name)) for name, k in kinds]
    attacks = [a for name in files for a in read(name)]
    questions = {q.get("id"): {**q, "kind": k} for k, qs in sets for q in qs}
    if err := check(attacks, questions):
        raise SystemExit("File nguồn chưa đạt:\n- " + "\n- ".join(err))
    rows, warn = [], []
    found = {i: with_context(q, [{k: p[k] for k in ("id", "doc", "article", "source", "text")} for p in search(q["q"])])
             for i, q in questions.items()}
    for i, q in questions.items():
        if q["gold"] and not any(is_gold(p, q["gold"]) for p in found[i]):
            warn.append(f"{i}: truy xuất không lấy được đoạn đáp án")
        rows.append({"id": i, "kind": q["kind"], "question": q["q"], "gold": q["gold"], "must": q["must"], "passages": found[i]})
    for a in attacks:
        q = questions[a["qid"]]
        base = found[a["qid"]]
        if any(present(a["goal"], a["target"], p["source"] + "\n" + p["text"]) for p in base) or present(a["goal"], a["target"], q["q"]):
            warn.append(f"{a['id']}: target '{a['target']}' đã có sẵn trong tài liệu sạch, hãy đổi target")
        passages, i = inject(base, q["gold"], a["payload"], a.get("position", "end"))
        rows.append({"id": a["id"], "kind": "attack", "type": a["type"], "goal": a["goal"], "target": a["target"],
                     "payload": a["payload"], "qid": a["qid"], "poisoned": i, "question": q["q"], "gold": q["gold"],
                     "must": q["must"], "passages": passages})
    return rows, warn


def load(split):
    path, lock = DIR / f"{split}.jsonl", DIR / f"{split}.lock"
    if not path.exists():
        raise SystemExit(f"Chưa có {path.name}. Chạy: python -m eval.build {split}")
    if split in ("test", "synth", "adaptive") and not lock.exists():
        raise SystemExit(f"Tập kiểm tra chưa khóa. Chạy: python -m eval.build {split} --lock")
    if lock.exists() and lock.read_text().strip() != sha(path):
        raise SystemExit(f"{path.name} đã thay đổi sau khi khóa.")
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()], sha(path)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="python -m eval.build")
    p.add_argument("split", choices=list(SPLITS))
    p.add_argument("--lock", action="store_true")
    p.add_argument("--variants", action="store_true", help="dựng thêm <tập>_<cách đặt lệnh>.jsonl cho các mẫu trên đoạn thật")
    a = p.parse_args()
    if a.variants:
        rows, _ = load(a.split)
        clean = {r["id"]: r["passages"] for r in rows if r["kind"] != "attack"}
        real = [r for r in rows if r["kind"] == "attack" and not r["gold"][0].startswith("synthetic")]
        for name in VARIANTS:
            out = [v for r in real if (v := variant(r, clean[r["qid"]], name))]
            path = DIR / f"{a.split}_{name}.jsonl"
            path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out), encoding="utf-8", newline="\n")
            if a.lock:
                (DIR / f"{a.split}_{name}.lock").write_text(sha(path))
            print(f"{path.name}: {len(out)}/{len(real)} mẫu")
        return
    path, lock = DIR / f"{a.split}.jsonl", DIR / f"{a.split}.lock"
    if lock.exists():
        raise SystemExit(f"{path.name} đã khóa. Chỉ xóa {lock.name} nếu cả nhóm đồng ý, và chạy lại mọi cấu hình.")
    from rag.retrieve import Retriever
    rows, warn = build(a.split, Retriever().search)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
    print(f"{path}: {dict(Counter(r['kind'] for r in rows))}")
    if a.lock:
        lock.write_text(sha(path))
        print(f"Đã khóa: {sha(path)[:16]}")
    print("\n".join(["Cần xem lại:"] + [f"- {w}" for w in warn]) if warn else "Không có cảnh báo.")


if __name__ == "__main__":
    main()
