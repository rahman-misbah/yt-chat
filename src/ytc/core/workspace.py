import re
import shutil
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ytc.core.chroma import clear_chroma_cache

_NAME_REGEX = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}")


##### Manifest
# Errors
class InvalidManifestError(Exception):
    pass


# Classes
class Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    manifest_version: Annotated[int, Field(default=1, ge=1, description="Manifest Version")]
    created_at: Annotated[
        datetime,
        Field(default_factory=lambda: datetime.now(UTC), description="Manifest creation timestamp"),
    ]


# Functions
def write_manifest(manifest: Manifest, path: Path) -> None:
    tmp = path.with_name(path.name + ".tmp")

    try:
        tmp.write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def read_manifest(path: Path) -> Manifest:
    try:
        manifest = Manifest.model_validate_json(path.read_text(encoding="utf-8"))
    except ValidationError:
        raise InvalidManifestError(f"Manifest {path!r} is invalid") from None

    return manifest


##### Workspace
# Errors
class InvalidWorkspaceNameError(Exception):
    pass


class WorkspaceExistsError(Exception):
    pass


class WorkspaceNotFoundError(Exception):
    pass


# Classes
@dataclass(frozen=True)
class Workspace:
    name: str
    root: Path

    def __post_init__(self):
        if _NAME_REGEX.fullmatch(self.name) is None:
            raise InvalidWorkspaceNameError(
                f"Invalid workspace name {self.name!r}: use letters, digits, '-' or '_', "
                "starting with a letter or digit (max 64 characters)."
            )

    # Properties
    @property
    def manifest_path(self) -> Path:
        return self.root / "workspace.json"

    @property
    def chroma_path(self) -> Path:
        return self.root / "chroma"

    # Methods
    def load_manifest(self) -> Manifest:
        return read_manifest(self.manifest_path)


@dataclass(frozen=True)
class WorkspaceListing:
    valid: list[Workspace] = field(default_factory=list)
    broken: list[str] = field(default_factory=list)

    @property
    def valid_count(self) -> int:
        return len(self.valid)

    @property
    def broken_count(self) -> int:
        return len(self.broken)


# Functions
def create_workspace(name: str, workspaces_dir: Path) -> Workspace:
    # TODO: folder exists without a manifest (crash between mkdir and write)
    # -> repair or clearer error
    ws = _workspace_at(name, workspaces_dir)

    try:
        ws.root.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        raise WorkspaceExistsError(f"Workspace {name!r} already exists!") from None

    write_manifest(Manifest(), ws.manifest_path)

    return ws


def resolve_workspace(name: str, workspaces_dir: Path) -> Workspace:
    ws = _workspace_at(name, workspaces_dir)

    if not ws.manifest_path.is_file():
        raise WorkspaceNotFoundError(f"Workspace {name!r} not found!")

    ws.load_manifest()  # Fail early if manifest is invalid

    return ws


def list_workspaces(workspaces_dir: Path) -> WorkspaceListing:
    if not workspaces_dir.is_dir():  # Workspaces directory doesn't exist
        return WorkspaceListing()

    dir_names = sorted(file.name for file in workspaces_dir.iterdir() if file.is_dir())
    valid_workspaces = []
    broken_workspaces = []

    for name in dir_names:
        try:
            ws = resolve_workspace(name, workspaces_dir)
        except (InvalidWorkspaceNameError, WorkspaceNotFoundError):
            continue
        except InvalidManifestError:
            broken_workspaces.append(name)
        else:
            valid_workspaces.append(ws)

    return WorkspaceListing(valid_workspaces, broken_workspaces)


def delete_workspace(name: str, workspaces_dir: Path) -> None:
    ws = _workspace_at(name, workspaces_dir)

    if not ws.manifest_path.is_file():
        raise WorkspaceNotFoundError(f"Workspace {ws.name!r} not found!")

    shutil.rmtree(ws.root)
    clear_chroma_cache()


# Helper Functions
def _workspace_at(name: str, workspaces_dir: Path) -> Workspace:
    return Workspace(name, workspaces_dir / name)
