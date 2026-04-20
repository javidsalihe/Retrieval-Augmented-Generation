from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance, PointStruct
from qdrant_client.models import Filter, FieldCondition, MatchValue


# class VectorDatabase:
#     def __init__(dim=1536):
class VectorDatabase:
    def __init__(self, url="http://localhost:6333", collection="documents", dim=1024):
        self.client = QdrantClient(url=url, timeout=30)
        self.collection = collection
        self.dim = dim

        try:
            collections_response = self.client.get_collections()
            collections_names = [c.name for c in collections_response.collections]

            if self.collection not in collections_names:
                print(f"Collection '{self.collection}' not found. Creating collection with dim={self.dim}...")
                self.client.recreate_collection(
                    collection_name=self.collection,
                    vectors_config=VectorParams(size=self.dim, distance=Distance.COSINE)
                )
                print(f"Collection '{self.collection}' created successfully.")
            else:
                info = self.client.get_collection(self.collection)
                current_dim = info.config.params.vectors.size
                if current_dim != self.dim:
                    print(
                        f"WARNING: Collection '{self.collection}' has wrong dimension ({current_dim}). Deleting and recreating...")
                    self.client.delete_collection(self.collection)
                    self.client.recreate_collection(
                        collection_name=self.collection,
                        vectors_config=VectorParams(size=self.dim, distance=Distance.COSINE)
                    )
                    print(f"Collection '{self.collection}' successfully recreated with dim={self.dim}.")
                else:
                    print(f"Collection '{self.collection}' found with correct dimension ({self.dim}).")

        except Exception as e:
            print("---------------------------------------------------------")
            print(f"FATAL: Qdrant Server is running, but initial collection check failed.")
            print(f"Error: {e}")
            print("---------------------------------------------------------")
            raise

    def insert(self, ids, vectors, payloads):
        points = [
            PointStruct(id=ids[i], vector=vectors[i], payload=payloads[i])
            for i in range(len(ids))
        ]
        self.client.upsert(self.collection, points=points, wait=True)

    def search(self, query_vector, top_k: int = 5, source_id: str = None):
        search_filter = None
        if source_id:
            search_filter = Filter(
                must=[
                    FieldCondition(
                        key="source",
                        match=MatchValue(value=source_id)
                    )
                ]
            )

        results = self.client.search(
            collection_name=self.collection,
            query_vector=query_vector,
            query_filter=search_filter,
            with_payload=True,
            limit=top_k
        )

        contexts = []
        sources = set()
        for result in results:
            payload = getattr(result, "payload", None) or {}
            text = payload.get("text", "")
            source = payload.get("source", "")
            if text:
                contexts.append(text)
                sources.add(source)

        return {"contexts": contexts, "sources": list(sources)}

# from qdrant_client import QdrantClient
# from qdrant_client.models import VectorParams, Distance, PointStruct
# from qdrant_client.http.exceptions import *  # Beibehalten für andere Fehler
# from qdrant_client.http.exceptions import UnexpectedResponse
#
#
# class VectorDatabase:
#     def __init__(self, url="http://localhost:6333", collection="documents", dim=1536):
#         self.client = QdrantClient(url=url, timeout=30)
#         self.collection = collection
#         self.dim = dim
#
#         try:
#             collections_response = self.client.get_collections()
#             collections_names = [c.name for c in collections_response.collections]
#
#             if self.collection not in collections_names:
#                 print(f"Collection '{self.collection}' not found. Creating collection with dim={self.dim}...")
#                 self.client.recreate_collection(
#                     collection_name=self.collection,
#                     vectors_config=VectorParams(size=self.dim, distance=Distance.COSINE)
#                 )
#                 print(f"Collection '{self.collection}' created successfully.")
#             else:
#                 info = self.client.get_collection(self.collection)
#                 current_dim = info.config.params.vectors.size
#                 if current_dim != self.dim:
#                     print(
#                         f"WARNING: Collection '{self.collection}' has wrong dimension ({current_dim}). Deleting and recreating...")
#                     self.client.delete_collection(self.collection)
#                     self.client.recreate_collection(
#                         collection_name=self.collection,
#                         vectors_config=VectorParams(size=self.dim, distance=Distance.COSINE)
#                     )
#                     print(f"Collection '{self.collection}' successfully recreated with dim={self.dim}.")
#                 else:
#                     print(f"Collection '{self.collection}' found with correct dimension ({self.dim}).")
#
#         except Exception as e:
#             # .. ...
#             raise
#
#     def insert(self, ids, vectors, payloads):
#         points = [
#             PointStruct(id=ids[i], vector=vectors[i], payload=payloads[i])
#             for i in range(len(ids))
#         ]
#         self.client.upsert(self.collection, points=points, wait=True)
#
#     def search(self, query_vector, top_k: int = 5):
#         results = self.client.search(
#             collection_name=self.collection,
#             query_vector=query_vector,
#             with_payload=True,
#             limit=top_k
#         )
#         contexts = []
#         sources = set()
#
#         # 1. Ergebnisse sammeln
#         for result in results:
#             payload = getattr(result, "payload", None) or {}
#             text = payload.get("text", "")
#             source = payload.get("source", "")
#             if text:
#                 contexts.append(text)
#                 sources.add(source)
#
#         # 2. **Sicherstellen, dass immer ein Dictionary zurückgegeben wird.**
#         return {"contexts": contexts, "sources": list(sources)}