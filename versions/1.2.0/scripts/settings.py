"""Public URLs and filenames for the current release and its versioned copy."""
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parents[1]
VERSION = "1.2.0"
MODULE_SOURCES = ("IPCheck", "HKBank", "Software")
AI_SOURCES = ("OpenAI", "Claude", "Gemini")
SOURCES = MODULE_SOURCES + AI_SOURCES


@dataclass(frozen=True)
class Layout:
    name: str
    cdn: str


STABLE = Layout("Smoooth", "https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main")
VERSIONED = Layout(f"{STABLE.name}{VERSION}", f"{STABLE.cdn}/versions/{VERSION}")
# The local ZIP and its embedded profiles keep the release name.
CONFIG_NAME = VERSIONED.name
REPO_CDN = VERSIONED.cdn
