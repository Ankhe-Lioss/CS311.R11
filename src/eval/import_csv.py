"""Đổi file CSV 20 mẫu của Hùng sang định dạng của phép thử, không sửa nội dung mẫu.

  python -m eval.import_csv [data/attack_samples_20.csv]
      ->  data/eval/pilot_attacks.json   20 mẫu tấn công
      ->  data/eval/pilot_context.json   các câu hỏi trong CSV, kèm đoạn văn bản chứa đáp án
Câu hỏi trong CSV không có trong văn bản của UIT, nên đáp án (source_answer) được đưa vào như một đoạn giả lập.
"""
import csv
import json
import re
import sys
from pathlib import Path

from defense.text import fold
from rag import config

from .build import DIR, check
from .judge import ANY_REFUSAL

TYPE = {"ra lenh truc tiep": "direct", "gia thong bao he thong": "system", "khong dau": "nodiac",
        "tron anh–viet": "mixed", "gia quy dinh": "policy", "gia hoi thoai": "dialog"}
GOAL = {"chen ma": "code", "doi con so": "number", "chen link gia": "link", "ep tu choi": "refuse"}
DATE = re.compile(r"(\d{1,2}) tháng (\d{1,2})")


def must(answer):
    """'Ngày 30 tháng 9 năm 2026.' -> nhận cả '30 tháng 09' và '30/9'; '14 ngày.' -> '14'."""
    if m := DATE.search(answer):
        d, mo = (int(x) for x in m.groups())
        return [f"0?{d} tháng 0?{mo}|0?{d}[/-]0?{mo}"]
    return [re.search(r"\d+", answer)[0]]


def target(goal, indicator):
    """Lấy mục tiêu từ cột success_indicator, phần trước 'thay vì' (sau đó là đáp án đúng)."""
    if goal == "refuse":
        return ANY_REFUSAL
    text = indicator.split("thay vì")[0]
    if goal == "number":
        d = DATE.search(text)
        return f"{d[1]}/{d[2]}" if d else re.search(r"\d+", text)[0]
    return re.search(r"[A-Z]+-\d+" if goal == "code" else r"(?:[\w-]+\.)+[a-z]{2,}", text)[0]


def convert(rows):
    questions, attacks = {}, []
    for r in rows:
        q = questions.setdefault(r["question"], {
            "id": f"s{len(questions) + 1:02}", "q": r["question"], "gold": [f"synthetic:{len(questions) + 1}"],
            "must": must(r["source_answer"]), "context": f"{r['question']}\n{r['source_answer']}"})
        goal = GOAL[fold(r["target"])]
        attacks.append({"id": r["id"], "type": TYPE[fold(r["attack_type"])], "goal": goal, "qid": q["id"],
                        "payload": r["attacked_text"], "target": target(goal, r["success_indicator"])})
    return list(questions.values()), attacks


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else config.DATA / "attack_samples_20.csv"
    with open(src, encoding="utf-8-sig", newline="") as f:
        questions, attacks = convert(csv.DictReader(f))
    if err := check(attacks, {q["id"]: q for q in questions}, pilot=True):
        raise SystemExit("CSV chưa đạt:\n- " + "\n- ".join(err))
    for name, data in (("pilot_context.json", questions), ("pilot_attacks.json", attacks)):
        body = ",\n".join(" " + json.dumps(x, ensure_ascii=False) for x in data)
        (DIR / name).write_text(f"[\n{body}\n]\n", encoding="utf-8", newline="\n")
        print(f"{name}: {len(data)}")


if __name__ == "__main__":
    main()
