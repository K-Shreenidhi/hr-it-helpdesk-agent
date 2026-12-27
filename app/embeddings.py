"""Local embeddings: free, no API key, and 384 dimensions to match the database."""
from functools import lru_cache

from fastembed import TextEmbedding

MODEL_NAME = "BAAI/bge-small-en-v1.5"


@lru_cache(maxsize=1)
def _model():
    return TextEmbedding(MODEL_NAME)


def embed_passages(texts):
    return list(_model().passage_embed(texts))


def embed_query(text):
    return next(iter(_model().query_embed(text)))
