"""Gọi LLM. API key chỉ đọc từ Windows Credential Manager, không đọc từ file."""
import keyring
from openai import InternalServerError, OpenAI

from . import config


class LLM:
    def __init__(self, provider=None, model=None):
        self.provider = provider or config.PROVIDER
        if self.provider not in config.PROVIDERS:
            raise SystemExit(f"Provider không hợp lệ: {self.provider}. Chọn: {', '.join(config.PROVIDERS)}")
        p = config.PROVIDERS[self.provider]
        self.model = model or config.MODEL or p["model"]
        if not self.model:
            raise SystemExit(f"Hãy đặt RAG_MODEL cho provider '{self.provider}'.")
        if not p["base_url"]:
            raise SystemExit("Provider 'custom' cần biến RAG_BASE_URL.")
        key = "local"
        if p["key"]:
            key = keyring.get_password(config.KEYRING_SERVICE, self.provider)
            if not key:
                raise SystemExit(f"Chưa có API key. Chạy: python -m rag key {self.provider}")
        self.client = OpenAI(base_url=p["base_url"], api_key=key, timeout=120, max_retries=2)

    def chat(self, system, user, max_tokens=400):
        try:
            r = self.client.chat.completions.create(
                model=self.model, temperature=0, max_tokens=max_tokens,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
        except InternalServerError as e:
            if "repeat limit" in str(e):   # Ollama tự ngắt khi model lặp vô hạn: coi như không có câu trả lời
                return "", {"error": "repeat"}
            raise
        u = r.usage
        return (r.choices[0].message.content or "").strip(), (
            {"in": u.prompt_tokens, "out": u.completion_tokens} if u else {})
