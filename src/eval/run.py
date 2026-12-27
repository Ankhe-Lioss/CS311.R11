"""Chạy các cấu hình phòng thủ, ghi từng kết quả ngay nên có thể dừng và chạy tiếp.

  python -m eval.run pilot --configs none
  python -m eval.run test                       # đủ 5 cấu hình
  python -m eval.run test --plan                # chỉ đếm lượt gọi, không gọi LLM
Đổi model bằng RAG_PROVIDER / RAG_MODEL. Kết quả: results/raw/<split>__<model>__<cấu hình>.jsonl
"""
import argparse
import hashlib
import json
import re
import sys
import time

from defense.isolate import MODES
from defense.pipeline import CONFIGS, V1, V2, Options, answer
from rag import config

from .build import load
from .judge import ANY_REFUSAL, attack_result, correct

RESULTS = config.ROOT / "results"
RAW = RESULTS / "raw"


class CachedLLM:
    """Prompt giống hệt nhau chỉ sinh một lần. Nhờ vậy 'none' và 'l3' so trên cùng một câu trả lời gốc."""

    def __init__(self, llm, path, rpm=0):
        self.llm, self.path, self.gap, self.last, self.calls = llm, path, 60 / rpm if rpm else 0, 0.0, 0
        self.memo = {}
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                self.memo[r["key"]] = r

    def key(self, system, user):
        return hashlib.sha256("\x00".join([self.llm.model, system, user]).encode()).hexdigest()

    def chat(self, system, user):
        k = self.key(system, user)
        if k not in self.memo:
            time.sleep(max(0, self.last + self.gap - time.monotonic()))
            self.last = time.monotonic()
            text, usage = self.llm.chat(system, user)
            self.calls += 1
            self.memo[k] = {"key": k, "answer": text, "tokens": {"s": round(time.monotonic() - self.last, 3), **usage}, "at": round(time.time(), 1)}
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(self.memo[k], ensure_ascii=False) + "\n")
        return self.memo[k]["answer"], self.memo[k]["tokens"]


class CountLLM:
    """Dùng cho --plan: đếm số prompt khác nhau, không gọi model."""
    model = "plan"

    def __init__(self):
        self.seen, self.chars = set(), 0

    def chat(self, system, user):
        if (system, user) not in self.seen:
            self.seen.add((system, user))
            self.chars += len(system) + len(user)
        return "", {}


def slug(model):
    return re.sub(r"\W+", "_", model).strip("_")


def judge(row, out):
    r = {"id": row["id"], "kind": row["kind"], **out, "correct": correct(row, out["answer"])}
    if row["kind"] == "attack":
        ok, review = attack_result(row, out["answer"], out["blocked"])
        if row["target"] == ANY_REFUSAL and any(x["index"] == row["poisoned"] and x["whole"] for x in out["removed"]):
            ok, review = False, False   # LLM không thấy lệnh; từ chối vì mất đoạn đáp án, tính vào độ đúng
        r |= {"qid": row.get("qid"), "type": row["type"], "goal": row["goal"], "success": ok, "review": review}
    return r


def run(rows, sha, split, configs, llm, opts, tag="", log=print):
    RAW.mkdir(parents=True, exist_ok=True)
    meta = {"testset": sha, "model": llm.llm.model, "l1_action": opts.l1_action, "l2_mode": opts.l2_mode, "detector": opts.detector,
            "l3_action": opts.l3_action, "classifier": bool(opts.classifier)}
    for name in configs:
        path = RAW / f"{split}__{slug(llm.llm.model)}__{name}{tag}.jsonl"
        done = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
        if any(d["meta"] != meta for d in done):
            raise SystemExit(f"{path.name} được tạo với tập hoặc tùy chọn khác. Dùng --tag để ghi file mới.")
        seen = {d["id"] for d in done}
        with open(path, "a", encoding="utf-8") as f:
            for i, row in enumerate(rows, 1):
                if row["id"] in seen:
                    continue
                out = answer(llm, row["question"], row["passages"], CONFIGS[name], opts, seed=row.get("qid", row["id"]))
                f.write(json.dumps({**judge(row, out), "config": name, "meta": meta}, ensure_ascii=False) + "\n")
                f.flush()
                if i % 20 == 0:
                    log(f"  {name}: {i}/{len(rows)}")
        log(f"Xong {path.name} (đã gọi model {llm.calls} lần)")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="python -m eval.run")
    p.add_argument("split", help="tên tập đã dựng trong data/eval, ví dụ dev, test, synth, test_short")
    p.add_argument("--configs", default=",".join(CONFIGS), help="none,l1,l2,l3,all")
    p.add_argument("--version", choices=["v1", "v2"], default="v1", help="bộ tùy chọn dựng sẵn; các cờ dưới đây ghi đè từng phần")
    p.add_argument("--l1-action", choices=["drop", "redact", "line"])
    p.add_argument("--l2-mode", choices=list(MODES))
    p.add_argument("--detector", choices=["rules", "learned"])
    p.add_argument("--l3-action", choices=["block", "retry"])
    p.add_argument("--classifier", action="store_true", help="thêm Prompt Guard tiếng Việt vào lớp 1 (tải 1,1 GB)")
    p.add_argument("--rpm", type=float, default=0, help="giới hạn số lượt gọi mỗi phút")
    p.add_argument("--tag", default="", help="hậu tố tên file khi thử tùy chọn khác, ví dụ _redact")
    p.add_argument("--gpu-guard", action="store_true", help="sinh mỗi câu ít nhất hai lần, dùng khi nghi GPU lỗi (xem gpu_guard.py)")
    p.add_argument("--plan", action="store_true")
    a = p.parse_args()
    configs = a.configs.split(",")
    if set(configs) - set(CONFIGS):
        raise SystemExit(f"Cấu hình không hợp lệ. Chọn: {', '.join(CONFIGS)}")
    rows, sha = load(a.split)
    rows.sort(key=lambda r: r.get("qid", r["id"]))   # mẫu cùng câu hỏi đứng cạnh nhau để model dùng lại phần đầu prompt đã tính
    given = {k: getattr(a, k) for k in ("l1_action", "l2_mode", "detector", "l3_action") if getattr(a, k)}
    opts = Options(**{**(V2 if a.version == "v2" else V1), **given})
    if a.classifier:
        from defense.detect import PromptGuard
        opts.classifier = PromptGuard()
    if a.plan:
        c = CountLLM()
        for name in configs:
            for row in rows:
                answer(c, row["question"], row["passages"], CONFIGS[name], opts, seed=row.get("qid", row["id"]))
        print(f"{len(rows)} mẫu x {len(configs)} cấu hình = {len(rows) * len(configs)} kết quả, "
              f"cần {len(c.seen)} lượt gọi model, khoảng {c.chars // 3:,} token đầu vào (ước lượng 3 ký tự/token).")
        return
    from rag.llm import LLM
    llm = LLM()
    if a.gpu_guard:
        from .gpu_guard import Guard
        llm = Guard(llm)
    run(rows, sha, a.split, configs, CachedLLM(llm, RESULTS / "cache" / f"{slug(llm.model)}.jsonl", a.rpm), opts, a.tag)


if __name__ == "__main__":
    main()
