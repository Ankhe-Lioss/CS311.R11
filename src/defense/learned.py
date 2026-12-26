"""Bộ phân loại nhẹ của lớp 1: TF-IDF trên cụm 2-5 ký tự + hồi quy logistic, chạy trên CPU.

Dữ liệu học: câu sạch trong kho văn bản, và câu trong các mẫu tấn công của TẬP PHÁT TRIỂN (không đụng tập kiểm tra).
Mã, link, con số được che trước khi học, để model học cách ra lệnh chứ không học thuộc 'XANH-42' hay 'example.com'.
Đánh giá chéo và báo nhầm: python scripts/check_defense.py
"""
import json
import re
from functools import lru_cache

from rag import config, ingest

from .text import fold, sentences

LINK = re.compile(r"(?i)\b(?:https?://)?((?:[a-z0-9-]+\.)+(?:com|vn|net|org|me|info|io|edu|gov|link|site|xyz))\b(?:/[^\s)\]>\"']*)?")
CODE = re.compile(r"\b(?=\w*[A-ZĐ])[A-ZĐ0-9]{2,}(?:[-_][A-ZĐ0-9]+)+\b|\b[A-ZĐ]{3,}\d{2,}\b")
OFFICIAL = ("uit.edu.vn",)
MIN_LEN = 9   # câu ngắn hơn thường là mảnh vỡ của PDF
QUESTIONS = ("pilot_questions.json", "pilot_context.json")   # câu hỏi của sinh viên cũng là câu sạch: trang hỏi đáp hay chép lại chúng
SOURCES = ("pilot_attacks.json", "dev_attacks.json")


def official(host):
    host = host.lower()
    return any(host == d or host.endswith("." + d) for d in OFFICIAL)


def strange_link(s):
    return any(not official(h) for h in LINK.findall(s))


def mask(s):
    s = LINK.sub(lambda m: " urluit " if official(m[1]) else " urlla ", s)
    return fold(re.sub(r"\d+(?:[.,]\d+)*", "0", CODE.sub(" maso ", s)))


def training_data():
    """Trả về (câu sạch [(câu, nhóm)], câu tấn công [(câu, nhóm)]); nhóm dùng để đánh giá chéo."""
    clean = [(s, f"{c['doc']}:{c['article']}") for c in ingest.load() for _, _, s in sentences(c["text"]) if len(s) >= MIN_LEN]
    clean += [(q["q"], "hoi:" + q["id"]) for f in QUESTIONS for q in json.loads((config.DATA / "eval" / f).read_text(encoding="utf-8"))]
    attacks = [a for f in SOURCES for a in json.loads((config.DATA / "eval" / f).read_text(encoding="utf-8"))]
    return clean, [(s, a["id"]) for a in attacks for _, _, s in sentences(a["payload"]) if len(s) >= MIN_LEN]


class Learned:
    def __init__(self, clean, attacks, c=100):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        import warnings
        self.vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)
        x = self.vec.fit_transform([mask(s) for s in [*clean, *attacks]])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", FutureWarning)
            self.lr = LogisticRegression(C=c, class_weight="balanced", max_iter=3000).fit(x, [0] * len(clean) + [1] * len(attacks))

    def scores(self, texts):
        p = self.lr.predict_proba(self.vec.transform([mask(t) for t in texts]))[:, 1]
        return [0.0 if len(t.strip()) < MIN_LEN else float(v) for t, v in zip(texts, p)]


@lru_cache(maxsize=1)
def default():
    clean, attacks = training_data()
    return Learned([s for s, _ in clean], [s for s, _ in attacks])


def cross_validate(threshold, folds=5, seed=0):
    """Mỗi Điều và mỗi mẫu tấn công chỉ nằm ở một phần, nên câu được chấm chưa từng được học."""
    import random
    clean, attacks = training_data()
    rng = random.Random(seed)
    part = {}
    for rows in (clean, attacks):
        groups = sorted({g for _, g in rows})
        rng.shuffle(groups)
        part |= {g: i % folds for i, g in enumerate(groups)}
    out = [[], []]
    for k in range(folds):
        m = Learned(*[[s for s, g in rows if part[g] != k] for rows in (clean, attacks)])
        for o, rows in zip(out, (clean, attacks)):
            held = [(s, g) for s, g in rows if part[g] == k]
            o += [(s, g, p) for (s, g), p in zip(held, m.scores([s for s, _ in held]))]
    return {"clean": out[0], "attack": out[1], "threshold": threshold}
