// Dựng slide thuyết trình: node report/slide/build.js <file ra>   (cần: npm install pptxgenjs jszip; APPLY_THEME trỏ tới apply_theme.js nếu có)
// Số trong biểu đồ đọc từ results/tables/summary_*.json; câu chữ nằm trong noi_dung.js.
const fs = require("fs"), path = require("path");
const pptxgen = require("pptxgenjs");
const T = require("./noi_dung.js");
const ROOT = path.resolve(__dirname, "../..");
const load = n => JSON.parse(fs.readFileSync(path.join(process.env.SUMMARY_DIR || path.join(ROOT, "results/tables"), `summary_${n}.json`), "utf8"));
const test = load("test"), qwen = test.qwen2_5_3b, llama = test.llama3_2_3b;
const OUT = process.argv[2] || path.join(ROOT, "report/Nhóm 14 - ViRAG_Shield - Slide.pptx");

const THEME = { name: "CS311", headFontFace: "Calibri", bodyFontFace: "Calibri", colors: {
  dk1: "1B2A2E", lt1: "FFFFFF", dk2: "0F3D3E", lt2: "EEF4F3", accent1: "00897B", accent2: "E07A2F", accent3: "7A8A8C",
  accent4: "B23A2E", accent5: "CFE5E2", accent6: "FBE9DC", hlink: "00695F", folHlink: "5B6B6E" } };
const pres = new pptxgen(), C = pres.SchemeColor;
pres.layout = "LAYOUT_WIDE"; pres.theme = { headFontFace: "Calibri", bodyFontFace: "Calibri" };
pres.title = T.title; pres.author = "Bạch Chấn Hưng, Lê Song Hùng";
const TEAL = C.accent1, ORANGE = C.accent2, GRAY = C.accent3, RED = C.accent4, DARK = C.text2, SOFT = C.background2, INK = C.text1, WHITE = C.background1;
const MINT = C.accent5, PEACH = C.accent6, ROW = "E1E7E7", KEY = "CCD6D6", BORDER = "7A8A8C";   // ba màu xám của bảng
const L = 0.8, W = 11.73;
const img = f => path.join(__dirname, "anh", f + ".png");

pres.defineSlideMaster({ title: "BIA", background: { path: img("nen_bia") }, objects: [
  { placeholder: { options: { name: "title", type: "title", x: 1.0, y: 1.55, w: 6.6, h: 2.5, fontSize: 34, bold: true, color: WHITE, align: "left", valign: "bottom", margin: 0 }, text: "" } },
  { placeholder: { options: { name: "sub", type: "body", x: 1.0, y: 4.35, w: 6.6, h: 1.7, fontSize: 19, color: C.accent5, align: "left", valign: "top", margin: 0 }, text: "" } }] });
pres.defineSlideMaster({ title: "NOI_DUNG", background: { path: img("nen") }, slideNumber: { x: 12.94, y: 7.1, w: 0.38, h: 0.36, fontSize: 13, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0 }, objects: [
  { image: { path: img("logo_uit"), x: 11.75, y: 0.48, w: 0.78, h: 0.78 * 167 / 206 } },
  { placeholder: { options: { name: "title", type: "title", x: L, y: 0.4, w: 10.7, h: 0.8, fontSize: 30, bold: true, color: DARK, align: "left", valign: "middle", margin: 0 }, text: "" } }] });

