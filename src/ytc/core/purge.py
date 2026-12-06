from dataclasses import dataclass, field
from pathlib import Path

from chromadb.errors import NotFoundError

from src.ytc.config import TRANSCRIPT_CACHE_DIR
from ytc.core.chroma import get_chroma_client
from ytc.core.workspace import Workspace


# Dataclasses
@dataclass
class PurgeTranscriptResult:
    deleted: list[Path] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.deleted)


@dataclass
class PurgeIndexResult:
    index_name: list[str] = field(default_factory=list)
    chunk_count: int = 0

    @property
    def index_count(self):
        return len(self.index_name)


# Error class
class NotCachedError(Exception):
    pass


# Transcripts
def purge_transcript(video_id: str, language_code: str = "en") -> PurgeTranscriptResult:
    target_transcript = TRANSCRIPT_CACHE_DIR / f"{video_id}_{language_code}.json"

    if not target_transcript.is_file():
        raise NotCachedError(
            f"Transcript for Video ID {video_id}, with language {language_code} not found!"
        )

    target_transcript.unlink()
    result = PurgeTranscriptResult([target_transcript])

    return result


def purge_all_transcripts() -> PurgeTranscriptResult:
    files = TRANSCRIPT_CACHE_DIR.glob("*.json")
    result = PurgeTranscriptResult()

    for file in files:
        file.unlink()
        result.deleted.append(file)

    return result


# Documents
def purge_index(index_name: str, workspace: Workspace) -> PurgeIndexResult:
    client = get_chroma_client(workspace.chroma_path)

    try:
        index = client.get_collection(index_name)
    except NotFoundError:
        raise NotCachedError(f"Index {index_name} not found!") from None

    result = PurgeIndexResult([index_name], index.count())
    client.delete_collection(index_name)

    return result


def purge_all_index(workspace: Workspace) -> PurgeIndexResult:
    client = get_chroma_client(workspace.chroma_path)
    result = PurgeIndexResult()

    for index in client.list_collections():
        result.index_name.append(index.name)
        result.chunk_count += index.count()
        client.delete_collection(index.name)

    return result


# PURGE ALL
def purge_all(
    workspace: Workspace,
) -> tuple[PurgeTranscriptResult, PurgeIndexResult]:
    transcript_result = purge_all_transcripts()
    index_result = purge_all_index(workspace)

    return transcript_result, index_result
