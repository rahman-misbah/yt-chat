from functools import cache
from pathlib import Path

import chromadb


def get_chroma_client(chroma_dir: Path) -> chromadb.ClientAPI:
    chroma_dir = chroma_dir.resolve()
    return _get_chroma_client(chroma_dir)


@cache
def _get_chroma_client(chroma_dir: Path) -> chromadb.ClientAPI:
    return chromadb.PersistentClient(path=chroma_dir)


def clear_chroma_client() -> None:
    """Forgets all cached clients"""
    _get_chroma_client.cache_clear()
