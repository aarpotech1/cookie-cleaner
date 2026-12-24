CAPTAIN RICK'S COOKIE CLEANER — by AARPOTECH
Cleans the bad cookies. Keeps the good ones.
Free bonus tool — ships with Captain Rick's Personal Tricorder.

================================================================
WHAT IT IS
================================================================
A small program that reads a cookie file YOU point it at, shows you
every cookie in it, sorts them into KEEP and CLEAN, and — only when
you confirm, in so many words — deletes the CLEAN ones.

  KEEP   sign-ins, sessions, preferences, carts, consent choices.
         The good ones. The ones that remember you so you don't
         have to sign in every five minutes.
  CLEAN  cookies whose name or host matches a built-in list of
         known trackers and advertising networks. The bad ones.
         The ones that follow you around the internet.

Anything the cleaner cannot NAME as a tracker is KEPT.
When in doubt, it keeps. That rule is in the code and it does
not bend.

================================================================
THE RULES (they are also printed in the code)
================================================================
1. LIST FIRST. The cleaner always shows you the cookies and the
   verdicts before anything can be deleted.
2. CONFIRM EVERY RUN. Deleting requires you to type the word
   CLEAN. No confirmation, no deletion. No exceptions.
3. BACKUP FIRST. Before a single cookie is deleted, a copy of
   the file is saved as <file>.bak, so any clean can be undone
   by putting the backup back.
4. YOUR FILE, YOUR MACHINE, YOUR HAND. It only ever touches the
   one file you name. It never runs in the background, never
   phones home, never cleans on a schedule.
5. THE PLAIN SCOPE. This program cleans the cookies you show it.
   It works on your own computer and your own browser profiles.
   No program can reach into a stranger's browser — and this one
   doesn't pretend to.

================================================================
HOW TO USE IT
================================================================
You need Python 3 (standard library only — nothing to install).

TRY IT ON THE DEMO STORE FIRST (safe, fake cookies):
    python3 cookie_cleaner.py seed-demo
    python3 cookie_cleaner.py list --file demo-cookies.db
    python3 cookie_cleaner.py clean --file demo-cookies.db
    python3 cookie_cleaner.py serve
        ...then open http://127.0.0.1:8765 for the web face.

CLEAN YOUR OWN BROWSER'S COOKIES (the careful way):
  1. Close the browser completely.
  2. Find its cookie file and make a COPY of it:
       Chrome / Chromium:  "Cookies" (in the profile folder,
                           usually under Default/)
       Firefox:            "cookies.sqlite" (in the profile folder)
  3. Clean the COPY:
       python3 cookie_cleaner.py list  --file my-copy.db
       python3 cookie_cleaner.py clean --file my-copy.db
  4. If you like the result, put the cleaned copy back where the
     original lives (keep the .bak the cleaner made, and your
     own original, until you've browsed a while and all your
     sign-ins still work).

Note: Chrome encrypts cookie VALUES on disk. This cleaner never
needs the values — it judges by host and name only, and deletes
whole rows, which works the same either way.

================================================================
WHAT'S IN THE PACKAGE (the CODE RULE: it's all here, readable)
================================================================
  cookie_cleaner.py          the program, full source
  cookie-cleaner-panel.html  the web face, full source
  test_cookie_cleaner.py     the counted test, full source
  TEST.txt                   the test results, with counts
  README.txt                 this file
  LICENSE.txt                the AARPOTECH Attribution License
  demo-cookies.db            appears when you run seed-demo

The tracker lists live at the top of cookie_cleaner.py
(TRACKER_DOMAINS and TRACKER_NAMES). Read them. Edit them.
Add your own. It's your cleaner.

================================================================
Captain Rick's Cookie Cleaner, by AARPOTECH (est. 2002),
Lansing, Michigan. Free with Captain Rick's Personal Tricorder.


THE CAPTAIN'S COMPILED NOTES
----------------------------
The Captain's own notes for this build — compiled and edited
from the note papers in this folder — stand in COMPILED-NOTES.txt,
distributed with her papers under the house Notes Law
(December 23, 2026).

=====================================================================
TESTERS WANTED — CAPTAIN RICK'S COOKIE CLEANER
=====================================================================
The Captain is asking for testers, and for design help, to bring
her up to par.

What to test: a sweep of a test browser profile; what she finds; and what she leaves alone.

How to report: open an Issue on her GitHub repo and say what you
pressed, what happened, and your device and browser. Design help
is welcome by the same road.

THE CAPTAIN'S PROMISE: testers and design helpers whose work lands
in the build will be mentioned in the final build for their
attributes — your name in her credits, for what you gave.



FCC NOTICE — RECEIVE-ONLY SOFTWARE. This program is software only. It
contains no radio transmitter and no radio receiver, it emits no
radio-frequency energy, and it is not a radio frequency device under
47 CFR 2.801 or 47 CFR Part 15; no FCC equipment authorization is required
for this software, none is held for it, and AARPOTECH claims no FCC
certification, approval, or endorsement for it. The program reads data
published for the public (such as USGS and NASA feeds) and plays, by link,
the streams that licensed stations publish for the public, over your own
device's internet connection; the stations — not this program — hold the
FCC licenses for their transmissions. Any radio hardware you use with this
program (your telephone, or a receiver or antenna you supply) is the
equipment of its own manufacturer, which is responsible for that hardware's
compliance with Part 15 of the FCC Rules; the maker of this software is not
the manufacturer of your hardware. Operation of any radio frequency device
is subject to the condition that it must not cause harmful interference
(47 CFR 15.5). This software is not designed or marketed to receive
cellular telephone frequencies, and it must not be used to intercept
private communications (47 CFR 15.9 and 15.121; 18 U.S.C. 2511;
47 U.S.C. 605).

AARPOTECH · SEAL OF INTEGRITY — True words in the papers. Honest counts
on the bench. Nothing forced on anybody.
We will not be compromised.