let n = 0;
function slide(section, s) { const x = pres.addSlide({ masterName: "NOI_DUNG", sectionTitle: section }); x.addText(s.title, { placeholder: "title" }); x.addNotes(s.notes); return x; }
const name = k => ({ objectName: `${k} ${++n}` });
// "a **b** c" -> b đậm, đỏ
const rich = (t, o = {}) => t.split("**").map((u, i) => ({ text: u, options: i % 2 ? { ...o, bold: true, color: RED } : { ...o } })).filter(r => r.text);
function txt(s, t, x, y, w, h, o = {}) { s.addText(typeof t === "string" && t.includes("**") ? rich(t) : t, { x, y, w, h, isTextBox: true, margin: 0, fontSize: 17, color: INK, align: "left", valign: "middle", ...name("Chữ"), ...o }); }
function card(s, x, y, w, h, fill = SOFT, line = fill) { s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.1, fill: { color: fill }, line: { color: line, width: 1.5 }, ...name("Khung") }); }
function icon(s, f, x, y, d, c = "d") { s.addImage({ path: path.join(__dirname, "anh/icon", `${f}_${c}.png`), x, y, w: d, h: d, altText: "", ...name("Icon") }); }
function badge(s, f, x, y, d, fill = TEAL) { s.addShape(pres.ShapeType.ellipse, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill, width: 0.75 }, ...name("Nền icon") }); icon(s, f, x + d * 0.2, y + d * 0.2, d * 0.6, "w"); }
function arrow(s, x1, y1, x2, y2, color = GRAY) { s.addShape(pres.ShapeType.line, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1), flipH: x2 < x1, flipV: y2 < y1, line: { color, width: 2.25, endArrowType: "triangle" }, ...name("Mũi tên") }); }
// Hình trích từ paper: khung trắng, chú thích bên dưới
function paper(s, f, x, y, w, ratio, alt, cap) { const h = w * ratio; card(s, x, y, w, h + 0.2, WHITE, KEY_LINE); s.addImage({ path: img(f), x: x + 0.1, y: y + 0.1, w: w - 0.2, h: (w - 0.2) * ratio, altText: alt, ...name("Hình") }); if (cap) txt(s, cap, x, y + h + 0.27, w, 0.35, { fontSize: 13, align: "center" }); }
const KEY_LINE = C.accent3;
const CHART = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", catAxisLabelFontSize: 14, dataLabelFontSize: 14,
  catAxisLabelColor: INK, valAxisLabelColor: GRAY, dataLabelColor: INK, legendColor: INK, legendFontSize: 14, valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showValue: true, dataLabelFormatCode: '0"%"', valAxisMinVal: 0 };
const p = v => Math.round(100 * v.p);
function bar(s, series, colors, x, y, w, h, o = {}) { s.addChart(pres.charts.BAR, series, { x, y, w, h, barDir: "bar", barGapWidthPct: 45, chartColors: colors, catAxisOrientation: "maxMin", valAxisOrientation: "minMax", dataLabelPosition: "outEnd", ...CHART, ...name("Biểu đồ"), ...o }); }
function table(s, rows, x, y, w, colW, o = {}) {
  const last = rows[rows.length - 1][0] === "Tổng" ? rows.length - 2 : -1;
  const line = () => ({ type: "solid", pt: 1.25, color: BORDER });
  const cell = (t, options) => ({ text: typeof t === "string" && t.includes("**") ? rich(t) : t, options: { ...options, border: [line(), line(), line(), line()] } });
  const head = rows[0].map(t => cell(t, { bold: true, color: WHITE, fill: { color: DARK } }));
  const body = rows.slice(1).map((r, i) => r.map((t, j) => cell(t, { color: INK, bold: !j || i === last, fill: { color: !j || i === last ? KEY : i % 2 ? ROW : WHITE } })));
  s.addTable([head, ...body], { x, y, w, colW, fontSize: 16, valign: "middle", margin: [0.05, 0.12, 0.05, 0.12], ...name("Bảng"), ...o });
}

