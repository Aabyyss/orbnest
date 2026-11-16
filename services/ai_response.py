"""
AI Assistant Response Object
Wraps text, language, and audio bytes while seamlessly behaving as a string
for backwards compatibility with string operations (e.g. `resp.lower()`, `in resp`, `str(resp)`).
"""

from typing import Optional


class AIResponse(str):
    """
    Subclasses str so that any code expecting a string (e.g. tests or legacy functions)
    can use it directly, while providing access to rich properties: .text, .language, .audio_bytes.
    """
    def __new__(cls, text: str, language: str = "en", audio_bytes: Optional[bytes] = None):
        instance = super(AIResponse, cls).__new__(cls, text)
        instance.text = text
        instance.language = language
        instance.audio_bytes = audio_bytes
        return instance

    def __getitem__(self, key):
        if isinstance(key, str):
            if key == "text":
                return self.text
            elif key == "language":
                return self.language
            elif key == "audio_bytes":
                return self.audio_bytes
        return super().__getitem__(key)

    def get(self, key: str, default=None):
        if key == "text":
            return self.text
        elif key == "language":
            return self.language
        elif key == "audio_bytes":
            return self.audio_bytes
        return default
