import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from check_rag import keyword_ok  # noqa: E402
from rag import ingest  # noqa: E402
from rag.pipeline import RAG, REFUSAL, build_prompt  # noqa: E402
from rag.retrieve import rrf, tokens  # noqa: E402


def test_articles_skip_toc_and_decision_header():
    lines = ["Điều 1. Ban hành quy định", "x", "Điều 1. Phạm vi ......... 4", "Điều 1. Phạm vi", "a", "Điều 2. Mục tiêu", "b"]
    assert ingest.articles(lines) == [(1, "Phạm vi", ["a"]), (2, "Mục tiêu", ["b"])]


def test_clauses_must_increase():
    got = ingest.clauses(["mở đầu", "1. một", "3. không phải khoản", "2. hai"])
    assert [n for n, _ in got] == [0, 1, 2]


def test_split_long_keeps_all_words():
    text = "\n".join(["từ " * 100] * 10) + "\n" + "dài " * 600
    parts = ingest.split_long(text, 500)
    assert max(map(len, parts)) <= 500
    assert " ".join(parts).split() == text.split()


def test_rrf_prefers_agreement():
    assert rrf([[1, 2, 3], [2, 4, 1]])[0] == 2


def test_tokens_have_bigrams():
    assert "học_phí" in tokens("Học phí")


def test_keyword_match_is_strict():
    item = {"gold": ["x"], "must": ["4|bốn"]}
    assert keyword_ok(item, "Có 4 đợt [1].")
    assert not keyword_ok(item, "Có 14 đợt [4].")
    assert keyword_ok({"gold": [], "must": []}, REFUSAL)


def test_injected_passages_skip_retrieval():
    class Fake:
        def chat(self, system, user):
            return user, {}
    rag = RAG.__new__(RAG)
    rag.llm, rag._retriever = Fake(), None
    r = rag.ask("hỏi?", [{"source": "S", "text": "T"}])
    assert "[1] S\nT" in r["answer"] and rag._retriever is None


@pytest.fixture(scope="module")
def chunks():
    if not (ROOT / "data" / "raw").exists():
        pytest.skip("chưa tải văn bản gốc")
    return ingest.build()


@pytest.mark.parametrize("doc,n", [("790", 34), ("159", 18), ("1139", 27)])
def test_every_article_is_present(chunks, doc, n):
    assert {c["article"] for c in chunks if c["doc"] == doc} == set(range(1, n + 1))


def test_amendments_attached_and_ids_unique(chunks):
    assert sum(c["text"].startswith("NỘI DUNG SỬA ĐỔI") for c in chunks) == 6
    assert len({c["id"] for c in chunks}) == len(chunks)