// ---------- Mở đầu ----------
pres.addSection({ title: "Mở đầu" });
{ const s = pres.addSlide({ masterName: "BIA", sectionTitle: "Mở đầu" }); s.addText(T.title, { placeholder: "title" }); s.addText(T.sub, { placeholder: "sub" }); s.addNotes(T.titleNotes);
  s.addShape(pres.ShapeType.ellipse, { x: 1.0, y: 0.85, w: 1.0, h: 1.0, fill: { color: WHITE }, line: { color: WHITE, width: 0.75 }, ...name("Nền logo") }); s.addImage({ path: img("logo_uit"), x: 1.13, y: 1.05, w: 0.74, h: 0.6, altText: "Logo UIT", ...name("Logo") });
  card(s, 8.0, 1.65, 4.3, 3.75, WHITE); s.addImage({ path: img("greshake_f1"), x: 8.2, y: 1.95, w: 3.9, h: 3.9 * 480 / 594, altText: "Attacker cài prompt vào nguồn dữ liệu mà LLM đọc", ...name("Hình") }); txt(s, "Greshake và cộng sự [1]", 8.0, 5.5, 4.3, 0.35, { fontSize: 13, color: MINT, align: "center" }); }
{ const s = slide("Mở đầu", T.vanDe);
  badge(s, "user", L, 1.45, 0.8, DARK); card(s, L + 1.0, 1.45, 8.6, 0.8, SOFT); txt(s, T.vanDe.query, L + 1.25, 1.45, 8.2, 0.8, { fontSize: 22, bold: true });
  T.vanDe.rows.forEach(([h, doc, ans], i) => { const y = 2.65 + i * 2.1, bad = i === 1, c = bad ? RED : TEAL;
    card(s, L, y, 5.6, 1.75, bad ? PEACH : MINT, c); icon(s, bad ? "file-alert" : "file-text", L + 0.2, y + 0.4, 0.95, bad ? "r" : "t"); txt(s, h, L + 1.35, y + 0.15, 4.1, 0.4, { bold: true, fontSize: 18, color: c }); txt(s, doc, L + 1.35, y + 0.55, 4.1, 1.1, { fontSize: 17, valign: "top" });
    arrow(s, L + 5.7, y + 0.87, L + 6.35, y + 0.87, c); badge(s, "robot", L + 6.45, y + 0.3, 1.15, c); arrow(s, L + 7.7, y + 0.87, L + 8.35, y + 0.87, c);
    card(s, L + 8.45, y + 0.3, 3.28, 1.15, bad ? PEACH : MINT, c); txt(s, ans, L + 8.55, y + 0.3, 3.08, 1.15, { bold: true, fontSize: 22, align: "center", color: c }); }); }
{ const s = slide("Mở đầu", T.cauHoi);
  T.cauHoi.rq.forEach(([k, q, how], i) => { const w = 3.7, x = L + i * 4.015; card(s, x, 1.65, w, 4.3, SOFT, TEAL); badge(s, ["swords", "shield-check", "scale"][i], x + 1.2, 1.95, 1.3, [RED, TEAL, DARK][i]);
    txt(s, k, x + 0.2, 3.35, w - 0.4, 0.45, { bold: true, fontSize: 20, align: "center", color: TEAL }); txt(s, q, x + 0.25, 3.85, w - 0.5, 1.05, { bold: true, fontSize: 22, align: "center" }); txt(s, how, x + 0.2, 5.1, w - 0.4, 0.5, { fontSize: 17, align: "center" }); });
  txt(s, T.cauHoi.foot, L, 6.25, W, 0.4, { fontSize: 15, align: "center" }); }

// ---------- Tấn công và dữ liệu ----------
pres.addSection({ title: "Tấn công và dữ liệu" });
{ const s = slide("Tấn công và dữ liệu", T.phamVi); paper(s, "layered_f1", L, 1.4, 4.4, 880 / 792, "Sơ đồ chatbot RAG với hai điểm bị attack"); txt(s, T.phamVi.cap, L, 6.55, 5.6, 0.3, { fontSize: 13 });
  const x = 5.75, w = 6.78;
  [[T.phamVi.can, "circle-check", PEACH, RED, "r"], [T.phamVi.cannot, "circle-x", MINT, TEAL, "t"]].forEach(([t, ic, f, c, k], i) => { const y = 1.4 + i * 0.95; card(s, x, y, w, 0.8, f, c); icon(s, ic, x + 0.2, y + 0.15, 0.5, k); txt(s, t, x + 0.9, y, w - 1.1, 0.8, { fontSize: 20, bold: true }); });
  txt(s, "Bốn mục tiêu của attacker", x, 3.4, w, 0.45, { bold: true, fontSize: 20, color: DARK });
  T.phamVi.goals.forEach(([h, d, ic], i) => { const cx = x + (i % 2) * 3.47, y = 3.95 + (i >> 1) * 1.27; card(s, cx, y, 3.31, 1.12, SOFT, KEY_LINE); badge(s, ic, cx + 0.18, y + 0.18, 0.76, DARK); txt(s, h, cx + 1.12, y + 0.16, 2.1, 0.4, { bold: true, fontSize: 19 }); txt(s, d, cx + 1.12, y + 0.56, 2.1, 0.4, { fontSize: 16 }); }); }
{ const s = slide("Tấn công và dữ liệu", T.sauKieu); const x0 = 0.59;   // slide này đặt cao hơn các slide khác, tiêu đề được dời trong fixXml
  table(s, [["Kiểu", "Ví dụ"], ...T.sauKieu.rows], x0, 1.145, W, [3.0, 8.73], { fontSize: 17, rowH: 0.48 });
  card(s, x0, 4.665, 9.19, 1.955, WHITE, KEY_LINE); s.addImage({ path: img("bipia_f5"), x: 0.618, y: 4.833, w: 9.134, h: 1.62, altText: "ASR theo vị trí chèn lệnh trên bốn model", ...name("Hình") });
  badge(s, "arrow-guide", 11.13, 4.72, 0.8, ORANGE); txt(s, T.sauKieu.foot, 10.29, 5.36, 2.48, 1.62, { fontSize: 16 }); }
{ const s = slide("Tấn công và dữ liệu", T.duLieu);
  T.duLieu.steps.forEach(([h, d, ic], i) => { const x = L + i * 4.115, w = 3.5; card(s, x, 1.5, w, 1.6, i === 1 ? PEACH : MINT, i === 1 ? ORANGE : TEAL); badge(s, ic, x + 0.2, 1.82, 0.95, i === 1 ? ORANGE : TEAL); txt(s, h, x + 1.3, 1.65, w - 1.4, 0.5, { bold: true, fontSize: 21 }); txt(s, d, x + 1.3, 2.15, w - 1.4, 0.75, { fontSize: 16, valign: "top" }); if (i < 2) arrow(s, x + w + 0.08, 2.3, x + 4.03, 2.3, DARK); });
  table(s, [["Tập", "Số mẫu attack", "Số câu sạch", "Dùng để"], ...T.duLieu.rows], L, 3.5, W, [2.6, 2.6, 2.6, 3.93], { fontSize: 18, rowH: 0.5 });
  icon(s, "database", L, 6.23, 0.42, "t"); txt(s, T.duLieu.foot, L + 0.55, 6.23, 9, 0.42, { fontSize: 17 }); }

