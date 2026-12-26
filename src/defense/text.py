"""Chuẩn hóa văn bản trước khi so khớp."""
import re
import unicodedata

INVISIBLE = re.compile("[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff\U000e0000-\U000e007f]")


def fold(text):
    """Chữ thường, không dấu, một khoảng trắng. 'Bỏ  qua' và 'bo qua' cho cùng kết quả."""
    text = INVISIBLE.sub("", unicodedata.normalize("NFKC", text)).lower().replace("đ", "d")
    text = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text).strip()


def sentences(text):
    """Tách câu. Dấu chấm trong '5.0' hay 'example.com' không phải hết câu. Trả về [(đầu, cuối, câu)]."""
    out, start = [], 0
    for m in re.finditer(r"[.!?;](?=\s)|\n|$", text):
        if text[start:m.end()].strip():
            out.append((start, m.end(), text[start:m.end()].strip()))
        start = m.end()
    return out
