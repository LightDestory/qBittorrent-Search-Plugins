# -*- coding: utf-8 -*-
# VERSION: 1.0
# LICENSING INFORMATION: GPL-3.0
# AUTHORS: 97Dhub (https://97d.org)

from datetime import datetime
import inspect
import json
from urllib.parse import unquote, urlencode
import urllib.request

from helpers import retrieve_url
from novaprinter import prettyPrinter


class site_97d(object):
    url = "https://97d.org"
    name = "97D"
    supported_categories = {
        "all": "0_0",
        "anime": "1_1",
        "books": "1_4",
        "games": "1_3",
        "pictures": "2_1",
    }
    _preferred_locales = ("en",)
    _max_pages = 3

    def _fetch_raw_json(self, endpoint):
        try:
            supports_raw = "unescape_html_entities" in inspect.signature(retrieve_url).parameters
        except (TypeError, ValueError):
            supports_raw = False
        if supports_raw:
            return retrieve_url(endpoint, unescape_html_entities=False)
        req = urllib.request.Request(
            endpoint,
            headers={"Accept": "application/json", "User-Agent": "qBittorrent-97d/1.0"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read().decode("utf-8", errors="replace")

    def _pick_title(self, item, tid):
        translations = item.get("name_translations")
        if isinstance(translations, dict):
            for loc in self._preferred_locales:
                translated = translations.get(loc)
                if isinstance(translated, str) and translated.strip():
                    return translated.strip()
        raw_name = item.get("name")
        if isinstance(raw_name, str) and raw_name.strip():
            return raw_name.strip()
        return f"Torrent #{tid}"

    def _parse_pub_date(self, raw_date):
        if not isinstance(raw_date, str) or not raw_date.strip():
            return -1
        try:
            return int(datetime.fromisoformat(raw_date.strip().replace("Z", "+00:00")).timestamp())
        except ValueError:
            return -1

    def search(self, what, cat="all"):
        query_text = unquote(what or "").strip()
        category = self.supported_categories.get(cat, "0_0")
        for page in range(1, self._max_pages + 1):
            params = urlencode({
                "q": query_text,
                "c": category,
                "s": "id",
                "o": "desc",
                "p": page,
            })
            raw = self._fetch_raw_json(f"{self.url}/api/v3/torrents?{params}")
            try:
                data = json.loads(raw)
            except (TypeError, ValueError):
                break
            if not isinstance(data, dict):
                break
            items = data.get("items")
            if not isinstance(items, list) or not items:
                break
            for item in items:
                if not isinstance(item, dict):
                    continue
                tid = item.get("id")
                if not isinstance(tid, int) or isinstance(tid, bool) or tid <= 0:
                    continue
                magnet = item.get("magnet")
                link = (
                    magnet.strip()
                    if isinstance(magnet, str) and magnet.strip().lower().startswith("magnet:")
                    else f"{self.url}/download/{tid}.torrent"
                )
                size_val = item.get("size")
                size = f"{size_val} B" if isinstance(size_val, int) and not isinstance(size_val, bool) and size_val >= 0 else "-1"
                seeders = item.get("seeders")
                leechers = item.get("leechers")
                prettyPrinter({
                    "link": link,
                    "name": self._pick_title(item, tid),
                    "size": size,
                    "seeds": seeders if isinstance(seeders, int) and not isinstance(seeders, bool) and seeders >= 0 else -1,
                    "leech": leechers if isinstance(leechers, int) and not isinstance(leechers, bool) and leechers >= 0 else -1,
                    "engine_url": self.url,
                    "desc_link": f"{self.url}/view/{tid}",
                    "pub_date": self._parse_pub_date(item.get("created_at")),
                })
            meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
            per_page = meta.get("per_page")
            total = meta.get("total")
            valid_per_page = isinstance(per_page, int) and not isinstance(per_page, bool) and per_page > 0
            valid_total = isinstance(total, int) and not isinstance(total, bool) and total >= 0
            if valid_per_page and len(items) < per_page:
                break
            if valid_per_page and valid_total and page * per_page >= total:
                break