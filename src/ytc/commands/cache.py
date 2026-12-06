import typer

from .cache_commands import purge_app

app = typer.Typer(name="cache", no_args_is_help=True)


# Purge
app.add_typer(purge_app, name="purge")