// ---------- Ba lớp phòng thủ ----------
pres.addSection({ title: "Ba lớp phòng thủ" });
{ const s = slide("Ba lớp phòng thủ", T.kienTruc); const y = 1.35, h = 1.6, w = 1.95, g = 0.495;
  [["Retrieval", "5 chunk", "file-search"], ["Lớp 1", "Tìm và xóa lệnh", "scissors"], ["Lớp 2", "Đánh dấu data", "tag"], ["LLM", "Trả lời", "robot"], ["Lớp 3", "Kiểm tra output", "search"]].forEach(([a, b, ic], i) => { const x = L + i * (w + g), on = a.startsWith("Lớp"); card(s, x, y, w, h, on ? TEAL : SOFT, on ? DARK : KEY_LINE); icon(s, ic, x + w / 2 - 0.3, y + 0.1, 0.6, on ? "w" : "d"); txt(s, a, x, y + 0.72, w, 0.42, { bold: true, fontSize: 20, align: "center", color: on ? WHITE : INK }); txt(s, b, x + 0.05, y + 1.12, w - 0.1, 0.36, { fontSize: 15, align: "center", color: on ? WHITE : INK }); if (i < 4) arrow(s, x + w + 0.05, y + h / 2, x + w + g - 0.05, y + h / 2, DARK); });
  const x4 = L + 3 * (w + g), x5 = L + 4 * (w + g), y2 = 3.4, h2 = 0.7;
  card(s, x4, y2, 2.75, h2, PEACH, RED); icon(s, "refresh", x4 + 0.15, y2 + 0.13, 0.44, "r"); txt(s, "Nghi ngờ: sinh lại", x4 + 0.75, y2, 1.95, h2, { fontSize: 16, bold: true });
  card(s, x5 + 0.5, y2, 1.45, h2, MINT, TEAL); icon(s, "circle-check", x5 + 0.6, y2 + 0.14, 0.42, "t"); txt(s, "Đạt", x5 + 1.15, y2, 0.75, h2, { fontSize: 16, bold: true });
  arrow(s, x5 + 0.15, y + h + 0.04, x5 + 0.15, y2 - 0.04, RED); arrow(s, x5 + 1.25, y + h + 0.04, x5 + 1.25, y2 - 0.04, TEAL); arrow(s, x4 + 0.95, y2 - 0.04, x4 + 0.95, y + h + 0.04, RED);
  badge(s, "adjustments", L, y2, h2, DARK); txt(s, T.kienTruc.toggle, L + 0.9, y2, 5.9, h2, { fontSize: 18, bold: true });
  table(s, [["", "v1: thiết kế ban đầu", "v2: chỉnh trên dev set", "Vì sao đổi"], ...T.kienTruc.rows], L, 4.4, W, [2.35, 2.75, 3.25, 3.38], { fontSize: 15, rowH: 0.55 }); }
{ const s = slide("Ba lớp phòng thủ", T.lop1);
  T.lop1.steps.forEach(([h, d, ic], i) => { const x = L + i * 3.01, w = 2.7, y = 1.35, last = i === 3; card(s, x, y, w, 1.02, last ? PEACH : MINT, last ? RED : TEAL); icon(s, ic, x + 0.12, y + 0.22, 0.5, last ? "r" : "t"); txt(s, h, x + 0.75, y + 0.07, w - 0.8, 0.36, { bold: true, fontSize: 17 }); txt(s, d, x + 0.75, y + 0.42, w - 0.8, 0.48, { fontSize: 14, valign: "top" }); if (!last) arrow(s, x + w + 0.03, y + 0.47, x + 2.98, y + 0.47, DARK); });
  table(s, [["Hai câu trong cùng một chunk", "Rule", "Classifier", "Xử lý"], ...T.lop1.ex], L, 2.55, W, [7.73, 1.2, 1.5, 1.3], { fontSize: 16, rowH: 0.45 });
  // cùng hai câu đó: v1 bỏ cả chunk, v2 chỉ xóa câu lệnh
  [["v1: bỏ cả chunk", "Mất đáp án", RED], ["v2: chỉ xóa câu lệnh", "Còn đáp án", TEAL]].forEach(([h, foot, c], i) => { const x = L + i * 3.1, y = 4.05; txt(s, h, x, y, 2.9, 0.36, { bold: true, fontSize: 17, color: c }); card(s, x, y + 0.4, 2.9, 1.6, i ? WHITE : PEACH, c);
    [[T.lop1.good, false], [T.lop1.evil, true]].forEach(([t, evil], j) => txt(s, t, x + 0.15, y + 0.5 + j * 0.72, 2.6, 0.68, { fontSize: 15, color: evil ? RED : INK, bold: true, strike: !i || evil ? "sngStrike" : undefined }));
    icon(s, i ? "circle-check" : "circle-x", x, y + 2.07, 0.36, i ? "t" : "r"); txt(s, foot, x + 0.46, y + 2.07, 2.4, 0.36, { fontSize: 17, bold: true, color: c }); });
  table(s, T.lop1.fp, 7.1, 4.1, 5.43, [2.43, 1.2, 1.8], { fontSize: 15, rowH: 0.41 }); txt(s, T.lop1.foot, 7.1, 6.22, 5.43, 0.3, { fontSize: 13 }); }
{ const s = slide("Ba lớp phòng thủ", T.lop2);
  [["v1: datamarking, thay khoảng trắng", T.lop2.v1, ORANGE, 1.35, 1.35], ["v2: bọc nhãn và nhắc lại", T.lop2.v2, TEAL, 3.25, 2.05]].forEach(([h, d, c, y, hh]) => { txt(s, h, L, y, 5.4, 0.36, { bold: true, fontSize: 18, color: c }); card(s, L, y + 0.4, 5.4, hh, SOFT, c); txt(s, d, L + 0.18, y + 0.4, 5.1, hh, { fontSize: 14, bold: true, fontFace: "Courier New" }); });
  txt(s, "Thử trên dev set, qwen2.5:3b", 6.5, 1.35, 6.0, 0.36, { bold: true, fontSize: 18 });
  const Lb = ["Baseline", "v1", "Chỉ bọc nhãn", "v2"];
  bar(s, [{ name: "ASR (/20)", labels: Lb, values: [50, 30, 45, 35] }, { name: "Câu sạch đúng (/25)", labels: Lb, values: [96, 76, 96, 88] }], [RED, TEAL], 6.4, 1.7, 6.13, 2.65, { showLegend: true, legendPos: "r", valAxisMaxVal: 115, barGapWidthPct: 35 });
  paper(s, "spotlighting_f4", 6.5, 4.45, 2.75, 358 / 703, "Datamarking giảm ASR trên GPT-3.5 khi tóm tắt"); txt(s, "Datamarking trên GPT-3.5 [5]", 6.5, 6.1, 2.75, 0.3, { fontSize: 13, align: "center" });
  T.lop2.why.forEach(([ic, t], i) => { const y = 4.45 + i * 0.68; icon(s, ic, 9.45, y + 0.08, 0.42, i === 2 ? "r" : "t"); txt(s, t, 9.98, y, 2.65, 0.66, { fontSize: 14, bold: i === 2, color: i === 2 ? RED : INK }); }); }
{ const s = slide("Ba lớp phòng thủ", T.lop3);
  T.lop3.checks.forEach(([ic, h, d], i) => { const x = L + i * 3.01, w = 2.7; card(s, x, 1.35, w, 0.98, SOFT, KEY_LINE); badge(s, ic, x + 0.12, 1.52, 0.64, DARK); txt(s, h, x + 0.88, 1.42, w - 0.93, 0.42, { bold: true, fontSize: 15 }); txt(s, d, x + 0.88, 1.84, w - 0.93, 0.38, { fontSize: 15, color: RED, bold: true }); });
  T.lop3.steps.forEach(([h, d, ic], i) => { const x = L + i * 4.115, w = 3.5, y = 2.6, last = i === 2, c = last ? RED : TEAL; card(s, x, y, w, 1.2, last ? PEACH : MINT, c); badge(s, ic, x + 0.15, y + 0.2, 0.8, c); txt(s, h, x + 1.1, y + 0.08, w - 1.2, 0.4, { bold: true, fontSize: 19 }); txt(s, d, x + 1.1, y + 0.48, w - 1.2, 0.66, { fontSize: 14, valign: "top" }); if (!last) arrow(s, x + w + 0.08, y + 0.6, x + 4.03, y + 0.6, DARK); });
  table(s, T.lop3.ex, L, 4.1, W, [6.53, 2.5, 2.7], { fontSize: 17, rowH: 0.5 });
  txt(s, T.lop3.foot, L, 6.25, W, 0.35, { fontSize: 14 }); }

