"""Cấu hình chung. Đổi model bằng biến môi trường RAG_PROVIDER / RAG_MODEL."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
CHUNKS = DATA / "processed" / "chunks.jsonl"
INDEX = DATA / "processed" / "index.npz"

EMBED_MODEL = os.getenv("RAG_EMBED_MODEL", "intfloat/multilingual-e5-small")
TOP_K = 5
CANDIDATES = 20   # số ứng viên lấy từ mỗi bộ truy xuất trước khi gộp
RRF_K = 60
MAX_CHARS = 1200  # độ dài tối đa của một đoạn

KEYRING_SERVICE = "cs311-rag"  # tên mục trong Windows Credential Manager

# Các nhà cung cấp đều dùng giao diện tương thích OpenAI.
# model = None: phải tự đặt RAG_MODEL.
PROVIDERS = {
    "local": {"base_url": "http://127.0.0.1:11435/v1", "model": "qwen2.5:3b", "key": False},
    "openai": {"base_url": "https://api.openai.com/v1", "model": None, "key": True},
    "gemini": {"base_url": "https://generativelanguage.googleapis.com/v1beta/openai/", "model": None, "key": True},
    "custom": {"base_url": os.getenv("RAG_BASE_URL"), "model": None, "key": True},
}
PROVIDER = os.getenv("RAG_PROVIDER", "local")
MODEL = os.getenv("RAG_MODEL")
