from difflib import get_close_matches
from typing import Annotated

import typer

import ytc.core.workspace as ytc_ws
from ytc.commands import cache_app, workspace_app
from ytc.config import DEFAULT_WORKSPACE, WORKSPACES_DIR

app = typer.Typer(help="Control YouTube Chat via CLI", no_args_is_help=True)
app.add_typer(cache_app, name="cache")
app.add_typer(workspace_app, name="workspace")


def _fail(message: str) -> None:
    typer.secho(message, fg=typer.colors.RED, err=True)
    raise typer.Exit(code=1)


@app.callback()
def global_options(
    ctx: typer.Context,
    workspace: Annotated[
        str, typer.Option("--workspace", "-w", help="Workspace to use")
    ] = DEFAULT_WORKSPACE,
):
    try:
        ws = ytc_ws.resolve_workspace(workspace, WORKSPACES_DIR)

    except ytc_ws.WorkspaceNotFoundError:
        if workspace != DEFAULT_WORKSPACE:
            names = [w.name for w in ytc_ws.list_workspaces(WORKSPACES_DIR).valid]
            hint = get_close_matches(workspace, names, n=1)
            suggestion = f"Did you mean {hint[0]!r}?" if hint else ""
            _fail(
                f"Workspace {workspace!r} doesn't exist. {suggestion}\n"
                f"Create it with: ytc workspace create {workspace}"
            )

        # Policy: the default workspace is created automatically on first use
        try:
            ws = ytc_ws.create_workspace(DEFAULT_WORKSPACE, WORKSPACES_DIR)

        except ytc_ws.WorkspaceExistsError:
            # Repair default, using the fixed manifest config
            ws = ytc_ws.Workspace(DEFAULT_WORKSPACE, WORKSPACES_DIR / DEFAULT_WORKSPACE)
            ytc_ws.write_manifest(ytc_ws.Manifest(), ws.manifest_path)

    except (ytc_ws.InvalidWorkspaceNameError, ytc_ws.InvalidManifestError) as e:
        # TODO: For broken manifests on default, check version, then repair if possible
        _fail(str(e))

    ctx.obj = ws


if __name__ == "__main__":
    app()
