# yt-transcript-chat

Chat with YouTube videos using retrieval-augmented generation (RAG) over their transcripts.

> **Status:** work in progress. The ingestion pipeline, workspaces and evaluation studies are under active development.

## Installation

Requires Python 3.12+.

```bash
git clone https://github.com/rahman-misbah/yt-transcript-chat.git
cd yt-transcript-chat
python -m venv venv
source venv/bin/activate
pip install -e ".[dev]"
```

## Usage

The `ytc` command is the entry point:

```bash
ytc --help
```

Manage the transcript cache:

```bash
ytc cache purge transcript VIDEO_ID            # delete one cached transcript (English)
ytc cache purge transcript VIDEO_ID --lang hi  # delete the Hindi transcript
ytc cache purge transcript --all               # delete all cached transcripts
```

Every command and group has its own `--help`.

## Project layout

```
src/ytc/
├── cli.py        # top-level CLI app
├── config.py     # paths and shared settings
├── commands/     # CLI commands (thin layer over core)
└── core/         # pipeline logic, independent of the CLI
```

Runtime data (cached transcripts, vector indexes) is stored in `data/`, which is not tracked by git.

## License

TBD