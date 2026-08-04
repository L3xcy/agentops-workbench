import hashlib
import json
import math
import re
from pathlib import Path

from pydantic import BaseModel

from app.providers.base import EmbeddingProvider
from app.tools.repository import SyntheticDataRepository


class RunbookChunk(BaseModel):
    id: str
    document: str
    title: str
    section: str
    content: str

    @property
    def embedding_text(self) -> str:
        return f"{self.title}\n{self.section}\n{self.content}"


class IndexedChunk(BaseModel):
    chunk: RunbookChunk
    vector: list[float]


class IndexCache(BaseModel):
    fingerprint: str
    embedding_model: str
    chunks: list[IndexedChunk]


class SearchResult(BaseModel):
    chunk: RunbookChunk
    score: float


def _slug(value: str) -> str:
    result = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    return result or "section"


def _cosine(left: list[float], right: list[float]) -> float:
    if len(left) != len(right) or not left:
        return 0.0
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    return dot / (left_norm * right_norm) if left_norm and right_norm else 0.0


def _append_chunk(
    chunks: list[RunbookChunk],
    path: Path,
    title: str,
    section: str,
    lines: list[str],
) -> None:
    content = "\n".join(lines).strip()
    if not content:
        return
    chunks.append(
        RunbookChunk(
            id=f"{path.stem}-{_slug(section)}",
            document=path.name,
            title=title,
            section=section,
            content=content,
        )
    )


class RunbookVectorIndex:
    def __init__(
        self,
        repository: SyntheticDataRepository,
        provider: EmbeddingProvider,
        cache_path: Path,
    ):
        self.repository = repository
        self.provider = provider
        self.cache_path = cache_path
        self._index: IndexCache | None = None

    def chunks(self) -> list[RunbookChunk]:
        chunks: list[RunbookChunk] = []
        for path in self.repository.list_runbooks():
            title = path.stem.replace("-", " ").title()
            section = "Overview"
            buffer: list[str] = []

            for line in path.read_text(encoding="utf-8").splitlines():
                if line.startswith("# "):
                    title = line.removeprefix("# ").strip()
                elif line.startswith("## "):
                    _append_chunk(chunks, path, title, section, buffer)
                    buffer = []
                    section = line.removeprefix("## ").strip()
                else:
                    buffer.append(line)
            _append_chunk(chunks, path, title, section, buffer)
        return chunks

    def fingerprint(self, chunks: list[RunbookChunk]) -> str:
        payload = json.dumps(
            [chunk.model_dump() for chunk in chunks], sort_keys=True, ensure_ascii=False
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    async def build(self, force: bool = False) -> IndexCache:
        chunks = self.chunks()
        fingerprint = self.fingerprint(chunks)
        if not force:
            cached = self._load_cache()
            if (
                cached
                and cached.fingerprint == fingerprint
                and cached.embedding_model == self.provider.model
            ):
                self._index = cached
                return cached

        vectors = await self.provider.embed([chunk.embedding_text for chunk in chunks])
        index = IndexCache(
            fingerprint=fingerprint,
            embedding_model=self.provider.model,
            chunks=[
                IndexedChunk(chunk=chunk, vector=vector)
                for chunk, vector in zip(chunks, vectors, strict=True)
            ],
        )
        self._write_cache(index)
        self._index = index
        return index

    async def search(self, query: str, limit: int = 3) -> list[SearchResult]:
        index = self._index or await self.build()
        query_vector = (await self.provider.embed([query]))[0]
        ranked = sorted(
            (
                SearchResult(chunk=item.chunk, score=_cosine(query_vector, item.vector))
                for item in index.chunks
            ),
            key=lambda item: item.score,
            reverse=True,
        )
        return ranked[:limit]

    def _load_cache(self) -> IndexCache | None:
        if not self.cache_path.is_file():
            return None
        try:
            return IndexCache.model_validate_json(self.cache_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def _write_cache(self, index: IndexCache) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.cache_path.with_suffix(".tmp")
        temporary.write_text(index.model_dump_json(indent=2), encoding="utf-8")
        temporary.replace(self.cache_path)
