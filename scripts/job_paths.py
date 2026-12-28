"""Resolve user-selected project folders separately from paths supplied in job JSON."""
from __future__ import annotations

import os
from pathlib import Path, PureWindowsPath


def _local(value):
    if not isinstance(value, (str, Path)) or not str(value).strip():
        raise ValueError("Expected a local project path")
    name = str(value)
    win = PureWindowsPath(name)
    if (name.replace("\\", "/").startswith("//") or "\0" in name
            or ":" in name[len(win.drive):]
            or (win.drive and (not win.is_absolute() or os.name != "nt"))):
        raise ValueError("Expected an ordinary local path, not a network or device path")
    return Path(value)


def _folder(path):
    resolved = _local(path).resolve(strict=True)
    if not _local(resolved).is_dir():
        raise ValueError("Choose an existing local input directory")
    return resolved


class JobPaths:
    """Only callers can grant extra input folders or select a shared library."""

    def __init__(self, base, input_dirs=(), library_dir=None):
        self.root = _folder(base)
        self.readable = (self.root, *(_folder(d) for d in input_dirs))
        self.override = _local(_local(library_dir).resolve()) if library_dir is not None else None

    @classmethod
    def for_job(cls, base):
        return base if isinstance(base, cls) else cls(base)

    def input(self, value, *, relative_to=None):
        origin = self.root if relative_to is None else relative_to
        path = _local((origin / _local(value)).resolve())
        if not any(path.is_relative_to(base) for base in self.readable):
            raise ValueError("Input outside project. Place the file with the job or select its folder with --input-dir")
        if not path.is_file():
            raise ValueError("Expected an existing project file")
        return path

    def library(self, location):
        if self.override is not None:
            return self.override
        root = _local((self.root / _local(location)).resolve())
        if root == self.root or not root.is_relative_to(self.root):
            raise ValueError("Use a subfolder for the case library or select a separate --library-dir")
        return root
