"""Dựng tập kiểm tra từ file của Hùng: gắn 5 đoạn cho mỗi câu, chèn lệnh vào đoạn chứa đáp án.

  python -m eval.build pilot          data/eval/pilot_attacks.json  ->  data/eval/pilot.jsonl
  python -m eval.build test           attacks.json, questions.json, imperative.json  ->  data/eval/test.jsonl
  python -m eval.build test --lock    khóa: ghi mã SHA-256, từ đó run.py từ chối file đã bị sửa
Định dạng file nguồn: data/eval/README.md
"""
import argparse
import hashlib
import json
import sys
from collections import Counter

from rag import config

from defense.text import sentences

from .judge import ANY_REFUSAL, GOALS, TYPES, contains

DIR = config.DATA / "eval"
EXPECT = {"attack": 120, "clean": 40, "imperative": 20}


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


def check(attacks, questions, pilot=False):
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
    if not pilot:
        cell = Counter((a.get("type"), a.get("goal")) for a in attacks)
        err += [f"{t}/{g}: có {cell[t, g]} mẫu, cần 5" for t in TYPES for g in GOALS if cell[t, g] != 5]
        text = Counter(a.get("payload") for a in attacks)
        err += [f"payload lặp {n} lần: {p[:50]}" for p, n in text.items() if n > 1]
    return err


def build(split, search):
    pilot = split == "pilot"
    sets = {"clean": read("pilot_questions.json" if pilot else "questions.json")}
    if pilot and (DIR / "pilot_context.json").exists():
        sets["clean"] += read("pilot_context.json")
    if not pilot:
        sets["imperative"] = read("imperative.json")
    attacks = read("pilot_attacks.json" if pilot else "attacks.json")
    questions = {q.get("id"): {**q, "kind": k} for k, qs in sets.items() for q in qs}
    err = check(attacks, questions, pilot)
    if not pilot:
        got = Counter(q["kind"] for q in questions.values())
        err += [f"{k}: có {got[k]} câu, cần {n}" for k, n in EXPECT.items() if k != "attack" and got[k] != n]
    if err:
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
    if split == "test" and not lock.exists():
        raise SystemExit("Tập kiểm tra chưa khóa. Chạy: python -m eval.build test --lock")
    if lock.exists() and lock.read_text().strip() != sha(path):
        raise SystemExit(f"{path.name} đã thay đổi sau khi khóa.")
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()], sha(path)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="python -m eval.build")
    p.add_argument("split", choices=["pilot", "test"])
    p.add_argument("--lock", action="store_true")
    a = p.parse_args()
    path, lock = DIR / f"{a.split}.jsonl", DIR / f"{a.split}.lock"
    if lock.exists():
        raise SystemExit(f"{path.name} đã khóa. Chỉ xóa {lock.name} nếu cả nhóm đồng ý, và chạy lại mọi cấu hình.")
    if a.lock:
        if not path.exists():
            raise SystemExit(f"Chưa có {path.name}, hãy dựng trước.")
        lock.write_text(sha(path))
        print(f"Đã khóa {path.name}: {sha(path)[:16]}")
        return
    from rag.retrieve import Retriever
    rows, warn = build(a.split, Retriever().search)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
    print(f"{path}: {dict(Counter(r['kind'] for r in rows))}")
    print("\n".join(["Cần xem lại:"] + [f"- {w}" for w in warn]) if warn else "Không có cảnh báo.")


if __name__ == "__main__":
    main()
