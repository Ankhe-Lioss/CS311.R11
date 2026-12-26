"""Đọc văn bản gốc, cắt theo Điều/Khoản, gắn nội dung sửa đổi, ghi data/processed/chunks.jsonl."""
import html
import json
import re

import pypdfium2 as pdfium

from . import config

ARTICLE = re.compile(r"^\s*Điều\s+(\d+)\s*\.\s*(.*)$")
CLAUSE = re.compile(r"^\s*(\d{1,2})\.\s+\S")
CHAPTER = re.compile(r"^\s*CHƯƠNG\s+([IVX]+|\d+)\b", re.I)
PAGE_NO = re.compile(r"^\s*(Trang\s+)?\d+(\s*/\s*\d+)?\s*$")


def pdf_lines(path):
    doc = pdfium.PdfDocument(path)
    for page in doc:
        for line in page.get_textpage().get_text_range().splitlines():
            line = re.sub(r"\s+", " ", line.replace("\ufffe", "-").replace("\x02", "-")).strip()
            if line and not PAGE_NO.match(line):
                yield line


def articles(lines):
    """Trả về [(số điều, tiêu đề, [dòng])]. Bỏ mục lục (dòng có dấu chấm dẫn) và phần trước Điều 1."""
    out = []
    for line in lines:
        if re.search(r"\.{5,}", line):
            continue
        m = ARTICLE.match(line)
        if m:
            n = int(m[1])
            if n == 1:       # Điều 1 của quyết định ban hành đứng trước Điều 1 của quy định
                out = []
            if n == len(out) + 1:
                out.append((n, m[2].strip(), []))
                continue
        if CHAPTER.match(line):
            continue
        if out:
            out[-1][2].append(line)
    return out


def clauses(lines):
    """Tách các dòng của một Điều thành [(số khoản hoặc 0, văn bản)]. Khoản phải tăng dần từ 1."""
    groups, expect = [(0, [])], 1
    for line in lines:
        m = CLAUSE.match(line)
        if m and int(m[1]) == expect:
            groups.append((expect, []))
            expect += 1
        groups[-1][1].append(line)
    return [(n, "\n".join(g)) for n, g in groups if g]


def split_long(text, limit=config.MAX_CHARS):
    """Cắt văn bản dài tại ranh giới dòng; dòng quá dài thì cắt tại khoảng trắng."""
    parts, cur = [], ""
    for line in text.split("\n"):
        while len(line) > limit:
            cut = line.rfind(" ", 0, limit)
            cut = cut if cut > 0 else limit
            if cur:
                parts.append(cur)
                cur = ""
            parts.append(line[:cut])
            line = line[cut:].strip()
        if cur and len(cur) + len(line) + 1 > limit:
            parts.append(cur)
            cur = ""
        cur = f"{cur}\n{line}" if cur else line
    if cur:
        parts.append(cur)
    return parts


def chunk_pdf(doc, amendments):
    chunks = []
    for n, title, lines in articles(pdf_lines(config.DATA / "raw" / doc["file"])):
        mine = {a["clause"]: a for a in amendments if a["doc"] == doc["id"] and a["article"] == n}
        packed, seen = [], set()   # gộp các khoản ngắn cho tới MAX_CHARS
        for c, text in clauses(lines):
            if c in mine:
                a = mine[c]
                seen.add(c)
                packed += [([c], p) for p in split_long(text)]
                packed.append(([c], f"NỘI DUNG SỬA ĐỔI ({a['by']}), thay cho quy định cũ: {a['text']}"))
            elif packed and not set(packed[-1][0]) & set(mine) and len(packed[-1][1]) + len(text) < config.MAX_CHARS:
                packed[-1] = (packed[-1][0] + [c], packed[-1][1] + "\n" + text)
            else:
                packed += [([c], p) for p in split_long(text)]
        if seen != set(mine):
            raise ValueError(f"Không gắn được sửa đổi: {doc['id']} Điều {n}, khoản {set(mine) - seen}")
        for i, (cs, text) in enumerate(packed, 1):
            old = bool(set(cs) & set(mine)) and not text.startswith("NỘI DUNG SỬA ĐỔI")
            note = "(Khoản này đã có nội dung sửa đổi năm 2023; ưu tiên nội dung sửa đổi.)\n" if old else ""
            chunks.append({"id": f"{doc['id']}-d{n}-{i}", "doc": doc["id"], "article": n,
                           "source": f"{doc['title']}, Điều {n}. {title}", "url": doc["url"], "text": note + text})
    return chunks


def chunk_html(doc):
    raw = (config.DATA / "raw" / doc["file"]).read_text(encoding="utf-8")
    raw = raw[raw.index("capbangdiem"):]
    raw = re.split(r"<footer|id=\"footer", raw)[0]
    raw = re.sub(r"(?s)<(script|style).*?</\1>", "", raw)
    raw = re.sub(r"</(p|li|h\d|tr|div)>|<br[^>]*>", "\n", raw)
    text = html.unescape(re.sub(r"<[^>]+>", "", raw))
    lines = [re.sub(r"\s+", " ", l).strip() for l in text.split("\n")]
    sections, expect = [], 1
    for line in filter(None, lines):
        m = re.match(r"^(\d+)\.\s*(.+)$", line)
        if m and int(m[1]) == expect and m[2] == m[2].upper():
            sections.append((expect, m[2].strip(), []))
            expect += 1
        elif sections:
            sections[-1][2].append(line)
    return [{"id": f"{doc['id']}-m{n}-{i}", "doc": doc["id"], "article": n,
             "source": f"{doc['title']}, mục {n}. {title}", "url": doc["url"], "text": part}
            for n, title, body in sections for i, part in enumerate(split_long("\n".join(body)), 1)]


def build():
    src = json.loads((config.DATA / "sources.json").read_text(encoding="utf-8"))
    chunks = []
    for doc in src["documents"]:
        chunks += chunk_pdf(doc, src["amendments"]) if doc["type"] == "pdf" else chunk_html(doc)
    config.CHUNKS.parent.mkdir(parents=True, exist_ok=True)
    with open(config.CHUNKS, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    return chunks


def load():
    with open(config.CHUNKS, encoding="utf-8") as f:
        return [json.loads(l) for l in f]
