#!/usr/bin/env python3
"""
polite_fetch.py - proof-of-concept polite client for PGx knowledge-base APIs.

Scope: feasibility study (piece 4). NOT for bulk harvesting. Bulk data must come
from the official bulk downloads (ClinPGx downloads page, CPIC DB export on GitHub
releases). This client exists for small, targeted, incremental look-ups.

Politeness rules built in
  * identifies itself with a research User-Agent (contact taken from env PGX_CONTACT,
    never hard-coded; nothing is sent if unset except the tool name)
  * per-host minimum interval between requests (ClinPGx documents a limit of 2 req/s;
    we stay at 1 req/s; CPIC documents no limit, we still use 1 req/s; PGxDB 0.5 req/s)
  * hard cap on requests per run (default 10) so it cannot be looped into a crawler
  * checks robots.txt for the host once per run (cached) and refuses disallowed paths
  * on-disk cache with TTL; conditional GET (If-None-Match / If-Modified-Since) when the
    server provides ETag / Last-Modified; a 304 is served from cache
  * honours 429/503 Retry-After with bounded exponential backoff (max 3 attempts)
  * refuses bodies larger than --max-bytes (default 5 MB)

Standard library only (urllib), Python >= 3.8.

Examples (single request each):
  python3 polite_fetch.py --source cpic   --path "/gene?symbol=eq.CYP2C19&select=symbol,hgncid,version"
  python3 polite_fetch.py --source clinpgx --path "/data/gene?symbol=CYP2C19&view=min"
  python3 polite_fetch.py --source pgxdb  --path "/atc/description/N06AB/"
  python3 polite_fetch.py --selftest      # offline test against a local http.server
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SOURCES = {
    # base URL, min seconds between requests to this host
    "clinpgx": ("https://api.clinpgx.org/v1", 1.0),   # docs: "limit requests to 2 per second" -> 429
    "cpic": ("https://api.cpicpgx.org/v1", 1.0),      # PostgREST; no documented limit
    "pgxdb": ("https://pgx-db.org/rest-api", 2.0),     # Django REST; no documented limit, small server
}

TOOL = "HUVYA-PGx-feasibility-poc/0.1 (research use; polite single requests)"


def user_agent() -> str:
    contact = os.environ.get("PGX_CONTACT", "").strip()
    return f"{TOOL}; contact={contact}" if contact else TOOL


class BudgetExceeded(RuntimeError):
    pass


class PoliteClient:
    def __init__(self, cache_dir: Path, ttl_s: int = 86400, max_requests: int = 10,
                 max_bytes: int = 5_000_000, timeout_s: int = 30, check_robots: bool = True):
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ttl_s = ttl_s
        self.max_requests = max_requests
        self.max_bytes = max_bytes
        self.timeout_s = timeout_s
        self.check_robots = check_robots
        self.network_requests = 0
        self._last_hit: dict[str, float] = {}
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}

    # ---------- helpers ----------
    def _key(self, url: str) -> Path:
        return self.cache_dir / (hashlib.sha256(url.encode()).hexdigest()[:32] + ".json")

    def _throttle(self, host: str, min_interval: float) -> None:
        last = self._last_hit.get(host)
        if last is not None:
            wait = min_interval - (time.monotonic() - last)
            if wait > 0:
                time.sleep(wait)
        self._last_hit[host] = time.monotonic()

    def _spend(self) -> None:
        if self.network_requests >= self.max_requests:
            raise BudgetExceeded(f"request budget of {self.max_requests} reached; this is not a crawler")
        self.network_requests += 1

    def _allowed(self, url: str) -> bool:
        if not self.check_robots:
            return True
        p = urllib.parse.urlsplit(url)
        root = f"{p.scheme}://{p.netloc}"
        if root not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                self._spend()
                req = urllib.request.Request(root + "/robots.txt", headers={"User-Agent": user_agent()})
                with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
                    rp.parse(r.read(200_000).decode("utf-8", "replace").splitlines())
            except urllib.error.HTTPError as e:
                # 4xx on robots.txt means "no rules" by convention
                rp = None if e.code >= 400 else rp
            except urllib.error.URLError:
                rp = None
            self._robots[root] = rp
        rp = self._robots[root]
        return True if rp is None else rp.can_fetch(TOOL, url)

    # ---------- main ----------
    def get_json(self, url: str, min_interval: float = 1.0) -> dict:
        path = self._key(url)
        cached = json.loads(path.read_text()) if path.exists() else None
        if cached and time.time() - cached["fetched_at"] < self.ttl_s:
            return {"source": "cache-fresh", "status": cached["status"], "data": cached["data"]}

        if not self._allowed(url):
            raise PermissionError(f"robots.txt disallows {url}")

        headers = {"User-Agent": user_agent(), "Accept": "application/json"}
        if cached:
            if cached.get("etag"):
                headers["If-None-Match"] = cached["etag"]
            if cached.get("last_modified"):
                headers["If-Modified-Since"] = cached["last_modified"]

        host = urllib.parse.urlsplit(url).netloc
        delay = min_interval
        for attempt in range(3):
            self._throttle(host, min_interval)
            self._spend()
            req = urllib.request.Request(url, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
                    body = r.read(self.max_bytes + 1)
                    if len(body) > self.max_bytes:
                        raise ValueError(f"body exceeds {self.max_bytes} bytes; use the bulk download instead")
                    rec = {
                        "url": url, "status": r.status, "fetched_at": time.time(),
                        "etag": r.headers.get("ETag"), "last_modified": r.headers.get("Last-Modified"),
                        "data": json.loads(body.decode("utf-8")),
                    }
                    path.write_text(json.dumps(rec))
                    return {"source": "network", "status": r.status, "data": rec["data"]}
            except urllib.error.HTTPError as e:
                if e.code == 304 and cached:
                    cached["fetched_at"] = time.time()
                    path.write_text(json.dumps(cached))
                    return {"source": "cache-revalidated-304", "status": 304, "data": cached["data"]}
                if e.code in (429, 503):
                    ra = e.headers.get("Retry-After")
                    wait = float(ra) if ra and ra.isdigit() else delay
                    time.sleep(min(wait, 60))
                    delay *= 2
                    continue
                raise
        raise RuntimeError(f"gave up after 3 attempts: {url}")


# ---------------- offline self-test ----------------
class _H(BaseHTTPRequestHandler):
    hits = 0

    def log_message(self, *a):  # silence
        pass

    def do_GET(self):
        if self.path == "/robots.txt":
            self.send_response(200); self.end_headers()
            self.wfile.write(b"User-agent: *\nDisallow: /private\n")
            return
        _H.hits += 1
        etag = '"v1"'
        if self.headers.get("If-None-Match") == etag:
            self.send_response(304); self.send_header("ETag", etag); self.end_headers(); return
        if _H.hits == 1:
            self.send_response(429); self.send_header("Retry-After", "1"); self.end_headers(); return
        body = json.dumps({"symbol": "CYP2C19", "hit": _H.hits}).encode()
        self.send_response(200); self.send_header("ETag", etag)
        self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(body)


def selftest(tmp: Path) -> int:
    srv = HTTPServer(("127.0.0.1", 0), _H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    c = PoliteClient(tmp, ttl_s=0, max_requests=8)
    r1 = c.get_json(base + "/gene", 0.2)          # 429 then 200
    r2 = c.get_json(base + "/gene", 0.2)          # conditional GET -> 304
    blocked = False
    try:
        c.get_json(base + "/private/x", 0.2)
    except PermissionError:
        blocked = True
    c2 = PoliteClient(tmp, ttl_s=3600, max_requests=0)
    r3 = c2.get_json(base + "/gene", 0.2)         # fresh cache, zero network budget
    budget = False
    try:
        PoliteClient(tmp / "b", max_requests=1, check_robots=False).get_json(base + "/other", 0.2) and \
            PoliteClient(tmp / "b", max_requests=0, check_robots=False).get_json(base + "/other2", 0.2)
    except BudgetExceeded:
        budget = True
    srv.shutdown()
    checks = {
        "429_retry_then_200": r1["source"] == "network" and r1["status"] == 200,
        "etag_revalidation_304": r2["source"] == "cache-revalidated-304",
        "robots_disallow_respected": blocked,
        "fresh_cache_no_network": r3["source"] == "cache-fresh",
        "request_budget_enforced": budget,
    }
    print(json.dumps(checks, indent=1))
    return 0 if all(checks.values()) else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", choices=sorted(SOURCES))
    ap.add_argument("--path", help="path + query appended to the source base URL")
    ap.add_argument("--cache-dir", default=os.environ.get("PGX_CACHE", str(Path.home() / ".cache" / "pgx_poc")))
    ap.add_argument("--ttl", type=int, default=86400)
    ap.add_argument("--max-requests", type=int, default=10)
    ap.add_argument("--max-bytes", type=int, default=5_000_000)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            return selftest(Path(d))
    if not (a.source and a.path):
        ap.error("--source and --path are required (or --selftest)")
    base, interval = SOURCES[a.source]
    c = PoliteClient(Path(a.cache_dir), a.ttl, a.max_requests, a.max_bytes)
    res = c.get_json(base + a.path, interval)
    print(json.dumps({"source": res["source"], "status": res["status"],
                      "network_requests": c.network_requests, "data": res["data"]}, indent=1)[:4000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
