# VERSION: 1.1
# AUTHORS: LightDestory (https://github.com/LightDestory)
# CONTRIBUTORS: Community update for torrentgalaxy.one

import datetime
import html
import re
from urllib.parse import quote, unquote

from helpers import retrieve_url
from novaprinter import prettyPrinter


class torrentgalaxy:
    """qBittorrent search plugin for torrentgalaxy.one."""

    url = "https://torrentgalaxy.one"
    name = "TorrentGalaxy"
    supported_categories = {
        "all": "",
        "movies": "category:Movies:",
        "tv": "category:TV:",
        "music": "category:Music:",
        "games": "category:Games:",
        "anime": "category:Anime:",
        "software": "category:Apps:",
        "books": "category:Books:",
    }

    _ROW_SPLIT = re.compile(r'<div class=["\']tgxtablerow\b')
    _TITLE_RE = re.compile(
        r'<a[^>]*class=["\']txlight["\'][^>]*title=["\']([^"\']+)["\'][^>]*href=["\'](/post-detail/[^"\']+)["\']',
        re.S,
    )
    _MAGNET_RE = re.compile(r'href=["\'](magnet:\?xt=[^"\']+)["\']')
    _SIZE_RE = re.compile(r'<span[^>]*badge-secondary[^>]*>([^<]+)</span>')
    _PEERS_RE = re.compile(
        r'Seeders/Leechers["\'][^>]*>\s*\[<font[^>]*><b>(\d+)</b></font>/<font[^>]*><b>(\d+)</b></font>\]',
        re.S,
    )
    _DATE_RE = re.compile(r'<small class=["\']added-date["\']>([^<]+)</small>')

    def download_torrent(self, info: str) -> None:
        print(info + " " + info)

    def _parse_date(self, raw: str) -> int:
        text = raw.strip()
        try:
            return int(datetime.datetime.strptime(text, "%d/%m/%y %H:%M").timestamp())
        except ValueError:
            return -1

    def _parse_page(self, html_text: str) -> int:
        chunks = self._ROW_SPLIT.split(html_text)
        count = 0
        for row in chunks[1:]:
            magnet_m = self._MAGNET_RE.search(row)
            title_m = self._TITLE_RE.search(row)
            if not magnet_m or not title_m:
                continue

            size_m = self._SIZE_RE.search(row)
            peers_m = self._PEERS_RE.search(row)
            date_m = self._DATE_RE.search(row)

            prettyPrinter(
                {
                    "link": html.unescape(magnet_m.group(1)),
                    "name": html.unescape(title_m.group(1).strip()),
                    "size": size_m.group(1).replace("\xa0", " ").strip() if size_m else "-1",
                    "seeds": int(peers_m.group(1)) if peers_m else -1,
                    "leech": int(peers_m.group(2)) if peers_m else -1,
                    "engine_url": self.url,
                    "desc_link": self.url + title_m.group(2),
                    "pub_date": self._parse_date(date_m.group(1)) if date_m else -1,
                }
            )
            count += 1
        return count

    def search(self, what: str, cat: str = "all") -> None:
        query = quote(unquote(what).strip())
        cat_prefix = self.supported_categories.get(cat.lower(), "")
        headers = {"Cookie": "tgok=1"}
        for page in (1, 2):
            page_url = f"{self.url}/get-posts/{cat_prefix}keywords:{query}/?page={page}"
            webpage = retrieve_url(page_url, custom_headers=headers)
            if not webpage or self._parse_page(webpage) < 50:
                break
