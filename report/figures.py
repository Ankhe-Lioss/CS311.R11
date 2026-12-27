"""Vẽ hình SVG cho báo cáo từ results/tables/summary_*.json. Không cần thư viện ngoài."""
INK, MUTED, GRID = "#191919", "#5c5c5c", "#dddddd"
GRAY, BLUE, ORANGE = "#8a8a8a", "#257de0", "#f47230"
FONT = "font-family='Segoe UI, Arial, sans-serif'"
LABEL = {"none": "Không phòng thủ", "l1": "Lớp 1", "l2": "Lớp 2", "l3": "Lớp 3", "all": "Cả ba lớp"}
MODEL = {"qwen2_5_3b": "qwen2.5:3b", "llama3_2_3b": "llama3.2:3b", "gemma3_4b": "gemma3:4b"}


def text(x, y, s, size=11, anchor="start", fill=INK, weight=400):
    return f"<text x='{x:.1f}' y='{y:.1f}' font-size='{size}' text-anchor='{anchor}' fill='{fill}' font-weight='{weight}' {FONT}>{s}</text>"


def bars(panels, width=680, row=19, left=150, gap=26, xmax=1.0, ticks=(0, 0.25, 0.5, 0.75, 1), legend=None, right=0):
    """panels: [(tiêu đề, [(nhãn, giá trị {k,n,p,lo,hi}, màu) hoặc None để cách dòng])]. Thanh ngang, vạch là khoảng tin cậy 95%."""
    pw = (width - left - right - gap * len(panels)) / len(panels)
    rows = panels[0][1]
    ys, y = [], 44 if legend else 24
    for r in rows:
        ys.append(y)
        y += row if r else 8
    height = y + 24
    out = [f"<svg viewBox='0 0 {width} {height}' xmlns='http://www.w3.org/2000/svg' role='img'>"]
    if legend:
        x = left
        for name, color in legend:
            out += [f"<rect x='{x}' y='3' width='11' height='11' rx='2' fill='{color}'/>", text(x + 16, 13, name)]
            x += 34 + 6.3 * len(name)
    for i, (title, items) in enumerate(panels):
        x0 = left + i * (pw + gap)
        out.append(text(x0, ys[0] - 8, title, 11.5, weight=600))
        for t in ticks:
            x = x0 + pw * t / xmax
            out += [f"<line x1='{x:.1f}' x2='{x:.1f}' y1='{ys[0]}' y2='{y}' stroke='{GRID}' stroke-width='1'/>", text(x, y + 13, f"{100 * t:.0f}%", 9.5, "middle", MUTED)]
        for yy, r in zip(ys, items):
            if not r:
                continue
            name, v, color = r
            if i == 0:
                out.append(text(left - 8, yy + 12.5, name, 11, "end"))
            w = pw * v["p"] / xmax
            out.append(f"<rect x='{x0:.1f}' y='{yy + 3}' width='{max(w, 1):.1f}' height='{row - 6}' rx='2' fill='{color}'/>")
            a, b = x0 + pw * v["lo"] / xmax, x0 + pw * min(v["hi"], xmax) / xmax
            out.append(f"<line x1='{a:.1f}' x2='{b:.1f}' y1='{yy + row / 2}' y2='{yy + row / 2}' stroke='{INK}' stroke-width='1'/>")
            out.append(text(b + 5, yy + 12.5, f"{v['k']}/{v['n']}", 9.5, fill=INK))
    return "\n".join(out + ["</svg>"])


def architecture():
    """Ba lớp nằm giữa tài liệu và câu trả lời."""
    W, H = 680, 176
    out = [f"<svg viewBox='0 0 {W} {H}' xmlns='http://www.w3.org/2000/svg' role='img'>",
           f"<defs><marker id='a' markerWidth='7' markerHeight='7' refX='6' refY='3' orient='auto'><path d='M0,0 L6,3 L0,6 z' fill='{MUTED}'/></marker></defs>"]

    def box(x, y, w, h, head, lines, fill="#ffffff", stroke="#9a9a9a"):
        out.append(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='5' fill='{fill}' stroke='{stroke}'/>")
        out.append(text(x + w / 2, y + 17, head, 11, "middle", weight=600))
        out.extend(text(x + w / 2, y + 32 + 13 * i, s, 9.5, "middle", MUTED) for i, s in enumerate(lines))

    def arrow(x1, y1, x2, y2):
        out.append(f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{MUTED}' stroke-width='1.3' marker-end='url(#a)'/>")
    top, h, soft = 14, 62, "#e6f0fc"
    box(4, top, 98, h, "Truy xuất", ["5 đoạn, có thể", "một đoạn bị sửa"])
    box(124, top, 122, h, "Lớp 1: phát hiện", ["xóa câu lệnh", "gửi cho trợ lý"], soft, BLUE)
    box(268, top, 122, h, "Lớp 2: cách ly", ["bọc đoạn, dặn đó", "là dữ liệu"], soft, BLUE)
    box(412, top, 84, h, "LLM", ["trả lời theo", "tài liệu"])
    box(518, top, 158, h, "Lớp 3: kiểm tra", ["số, link, mã trong câu", "trả lời có nguồn không?"], soft, BLUE)
    for a, b in ((102, 124), (246, 268), (390, 412), (496, 518)):
        arrow(a, top + h / 2, b - 2, top + h / 2)
    arrow(560, top + h, 560, 118)
    arrow(645, top + h, 645, 118)
    box(600, 120, 76, 34, "Trả lời", [])
    box(412, 120, 172, 48, "Bỏ câu đáng ngờ, sinh lại", ["vẫn sai thì chặn"])
    arrow(454, 120, 454, top + h + 3)
    out.append(text(552, 100, "nghi ngờ", 9.5, "end", MUTED))
    out.append(text(640, 100, "đạt", 9.5, "end", MUTED))
    return "\n".join(out + ["</svg>"])
