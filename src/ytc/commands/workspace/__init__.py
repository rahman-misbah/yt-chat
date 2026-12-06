import typer

from ytc.commands.workspace.ls import list_command

workspace_app = typer.Typer(name="workspace", no_args_is_help=True)

workspace_app.command("ls")(list_command)

__all__ = ["workspace_app"]
