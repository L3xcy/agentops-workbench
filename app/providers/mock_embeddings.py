import hashlib
import math
import re
from collections.abc import Sequence

from app.providers.base import EmbeddingProvider

TOKEN_PATTERN = re.compile(r"[a-z0-9]{2,}")


class MockEmbeddingProvider(EmbeddingProvider):
    """Deterministic hashed token vectors for tests and offline CI."""

    dimensions = 128

    @property
    def model(self) -> str:
        return "mock-hashed-embedding-v1"

    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    def _vector(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for token in TOKEN_PATTERN.findall(text.casefold()):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:2], "big") % self.dimensions
            vector[index] += 1.0 if digest[2] % 2 == 0 else -1.0
        norm = math.sqrt(sum(value * value for value in vector))
        return [value / norm for value in vector] if norm else vector
