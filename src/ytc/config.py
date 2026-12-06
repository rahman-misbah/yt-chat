from functools import cache
from pathlib import Path

import chromadb

# CONSTANT
ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
TRANSCRIPT_CACHE_DIR = DATA_DIR / "transcript_cache"
WORKSPACE_ROOT = DATA_DIR / "workspace"

# Ensure directories exist
TRANSCRIPT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
WORKSPACE_ROOT.mkdir(parents=True, exist_ok=True)


# Lazy load client
@cache
def get_chroma_client(workspace_name: str) -> chromadb.ClientAPI:
    workspace_dir = WORKSPACE_ROOT / workspace_name / "chroma"
    return chromadb.PersistentClient(path=str(workspace_dir))
