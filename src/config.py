"""TOML configuration and validation."""
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

KEYS = {"package", "repository", "test_mode", "version", "ascii_tree"}
NAME = r"[A-Za-z0-9_][A-Za-z0-9_.-]*"
VERSION = r"[A-Za-z0-9][A-Za-z0-9_.+-]*"


@dataclass(frozen=True)
class Config:
    """User settings."""
    package: str
    repository: str
    test_mode: bool
    version: str
    ascii_tree: bool


def validate(data):
    """Validate required fields and values."""
    if set(data) != KEYS:
        raise ValueError(f"Expected fields: {', '.join(sorted(KEYS))}")
    for key in ("test_mode", "ascii_tree"):
        if type(data[key]) is not bool:
            raise ValueError(f"{key}: expected boolean")
    for key in ("package", "repository", "version"):
        if not isinstance(data[key], str) or not data[key].strip():
            raise ValueError(f"{key}: expected nonempty string")
    pattern = r"[A-Z]+" if data["test_mode"] else f"{NAME}:{NAME}"
    if not re.fullmatch(pattern, data["package"]):
        raise ValueError("package: invalid name")
    if not re.fullmatch(VERSION, data["version"]):
        raise ValueError("version: invalid version")
    return Config(**data)


def load_config(path):
    """Read TOML and validate URL or test file."""
    path = Path(path)
    config = validate(tomllib.loads(path.read_text(encoding="utf-8")))
    if config.test_mode:
        source = (path.parent / config.repository).resolve()
        if not source.is_file():
            raise ValueError("repository: file not found")
        return Config(config.package, str(source), True,
                      config.version, config.ascii_tree)
    url = urlparse(config.repository)
    if url.scheme not in ("http", "https") or not url.netloc:
        raise ValueError("repository: expected HTTP(S) URL")
    return config
