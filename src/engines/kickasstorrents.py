# VERSION: 1.3
# AUTHORS: LightDestory (https://github.com/LightDestory) and Snake
# CONTRIBUTORS: Parallel detail magnet resolution & bounded pagination

from concurrent.futures import ThreadPoolExecutor
import html
import re
from urllib.parse import quote, unquote

from helpers import retrieve_url
from novaprinter import prettyPrinter


class kickasstorrents:
    """qBittorrent search plugin for katcr.to with parallel magnet resolution."""

    url = "https://katcr.to/"
    name = "Kickasstorrents"

    supported_categories = {
        "all": "",
        "movies": "movies",
        "tv": "tv",
        "music": "music",
        "games": "games",
        "anime": "anime",
        "software": "apps",
    }

    _TR_RE = re.compile(r'<tr class="(?:odd|even)"\s*>.*?</tr>', re.S)
    _ROW_RE = re.compile(
        r'<div class="torrentname">.*?<a href="([^"]+)"\s+class="cellMainLink">\s*(.*?)\s*</a>'
        r'.*?<td[^>]*>\s*([\d.,]+\s*(?:TB|GB|MB|KB))\s*</td>'
        r'.*?<td class="green center">\s*([0-9,]+)\s*</td>'
        r'.*?<td class="red lasttd center">\s*([0-9,]+)\s*</td>',
        re.S,
    )
    _MAGNET_RE = re.compile(r'"(magnet:[^"]+)"')

    def download_torrent(self, info: str) -> None:
        print(info + " " + info)

    def _resolve_row(self, item: tuple[str, str, str, str, str]) -> dict[str, str] | None:
        rel_href, title, size, seeds, leech = item
        detail_link = f"{self.url}{rel_href.lstrip('/')}"
        page_html = retrieve_url(detail_link)
        m = self._MAGNET_RE.search(page_html) if page_html else None
        if not m:
            return None
        return {
            "link": m.group(1),
            "name": html.unescape(title),
            "size": size.replace(",", ""),
            "seeds": seeds.replace(",", ""),
            "leech": leech.replace(",", ""),
            "engine_url": self.url,
            "desc_link": detail_link,
        }

    def search(self, what: str, cat: str = "all") -> None:
        cat_slug = self.supported_categories.get(cat.lower(), "")
        category = "" if not cat_slug else f"category/{cat_slug}/"
        seen_links: set[str] = set()

        query = quote(unquote(what).strip())
        for counter in range(2):
            search_url = f"{self.url}search/{query}/{category}{counter}/"
            page = retrieve_url(search_url)
            if not page:
                break
            cleaned = re.sub(r"<strong[^>]*>|</strong>", "", page)
            rows: list[tuple[str, str, str, str, str]] = []
            for tr in self._TR_RE.findall(cleaned):
                m = self._ROW_RE.search(tr)
                if m:
                    rows.append((m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)))
            if not rows:
                break

            with ThreadPoolExecutor(max_workers=10) as pool:
                for res in pool.map(self._resolve_row, rows):
                    if res is not None and res["link"] not in seen_links:
                        seen_links.add(res["link"])
                        prettyPrinter(res)
