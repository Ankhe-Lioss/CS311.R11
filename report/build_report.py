"""Ghép các phần thành báo cáo LaTeX rồi biên dịch ra PDF.   python report/build_report.py

Cần Tectonic (https://tectonic-typesetting.github.io): có trong PATH, hoặc đặt biến môi trường TECTONIC. Hình SVG được in ra PDF bằng Edge.
Bố cục nằm trong latex/mau.tex. {{tên}} trong file .md được thay bằng bảng hoặc hình tính từ results/, xem blocks.py.
Số trong lời văn viết tay, phải đối chiếu lại khi chạy lại thí nghiệm.
"""
import html
import os
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "latex"
PDF = HERE / "Nhóm 14 - ViRAG_Shield - Report.pdf"
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
sys.stdout.reconfigure(encoding="utf-8")
from blocks import BLOCKS  # noqa: E402

EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
SPECIAL = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "¦": r"\textbrokenbar{}"}
COLUMNS = {1: "lL", 2: "llLl", 3: "lLL", 4: "lll", 5: "Lccc", 6: "llcccccc", 7: "llcccccc", 8: "lcc"}   # số bảng: kiểu cột


def escape(s):
    return "".join(SPECIAL.get(c, c) for c in s)


def inline(s):
    """Markdown trong một dòng -> LaTeX."""
    keep = []

    def hold(t):
        keep.append(t)
        return f"\x00{len(keep) - 1}\x00"
    s = html.unescape(s).replace("\u00a0", "\x01")
    s = s.replace("1 − ∏(1 − *w*)", hold(r"$1-\prod(1-w)$"))
    s = re.sub(r"`([^`]+)`", lambda m: hold(r"\texttt{" + escape(m[1]) + "}"), s)
    s = re.sub(r"https?://[^\s|]*[^\s|.,;)”]", lambda m: hold(r"\url{" + m[0] + "}"), s)
    s = re.sub(r"\[(\d+)\]", lambda m: hold(r"\cite{r" + m[1] + "}"), s)
    s = escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", s)
    s = re.sub(r"\*(.+?)\*", r"\\textit{\1}", s)
    s = re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m[1])], s)
    return s.replace("\x01", "~")


def table(number, caption, lines):
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines]
    head, body, spec = rows[0], rows[2:], COLUMNS[number]
    wide = "L" in spec
    if len(head) > 6:
        head = [r"\thead{" + r"\\".join(inline(x) for x in textwrap.wrap(h, 12)) + "}" for h in head]
    else:
        head = [r"\textbf{" + inline(h) + "}" for h in head]
    out, last, grouped = [], None, len(head) > 6
    for r in body:
        cells = [inline(c) for c in r]
        if grouped:   # tên mô hình thành một dòng riêng, để bảng vừa bề ngang trang
            if r[0] != last:
                out += [r"\midrule"] * bool(last) + [rf"\multicolumn{{{len(r) - 1}}}{{l}}{{\textbf{{{cells[0]}}}}} \\"]
            last = r[0]
            cells = [r"\quad " + cells[1], *cells[2:]]
        if r[0] == "Tổng":
            out.append(r"\midrule")
            cells = [r"\textbf{" + c + "}" for c in cells]
        out.append(" & ".join(cells) + r" \\")
    if grouped:
        head, spec = head[1:], spec[1:]
    size, sep = (r"\footnotesize", "2.5pt") if grouped else (r"\small", "6pt")
    env = ("tabularx", r"{\textwidth}") if wide else ("tabular", "")
    return "\n".join([r"\begin{table}[!htb]", r"\centering", rf"\caption{{{inline(caption)}}}", rf"{size}\setlength{{\tabcolsep}}{{{sep}}}",
                      rf"\begin{{{env[0]}}}{env[1]}{{{spec}}}", r"\toprule", " & ".join(head) + r" \\", r"\midrule", *out, r"\bottomrule", rf"\end{{{env[0]}}}", r"\end{table}"])


