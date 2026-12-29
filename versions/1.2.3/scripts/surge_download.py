"""Build the reviewed Surge download block without modifying other clients' providers."""
import re

from settings import ROOT

SNAPSHOT = ROOT / "sources/Download.list"
NOTICE = """# Embedded Download rules adapted from ACL4SSR under CC BY-SA 4.0.
# https://github.com/ACL4SSR/ACL4SSR/blob/641b39c699024bb2f3815fed2a0e20acae58ab98/Clash/Download.list
# https://creativecommons.org/licenses/by-sa/4.0/
# Smoooth removed optional BT wildcards and bounded two 360 prefixes."""
# Surge searches for a match anywhere in a URL. Only the boolean result
# matters. Preserve the minimum prefix length and literal dot where required.
_REWRITES = {
    r"(.+.|^)(360|so|qihoo|360safe|qhimg|360totalsecurity|yunpan).(cn|com)":
        r"(..|^)(360|so|qihoo|360safe|qhimg|360totalsecurity|yunpan).(cn|com)",
    r"(.+.)?(torrent|announce.php?passkey=|tracker|BitTorrent|bt_key|ed2k|find_node|get_peers|info_hash|magnet:|peer_id=|xunlei)(..+)?":
        r"(torrent|announce.php?passkey=|tracker|BitTorrent|bt_key|ed2k|find_node|get_peers|info_hash|magnet:|peer_id=|xunlei)",
    r"(.+\.|^)(360|so)\.(cn|com)": r"(.\.|^)(360|so)\.(cn|com)",
}


def _active(text):
    return [line for raw in text.lstrip("\ufeff").splitlines()
            if (line := raw.strip()) and not line.startswith(("#", ";", "//"))]


def check_download_sync(text):
    # Preserve regex punctuation, row order and duplicates during comparison.
    if _active(text) != _active(SNAPSHOT.read_text(encoding="utf-8")):
        raise ValueError("Download.list changed upstream. Review the Surge snapshot and rerun the regex checks.")


def download_rules():
    rows = _active(SNAPSHOT.read_text(encoding="utf-8"))
    changed = set()
    result = []
    for line in rows:
        kind, _, value = line.partition(",")
        if (not value or "," in value or kind not in
                {"DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "PROCESS-NAME", "URL-REGEX"}):
            raise ValueError(f"Unexpected Download.list rule: {line}")
        if kind == "URL-REGEX":
            if value in _REWRITES:
                changed.add(value)
                value = _REWRITES[value]
            try:
                re.compile(value)
            except re.error as error:
                raise ValueError(f"Invalid Download.list expression: {error}") from error
        result.append(f"{kind},{value},软件分流")
    if len(rows) != 22 or len(set(result)) != 22 or changed != _REWRITES.keys():
        raise ValueError("Expected all 22 Download.list rules and three reviewed rewrites")
    return result