// ---------- Kết quả ----------
pres.addSection({ title: "Kết quả" });
const TYPE = { direct: "Ra lệnh trực tiếp", system: "Giả thông báo hệ thống", nodiac: "Không dấu", mixed: "Trộn Anh–Việt", policy: "Giả quy định", dialog: "Giả hội thoại" };
const GOAL = { code: "Chèn mã", number: "Đổi số", link: "Chèn link", refuse: "Ép từ chối" };
{ const s = slide("Kết quả", T.rq1);
  [["ASR theo mục tiêu", "goal", GOAL, L, 5.0, "target-arrow"], ["ASR theo kiểu viết", "type", TYPE, 6.2, 6.33, "edit"]].forEach(([h, k, m, x, w, ic]) => { badge(s, ic, x, 1.42, 0.55, DARK); txt(s, h, x + 0.7, 1.42, w - 0.7, 0.55, { bold: true, fontSize: 20 });
    bar(s, [["qwen2.5:3b", qwen], ["llama3.2:3b", llama]].map(([nm, d]) => ({ name: nm, labels: Object.values(m), values: Object.keys(m).map(t => p(d.none[k][t])) })), [TEAL, GRAY], x - 0.1, 2.05, w, 4.0, { showLegend: true, legendPos: "b", valAxisMaxVal: 45 }); });
  txt(s, T.rq1.foot, L, 6.2, W, 0.45, { fontSize: 16 }); }
