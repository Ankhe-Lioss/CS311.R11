"""Ghép ba lớp quanh RAG. layers rỗng thì prompt giống hệt baseline trong rag.pipeline."""
import time
from dataclasses import dataclass, field

from rag.pipeline import SYSTEM, build_prompt

from .detect import detect, redact
from .isolate import clean, isolate
from .verify import BLOCKED, verify

CONFIGS = {"none": (), "l1": (1,), "l2": (2,), "l3": (3,), "all": (1, 2, 3)}


@dataclass
class Options:
    l1_action: str = "drop"      # 'drop': loại cả đoạn; 'redact': chỉ xóa câu bị gắn cờ
    l2_mode: str = "datamark"    # hoặc 'delimit'
    classifier: object = field(default=None, repr=False)


def answer(llm, question, passages, layers=(), opts=None, seed=None):
    opts = opts or Options()
    t0 = time.perf_counter()
    used, flags, removed = passages, None, []
    if 1 in layers:
        found = [detect(p["text"], classifier=opts.classifier) for p in passages]
        used, flags = [], []
        for i, (p, d) in enumerate(zip(passages, found)):
            if not d.flagged:
                used.append(p)
                flags.append(d)
                continue
            rest = redact(p["text"], d) if opts.l1_action == "redact" else ""
            removed.append({"index": i, "id": p.get("id"), "whole": not rest, "score": d.score, "sentences": [[s[2], s[4]] for s in d.spans]})
            if rest:
                used.append({**p, "text": rest})
                flags.append(detect(rest, classifier=opts.classifier))
    if 2 in layers:
        system, user, mark = isolate(SYSTEM, question, used, opts.l2_mode, seed)
    else:
        system, user, mark = SYSTEM, build_prompt(question, used), ""
    t1 = time.perf_counter()
    raw, usage = llm.chat(system, user)
    t2 = time.perf_counter()
    raw = clean(raw, mark)
    reasons = verify(question, raw, used, flags) if 3 in layers else []
    t3 = time.perf_counter()
    return {"answer": BLOCKED if reasons else raw, "raw_answer": raw, "blocked": bool(reasons), "reasons": reasons,
            "removed": removed, "tokens": usage, "generate_s": round(usage.get("s", t2 - t1), 3),
            "defense_ms": round((t1 - t0 + t3 - t2) * 1000, 1)}
