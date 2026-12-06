from typing import Annotated

import typer

from ytc.config import WORKSPACES_DIR
from ytc.core.workspace import WorkspaceListing, list_workspaces


def list_command(
    valid: Annotated[bool, typer.Option("--valid", "-v", help="List valid workspaces")] = False,
    broken: Annotated[
        bool, typer.Option("--broken", "-b", help="List all broken workspaces")
    ] = False,
):
    """Lists workspaces"""

    # Verify parameters
    if valid and broken:
        raise typer.BadParameter("give --valid or --broken, not both")

    workspaces = list_workspaces(WORKSPACES_DIR)

    if not valid and not broken:
        print_valid_workspaces(workspaces)
        typer.secho()
        print_broken_workspaces(workspaces)

    elif valid:
        print_valid_workspaces(workspaces)

    elif broken:
        print_broken_workspaces(workspaces)


# Helper functions
def print_valid_workspaces(workspaces: WorkspaceListing) -> None:
    if workspaces.valid_count > 0:
        typer.secho("Valid Workspaces:")
        for ws in workspaces.valid:
            typer.secho(f"  {ws.name}")

    else:
        typer.secho("No valid workspaces found!", fg=typer.colors.YELLOW)


def print_broken_workspaces(workspaces: WorkspaceListing) -> None:
    if workspaces.broken_count > 0:
        typer.secho("Broken Workspaces:", fg=typer.colors.RED)
        for ws in workspaces.broken:
            typer.secho(f"  {ws}", fg=typer.colors.RED)

        typer.secho(
            "\nDelete broken workspaces with: ytc workspace delete --broken",
            fg=typer.colors.YELLOW,
        )

    else:
        typer.secho("No broken workspaces found!", fg=typer.colors.GREEN)
