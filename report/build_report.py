"""Ghép các phần thành báo cáo HTML rồi in PDF bằng Edge.   python report/build_report.py   (cần: pip install markdown)

{{tên}} trong file .md được thay bằng bảng hoặc hình tính từ results/, xem blocks.py. Số trong lời văn viết tay, phải đối chiếu lại khi chạy lại thí nghiệm.
"""
import re
import subprocess
import sys
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
sys.stdout.reconfigure(encoding="utf-8")
from blocks import BLOCKS  # noqa: E402

EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
CSS = """
@page{size:A4;margin:19mm 18mm 18mm}
body{font:10.8pt/1.42 'Times New Roman',serif;color:#111;margin:0;text-align:justify;hyphens:none}
h1{font-size:17pt;line-height:1.25;text-align:center;margin:0 0 6pt}h2{font-size:12.8pt;margin:13pt 0 4pt}h3{font-size:11.2pt;margin:9pt 0 3pt}
h2,h3,em.cap{break-after:avoid;text-align:left}p{margin:0 0 5.5pt}ul,ol{margin:0 0 6pt;padding-left:18pt}li{margin-bottom:2pt}
.who{text-align:center;margin-bottom:9pt}.abs{margin:0 22pt 8pt;font-size:10.2pt}
table{border-collapse:collapse;width:100%;font-size:9.3pt;margin:2pt 0 9pt;break-inside:avoid;text-align:left}
th{border-top:1.2pt solid #111;border-bottom:.7pt solid #111;padding:3pt 5pt;text-align:left}td{padding:2.4pt 5pt;border-bottom:.4pt solid #ccc;vertical-align:top}
tr:last-child td{border-bottom:1.2pt solid #111}.cap{display:block;font-size:9.6pt;margin:5pt 0 3pt;text-align:left}
figure{margin:7pt 0 9pt;break-inside:avoid}figcaption{font-size:9.6pt;font-style:italic;margin-top:3pt;text-align:left}
svg{width:100%;height:auto}code{font:9.4pt Consolas,monospace}a{color:inherit;text-decoration:none}.ref{font-size:9.6pt;text-align:left}
"""


def main():
    text = "\n\n".join(p.read_text(encoding="utf-8") for p in sorted(HERE.glob("phan_*.md")))
    text = re.sub(r"\{\{(\w+)\}\}", lambda m: BLOCKS[m[1]](), text)
    if left := re.findall(r"\[(?:ĐIỀN|CẦN)[^\]]*\]", text):
        print("Còn chỗ trống:", *left, sep="\n  ")
    body = markdown.markdown(text, extensions=["tables", "md_in_html", "sane_lists"])
    body = re.sub(r"<p><em>((?:Bảng|Hình) \d+\..*?)</em></p>", r"<em class='cap'>\1</em>", body, flags=re.S)
    html = HERE / "bao_cao.html"
    html.write_text(f"<!DOCTYPE html><html lang='vi'><head><meta charset='utf-8'><title>Báo cáo CS311</title><style>{CSS}</style></head><body>{body}</body></html>", encoding="utf-8")
    pdf = HERE / "bao_cao.pdf"
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", html.as_uri()], check=True, capture_output=True, timeout=90)
    print(pdf, pdf.stat().st_size)


if __name__ == "__main__":
    main()
