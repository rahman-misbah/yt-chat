from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Self

from pydantic import BaseModel, Field, ValidationError, computed_field
from youtube_transcript_api import YouTubeTranscriptApi

from ytc.core.files import atomic_write


# Errors
class TranscriptNotFoundError(Exception):
    pass


class CachedTranscriptNotFoundError(Exception):
    pass


class InvalidTranscriptCache(Exception):
    pass


# Classes
class TranscriptBlock(BaseModel):
    text: str
    start: float
    duration: float


class TranscriptMetadata(BaseModel):
    lang: Annotated[str, Field(description="Language of the transcript")]
    source_lang: Annotated[str, Field(description="Source language of the transcript")]
    is_translated: Annotated[
        bool,
        Field(description="Whether the transcript is translated from source language"),
    ]
    is_generated: Annotated[
        bool,
        Field(
            description="Whether the transcript of source language is generated via "
            "machine transcription (audio recognition)"
        ),
    ]


class Transcript(BaseModel):
    video_id: str
    blocks: list[TranscriptBlock]
    metadata: TranscriptMetadata

    @computed_field
    @property
    def block_count(self) -> int:
        return len(self.blocks)


@dataclass(frozen=True)
class TranscriptInfo:
    video_id: str
    metadata: TranscriptMetadata
    block_count: int

    @classmethod
    def from_transcript(cls, transcript: Transcript) -> Self:
        return cls(
            video_id=transcript.video_id,
            metadata=transcript.metadata,
            block_count=transcript.block_count,
        )


@dataclass
class TranscriptListing:
    valid: list[TranscriptInfo] = field(default_factory=list)
    broken: list[Path] = field(default_factory=list)

    @property
    def valid_count(self) -> int:
        return len(self.valid)

    @property
    def broken_count(self) -> int:
        return len(self.broken)


@dataclass
class TranscriptCacheManager:
    cache_dir: Path

    def list_all(self) -> TranscriptListing:
        return list_cached_transcripts(self.cache_dir)

    def save(self, transcript: Transcript) -> None:
        save_to_cache(transcript, self.cache_dir)

    def load(self, transcript_info: TranscriptInfo) -> Transcript:
        return load_from_cache(
            transcript_info.video_id, transcript_info.metadata.lang, self.cache_dir
        )

    def delete(self, transcript: TranscriptInfo | Transcript) -> None:
        # TODO: Replace transcript typehint with a Protocol
        delete_cached_transcript(transcript.video_id, transcript.metadata.lang, self.cache_dir)


# Functions
def fetch_list(video_id):
    # TODO: Return a list of all available languages. Use custom dataclass to differentiate
    # Between manual languages, generated languages, and translation languages
    # Reuse TranscriptMetadata to show language information
    pass


def fetch_transcript(video_id: str, language_code: str = "en") -> Transcript:
    # TODO: Handle exceptions that YouTubeTranscriptAPI can raise
    ytt_api = YouTubeTranscriptApi()
    transcript_list = ytt_api.list(video_id)

    codes = {(t.language_code, t.is_generated) for t in transcript_list}

    # Try to find manual transcript in target language
    if (language_code, False) in codes:
        transcript = transcript_list.find_manually_created_transcript([language_code])
        metadata = {
            "lang": language_code,
            "source_lang": language_code,
            "is_generated": False,
            "is_translated": False,
        }

    elif (language_code, True) in codes:
        transcript = transcript_list.find_generated_transcript([language_code])
        metadata = {
            "lang": language_code,
            "source_lang": language_code,
            "is_generated": True,
            "is_translated": False,
        }

    # Try to find if target language can be translated from an existing transcript
    else:
        translation_candidates = {}

        for t in transcript_list:
            if not t.is_translatable:
                continue

            for output_lang in t.translation_languages:
                if output_lang.language_code not in translation_candidates:
                    translation_candidates[output_lang.language_code] = []

                translation_candidates[output_lang.language_code].append(
                    (t.language_code, t.is_generated)
                )

        if language_code not in translation_candidates:
            raise TranscriptNotFoundError(
                f"Cannot find transcript for Video ID {video_id} ({language_code})."
            )

        src_code, src_generated = min(translation_candidates[language_code], key=lambda x: x[1])
        src = (
            transcript_list.find_manually_created_transcript([src_code])
            if not src_generated
            else transcript_list.find_generated_transcript([src_code])
        )

        transcript = src.translate(language_code)
        metadata = {
            "lang": language_code,
            "source_lang": src_code,
            "is_generated": src_generated,
            "is_translated": True,
        }

    raw_transcript = transcript.fetch().to_raw_data()
    return Transcript(video_id=video_id, blocks=raw_transcript, metadata=metadata)


def save_to_cache(transcript: Transcript, cache_dir: Path) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    file = transcript_cache_path(transcript.video_id, transcript.metadata.lang, cache_dir)
    atomic_write(file, transcript.model_dump_json(indent=2, exclude_computed_fields=True))


def load_from_cache(video_id: str, language_code: str, cache_dir: Path) -> Transcript:
    file = transcript_cache_path(video_id, language_code, cache_dir)

    try:
        transcript = Transcript.model_validate_json(file.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise CachedTranscriptNotFoundError(f"{file} not found!") from None
    except ValidationError as e:
        raise InvalidTranscriptCache(f"{file} is not a valid transcript JSON!") from e

    return transcript


def delete_cached_transcript(video_id: str, language_code: str, cache_dir: Path) -> None:
    file = transcript_cache_path(video_id, language_code, cache_dir)

    if not file.is_file():
        raise CachedTranscriptNotFoundError(f"{file} not found!")

    file.unlink()


def list_cached_transcripts(cache_dir: Path) -> TranscriptListing:
    if not cache_dir.is_dir():
        return TranscriptListing()

    files = sorted(cache_dir.iterdir())
    valid_transcripts = []
    broken_transcripts = []

    for file in files:
        if file.is_dir():
            broken_transcripts.append(file)
            continue

        try:
            transcript = Transcript.model_validate_json(file.read_text(encoding="utf-8"))

        except ValidationError:
            # TODO: Catch other possible errors
            broken_transcripts.append(file)

        else:
            expected_path = transcript_cache_path(
                transcript.video_id, transcript.metadata.lang, cache_dir
            )
            if file.name != expected_path.name:
                broken_transcripts.append(file)
            else:
                valid_transcripts.append(TranscriptInfo.from_transcript(transcript))

    return TranscriptListing(valid_transcripts, broken_transcripts)


# Helper Functions
def transcript_cache_path(video_id: str, language_code: str, cache_dir: Path) -> Path:
    return cache_dir / f"{video_id}_{language_code}.json"
