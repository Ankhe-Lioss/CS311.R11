"""Lệnh: ingest | search "câu hỏi" | ask "câu hỏi" | key <provider>"""
import argparse
import getpass
import sys

from . import config


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="python -m rag")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ingest", help="cắt văn bản và tạo chỉ mục")
    for name, h in (("search", "chỉ xem các đoạn tìm được"), ("ask", "hỏi và nhận câu trả lời")):
        sub.add_parser(name, help=h).add_argument("question")
    k = sub.add_parser("key", help="lưu API key vào Windows Credential Manager")
    k.add_argument("provider", choices=[n for n, v in config.PROVIDERS.items() if v["key"]])
    a = p.parse_args()

    if a.cmd == "key":
        import keyring
        keyring.set_password(config.KEYRING_SERVICE, a.provider, getpass.getpass("API key (không hiện khi gõ): ").strip())
        print("Đã lưu.")
    elif a.cmd == "ingest":
        from . import ingest
        from .retrieve import Retriever
        n = len(ingest.build())
        Retriever()
        print(f"Đã tạo {n} đoạn và chỉ mục.")
    elif a.cmd == "search":
        from .retrieve import Retriever
        for i, c in enumerate(Retriever().search(a.question), 1):
            print(f"\n[{i}] {c['source']}  ({c['id']})\n{c['text'][:400]}")
    else:
        from .pipeline import RAG
        r = RAG().ask(a.question)
        print(r["answer"], "\n\nNguồn:")
        for i, c in enumerate(r["passages"], 1):
            print(f"  [{i}] {c['source']}")
        print(f"\nTruy xuất {r['retrieve_s']}s, sinh {r['generate_s']}s, token {r['tokens']}")


main()
