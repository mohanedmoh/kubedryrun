"""Files that the engine keeps in .kubedryrun/. They belong to the owner of the repo, not to root."""

import os
from pathlib import Path

from . import ROOT, proxy

STORE = ROOT / ".kubedryrun"


def save(name: str, text: str) -> Path:
    path = STORE / name
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_name(path.name + ".new")
    new.write_text(proxy.hide_login(text))  # the log of kind has the settings of a cluster in it
    os.replace(new, path)  # in one step, so a crash leaves the old file or the new one, and nothing in between
    give_back(path)
    return path


def give_back(path: Path) -> None:
    """The engine may run as root. Files in the repo must still be the user's."""
    owner = ROOT.stat()
    while path != ROOT and path.is_relative_to(ROOT):
        if path.stat().st_uid != owner.st_uid:
            os.chown(path, owner.st_uid, owner.st_gid)
        path = path.parent


def append(name: str, line: str) -> None:
    """Adds a line, always on a line of its own: a crash can leave half a line behind."""
    path = STORE / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab+") as file:
        if file.tell():
            file.seek(-1, os.SEEK_END)
            line = line if file.read(1) == b"\n" else "\n" + line
        file.write(line.encode() + b"\n")
    give_back(path)
