from typing import Annotated

import typer

from ytc.config import WORKSPACES_DIR
from ytc.core.workspace import (
    InvalidWorkspaceNameError,
    WorkspaceExistsError,
    create_workspace,
)


def create_command(
    name: Annotated[str | None, typer.Argument(help="Name of the workspace")] = None,
):
    """Create a new workspace"""
    if name is None:
        name = typer.prompt("Workspace Name")

    try:
        create_workspace(name, WORKSPACES_DIR)

    except (InvalidWorkspaceNameError, WorkspaceExistsError) as e:
        typer.secho(str(e), fg=typer.colors.RED)
        raise typer.Exit(code=1) from None
