import typer

from ytc.commands import cache_app

app = typer.Typer(help="Control YouTube Chat via CLI", no_args_is_help=True)
app.add_typer(cache_app, name="cache")

# @app.callback()
# def

if __name__ == "__main__":
    app()
