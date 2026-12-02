"""Check that every source URL in docs/research_sources.md still resolves.

Usage (from the project root):

    python scripts/check_source_links.py

URLs are read from the register itself (anything written as <https://...>), so
the check always covers exactly what the register cites. The script needs the
network and uses only the standard library. It exits with status 1 if any URL
does not return HTTP 200, or if a URL is not on an official domain.
"""

from __future__ import annotations

import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

REGISTER = Path(__file__).resolve().parent.parent / "docs" / "research_sources.md"

OFFICIAL_DOMAINS = (
    "gov.uk",
    "estv.admin.ch",
    "estv2.admin.ch",
    "bsv.admin.ch",
    "ahv-iv.ch",
    "fedlex.data.admin.ch",
    "zh.ch",
    "stadt-zuerich.ch",
)

URL_PATTERN = re.compile(r"<(https?://[^>\s]+)>")


def is_official(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in OFFICIAL_DOMAINS)


def check(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "source-link-check/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            response.read(1024)
            return "200" if response.status == 200 else str(response.status)
    except urllib.error.HTTPError as error:
        return str(error.code)
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return f"error: {type(error).__name__}"


def main() -> int:
    urls = sorted(set(URL_PATTERN.findall(REGISTER.read_text(encoding="utf-8"))))
    if not urls:
        print("No URLs found in the register.")
        return 1

    failures = 0
    for url in urls:
        official = is_official(url)
        status = check(url)
        ok = official and status == "200"
        failures += 0 if ok else 1
        note = "" if official else "  NOT AN OFFICIAL DOMAIN"
        print(f"{'ok  ' if ok else 'FAIL'} {status:>6}  {url}{note}")
        time.sleep(0.3)

    print(f"\n{len(urls) - failures} of {len(urls)} URLs passed.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