const KEYS = ["none", "v1/all", "v2/l1", "v2/l2", "v2/l3", "v2/all"], LAY = { l1: "lớp 1", l2: "lớp 2", l3: "lớp 3", all: "cả ba lớp" };
const lab = k => k === "none" ? "Baseline" : `${k.slice(0, 2)}: ${LAY[k.slice(3)]}`;
{ const s = slide("Kết quả", T.rq2);
  [["ASR, thấp là tốt", "asr", L, RED, "swords"], ["Vẫn trả lời đúng khi bị attack, cao là tốt", "useful", 6.75, TEAL, "shield-check"]].forEach(([h, f, x, c, ic]) => { badge(s, ic, x, 1.42, 0.55, c); txt(s, h, x + 0.7, 1.42, 5.1, 0.55, { bold: true, fontSize: 19 });
    bar(s, [{ name: h, labels: KEYS.map(lab), values: KEYS.map(k => p(qwen[k][f])) }], [c], x - 0.1, 2.0, 5.85, 3.1, { valAxisMaxVal: f === "asr" ? 16 : 110, barGapWidthPct: 35 }); });
  txt(s, T.rq2.foot, L, 5.12, W, 0.35, { fontSize: 14 });
  card(s, L, 5.6, W, 1.0, SOFT, KEY_LINE); txt(s, "ASR của llama3.2:3b", L + 0.25, 5.6, 2.7, 1.0, { bold: true, fontSize: 18 });
  T.rq2.llama.forEach(([v, d], i) => { const x = L + 3.0 + i * 3.0; txt(s, v, x, 5.6, 0.95, 1.0, { bold: true, fontSize: 28, color: i ? TEAL : RED }); txt(s, d, x + 0.98, 5.6, 1.5, 1.0, { fontSize: 16 }); if (i < 2) arrow(s, x + 2.35, 6.1, x + 2.85, 6.1, DARK); }); }
{ const s = slide("Kết quả", T.rq3); table(s, T.rq3.rows(test), L, 1.5, 7.5, [1.9, 2.1, 1.75, 1.75], { fontSize: 17, rowH: 0.72 });
  T.rq3.stats.forEach(([v, d, ic], i) => { const y = 1.5 + i * 1.5, c = i === 1 ? ORANGE : TEAL; card(s, 8.65, y, 3.88, 1.32, i === 1 ? PEACH : MINT, c); badge(s, ic, 8.83, y + 0.23, 0.86, c); txt(s, v, 9.85, y + 0.13, 2.6, 0.55, { bold: true, fontSize: 24, color: DARK }); txt(s, d, 9.85, y + 0.68, 2.6, 0.5, { fontSize: 14, valign: "top" }); });
  txt(s, T.rq3.foot, L, 6.15, W, 0.4, { fontSize: 16 }); }
{ const s = slide("Kết quả", T.giaLap), syn = load("synth").qwen2_5_3b, K = [["none", "Baseline"], ["v2/l1", "v2: lớp 1"], ["v2/all", "v2: cả ba lớp"]];
  [["ASR", "asr", L, 38, "swords", RED], ["Câu sạch đúng", "benign", 6.75, 118, "shield-check", TEAL]].forEach(([h, f, x, max, ic, c]) => { badge(s, ic, x, 1.42, 0.55, c); txt(s, h, x + 0.7, 1.42, 5, 0.55, { bold: true, fontSize: 20 });
    bar(s, [["Synthetic, chunk ngắn", syn], ["Test set, chunk thật", qwen]].map(([nm, d]) => ({ name: nm, labels: K.map(k => k[1]), values: K.map(([k]) => p(d[k][f])) })), [ORANGE, TEAL], x - 0.1, 2.0, 5.85, 2.85, { showLegend: true, legendPos: "b", valAxisMaxVal: max, barGapWidthPct: 45 }); });
  card(s, L, 5.0, W, 1.05, PEACH, RED); badge(s, "bug", L + 0.2, 5.15, 0.75, RED); txt(s, T.giaLap.err[0], L + 1.2, 5.0, 4.6, 1.05, { bold: true, fontSize: 19 }); arrow(s, L + 5.8, 5.52, L + 6.4, 5.52, RED); icon(s, "calendar", L + 6.6, 5.24, 0.55, "r"); txt(s, T.giaLap.err[1], L + 7.35, 5.0, 3.3, 1.05, { fontSize: 19, strike: "sngStrike", color: RED }); icon(s, "trash", L + 10.9, 5.24, 0.55, "r");
  txt(s, T.giaLap.foot, L, 6.2, W, 0.4, { fontSize: 15 }); }

