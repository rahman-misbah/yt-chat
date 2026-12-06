from pathlib import Path

# Directories
ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
TRANSCRIPT_CACHE_DIR = DATA_DIR / "transcript_cache"
WORKSPACES_DIR = DATA_DIR / "workspace"

# Constants
DEFAULT_WORKSPACE = "default"

# Ensure directories exist
TRANSCRIPT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
WORKSPACES_DIR.mkdir(parents=True, exist_ok=True)
