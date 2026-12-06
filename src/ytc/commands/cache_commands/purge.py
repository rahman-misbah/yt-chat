from typing import Annotated

import typer

from ytc.core.purge import (
    NotCachedError,
    purge_all,
    purge_all_index,
    purge_all_transcripts,
    purge_index,
    purge_transcript,
)

app = typer.Typer(name="purge", help="Delete cached transcripts or indexes", no_args_is_help=True)


@app.command()
def transcript(
    video_id: Annotated[str | None, typer.Argument(help="YouTube video ID")] = None,
    lang: Annotated[str, typer.Option("--lang", "-l", help="Transcript language code")] = "en",
    all_: Annotated[bool, typer.Option("--all", help="Delete ALL cached transcripts")] = False,
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Skip confirmation")] = False,
):
    """Delete the cached transcript for a video, or all with --all"""

    if all_ and video_id:
        raise typer.BadParameter("Give a VIDEO_ID or --all, not both")
    if not all_ and not video_id:
        raise typer.BadParameter("Give a VIDEO_ID, or use --all")

    if all_:
        if not yes:
            typer.confirm("Delete ALL cached transcripts?", abort=True)

        result = purge_all_transcripts()
        typer.secho(f"✓ Deleted {result.count} transcripts", fg=typer.colors.GREEN)
    else:
        try:
            purge_transcript(video_id, lang)
        except NotCachedError:
            typer.secho(
                f"No cached {lang.upper()} transcript for Video ID {video_id}",
                fg=typer.colors.RED,
                err=True,
            )
        else:
            typer.secho(
                f"✓ Deleted {lang.upper()} transcript for Video ID {video_id}",
                fg=typer.colors.GREEN,
            )


@app.command()
def index(
    ctx: typer.Context,
    video_id: Annotated[str | None, typer.Argument(help="YouTube video ID")] = None,
    lang: Annotated[str, typer.Option("--lang", "-l", help="Index language code")] = "en",
    all_: Annotated[bool, typer.Option("--all", help="Delete ALL cached indexes")] = False,
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Skip confirmation")] = False,
):
    """Delete the cached index for a video, or all with --all"""

    if all_ and video_id:
        raise typer.BadParameter("Give a VIDEO_ID or --all, not both")
    if not all_ and not video_id:
        raise typer.BadParameter("Give a VIDEO_ID, or use --all")

    workspace = ctx.obj

    if all_:
        if not yes:
            typer.confirm("Delete ALL cached indexes?", abort=True)

        result = purge_all_index(workspace)
        typer.secho(
            f"✓ Deleted {result.index_count} indexes ({result.chunk_count} chunks)",
            fg=typer.colors.GREEN,
        )
    else:
        try:
            purge_index(workspace, f"{video_id}_{lang}")
        except NotCachedError:
            typer.secho(
                f"No cached {lang.upper()} index for Video ID {video_id}",
                fg=typer.colors.RED,
                err=True,
            )
        else:
            typer.secho(
                f"✓ Deleted {lang.upper()} index for Video ID {video_id}",
                fg=typer.colors.GREEN,
            )


@app.command("all")
def all_(
    ctx: typer.Context,
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Skip confirmation")] = False,
):
    """Delete ALL CACHE. This includes all transcripts and indexes"""
    if not yes:
        typer.confirm(
            "Delete ALL cache? This will delete all indexes and transcripts. Continue?",
            abort=True,
        )
    workspace = ctx.obj
    transcript_result, index_result = purge_all(workspace)

    typer.secho(f"✓ Deleted {transcript_result.count} transcripts", fg=typer.colors.GREEN)
    typer.secho(
        f"✓ Deleted {index_result.index_count} Indexes ({index_result.chunk_count} chunks)",
        fg=typer.colors.GREEN,
    )
