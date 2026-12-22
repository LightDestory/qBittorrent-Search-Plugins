# VERSION: 1.3
# AUTHORS: LightDestory (https://github.com/LightDestory)
# CONTRIBUTORS: Updated for limetorrents.lol & magnet resolution

import html
from html.parser import HTMLParser
import re
from urllib.parse import quote, unquote

from helpers import retrieve_url
from novaprinter import prettyPrinter


class limetorrents:
    """qBittorrent search plugin for limetorrents.lol."""

    url = "https://www.limetorrents.lol/"
    name = "LimeTorrents"
    supported_categories = {
        "all": "all",
        "anime": "anime",
        "movies": "movies",
        "music": "music",
        "tv": "tv",
        "software": "applications",
        "games": "games",
    }

    _BTIH_RE = re.compile(r"/torrent/([A-Fa-f0-9]{40})\.torrent", re.I)
    _MAGNET_RE = re.compile(r'href="(magnet:\?xt=urn:btih:[^"]+)"', re.I)
    _DEFAULT_TRACKERS = (
        "&tr=udp%3A%2F%2Ftracker.opentrackr.org%3A1337%2Fannounce"
        "&tr=udp%3A%2F%2Fopen.stealth.si%3A80%2Fannounce"
        "&tr=udp%3A%2F%2Ftracker.torrent.eu.org%3A451%2Fannounce"
    )

    class _TableParser(HTMLParser):
        def __init__(self, base_url: str) -> None:
            super().__init__()
            self.base_url = base_url.rstrip("/")
            self.in_table = False
            self.in_row = False
            self.col_idx = -1
            self.capture_col = False
            self.current: dict[str, str] = {}
            self.items: list[dict[str, str]] = []

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            attr_map = dict(attrs)
            if tag == "table" and "table2" in (attr_map.get("class") or ""):
                self.in_table = True
                return
            if not self.in_table:
                return
            if tag == "tr" and attr_map.get("bgcolor") in ("#F4F4F4", "#FFFFFF"):
                self.in_row = True
                self.col_idx = -1
                self.current = {"engine_url": self.base_url + "/"}
                return
            if not self.in_row:
                return
            if tag == "td":
                self.col_idx += 1
                self.capture_col = self.col_idx in (2, 3, 4)
            elif self.col_idx == 0 and tag == "a" and attr_map.get("href"):
                href = attr_map["href"] or ""
                if href.startswith("http") and ".torrent" in href:
                    self.current["_itorrent"] = href
                elif href.startswith("/") and href.endswith(".html"):
                    full = self.base_url + href
                    self.current["desc_link"] = full
                    self.current["link"] = full

        def handle_data(self, data: str) -> None:
            if not self.in_row:
                return
            text = data.strip()
            if not text:
                return
            if self.col_idx == 0 and "desc_link" in self.current:
                self.current["name"] = self.current.get("name", "") + text
            elif self.capture_col:
                field = {2: "size", 3: "seeds", 4: "leech"}[self.col_idx]
                self.current[field] = self.current.get(field, "") + text

        def handle_endtag(self, tag: str) -> None:
            if tag == "td":
                self.capture_col = False
            elif tag == "tr" and self.in_row:
                self.in_row = False
                if self.current.get("desc_link") and self.current.get("name"):
                    self.items.append(self.current)
            elif tag == "table" and self.in_table:
                self.in_table = False

    def download_torrent(self, info: str) -> None:
        clean_info = unquote(info).strip()
        if clean_info.startswith("magnet:?"):
            print(clean_info + " " + clean_info)
            return
        page_html = retrieve_url(clean_info)
        if page_html:
            m = self._MAGNET_RE.search(page_html)
            if m:
                print(html.unescape(m.group(1)) + " " + info)
                return
        print(info + " " + info)

    def _emit_row(self, item: dict[str, str]) -> None:
        title = html.unescape(" ".join(item["name"].split()))
        itorrent = item.get("_itorrent", "")
        m_hash = self._BTIH_RE.search(itorrent)
        if m_hash:
            link = f"magnet:?xt=urn:btih:{m_hash.group(1)}&dn={quote(title)}{self._DEFAULT_TRACKERS}"
        else:
            link = item["desc_link"]
        prettyPrinter(
            {
                "link": link,
                "name": title,
                "size": item.get("size", "-1").replace(",", ""),
                "seeds": item.get("seeds", "-1").replace(",", ""),
                "leech": item.get("leech", "-1").replace(",", ""),
                "engine_url": self.url,
                "desc_link": item["desc_link"],
            }
        )

    def search(self, what: str, cat: str = "all") -> None:
        query = quote(unquote(what).strip()).replace("%20", "-")
        cat_slug = self.supported_categories.get(cat.lower(), "all")
        seen_desc: set[str] = set()

        for page in range(1, 4):
            page_url = f"{self.url}search/{cat_slug}/{query}/{page}/"
            body = retrieve_url(page_url, unescape_html_entities=False)
            if not body:
                break
            parser = self._TableParser(self.url)
            parser.feed(body)
            parser.close()
            if not parser.items:
                break
            new_rows = 0
            for row in parser.items:
                dl = row["desc_link"]
                if dl in seen_desc:
                    continue
                seen_desc.add(dl)
                self._emit_row(row)
                new_rows += 1
            if new_rows == 0:
                break
