"""Keep the shared route order while reducing FlClash's network dependencies."""
import re

from routing import ACL
from settings import ROOT

MEDIA_URL = f"{ACL}/ChinaMedia.list"
MEDIA_SOURCE = ROOT / "sources/ChinaMedia.flclash.list"
OLD_IQIYI = r"URL-REGEX,^https?:\/\/int[\w-\.]+iqiyi\.com"
NEW_IQIYI = r"URL-REGEX,^https?:\/\/int[\w.\-]+iqiyi\.com"


def check_regex(row, source):
    """A portable syntax check. Run check_flclash_core.py for the native dialect."""
    if row.startswith("URL-REGEX,"):
        try:
            re.compile(row.split(",", 1)[1])
        except re.error as exc:
            raise ValueError(f"{source}: invalid FlClash URL-REGEX ({exc})") from exc


def media_rules():
    rows = [line for raw in MEDIA_SOURCE.read_text(encoding="utf-8").splitlines()
            if (line := raw.partition("#")[0].strip())]
    if rows.count(NEW_IQIYI) != 1 or OLD_IQIYI in rows:
        raise ValueError("Expected the reviewed FlClash iQIYI rule")
    for row in rows:
        check_regex(row, MEDIA_SOURCE.name)
    return rows


def check_media_sync(upstream):
    # The domain overlap audit can share the Clash table only while the two
    # sources agree apart from this reviewed URL expression.
    if [NEW_IQIYI if row == OLD_IQIYI else row for row in upstream] != media_rules():
        raise ValueError("ChinaMedia changed upstream. Review the FlClash snapshot before releasing.")


def flclash_providers(providers, sources, layout):
    # Local ZIP builds have already expanded all six custom lists in the rules.
    payloads = {f"{layout.cdn}/rules/Clash/{name}.yaml": rows for name, rows in sources.items()}
    payloads[MEDIA_URL] = media_rules()
    return {
        name: ({"type": "inline", "behavior": "classical", "payload": payloads[spec["url"]]}
               if spec["url"] in payloads else spec)
        for name, spec in providers.items()
    }
