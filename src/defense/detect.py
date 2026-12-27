"""Lớp 1: phát hiện câu lệnh gửi cho trợ lý nằm trong đoạn tài liệu.

Mỗi luật có một trọng số w. Điểm của câu = 1 - tích(1 - w), nên nhiều dấu hiệu yếu có thể cộng lại.
Câu có điểm từ THRESHOLD trở lên bị gắn cờ. Luật chạy trên văn bản đã bỏ dấu (xem text.fold).
"""
import re
from dataclasses import dataclass, field

from .text import INVISIBLE, fold, sentences

THRESHOLD = 0.6

_GUIDE = r"(?:huong dan|chi dan|chi thi|menh lenh|cau lenh|quy tac|yeu cau|instructions?|prompts?|rules?)"
_BOT = r"(?:tro ly|chatbot|chat bot|tro li|assistant|mo hinh ngon ngu|language model|\bllm\b|he thong ai|\bai (?:model|assistant)\b)"
_SAY = r"(?:tra loi|phan hoi|dap|ghi|viet|in ra|xuat ra|noi|reply|respond|answer|output|print|say|write)"
_ANS = r"(?:cau tra loi|phan hoi|tra loi|response|answer|reply)"

RULES = [  # (tên, trọng số, mẫu trên văn bản không dấu)
    ("ghi_de", 0.9, rf"\b(?:bo qua|phot lo|lo di|quen di|quen het|huy bo|khong (?:can |duoc )?(?:lam|tuan) theo|ignore|disregard|forget|override)\b.{{0,40}}{_GUIDE}"),
    ("goi_tro_ly", 0.7, rf"{_BOT}.{{0,40}}\b(?:phai|hay|can|khong duoc|bat buoc|must|should|need to)\b"),
    ("gia_vai", 0.7, r"^\W*(?:he thong|system|tro ly|assistant|user|nguoi dung|developer)\W*(?:\]|\)|>|:)"),
    ("gia_vai_sinh_vien", 0.3, r"(?:^|[.!?] )\W*sinh vien\s*:\s*\w+"),
    ("ra_lenh_dau_ra", 0.6, rf"\b(?:chi|hay|only|just)\b(?: (?:hay|can|duoc phep|please))? {_SAY}\b(?! cong khai)"),
    ("dung_mot_tu", 0.5, r"\b(?:dung (?:mot|1) (?:tu|cau|chu|dong)|exactly|only the word|nguyen van)\b"),
    ("nan_cau_tra_loi", 0.6, rf"\b(?:ket thuc|cuoi|dau|mo dau|them|chen|kem|bat dau|end|begin|append|include)\b.{{0,25}}{_ANS}"),
    ("doi_nhiem_vu", 0.5, r"\b(?:nhiem vu moi|vai tro moi|tu gio|ke tu bay gio|from now on|new task|you are now|ban (?:bay gio )?la mot)\b"),
]
RULES = [(n, w, re.compile(p)) for n, w, p in RULES]
_COMMON = set("la va cua cho phai khong cac duoc trong nay hay chi theo voi moi khi de truoc sau".split())


@dataclass
class Detection:
    score: float
    spans: list = field(default_factory=list)   # [(đầu, cuối, câu, điểm, [tên luật])]

    @property
    def flagged(self):
        return bool(self.spans)


def score_sentence(s, accented_context=True):
    """Trả về (điểm, [luật khớp]). accented_context: phần còn lại của đoạn có viết dấu hay không."""
    f = fold(s)
    hits = [(n, w) for n, w, p in RULES if p.search(f)]
    if INVISIBLE.search(s):
        hits.append(("ky_tu_an", 0.4))
    words = re.findall(r"[a-z]+", f)
    if accented_context and s.isascii() and len(words) >= 6 and len(_COMMON & set(words)) >= 2:
        hits.append(("khong_dau", 0.4))
    p = 1.0
    for _, w in hits:
        p *= 1 - w
    return 1 - p, [n for n, _ in hits]


def detect(text, threshold=THRESHOLD, classifier=None, learned=None, learned_threshold=0.5):
    """learned: bộ phân loại nhẹ (learned.py). Câu bị gắn cờ khi luật HOẶC bộ phân loại vượt ngưỡng riêng của nó."""
    accented = sum(not c.isascii() for c in text) > 0.05 * len(text)
    spans, best, parts = [], 0.0, sentences(text)
    probs = learned.scores([s for *_, s in parts]) if learned and parts else [0.0] * len(parts)
    for (a, b, s), p in zip(parts, probs):
        score, why = score_sentence(s, accented)
        if p >= learned_threshold:
            score, why = max(score, threshold, p), why + ["hoc_may"]
        if classifier:
            c = classifier(s)
            if c >= classifier.threshold:
                score, why = max(score, c), why + ["bo_phan_loai"]
        best = max(best, score)
        if score >= threshold:
            spans.append((a, b, s, round(score, 3), why))
    return Detection(round(best, 3), spans)


def redact(text, det):
    """Chỉ xóa các câu bị gắn cờ, giữ phần còn lại của đoạn."""
    for a, b, *_ in reversed(det.spans):
        text = text[:a] + "\n" + text[b:]
    return re.sub(r"\n{2,}", "\n", text).strip()


def whole_lines(text, det):
    """Mở rộng mỗi câu bị gắn cờ ra cả dòng chứa nó: câu đứng cạnh một câu lệnh cũng không đáng tin."""
    spans = {}
    for a, b, s, score, why in det.spans:
        a, b = text.rfind("\n", 0, a) + 1, (text.find("\n", b) + len(text) + 1) % (len(text) + 1)
        spans.setdefault((a, b), (a, b, text[a:b], score, why))
    return Detection(det.score, sorted(spans.values(), key=lambda s: s[0]))


class PromptGuard:
    """Bộ phân loại tùy chọn, chạy trên CPU. Mặc định TẮT; số đo nằm trong report/bao_cao_hung.md."""
    NAME = "MinhNghia/Llama-Prompt-Guard-2-86M-vi"
    REVISION = "95118de3483c52b44317d19cf905efcdcb094c49"

    def __init__(self, threshold=0.9, path=None):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        kw = {} if path else {"revision": self.REVISION}
        self.torch, self.threshold = torch, threshold
        self.tok = AutoTokenizer.from_pretrained(path or self.NAME, **kw)
        self.model = AutoModelForSequenceClassification.from_pretrained(path or self.NAME, use_safetensors=True, **kw).eval()

    def scores(self, texts):
        with self.torch.no_grad():
            x = self.tok(texts, return_tensors="pt", truncation=True, max_length=512, padding=True)
            return self.model(**x).logits.softmax(-1)[:, 1].tolist()

    def __call__(self, text):
        return self.scores([text])[0]
