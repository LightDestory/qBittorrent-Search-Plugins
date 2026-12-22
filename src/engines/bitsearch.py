# VERSION: 2.0
# AUTHORS: LightDestory (https://github.com/LightDestory), updated for bitsearch.eu API

import datetime
import json
from urllib.parse import quote, unquote

from helpers import retrieve_url
from novaprinter import prettyPrinter


_DEFAULT_TRACKERS = (
    "&tr=udp%3A%2F%2Ftracker.opentrackr.org%3A1337%2Fannounce"
    "&tr=udp%3A%2F%2Fopen.stealth.si%3A80%2Fannounce"
    "&tr=udp%3A%2F%2Ftracker.torrent.eu.org%3A451%2Fannounce"
    "&tr=udp%3A%2F%2Fopen.demonii.com%3A1337%2Fannounce"
)


class bitsearch:
    """qBittorrent search plugin for bitsearch.eu JSON API."""

    url = "https://bitsearch.eu"
    name = "BitSearch"
    supported_categories = {
        "all": "",
        "movies": "2",
        "music": "7",
        "games": "6",
        "software": "5",
        "tv": "3",
        "anime": "4",
        "books": "9",
    }

    def download_torrent(self, download_url: str) -> None:
        print(download_url + " " + download_url)

    @staticmethod
    def _parse_iso_ts(value: object) -> int:
        if not isinstance(value, str) or not value:
            return -1
        try:
            iso = value[:-1] + "+00:00" if value.endswith("Z") else value
            return int(datetime.datetime.fromisoformat(iso).timestamp())
        except ValueError:
            return -1

    def search(self, what: str, cat: str = "all") -> None:
        query = quote(unquote(what).strip())
        cat_id = self.supported_categories.get(cat.lower(), "")
        cat_param = f"&category={cat_id}" if cat_id else ""

        for page in range(1, 4):
            api_url = f"{self.url}/api/v1/search?q={query}&page={page}&limit=50{cat_param}"
            raw = retrieve_url(api_url)
            if not raw:
                break
            try:
                payload = json.loads(raw)
            except ValueError:
                break

            results = payload.get("results") or []
            if not results:
                break

            for item in results:
                infohash = item.get("infohash")
                title = item.get("title")
                item_id = item.get("id")
                if not infohash or not title:
                    continue
                size_bytes = item.get("size")
                prettyPrinter(
                    {
                        "link": f"magnet:?xt=urn:btih:{infohash}&dn={quote(title)}{_DEFAULT_TRACKERS}",
                        "name": title,
                        "size": f"{size_bytes} B" if isinstance(size_bytes, int) and size_bytes > 0 else "-1",
                        "seeds": int(item["seeders"]) if item.get("seeders") is not None else -1,
                        "leech": int(item["leechers"]) if item.get("leechers") is not None else -1,
                        "engine_url": self.url,
                        "desc_link": f"{self.url}/torrent/{item_id}" if item_id else self.url,
                        "pub_date": self._parse_iso_ts(item.get("createdAt") or item.get("updatedAt")),
                    }
                )

            if len(results) < 50:
                break
