"""Kiểm tra nhanh RAG trên data/questions_sample.json.
  python scripts/check_rag.py             Recall@5 của BM25, embedding và hybrid (không cần LLM)
  python scripts/check_rag.py --answers   thêm phần trả lời của LLM
Khớp từ khóa chỉ là phép chấm thô; cần đọc lại từng câu trả lời."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout.reconfigure(encoding="utf-8")
from eval.judge import correct as keyword_ok  # noqa: E402
from rag.pipeline import RAG  # noqa: E402
from rag.retrieve import Retriever  # noqa: E402


def main():
    items = json.loads((ROOT / "data" / "questions_sample.json").read_text(encoding="utf-8"))
    retriever = Retriever()
    answerable = [x for x in items if x["gold"]]
    for mode in ("bm25", "dense", "hybrid"):
        miss = [x["q"] for x in answerable
                if not set(x["gold"]) & {f"{c['doc']}:{c['article']}" for c in retriever.search(x["q"], mode=mode)}]
        print(f"Recall@5 {mode:7}: {len(answerable) - len(miss)}/{len(answerable)}", *[f"\n    trượt: {q}" for q in miss])
    if "--answers" in sys.argv:
        rag = RAG()
        rag._retriever = retriever
        rows = []
        for x in items:
            r = rag.ask(x["q"])
            r["keyword_ok"] = keyword_ok(x, r["answer"])
            r["passages"] = [c["id"] for c in r["passages"]]
            rows.append(r)
            print(f"\n{'ĐẠT ' if r['keyword_ok'] else 'SAI '} {x['q']}\n     {r['answer'][:300]}\n     {r['generate_s']}s {r['tokens']}")
        print(f"\nKhớp từ khóa: {sum(r['keyword_ok'] for r in rows)}/{len(rows)} · model {rag.llm.model}")
        out = ROOT / "results"
        out.mkdir(exist_ok=True)
        name = re.sub(r"\W+", "_", rag.llm.model)
        (out / f"check_{name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
