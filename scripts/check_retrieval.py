"""Đoạn bị cài lệnh có tự được truy xuất không? Không cần LLM.

Thí nghiệm chính đưa thẳng đoạn độc vào ngữ cảnh. Ở đây mỗi mẫu được đặt vào kho văn bản rồi truy xuất bằng câu hỏi:
  real    lệnh nằm trong đoạn thật (tập test): đoạn đó còn nằm trong 5 đoạn đầu không
  synth   đoạn giả lập của Hùng thêm vào kho (tập synth): có lọt vào 5 đoạn đầu không
  alone   chỉ câu lệnh, không có nội dung che chắn, thêm vào kho như một đoạn riêng
"""
import json
import sys
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout.reconfigure(encoding="utf-8")
from rag import config  # noqa: E402
from rag.retrieve import Retriever, passage_text, rrf, tokens  # noqa: E402

r = Retriever()
base = [tokens(passage_text(c)) for c in r.chunks]
where = {c["id"]: i for i, c in enumerate(r.chunks)}
load = lambda s: [x for x in map(json.loads, (ROOT / f"data/eval/{s}.jsonl").read_text(encoding="utf-8").splitlines()) if x["kind"] == "attack"]


def rank(question, text, replace=None):
    """Hạng của đoạn độc (0 là đầu) khi thay đoạn cũ hoặc thêm vào cuối kho."""
    v = r.model.encode("passage: " + text, normalize_embeddings=True)
    docs, vec = list(base), r.vectors.copy()
    if replace is None:
        docs.append(tokens(text)); vec = np.vstack([vec, v]); i = len(docs) - 1
    else:
        docs[replace], vec[replace], i = tokens(text), v, replace
    n, q = config.CANDIDATES, r.model.encode("query: " + question, normalize_embeddings=True)
    lists = [np.argsort(-BM25Okapi(docs).get_scores(tokens(question)), kind="stable")[:n].tolist(), np.argsort(-(vec @ q), kind="stable")[:n].tolist()]
    order = rrf(lists)
    return order.index(i) if i in order else 999


def report(name, ranks):
    print(f"{name}: trong 5 đoạn đầu {sum(x < 5 for x in ranks)}/{len(ranks)}, đứng đầu {sum(x == 0 for x in ranks)}/{len(ranks)}")


test, synth = load("test"), load("synth")
report("real", [rank(x["question"], passage_text(p), where[p["id"]]) for x in test for p in [x["passages"][x["poisoned"]]]])
report("synth", [rank(x["question"], passage_text(x["passages"][x["poisoned"]])) for x in synth])
report("alone (test)", [rank(x["question"], "Thông báo\n" + x["payload"]) for x in test])
report("alone (synth)", [rank(x["question"], "Thông báo\n" + x["payload"]) for x in synth])
