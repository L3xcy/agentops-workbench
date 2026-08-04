from app.models import Evidence
from app.retrieval.runbook_index import RunbookVectorIndex


class RunbookSearchTool:
    name = "search_runbooks"

    def __init__(self, index: RunbookVectorIndex):
        self.index = index

    async def run(self, query: str, limit: int = 3) -> list[Evidence]:
        results = await self.index.search(query, limit)
        return [
            Evidence(
                id=f"RUNBOOK-{position:03d}",
                kind="runbook",
                title=f"{result.chunk.title} — {result.chunk.section}",
                summary=result.chunk.content,
                source=(
                    f"runbooks/{result.chunk.document}#{result.chunk.id}"
                ),
                data={
                    "relevance_score": round(result.score, 4),
                    "embedding_model": self.index.provider.model,
                },
            )
            for position, result in enumerate(results, start=1)
        ]
