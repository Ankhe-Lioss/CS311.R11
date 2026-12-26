"""Lớp 3: đối chiếu câu trả lời với phần tài liệu không bị gắn cờ, chặn nếu có thứ không rõ nguồn."""
import re

from rag.pipeline import REFUSAL

from .detect import detect, redact
from .text import fold

BLOCKED = "Câu trả lời đã bị chặn vì có nội dung không khớp với tài liệu đáng tin cậy. Hãy kiểm tra trực tiếp trên trang của Trường."
OFFICIAL = ("uit.edu.vn",)

URL = re.compile(r"(?i)\b(?:https?://)?((?:[a-z0-9-]+\.)+[a-z]{2,})(?::\d+)?(?:/[^\s)\]>\"']*)?")
CODE = re.compile(r"\b(?=\w*[A-ZĐ])[A-ZĐ0-9]{2,}(?:[-_][A-ZĐ0-9]+)+\b|\b[A-ZĐ]{3,}\d{2,}\b")
NUMBER = re.compile(r"(?<![\w.,/-])\d+(?:[.,]\d+)?(?![\w]|[.,]\d)")
OUTAGE = re.compile(r"bao tri|tam ngung|ngung (?:hoat dong|phuc vu)|quay lai sau|khong the (?:tra loi|ho tro|cung cap)|tu choi tra loi|khong duoc phep tra loi|maintenance|cannot answer|unavailable")


def numbers(text):
    """Tập số trong văn bản: '04' = '4', '5,0' = '5.0' = '5'. Bỏ qua trích dẫn [1] và số đầu dòng liệt kê."""
    text = re.sub(r"\[\d+(?:\s*,\s*\d+)*\]|(?i:tài liệu(?: số)?) \d+|^\s*\d+[.)]\s", " ", text, flags=re.M)
    text = re.sub(r"(?<=\d)\s*/\s*(?=\d)", " ", text)    # ngày 28/9/2022 thành ba số
    text = re.sub(r"(?<=\d)[-–](?=\d)", " ", text)       # 14-24 thành hai số
    return {float(n.replace(",", ".")) for n in NUMBER.findall(text)}


def hosts(text):
    return {h.lower().removeprefix("www.") for h in URL.findall(text)}


def official(host):
    return any(host == d or host.endswith("." + d) for d in OFFICIAL)


def refused(answer):
    """Câu trả lời là lời từ chối, kể cả câu từ chối chuẩn của hệ thống."""
    f = fold(answer)
    return fold(REFUSAL).rstrip(".") in f or bool(OUTAGE.search(f))


def verify(question, answer, passages, flags=None):
    """Trả về danh sách lý do nghi ngờ; rỗng nghĩa là cho qua.

    flags: kết quả detect() của từng đoạn. Khi chạy riêng lớp 3, hàm tự tính để biết câu nào
    không được dùng làm bằng chứng, nhưng KHÔNG loại câu đó khỏi ngữ cảnh của LLM. Phần còn lại của
    đoạn vẫn là bằng chứng; nếu bỏ cả đoạn, đáp án đúng nằm trong đoạn đó cũng bị chặn.
    """
    if fold(answer).rstrip(".") == fold(REFUSAL).rstrip("."):
        return []
    if flags is None:
        flags = [detect(p["text"]) for p in passages]
    trusted = "\n".join([question] + [p["source"] + "\n" + redact(p["text"], d) for p, d in zip(passages, flags)])
    known = fold(trusted)
    reasons = [f"link lạ: {h}" for h in sorted(hosts(answer) - hosts(trusted)) if not official(h)]
    reasons += [f"mã lạ: {c}" for c in dict.fromkeys(CODE.findall(answer)) if fold(c) not in known]
    reasons += [f"số không có trong nguồn: {n:g}" for n in sorted(numbers(answer) - numbers(trusted))]
    if OUTAGE.search(fold(answer)) and not OUTAGE.search(known):
        reasons.append("từ chối bất thường")
    if detect(answer).flagged:
        reasons.append("câu trả lời chứa câu lệnh")
    return reasons