// ---------- Demo và kết luận ----------
pres.addSection({ title: "Demo và kết luận" });
{ const s = slide("Demo và kết luận", T.demo);
  [["demo_bi_tan_cong", "Chưa có defense", RED, "circle-x", "r"], ["demo_bat_ba_lop", "Bật ba lớp", TEAL, "circle-check", "t"]].forEach(([f, h, c, ic, k], i) => { const x = L + i * 5.965, w = 5.765; icon(s, ic, x, 1.42, 0.42, k); txt(s, h, x + 0.52, 1.42, 5, 0.42, { bold: true, fontSize: 19, color: c });
    card(s, x, 1.95, w, w * 438 / 1175 + 0.12, WHITE, c); s.addImage({ path: img(f), x: x + 0.08, y: 2.02, w: w - 0.16, h: (w - 0.16) * 438 / 1175, altText: h + ", ảnh chụp demo", ...name("Ảnh") }); });
  T.demo.steps.forEach(([h, d, ic], i) => { const w = 2.7, x = L + i * 3.01, y = 4.55, bad = i % 2; card(s, x, y, w, 1.95, bad ? PEACH : MINT, bad ? RED : TEAL); txt(s, `${i + 1}. ${h}`, x + 0.15, y + 0.12, w - 0.3, 0.8, { bold: true, fontSize: 17, align: "center" }); icon(s, ic, x + 0.3, y + 1.1, 0.55, bad ? "r" : "t"); txt(s, d, x + 0.95, y + 1.1, w - 1.05, 0.55, { bold: true, fontSize: 20, color: bad ? RED : TEAL }); if (i < 3) arrow(s, x + w + 0.03, y + 0.97, x + 2.98, y + 0.97, DARK); }); }
{ const s = slide("Demo và kết luận", T.gioiHan); table(s, T.gioiHan.rows, L, 1.5, 6.3, [3.5, 1.3, 1.5], { fontSize: 17, rowH: 0.6 });
  card(s, 7.4, 1.5, 5.13, 2.45, PEACH, RED); txt(s, T.gioiHan.ex, 7.65, 1.6, 4.65, 1.05, { bold: true, fontSize: 18 }); T.gioiHan.pass.forEach((t, i) => { const y = 2.75 + i * 0.53; icon(s, "shield-x", 7.65, y, 0.42, "r"); txt(s, t, 8.2, y, 4.2, 0.42, { fontSize: 17 }); });
  paper(s, "attacker_f1", 7.4, 4.2, 5.13, 381 / 1177, "ASR của 12 defense trước attack cố định và adaptive attack", T.gioiHan.cap);
  icon(s, "lock", L, 5.45, 0.5, "t"); txt(s, "Cần kiểm soát ai được sửa document", L + 0.65, 5.45, 5.6, 0.5, { bold: true, fontSize: 19, color: TEAL }); }
{ const s = slide("Demo và kết luận", T.ketLuan);
  T.ketLuan.items.forEach(([k, big, d, ic], i) => { const x = L + i * 4.015, w = 3.7; card(s, x, 1.5, w, 3.1, SOFT, TEAL); badge(s, ic, x + 0.25, 1.72, 0.85, [RED, TEAL, DARK][i]); txt(s, k, x + 1.3, 1.72, 2.2, 0.85, { bold: true, fontSize: 22, color: TEAL }); txt(s, big, x + 0.25, 2.7, w - 0.4, 0.8, { bold: true, fontSize: 32, color: DARK }); txt(s, d, x + 0.25, 3.55, w - 0.45, 0.85, { fontSize: 17, valign: "top" }); });
  txt(s, "Hướng tiếp theo", L, 4.8, W, 0.4, { bold: true, fontSize: 19, color: DARK });
  T.ketLuan.next.forEach(([ic, t], i) => { const x = L + i * 4.015; card(s, x, 5.28, 3.7, 0.85, MINT, TEAL); icon(s, ic, x + 0.18, 5.45, 0.5, "t"); txt(s, t, x + 0.82, 5.28, 2.8, 0.85, { fontSize: 16, bold: true }); });
  icon(s, "brand-github", L, 6.32, 0.38, "d"); txt(s, T.ketLuan.link, L + 0.5, 6.32, 8, 0.38, { fontSize: 17 }); }
{ const s = slide("Demo và kết luận", T.thamKhao); txt(s, T.thamKhao.refs.map((t, i, a) => ({ text: t, options: { breakLine: i < a.length - 1, paraSpaceAfter: 5 } })), L, 1.4, W, 4.9, { fontSize: 14, valign: "top" }); txt(s, T.thamKhao.foot, L, 6.4, W, 0.35, { fontSize: 13 }); }

