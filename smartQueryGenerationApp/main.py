import os
import sys
import datetime
from dotenv import load_dotenv
import uuid
import logging
from fastapi import FastAPI
import inngest
import inngest.fast_api
from inngest.experimental import ai
# from loader_data import chuck_und_load_the_pdf, embed_the_texts
from loader_data import chuck_and_load_pdf, embed_the_texts
from vector_database import VectorDatabase
from custom_types import DocumentChunkَAndSrc, UpsetResult, SearchResult

load_dotenv()

inngest_client = inngest.Inngest(
    app_id="smart_query_generation",
    logger=logging.getLogger("uvicorn"),
    is_production=False,
    serializer=inngest.PydanticSerializer()
)


@inngest_client.create_function(
    fn_id="Ingest Pdf",
    trigger=inngest.TriggerEvent(event="sqg/inngest_pdf"),
    rate_limit=inngest.RateLimit(
        limit=1,
        period=datetime.timedelta(hours=12),
        key="event.data.source_id",
    ),
)
async def rag_inngest_pdf(ctx: inngest.Context):
    def load_document(ctx: inngest.Context) -> DocumentChunkَAndSrc:
        pdf_path = ctx.event.data["pdf_path"]
        source_id = ctx.event.data.get("source_id", pdf_path)
        chunks = chuck_and_load_pdf(pdf_path)
        return DocumentChunkَAndSrc(chunks=chunks, source_id=source_id)

    def insert_to_database(chunk_and_src: DocumentChunkَAndSrc) -> UpsetResult:
        chunks = chunk_and_src.chunks
        source_id = chunk_and_src.source_id
        vectors = embed_the_texts(chunks)
        ids = [str(uuid.uuid5(uuid.NAMESPACE_URL, f"{source_id}:{i}")) for i in range(len(chunks))]
        payloads = [{"source": source_id, "text": chunks[i]} for i in range(len(chunks))]
        VectorDatabase().insert(ids, vectors, payloads)
        return UpsetResult(ingested=len(chunks))

    chuck_and_src = await ctx.step.run(
        "load-and-chunk",
        lambda: load_document(ctx),
        output_type=DocumentChunkَAndSrc)

    ingested = await ctx.step.run(
        "embed-and-upsert",
        lambda: insert_to_database(chuck_and_src),
        output_type=UpsetResult)

    return ingested.model_dump()


@inngest_client.create_function(
    fn_id="Query Pdf",
    trigger=inngest.TriggerEvent(event="sqg/query_pdf_ai"),
)
async def rag_query_pdf_ai(ctx: inngest.Context) -> SearchResult:
    source_id_filter = ctx.event.data.get("source_id")

    def search(question: str, top_k: int = 5, source_id: str = None):
        query_vector = embed_the_texts([question])[0]
        store = VectorDatabase()
        found = store.search(query_vector, top_k, source_id=source_id)

        if found is None:
            found = {"contexts": [], "sources": []}

        return SearchResult(contexts=found["contexts"], sources=found["sources"])

    question = ctx.event.data["question"]
    top_k = int(ctx.event.data.get("top_k", 5))

    found = await ctx.step.run(
        "embed-and-search",
        lambda: search(question, top_k, source_id=source_id_filter),
        output_type=SearchResult
    )

    context_block = "\n\n".join(f"- {c}" for c in found.contexts)
    user_content = (
        "Use the following context to answer the question.\n\n"
        f"Context:\n{context_block}\n\n"
        f"Question: {question}\n"
        "Answer concisely using the context above."
    )

    # adapter = ai.openai.Adapter(
    #     auth_key=os.getenv("OPENAI_API_KEY"),
    #     model="gpt-4o-mini"
    # )

    adapter = ai.openai.Adapter(
        base_url="http://localhost:11434/v1",
        auth_key="ollama",
        model="llama3"
    )

    resource = await ctx.step.ai.infer(
        "llm-answer",
        adapter=adapter,
        body={
            "max_tokens": 1024,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": "You answer questions using only the provided context."},
                {"role": "user", "content": user_content}
            ]
        }
    )

    answer = resource["choices"][0]["message"]["content"].strip()
    return {"answer": answer, "sources": found.sources, "number_contexts": len(found.contexts)}


application_api = FastAPI()
inngest.fast_api.serve(application_api, inngest_client, [rag_inngest_pdf, rag_query_pdf_ai])


