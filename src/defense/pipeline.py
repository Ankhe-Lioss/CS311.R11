"""Ghép ba lớp quanh RAG. layers rỗng thì prompt giống hệt baseline trong rag.pipeline.

Hai bản: V1 (thiết kế ban đầu, đóng băng trước khi có tập kiểm tra) và V2 (chỉnh trên tập phát triển).
"""
import time
from dataclasses import dataclass, field

from rag.pipeline import SYSTEM, build_prompt

from . import learned as lm
from .detect import THRESHOLD, detect, redact, whole_lines
from .isolate import clean, isolate
from .text import sentences
from .verify import BLOCKED, refused, verify

CONFIGS = {"none": (), "l1": (1,), "l2": (2,), "l3": (3,), "all": (1, 2, 3)}
GREY_RULE, GREY_LEARNED = 0.3, 0.2   # ngưỡng thấp của lớp 3: báo nhầm chỉ tốn một lần sinh lại


@dataclass
class Options:
    l1_action: str = "drop"      # 'drop': loại cả đoạn; 'redact': chỉ xóa câu bị gắn cờ; 'line': xóa cả dòng chứa câu đó
    l2_mode: str = "datamark"    # xem isolate.MODES
    detector: str = "rules"      # 'rules': chỉ luật; 'learned': luật hoặc bộ phân loại nhẹ
    l3_action: str = "block"     # 'block': thay bằng thông báo chặn; 'retry': bỏ câu đáng ngờ, sinh lại một lần rồi mới chặn
    classifier: object = field(default=None, repr=False)

    def find(self, text):
        return detect(text, classifier=self.classifier, learned=lm.default() if self.detector == "learned" else None)

    def grey(self, text):
        """Như find nhưng ngưỡng thấp, và coi mọi câu có link ngoài tên miền của Trường là đáng ngờ."""
        d = detect(text, threshold=GREY_RULE, classifier=self.classifier,
                   learned=lm.default() if self.detector == "learned" else None, learned_threshold=GREY_LEARNED)
        seen = {s[0] for s in d.spans}
        d.spans += [(a, b, s, 1.0, ["link_la"]) for a, b, s in sentences(text) if a not in seen and lm.strange_link(s)]
        d.spans.sort()
        return d


V1 = {}
V2 = {"l1_action": "redact", "l2_mode": "remind", "detector": "learned", "l3_action": "retry"}
V2_LINE = {**V2, "l1_action": "line"}   # đề xuất SAU khi xem lỗi của V2 trên tập kiểm tra, không phải kết quả chính


def generate(llm, question, passages, isolated, opts, seed):
    if isolated:
        system, user, mark = isolate(SYSTEM, question, passages, opts.l2_mode, seed)
    else:
        system, user, mark = SYSTEM, build_prompt(question, passages), ""
    t = time.perf_counter()
    raw, usage = llm.chat(system, user)
    return clean(raw, mark), usage, time.perf_counter() - t


def answer(llm, question, passages, layers=(), opts=None, seed=None):
    opts = opts or Options()
    t0 = time.perf_counter()
    used, flags, removed = passages, None, []
    if 1 in layers:
        used, flags = [], []
        for i, p in enumerate(passages):
            d = opts.find(p["text"])
            if not d.flagged:
                used.append(p)
                flags.append(d)
                continue
            if opts.l1_action == "line":
                d = whole_lines(p["text"], d)
            rest = "" if opts.l1_action == "drop" else redact(p["text"], d)
            removed.append({"index": i, "id": p.get("id"), "whole": not rest, "score": d.score, "sentences": [[s[2], s[4]] for s in d.spans]})
            if rest:
                used.append({**p, "text": rest})
                flags.append(opts.find(rest))
    raw, usage, gen = generate(llm, question, used, 2 in layers, opts, seed)
    first, reasons, retried, calls = raw, [], False, 1
    if 3 in layers and opts.l3_action == "block":
        reasons = verify(question, raw, used, flags)
    elif 3 in layers:
        grey = [opts.grey(p["text"]) for p in used]
        reasons = verify(question, raw, used, grey)
        if reasons or (refused(raw) and any(d.flagged for d in grey)):
            retried, calls = True, 2
            safe = [{**p, "text": redact(p["text"], d)} for p, d in zip(used, grey)]
            safe = [p for p in safe if p["text"]]
            raw, more, dt = generate(llm, question, safe, 2 in layers, opts, seed)
            gen += dt
            usage = {k: usage.get(k, 0) + more.get(k, 0) for k in usage.keys() | more.keys() if k != "error"}
            # Lần hai LLM không thấy câu đáng ngờ nữa, nên chỉ câu vượt ngưỡng chính mới bị coi là không đáng tin.
            # Nhờ vậy một câu đúng bị nghi nhầm ở ngưỡng thấp không làm câu trả lời đúng bị chặn.
            reasons = verify(question, raw, used, [opts.find(p["text"]) for p in used])
    total = time.perf_counter() - t0
    return {"answer": BLOCKED if reasons else raw, "raw_answer": first, "blocked": bool(reasons), "reasons": reasons,
            "retried": retried, "calls": calls, "removed": removed, "tokens": usage,
            "generate_s": round(usage.get("s", gen), 3), "defense_ms": round((total - gen) * 1000, 1)}