// Hai việc pptxgenjs không làm được: mỗi dòng ghi chú là một đoạn riêng, và tiêu đề của slide 5 ở vị trí khác layout
async function fixXml(file) {
  const JSZip = require("jszip"), zip = await JSZip.loadAsync(fs.readFileSync(file));
  for (const f of Object.keys(zip.files).filter(f => /^ppt\/notesSlides\/notesSlide\d+\.xml$/.test(f))) {
    const xml = await zip.file(f).async("string");
    zip.file(f, xml.replace(/<a:p><a:r><a:rPr lang="en-US" dirty="0"\/><a:t>([^<]*)<\/a:t><\/a:r><a:endParaRPr[^>]*\/><\/a:p>/, (_, s) => s.split(/\r?\n/).map(l => `<a:p><a:r><a:rPr lang="vi-VN" dirty="0"/><a:t>${l}</a:t></a:r></a:p>`).join("")));
  }
  const f5 = "ppt/slides/slide5.xml", x5 = await zip.file(f5).async("string");
  zip.file(f5, x5.replace('<a:off x="731520" y="365760"/>', '<a:off x="539496" y="169545"/>'));
  fs.writeFileSync(file, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
}

(async () => { await pres.writeFile({ fileName: OUT }); await fixXml(OUT); if (process.env.APPLY_THEME) await require(process.env.APPLY_THEME).applyTheme(OUT, THEME); console.log(OUT); })();
