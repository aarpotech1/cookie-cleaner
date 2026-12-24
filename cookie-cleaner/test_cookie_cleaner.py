#!/usr/bin/env python3
"""
Counted test for Captain Rick's Cookie Cleaner.

Seeds a test cookie store with named GOOD and BAD cookies, then proves:
  1. every seeded cookie is classified as expected (good KEEP, bad CLEAN),
  2. cleaning removes exactly the bad ones and keeps exactly the good ones,
  3. a backup file is written before deletion,
  4. a Firefox-shaped store (moz_cookies) reads and cleans the same way,
  5. an unknown cookie is KEPT (when in doubt, we keep).

Writes the results, with counts, to TEST.txt beside this script.
Standard library only.
"""

import os
import sqlite3
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cookie_cleaner as cc

GOOD = [
    (".mybank.example", "session_id"),
    ("accounts.google.com", "SID"),
    (".google.com", "NID"),
    (".youtube.com", "PREF"),
    ("shop.example.com", "cart_id"),
    (".example.com", "theme"),
    (".wikipedia.org", "GeoIP"),
    (".facebook.com", "c_user"),
    (".facebook.com", "xs"),
    (".linkedin.com", "bcookie"),      # sign-in cookie on its home site
    (".someblog.example", "mystery_crumb"),  # unknown -> must be KEPT
]
BAD = [
    (".example.com", "_ga"),
    (".doubleclick.net", "IDE"),
    (".facebook.com", "fr"),
    (".criteo.com", "uid"),
    (".taboola.com", "t_gid"),
    (".hotjar.com", "_hjid"),
    (".amazon-adsystem.com", "ad-id"),
    (".scorecardresearch.com", "UID"),
    (".linkedin.com", "_ga"),          # tracker name, even on a sign-in host
]

lines = []
checks = []


def check(label, ok, detail=""):
    checks.append(ok)
    lines.append("%s  %s%s" % ("PASS" if ok else "FAIL", label,
                               (" — " + detail) if detail else ""))


def seed_chrome(path):
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE cookies (host_key TEXT, name TEXT, value TEXT)")
    conn.executemany("INSERT INTO cookies VALUES (?, ?, 'test')", GOOD + BAD)
    conn.commit()
    conn.close()


def seed_firefox(path):
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE moz_cookies (id INTEGER PRIMARY KEY, host TEXT, "
        "name TEXT, value TEXT)")
    conn.executemany("INSERT INTO moz_cookies (host, name, value) "
                     "VALUES (?, ?, 'test')", GOOD + BAD)
    conn.commit()
    conn.close()


def run():
    tmp = tempfile.mkdtemp(prefix="cookie-cleaner-test-")

    # --- classification, one by one ---
    good_ok = sum(1 for h, n in GOOD if cc.classify(h, n)[0] == "KEEP")
    bad_ok = sum(1 for h, n in BAD if cc.classify(h, n)[0] == "CLEAN")
    check("good cookies classified KEEP", good_ok == len(GOOD),
          "%d of %d" % (good_ok, len(GOOD)))
    check("bad cookies classified CLEAN", bad_ok == len(BAD),
          "%d of %d" % (bad_ok, len(BAD)))

    # --- Chrome-shaped store: read, clean, verify, backup ---
    store = os.path.join(tmp, "Cookies")
    seed_chrome(store)
    kind, rows = cc.read_store(store)
    check("chrome store detected", kind == "Chrome/Chromium", kind)
    check("chrome store row count", len(rows) == len(GOOD) + len(BAD),
          "%d rows" % len(rows))
    kept, cleaned = cc.delete_clean(store, kind)
    check("chrome clean removed exactly the bad", cleaned == len(BAD),
          "cleaned %d" % cleaned)
    check("chrome clean kept exactly the good", kept == len(GOOD),
          "kept %d" % kept)
    check("backup written before deletion", os.path.exists(store + ".bak"),
          store + ".bak")
    _, rows_after = cc.read_store(store)
    remaining = set(rows_after)
    check("every good cookie still present", set(GOOD) <= remaining)
    check("no bad cookie remains", not (set(BAD) & remaining))

    # --- Firefox-shaped store ---
    fstore = os.path.join(tmp, "cookies.sqlite")
    seed_firefox(fstore)
    fkind, frows = cc.read_store(fstore)
    check("firefox store detected", fkind == "Firefox", fkind)
    fkept, fcleaned = cc.delete_clean(fstore, fkind)
    check("firefox clean counts match", (fkept, fcleaned) == (len(GOOD), len(BAD)),
          "kept %d, cleaned %d" % (fkept, fcleaned))

    # --- demo store seed matches its promised counts ---
    dstore = os.path.join(tmp, "demo.db")
    cc.seed_demo(dstore)
    _, drows = cc.read_store(dstore)
    dkeep = sum(1 for h, n in drows if cc.classify(h, n)[0] == "KEEP")
    dclean = sum(1 for h, n in drows if cc.classify(h, n)[0] == "CLEAN")
    check("demo store seeds 9 good / 8 bad", (dkeep, dclean) == (9, 8),
          "keep %d, clean %d of %d" % (dkeep, dclean, len(drows)))

    total = len(GOOD) + len(BAD)
    header = [
        "CAPTAIN RICK'S COOKIE CLEANER — TEST RESULTS",
        "Seeded cookies: %d total (%d named good, %d named bad)"
        % (total, len(GOOD), len(BAD)),
        "",
    ]
    footer = [
        "",
        "CHECKS: %d run, %d passed, %d failed"
        % (len(checks), sum(checks), len(checks) - sum(checks)),
    ]
    out = "\n".join(header + lines + footer) + "\n"
    with open(os.path.join(HERE, "TEST.txt"), "w") as f:
        f.write(out)
    print(out)
    return 0 if all(checks) else 1


if __name__ == "__main__":
    sys.exit(run())
