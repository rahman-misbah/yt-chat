import typer

from .purge import app as purge_app

cache_app = typer.Typer(name="cache", no_args_is_help=True)

cache_app.add_typer(purge_app, name="purge")

__all__ = ["cache_app"]
