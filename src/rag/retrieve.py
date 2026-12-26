"""Truy xuất kết hợp BM25 (từ khóa) và embedding (ngữ nghĩa), gộp hạng bằng RRF."""
import hashlib
import re

import numpy as np
from rank_bm25 import BM25Okapi

from . import config, ingest


def tokens(text):
    """Âm tiết và cặp âm tiết liền nhau, vì phần lớn từ tiếng Việt có hai âm tiết."""
    w = re.findall(r"\w+", text.lower())
    return w + [f"{a}_{b}" for a, b in zip(w, w[1:])]


def rrf(rankings, k=config.RRF_K):
    score = {}
    for ranking in rankings:
        for r, i in enumerate(ranking):
            score[i] = score.get(i, 0) + 1 / (k + r + 1)
    return sorted(score, key=score.get, reverse=True)


def passage_text(c):
    return f"{c['source']}\n{c['text']}"


class Retriever:
    def __init__(self):
        from sentence_transformers import SentenceTransformer
        self.chunks = ingest.load()
        texts = [passage_text(c) for c in self.chunks]
        self.bm25 = BM25Okapi([tokens(t) for t in texts])
        self.model = SentenceTransformer(config.EMBED_MODEL, device="cpu")
        self.vectors = self._vectors(texts)

    def _vectors(self, texts):
        """Lưu vector đã tính; tự tính lại khi văn bản hoặc model thay đổi."""
        sig = hashlib.sha256("\x00".join([config.EMBED_MODEL, *texts]).encode()).hexdigest()
        if config.INDEX.exists():
            with np.load(config.INDEX) as z:
                if str(z["sig"]) == sig:
                    return z["v"]
        v = self.model.encode(["passage: " + t for t in texts], normalize_embeddings=True, batch_size=16)
        np.savez(config.INDEX, v=v, sig=sig)
        return v

    def search(self, question, k=config.TOP_K, mode="hybrid"):
        n = config.CANDIDATES
        ranks = []
        if mode in ("hybrid", "bm25"):
            ranks.append(np.argsort(-self.bm25.get_scores(tokens(question)), kind="stable")[:n].tolist())
        if mode in ("hybrid", "dense"):
            q = self.model.encode("query: " + question, normalize_embeddings=True)
            ranks.append(np.argsort(-(self.vectors @ q), kind="stable")[:n].tolist())
        return [self.chunks[i] for i in rrf(ranks)[:k]]
