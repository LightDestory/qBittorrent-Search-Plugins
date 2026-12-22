# VERSION: 1.2
# AUTHORS: LightDestory (https://github.com/LightDestory)
# CONTRIBUTORS: Bounded pagination & cleaned public trackers

import html
import re
from urllib.parse import quote, unquote

from helpers import retrieve_url
from novaprinter import prettyPrinter


class filemood:
    """qBittorrent search plugin for filemood.com."""

    url = "https://filemood.com/"
    name = "FileMood"

    _DEFAULT_TRACKERS = (
        "&tr=udp%3A%2F%2Ftracker.opentrackr.org%3A1337%2Fannounce"
        "&tr=udp%3A%2F%2Fopen.stealth.si%3A80%2Fannounce"
        "&tr=udp%3A%2F%2Ftracker.torrent.eu.org%3A451%2Fannounce"
        "&tr=udp%3A%2F%2Fopen.demonii.com%3A1337%2Fannounce"
    )
    _ROW_RE = re.compile(
        r'.+?href="([^"]*?([a-z0-9]{40})[^"]*?)" title="([^"]+)".+?b>([0-9,]+)/([0-9,]+).+?([0-9,.]+\s?(?:TB|GB|MB|KB))',
        re.I,
    )

    def download_torrent(self, info: str) -> None:
        unquoted = unquote(info)
        print(unquoted + " " + unquoted)

    def search(self, what: str, cat: str = "all") -> None:
        query = quote(unquote(what).strip()).replace("%20", "+")
        seen_hashes: set[str] = set()

        # Single page per search avoids triggering FileMood's strict HTTP 429 rate limit
        for page in range(0, 1):
            page_url = f"{self.url}result?q={query}+in%3Atitle&f={page * 20}"
            raw = retrieve_url(page_url)
            if not raw:
                break
            compact = re.sub(r"\s+", " ", raw).strip()
            tables = re.findall(r"<table>.+?</table>", compact)[7:]
            if not tables:
                break

            page_hits = 0
            for tr in tables:
                m = self._ROW_RE.search(tr)
                if not m:
                    continue
                btih = m.group(2).lower()
                if btih in seen_hashes:
                    continue
                seen_hashes.add(btih)

                title = html.unescape(m.group(3)).strip()
                desc_link = f"{self.url[:-1]}{m.group(1)}"
                magnet = f"magnet:?xt=urn:btih:{btih}&dn={quote(title)}{self._DEFAULT_TRACKERS}"
                prettyPrinter(
                    {
                        "link": magnet,
                        "name": title,
                        "size": m.group(6).replace(",", ""),
                        "seeds": m.group(4).replace(",", ""),
                        "leech": m.group(5).replace(",", ""),
                        "engine_url": self.url,
                        "desc_link": desc_link,
                    }
                )
                page_hits += 1

            if page_hits == 0:
                break
