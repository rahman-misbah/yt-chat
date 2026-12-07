import typer

from ytc.commands.workspace.create import create_command
from ytc.commands.workspace.ls import list_command
from ytc.commands.workspace.rm import delete_command, prune_command

workspace_app = typer.Typer(name="workspace", no_args_is_help=True)

workspace_app.command("create")(create_command)
workspace_app.command("ls")(list_command)
workspace_app.command("rm")(delete_command)
workspace_app.command("prune")(prune_command)

__all__ = ["workspace_app"]
