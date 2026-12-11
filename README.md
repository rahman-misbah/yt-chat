# yt-chat

Ask questions about a YouTube video and get answers grounded in its transcript, with links to the
exact timestamps they came from. `ytc` is a retrieval-augmented generation (RAG) pipeline and
command-line tool built to be measured: every stage can be switched on or off and evaluated
against question sets with known answers.

> **Status: work in progress.** Transcript fetching, the transcript cache and workspaces work
> today. Chunking, retrieval, chat and evaluation are being built; see [Roadmap](#roadmap).

## Why this project

Most "chat with a video" demos stop at "embed the transcript and ask an LLM". This one is built
around three ideas:

- **Answers you can check.** Every chunk keeps its start and end time, so each answer can cite
  timestamp links back into the video.
- **Small models for judgement, an LLM only for generation.** Reranking and pruning use small
  specialised models (a cross-encoder, a sentence pruner). The LLM only writes the final answer,
  and can run locally.
- **Evaluation first.** Each video gets a question set with gold timestamp ranges, and each
  pipeline stage gets an ablation, including the stages that don't help.

## Planned pipeline

```mermaid
flowchart LR
  subgraph Ingestion
    A[Fetch transcript<br/>+ cache] --> B[Normalise<br/>snippets] --> C[Join with<br/>offset map] --> D[Chunk with<br/>timestamps] --> E[(Embed into<br/>Chroma)]
  end
  subgraph Query
    Q[Question +<br/>chat history] --> R[Condense to<br/>standalone question] --> S[Retrieve] --> T[Cross-encoder<br/>rerank] --> U[Sentence<br/>pruning] --> V[LLM answer<br/>with timestamps]
  end
  E --> S
```

Only the first ingestion step is built today. The rest is the design the code is heading toward.

## What works today

- **Transcript fetching** with language fallback, using
  [youtube-transcript-api](https://github.com/jdepoix/youtube-transcript-api) 1.x. For a requested
  language it prefers a manual transcript, then an auto-generated one, then a translation from
  another language (preferring a manual source). Each transcript records how it was obtained:
  language, source language, and whether it was generated or translated.
- **Transcript cache** on disk, validated with Pydantic and written atomically (write to a temp file,
  then rename), so a crash never leaves a half-written file. Corrupt or misnamed files are listed
  as broken instead of crashing the tool.
- **Workspaces**: separate, named environments, each with its own manifest and Chroma vector store.
  The `default` workspace is created on first use, and invalid or broken workspaces are detected
  and can be pruned.
- **Cache management** from the CLI: delete one transcript or index, or everything.

## Installation

Requires Python 3.12+.

```bash
git clone https://github.com/rahman-misbah/yt-chat.git
cd yt-chat
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Usage

`ytc` is the entry point. Every command and group has its own `--help`.

```bash
ytc --help
```

### Workspaces

Every command runs in a workspace. Without `--workspace`, `ytc` uses `default`.

```bash
ytc workspace create lectures        # create a workspace
ytc workspace ls                     # list valid and broken workspaces
ytc workspace rm lectures            # delete one (asks first; -y to skip)
ytc workspace rm --all               # delete every workspace
ytc workspace prune                  # delete only broken workspaces

ytc -w lectures cache purge index --all   # run any command in a given workspace
```

Workspace names use letters, digits, `-` and `_`, start with a letter or digit, and are at most
64 characters long. A mistyped `--workspace` name gets a "did you mean" suggestion.

### Cache

```bash
ytc cache purge transcript VIDEO_ID            # delete one cached transcript (English)
ytc cache purge transcript VIDEO_ID --lang hi  # delete the Hindi transcript
ytc cache purge transcript --all               # delete all cached transcripts
ytc cache purge index VIDEO_ID                 # delete one video's index in the workspace
ytc cache purge index --all                    # delete all indexes in the workspace
ytc cache purge all                            # delete all transcripts and indexes
```

Commands that delete more than one thing ask for confirmation; pass `-y` to skip it.

## Project layout

```
src/ytc/
├── cli.py            # top-level Typer app; resolves --workspace for every command
├── config.py         # paths and shared settings
├── commands/         # CLI commands: a thin layer over core
│   ├── cache/        #   ytc cache purge …
│   └── workspace/    #   ytc workspace create | ls | rm | prune
└── core/             # pipeline logic, independent of the CLI
    ├── transcript.py #   fetch, cache, list and delete transcripts
    ├── workspace.py  #   workspaces and their manifests
    ├── chroma.py     #   one cached Chroma client per store
    ├── purge.py      #   cache deletion
    └── files.py      #   atomic writes
```

Runtime data lives in `data/`, which git ignores:

```
data/
├── transcript_cache/
│   └── <video_id>_<lang>.json    # one cached transcript per video and language
└── workspace/
    └── <name>/
        ├── workspace.json        # manifest: version, creation time
        └── chroma/               # the workspace's vector store
```

`core/` never imports from `commands/`, so the same logic can sit behind the CLI, a Streamlit app
or an API later.

## Roadmap

In progress:

- [ ] Pipeline configuration as typed, frozen Pydantic models (embedder, chunker, quantisation),
      with a stable hash of each config, so an index is rebuilt only when a setting that changes
      it changes (on the `feat/config` branch)
- [ ] Ingestion: normalise, join with an offset map, chunk with timestamps, embed into Chroma
- [ ] `ytc chat`: an interactive chat in the terminal
- [ ] Study runner: bulk questions with gold timestamp ranges, and an ablation table per stage

Later:

- [ ] Query stages: question condensing, cross-encoder reranking, extractive sentence pruning
- [ ] Ollama backend for fully local answers, and saved chat sessions
- [ ] Streamlit app for chat and for browsing study results
- [ ] Punctuation restoration for auto-generated captions, before chunking
- [ ] Search across a whole playlist or lecture series
- [ ] A Hinglish configuration: normalisation, multilingual embedders and a Hinglish question set
- [ ] Performance studies: per-stage latency, indexing throughput, GPU memory

## Development

```bash
ruff check .        # lint
ruff format .       # format
pytest              # tests (none yet)
```

## License

To be decided.
