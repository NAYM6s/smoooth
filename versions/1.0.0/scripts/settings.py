"""Release paths are relative to this file, independent of the caller's cwd."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.0.0"
CONFIG_NAME = f"Smoooth{VERSION}"
REPO_CDN = f"https://cdn.jsdelivr.net/gh/NAYM6s/smoooth@main/versions/{VERSION}"
SOURCES = ("HKBank", "Software", "IPCheck")