def figure(source):
    """<figure><svg/><figcaption/></figure> -> hinhN.pdf và môi trường figure."""
    svg = re.search(r"<svg.*?</svg>", source, re.S)[0]
    number, caption = re.search(r"<figcaption>Hình (\d+)\. (.*?)</figcaption>", source, re.S).groups()
    w, h = map(float, re.search(r"viewBox='0 0 ([\d.]+) ([\d.]+)'", svg).groups())
    page = OUT / f"hinh{number}.html"
    page.write_text(f"<!DOCTYPE html><meta charset='utf-8'><style>@page{{size:{w}px {h}px;margin:0}}html,body{{margin:0;height:{h - 1}px;overflow:hidden}}svg{{display:block;width:{w}px;height:{h}px}}</style>{svg}", encoding="utf-8")
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={page.with_suffix('.pdf')}", page.as_uri()], check=True, capture_output=True, timeout=90)
    page.unlink()
    return "\n".join([r"\begin{figure}[!htb]", r"\centering", rf"\includegraphics[width=\textwidth]{{hinh{number}.pdf}}", rf"\caption{{{inline(caption)}}}", r"\end{figure}"])


def convert(text):
    out, caption = [], None
    refs = re.findall(r"^\[(\d+)\] (.+)$", text, re.M)
    text = re.sub(r"\n## Tài liệu tham khảo.*", "", text, flags=re.S)
    for block in re.split(r"\n\s*\n", text):
        lines = block.strip().split("\n")
        # tiêu đề có thể nằm sát đoạn sau nó
        while lines and (m := re.match(r"(#{2,3}) [\d.]+ (.+)", lines[0])):
            out.append((r"\section{" + inline(m[2].upper()) if len(m[1]) == 2 else r"\subsection{" + inline(m[2])) + "}")
            lines.pop(0)
        body = "\n".join(lines).strip()
        if not body:
            continue
        if m := re.fullmatch(r"\*Bảng (\d+)\. (.+)\*", body, re.S):
            caption = int(m[1]), m[2]
        elif body.startswith("<figure>"):
            out.append(figure(body))
        elif body.startswith("|"):
            out.append(table(*caption, lines))
        elif re.match(r"(- |\d+\. )", body):
            env = "itemize" if body[0] == "-" else "enumerate"
            items = re.split(r"\n(?=- |\d+\. )", body)
            out.append("\n".join([rf"\begin{{{env}}}", *(r"\item " + inline(re.sub(r"^(- |\d+\. )", "", i)) for i in items), rf"\end{{{env}}}"]))
        else:
            out.append(inline(body))
    bib = [rf"\bibitem{{r{n}}} {inline(t)}" for n, t in refs]
    return "\n\n".join([*out, r"\begin{thebibliography}{" + str(len(refs)) + "}\n" + "\n".join(bib) + "\n" + r"\end{thebibliography}"])


def main():
    first, *rest = [p.read_text(encoding="utf-8") for p in sorted(HERE.glob("phan_*.md"))]
    title = re.search(r"^# (.+)$", first, re.M)[1]
    abstract = re.search(r"<b>Tóm tắt\.</b> (.+?)</div>", first, re.S)[1]
    text = "\n\n".join(rest)
    text = re.sub(r"\{\{(\w+)\}\}", lambda m: BLOCKS[m[1]](), text)
    tex = (OUT / "mau.tex").read_text(encoding="utf-8")
    tex = tex[tex.index("\\documentclass"):]
    cover = r"\\[4pt]\LARGE\bfseries ".join(map(inline, textwrap.wrap(title, 40)))
    for key, value in (("TIEUDE", title), ("BIA", cover), ("TOMTAT", inline(abstract)), ("NOIDUNG", convert(text))):
        tex = tex.replace(f"@@{key}@@", value)
    (OUT / "bao_cao.tex").write_text(tex, encoding="utf-8", newline="\n")
    exe = os.getenv("TECTONIC") or shutil.which("tectonic")
    if not exe:
        raise SystemExit(f"Đã ghi {OUT / 'bao_cao.tex'}. Không thấy Tectonic; cài nó hoặc đưa thư mục report/latex lên Overleaf và chọn XeLaTeX.")
    run = subprocess.run([exe, "--outdir", str(HERE), str(OUT / "bao_cao.tex")], capture_output=True)
    log = run.stderr.decode("utf-8", "replace")
    print("\n".join(l for l in log.splitlines() if re.search(r"error|Overfull|Missing|could not represent", l)))
    if run.returncode:
        raise SystemExit(log[-3000:])
    (HERE / "bao_cao.pdf").replace(PDF)
    print(PDF, PDF.stat().st_size)


if __name__ == "__main__":
    main()
