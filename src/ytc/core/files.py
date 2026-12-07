from pathlib import Path


def atomic_write(path: Path, text: str, encoding: str = "utf-8") -> None:
    tmp = path.with_name(path.name + ".tmp")

    try:
        tmp.write_text(text, encoding=encoding)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
