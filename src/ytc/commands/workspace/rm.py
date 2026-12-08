import shutil
from typing import Annotated

import typer

from ytc.core.workspace import (
    InvalidWorkspaceNameError,
    Workspace,
    delete_workspace,
    list_workspaces,
)
from ytc.settings import WORKSPACES_DIR


def delete_command(
    name: Annotated[str | None, typer.Argument(help="name of the workspace to delete")] = None,
    all_: Annotated[bool, typer.Option("--all", "-a", help="Delete all workspaces")] = False,
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Skip confirmation")] = False,
):
    """Deletes a workspace by name"""
    # "name" passed and "all" flag set, bad argument combination
    if name and all_:
        raise typer.BadParameter("Either pass a workspace name or use the --all flag, not both")

    # "all" flag set
    if all_:
        workspaces = list_workspaces(WORKSPACES_DIR)

        if not yes:
            typer.secho("Workspaces found:")

            typer.secho(f"Valid ({workspaces.valid_count}):")
            for ws in workspaces.valid:
                typer.secho(f"- {ws.name}")

            typer.secho()

            typer.secho(f"Broken ({workspaces.broken_count}):")
            for ws_name in workspaces.broken:
                typer.secho(f"- {ws_name}")

            typer.confirm(
                f"Remove {workspaces.valid_count + workspaces.broken_count} workspace(s)?",
                abort=True,
            )

        for ws in workspaces.valid:
            delete_workspace(ws.name, WORKSPACES_DIR)

        for ws_name in workspaces.broken:
            ws_path = WORKSPACES_DIR / ws_name
            shutil.rmtree(ws_path)

        typer.secho(
            f"✓ Removed {workspaces.valid_count + workspaces.broken_count} workspace(s)!",
            fg=typer.colors.GREEN,
        )

        raise typer.Exit()

    # Interactive "name" prompt
    if not name:
        name = typer.prompt("Workspace name")

    try:
        ws = Workspace(name, WORKSPACES_DIR)
    except InvalidWorkspaceNameError:
        typer.secho(f"{name!r} is an invalid workspace name", fg=typer.colors.RED, err=True)

    workspaces = list_workspaces(WORKSPACES_DIR)

    if ws in workspaces.valid:
        # Found a valid workspace
        if not yes:
            typer.confirm(f"Remove valid workspace {name!r}?", abort=True)
        delete_workspace(name, WORKSPACES_DIR)

        typer.secho(f"✓ Deleted valid workspace {name!r}", fg=typer.colors.GREEN)

        raise typer.Exit()

    if name in workspaces.broken:
        if not yes:
            typer.confirm(f"Remove broken workspace {name!r}?")
        ws_path = WORKSPACES_DIR / name
        shutil.rmtree(ws_path)

        typer.secho(f"✓ Deleted broken workspace {name!r}", fg=typer.colors.GREEN)

        raise typer.Exit()

    typer.secho(f"Workspace {name!r} not found!", fg=typer.colors.RED, err=True)


def prune_command(
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Skip confirmation")] = False,
):
    """Delete all broken workspaces"""
    workspaces = list_workspaces(WORKSPACES_DIR)

    if not yes:
        typer.secho(f"Broken Workspace ({workspaces.broken_count}):")
        for ws_name in workspaces.broken:
            typer.secho(f"- {ws_name}")

        typer.confirm(f"\nRemove {workspaces.broken_count} broken workspace?", abort=True)

    for ws_name in workspaces.broken:
        shutil.rmtree(WORKSPACES_DIR / ws_name)

    typer.secho(f"✓ Deleted {workspaces.broken_count} broken workspace", fg=typer.colors.GREEN)
