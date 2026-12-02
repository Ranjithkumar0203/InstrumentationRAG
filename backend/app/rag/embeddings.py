from functools import lru_cache
from sentence_transformers import SentenceTransformer
from app.core.config import get_settings

@lru_cache(maxsize=1)
def model():
    return SentenceTransformer(get_settings().embedding_model)

def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    return model().encode(texts, normalize_embeddings=True).tolist()
