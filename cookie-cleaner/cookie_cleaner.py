#!/usr/bin/env python3
"""
CAPTAIN RICK'S COOKIE CLEANER — by AARPOTECH

Cleans the BAD cookies and keeps the GOOD ones.

WHAT IT DOES
  - Reads a cookie database YOU point it at (a copy of a Chrome/Chromium
    "Cookies" file, a Firefox "cookies.sqlite", or this program's own
    built-in demo store).
  - LISTS every cookie it finds and classifies each one:
        KEEP  — sign-ins, preferences, carts, consent choices (the good ones)
        CLEAN — cookies whose host or name matches a built-in list of known
                trackers / advertising networks (the bad ones)
    Anything the cleaner cannot name as a tracker is KEPT. When in doubt,
    it keeps. It only removes cookies it can name.
  - Deletes ONLY the CLEAN cookies, ONLY from the file you chose, ONLY
    after you confirm the run in plain words. A backup copy (.bak) of the
    file is written first, every time.

WHAT IT NEVER DOES
  - Never runs in the background. Never deletes silently.
  - Never touches a file you did not point it at.
  - Cannot reach into anyone else's browser or computer. No program can.
    It cleans the cookies you show it, on your own machine, by your own hand.

USAGE
  python3 cookie_cleaner.py seed-demo            # build the demo store
  python3 cookie_cleaner.py list  --file PATH    # list + classify, no changes
  python3 cookie_cleaner.py clean --file PATH    # list, ask, then delete CLEAN
  python3 cookie_cleaner.py serve                # web face on 127.0.0.1:8765
                                                 # (works on the demo store)

Standard library only. Nothing to install.
"""

import argparse
import json
import os
import shutil
import sqlite3
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO_STORE = os.path.join(HERE, "demo-cookies.db")
PANEL_FILE = os.path.join(HERE, "cookie-cleaner-panel.html")

# --------------------------------------------------------------------------
# THE TRACKER LISTS (built into the code — edit them here if you like)
# A cookie is CLEAN only when its host matches a tracker domain below,
# or its name matches a tracker cookie name below. Everything else is KEPT.
# --------------------------------------------------------------------------

TRACKER_DOMAINS = [
    "doubleclick.net", "2mdn.net", "googlesyndication.com",
    "google-analytics.com", "googletagmanager.com",
    "adsrvr.org", "adnxs.com", "advertising.com", "amazon-adsystem.com",
    "criteo.com", "taboola.com", "outbrain.com", "adroll.com",
    "scorecardresearch.com", "comscore.com", "quantserve.com",
    "hotjar.com", "fullstory.com", "mouseflow.com",
    "rubiconproject.com", "pubmatic.com", "openx.net", "casalemedia.com",
    "contextweb.com", "bidswitch.net", "smartadserver.com",
    "moatads.com", "adsafeprotected.com", "doubleverify.com",
    "bluekai.com", "krxd.net", "exelator.com", "agkn.com",
    "demdex.net", "omtrdc.net", "everesttech.net",
    "addthis.com", "sharethis.com", "mathtag.com", "rlcdn.com",
    "serving-sys.com", "flashtalking.com", "spotxchange.com",
    "teads.tv", "triplelift.com", "yieldmo.com", "adform.net",
    "perfectaudience.com", "ads.linkedin.com", "analytics.twitter.com",
    "connect.facebook.net", "an.facebook.com", "ads.yahoo.com",
    "bat.bing.com", "ads.pinterest.com", "ads.tiktok.com",
    "ads.snapchat.com", "ads.reddit.com",
]

# Cookie names set by trackers/ad networks. Matched exactly or as a prefix
# where noted with a trailing '*'.
TRACKER_NAMES = [
    "_ga", "_ga_*", "_gid", "_gat", "_gat_*", "_gac_*", "_gcl_*",
    "__gads", "__gpi", "__gfp_*",
    "_fbp", "fr", "_fbc",
    "IDE", "DSID", "test_cookie",
    "_hjid", "_hjSession*", "_hjAbsoluteSessionInProgress",
    "_uetsid", "_uetvid", "_uetmsdns",
    "uid", "uuid2", "anj", "icu",
    "t_gid", "t_pt_gid", "taboola_*",
    "cto_bundle", "cto_criteo_*",
    "UID", "UIDR",
    "personalization_id", "guest_id", "guest_id_ads", "guest_id_marketing",
    "AMCV_*", "AMCVS_*", "s_cc", "mbox",
    "_scid", "_sctr", "_pin_unauth",
    "lidid", "li_sugr", "bcookie",  # bcookie note: LinkedIn login uses it too;
                                    # host rule below keeps linkedin.com itself.
    "_rdt_*", "msclkid", "_clck", "_clsk",
    "ad-id", "aam_uuid", "demdex",
]

