from fastembed import SparseTextEmbedding
from agentic_orchestration.utils.config import settings
from qdrant_client import AsyncQdrantClient, models
from openai import AsyncOpenAI
from flashrank import Ranker, RerankRequest
import logging
import uuid
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class RAGService:
    def __init__(self):
        self.qdrant_client = AsyncQdrantClient(url=settings.rag.vector_db_url)
        self.openai_client = AsyncOpenAI(
            api_key=settings.llm.api_key.get_secret_value(),
            base_url=settings.llm.endpoint,
        )
        self.embedding_model = settings.llm.embedding_model
        self.sparse_model = SparseTextEmbedding(model_name=settings.rag.sparse_model)
        self.reranker = Ranker(model_name=settings.rag.reranker_model)
        self.collection_name = settings.rag.collection_name
        self.retrieval_limit = settings.rag.retrival_limit
        self.num_retrieval = settings.rag.num_retrieval

    async def initialize_collection(self) -> None:
        if await self.qdrant_client.collection_exists(self.collection_name):
            logger.info(f"Collection {self.collection_name} already exists")
            return

        logger.info(f"Creating collection {self.collection_name}")
        await self.qdrant_client.create_collection(
            collection_name=self.collection_name,
            vectors_config={
                "dense": models.VectorParams(
                    size=settings.rag.embedding_dim,
                    distance=models.Distance.COSINE,
                )
            },
            sparse_vectors_config={
                "sparse": models.SparseVectorParams(
                    index=models.SparseIndexParams(
                        on_disk=False,  # for test keep it all in RAM for now
                    )
                )
            },
        )

    def _prepare_documents(self):
        from pathlib import Path
        import json

        data_files = Path(settings.rag.data_source_dir).glob("*.json")
        documents = []
        for file in data_files:
            try:
                with open(file, "r") as f:
                    data = json.load(f)
                    items = data if isinstance(data, list) else [data]
                    for item in items:
                        text_content = self._preprocess_data(item)
                        if not text_content:
                            continue
                        metadata = item.copy()
                        metadata["source_file"] = file.name
                        documents.append(
                            {
                                "id": str(uuid.uuid4()),
                                "text": text_content,
                                "metadata": metadata,
                            }
                        )

            except Exception:
                logger.exception("Error loading file %s", file)
        logger.info(f"Prepared {len(documents)} documents")
        return documents

    def _preprocess_data(self, data: Dict[str, Any]) -> str:
        parts = []
        if "question" in data and "answer" in data:
            parts.append(f"Question: {data['question']}\n")
            parts.append(f"Answer: {data['answer']}\n")
            if "keywords" in data:
                parts.append(f"Keywords: {','.join(data['keywords'])}")

        elif "product_name" in data and "specifications" in data:
            parts.append(f"Product : {data['product_name']}")
            parts.append(f"Description : {data.get('content', '')}")
            specs = data.get("specifications", [])
            if specs:
                spec_text = ", ".join(
                    [f"{k.replace('_', ' ').title()}: {v}" for k, v in specs.items()]
                )
                parts.append(f"Specifications: {spec_text}")
            if "price" in data:
                parts.append(f"Price: ${data['price']}")

        elif "title" in data and "content" in data:
            parts.append(f"Guide: {data['title']}")
            parts.append(f"Content: {data['content']}")

            if "category" in data:
                parts.append(f"Category: {data['category']}")

        else:
            for key, value in data.items():
                if isinstance(value, str):
                    parts.append(f"{key.replace('_', ' ')}: {value}")

        return "\n".join(parts).strip()

    async def _get_openai_embedding(self, text: str) -> List[float]:
        text = text.replace("\n", " ")
        response = await self.openai_client.embeddings.create(
            input=[text], model=self.embedding_model
        )
        return response.data[0].embedding

    async def _get_sparse_vector(self, text: str) -> models.SparseVector:
        """Get Sparse Vector using FastEmbed (Local)."""
        sparse_embedding = list(self.sparse_model.embed([text]))[0]

        return models.SparseVector(
            indices=sparse_embedding.indices.tolist(),
            values=sparse_embedding.values.tolist(),
        )

    async def index_knowledge_base(self):
        await self.initialize_collection()
        documents = self._prepare_documents()

        points = []
        logger.info(f"Indexing {len(documents)} documents...")

        for doc in documents:
            dense_vector = await self._get_openai_embedding(doc["text"])
            sparse_vector = await self._get_sparse_vector(doc["text"])
            points.append(
                models.PointStruct(
                    id=doc["id"],
                    vector={"dense": dense_vector, "sparse": sparse_vector},
                    payload={"text": doc["text"], **doc["metadata"]},
                )
            )
        if points:
            await self.qdrant_client.upsert(
                collection_name=self.collection_name, points=points
            )
        logger.info("Indexing complete.")

    async def search_knowledge_base(
        self, query: str, category_filter: str | None = None
    ) -> List[Dict[str, Any]]:
        dense_query = await self._get_openai_embedding(query)
        sparse_query = await self._get_sparse_vector(query)

        query_filter = None
        if category_filter:
            query_filter = models.Filter(
                must=[
                    models.FieldCondition(
                        key="category", match=models.MatchValue(value=category_filter)
                    )
                ]
            )
        results = await self.qdrant_client.query_points(
            collection_name=self.collection_name,
            prefetch=[
                models.Prefetch(
                    query=dense_query,
                    using="dense",
                    limit=self.retrieval_limit,
                    filter=query_filter,
                ),
                models.Prefetch(
                    query=sparse_query,
                    using="sparse",
                    limit=self.retrieval_limit,
                    filter=query_filter,
                ),
            ],
            query=models.FusionQuery(fusion=models.Fusion.RRF),
            limit=self.num_retrieval,
            with_payload=True,
        )

        if not results.points:
            return []

        logger.info("Reranking %d candidates... ", len(results.points))

        passages = [
            {"id": point.id, "text": point.payload["text"], "meta": point.payload}
            for point in results.points
        ]
        rerank_request = RerankRequest(query=query, passages=passages)
        reranked_results = self.reranker.rerank(rerank_request)
        final_output = []

        for item in reranked_results[: self.num_retrieval]:
            final_output.append(
                {
                    "id": item["id"],
                    "text": item["text"],
                    "score": item["score"],
                    "metadata": item["meta"],
                }
            )

        return final_output


rag_service = RAGService()


async def run_ingestion():
    await rag_service.index_knowledge_base()
