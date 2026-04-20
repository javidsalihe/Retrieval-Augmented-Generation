import pydantic

class DocumentChunkَAndSrc(pydantic.BaseModel):
    chunks: list[str]
    source_id: str = None

class UpsetResult(pydantic.BaseModel):
    ingested: int

class SearchResult(pydantic.BaseModel):
        contexts: list[str]
        sources: list[str]

class QueryResult(pydantic.BaseModel):
    answer: str
    source: list[str]
    number_contexts: int