# Names that mark a cookie as one of the GOOD ones — sign-ins, sessions,
# preferences, carts, security and consent choices. Checked AFTER the
# tracker names, so a tracker name on a normal site is still cleaned,
# but a sign-in name is never cleaned just for living on a big domain.
KEEP_NAME_HINTS = [
    "session", "sess", "auth", "token", "login", "logged", "sid",
    "csrf", "xsrf", "pref", "lang", "locale", "theme", "consent",
    "cookie", "remember", "user", "account", "cart", "basket",
    "currency", "timezone", "tz", "region", "country",
]

# Hosts whose cookies are a working sign-in for a service people use.
# A tracker NAME is still cleaned on these hosts (e.g. Facebook's "fr"),
# but nothing else on them is touched.
SIGNIN_HOSTS = [
    "facebook.com", "google.com", "youtube.com", "linkedin.com",
    "amazon.com", "apple.com", "microsoft.com", "live.com",
    "github.com", "x.com", "twitter.com", "instagram.com",
    "netflix.com", "paypal.com", "ebay.com", "walmart.com",
]


def _name_matches(name, patterns):
    for p in patterns:
        if p.endswith("*"):
            if name.startswith(p[:-1]):
                return p
        elif name == p:
            return p
    return None


def _host_matches(host, domains):
    h = host.lstrip(".").lower()
    for d in domains:
        if h == d or h.endswith("." + d):
            return d
    return None


def classify(host, name):
    """Return (verdict, reason). verdict is 'KEEP' or 'CLEAN'."""
    host = (host or "").strip()
    name = (name or "").strip()

    hit = _name_matches(name, TRACKER_NAMES)
    if hit:
        # LinkedIn's bcookie doubles as a sign-in cookie on linkedin.com
        # itself — keep it there, clean it anywhere else it is planted.
        if name == "bcookie" and _host_matches(host, ["linkedin.com"]):
            return "KEEP", "sign-in cookie on its own home site"
        return "CLEAN", "tracker cookie name (%s)" % hit

    hit = _host_matches(host, TRACKER_DOMAINS)
    if hit:
        return "CLEAN", "tracker/advertising host (%s)" % hit

    low = name.lower()
    for hint in KEEP_NAME_HINTS:
        if hint in low:
            return "KEEP", "looks like a sign-in/preference cookie (%s)" % hint

    if _host_matches(host, SIGNIN_HOSTS):
        return "KEEP", "cookie on a sign-in service; not a named tracker"

    return "KEEP", "not a named tracker — kept (when in doubt, we keep)"


# --------------------------------------------------------------------------
# READING STORES
# --------------------------------------------------------------------------

def _table_names(conn):
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    return {r[0] for r in rows}


def read_store(path):
    """Read a cookie DB copy. Returns (kind, [(host, name), ...])."""
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    conn = sqlite3.connect("file:%s?mode=ro" % path, uri=True)
    try:
        tables = _table_names(conn)
        if "moz_cookies" in tables:  # Firefox
            rows = conn.execute(
                "SELECT host, name FROM moz_cookies ORDER BY host, name"
            ).fetchall()
            return "Firefox", rows
        if "cookies" in tables:  # Chrome / Chromium / our demo store
            rows = conn.execute(
                "SELECT host_key, name FROM cookies ORDER BY host_key, name"
            ).fetchall()
            return "Chrome/Chromium", rows
        raise ValueError(
            "No cookie table found (looked for 'cookies' and 'moz_cookies').")
    finally:
        conn.close()


def delete_clean(path, kind):
    """Delete the CLEAN rows from the file at path. Backup first.
    Returns (kept_count, cleaned_count). Caller must have confirmed."""
    backup = path + ".bak"
    shutil.copy2(path, backup)
    conn = sqlite3.connect(path)
    try:
        if kind == "Firefox":
            rows = conn.execute("SELECT id, host, name FROM moz_cookies").fetchall()
            table, idcol = "moz_cookies", "id"
        else:
            rows = conn.execute(
                "SELECT rowid, host_key, name FROM cookies").fetchall()
            table, idcol = "cookies", "rowid"
        kill = [r[0] for r in rows if classify(r[1], r[2])[0] == "CLEAN"]
        for rid in kill:
            conn.execute("DELETE FROM %s WHERE %s=?" % (table, idcol), (rid,))
        conn.commit()
        kept = conn.execute("SELECT COUNT(*) FROM %s" % table).fetchone()[0]
        return kept, len(kill)
    finally:
        conn.close()


# --------------------------------------------------------------------------
# DEMO STORE — a small cookie jar of our own, with named good & bad cookies,
# so anyone can watch the cleaner work without pointing it at a real browser.
# --------------------------------------------------------------------------

DEMO_COOKIES = [
    # (host, name) — the GOOD ones
    (".mybank.example", "session_id"),
    ("accounts.google.com", "SID"),
    (".google.com", "NID"),
    (".youtube.com", "PREF"),
    ("shop.example.com", "cart_id"),
    (".example.com", "theme"),
    (".wikipedia.org", "GeoIP"),
    (".facebook.com", "c_user"),
    (".facebook.com", "xs"),
    # (host, name) — the BAD ones
    (".example.com", "_ga"),
    (".doubleclick.net", "IDE"),
    (".facebook.com", "fr"),
    (".criteo.com", "uid"),
    (".taboola.com", "t_gid"),
    (".hotjar.com", "_hjid"),
    (".amazon-adsystem.com", "ad-id"),
    (".scorecardresearch.com", "UID"),
]


def seed_demo(path=DEMO_STORE):
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    try:
        conn.execute(
            "CREATE TABLE cookies (host_key TEXT, name TEXT, value TEXT)")
        conn.executemany(
            "INSERT INTO cookies (host_key, name, value) VALUES (?, ?, 'demo')",
            DEMO_COOKIES)
        conn.commit()
    finally:
        conn.close()
    return path


# --------------------------------------------------------------------------
# COMMAND LINE
# --------------------------------------------------------------------------

def cmd_list(path):
    kind, rows = read_store(path)
    print("Store: %s (%s) — %d cookies" % (path, kind, len(rows)))
    print("%-6s %-28s %-28s %s" % ("", "HOST", "NAME", "WHY"))
    keep = clean = 0
    for host, name in rows:
        verdict, reason = classify(host, name)
        if verdict == "KEEP":
            keep += 1
        else:
            clean += 1
        print("%-6s %-28s %-28s %s" % (verdict, host, name, reason))
    print("\nKEEP: %d   CLEAN: %d   TOTAL: %d" % (keep, clean, len(rows)))
    print("Nothing was changed. Listing only.")
    return 0


def cmd_clean(path):
    kind, rows = read_store(path)
    bad = [(h, n) for h, n in rows if classify(h, n)[0] == "CLEAN"]
    print("Store: %s (%s)" % (path, kind))
    print("%d cookies total. %d are named trackers (CLEAN). %d will be KEPT."
          % (len(rows), len(bad), len(rows) - len(bad)))
    for h, n in bad:
        print("  CLEAN  %s  %s" % (h, n))
    if not bad:
        print("Nothing to clean. All cookies here are keepers.")
        return 0
    print("\nA backup will be written to %s.bak first." % path)
    answer = input(
        "Type CLEAN (all capitals) to delete those %d cookies "
        "from THIS file only: " % len(bad)).strip()
    if answer != "CLEAN":
        print("Not confirmed. Nothing was deleted.")
        return 0
    kept, cleaned = delete_clean(path, kind)
    print("Done. Cleaned: %d   Kept: %d   Backup: %s.bak"
          % (cleaned, kept, path))
    return 0


# --------------------------------------------------------------------------
# WEB FACE — serves the panel and works on the DEMO STORE only.
# Cleaning from the web face still needs the confirmation word.
# --------------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(PANEL_FILE, "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/list":
            if not os.path.exists(DEMO_STORE):
                seed_demo()
            kind, rows = read_store(DEMO_STORE)
            items = []
            for host, name in rows:
                verdict, reason = classify(host, name)
                items.append({"host": host, "name": name,
                              "verdict": verdict, "reason": reason})
            self._json({"kind": kind, "items": items})
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        if self.path != "/api/clean":
            self._json({"error": "not found"}, 404)
            return
        length = int(self.headers.get("Content-Length") or 0)
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            data = {}
        if data.get("confirm") != "CLEAN":
            self._json({"error": "confirmation word not given — "
                                  "nothing was deleted"}, 400)
            return
        kind, _ = read_store(DEMO_STORE)
        kept, cleaned = delete_clean(DEMO_STORE, kind)
        self._json({"cleaned": cleaned, "kept": kept,
                    "backup": DEMO_STORE + ".bak"})

    def log_message(self, *args):
        pass


def cmd_serve(port=8765):
    if not os.path.exists(DEMO_STORE):
        seed_demo()
    print("Captain Rick's Cookie Cleaner — demo face")
    print("Open http://127.0.0.1:%d in your browser." % port)
    print("It works on the built-in demo store only. Ctrl+C stops it.")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="cookie_cleaner",
        description="Captain Rick's Cookie Cleaner — cleans the bad "
                    "cookies, keeps the good ones.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("seed-demo", help="build the built-in demo cookie store")
    p_list = sub.add_parser("list", help="list + classify a cookie file")
    p_list.add_argument("--file", required=True)
    p_clean = sub.add_parser("clean", help="delete CLEAN cookies from a file "
                                           "(asks first, backs up first)")
    p_clean.add_argument("--file", required=True)
    p_serve = sub.add_parser("serve", help="web face (demo store only)")
    p_serve.add_argument("--port", type=int, default=8765)
    args = ap.parse_args(argv)

    try:
        if args.cmd == "seed-demo":
            seed_demo()
            print("Demo store built: %s (%d cookies)"
                  % (DEMO_STORE, len(DEMO_COOKIES)))
            return 0
        if args.cmd == "list":
            return cmd_list(args.file)
        if args.cmd == "clean":
            return cmd_clean(args.file)
        if args.cmd == "serve":
            return cmd_serve(args.port)
    except (FileNotFoundError, ValueError, sqlite3.Error) as e:
        print("Could not read that file: %s" % e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
