#!/usr/bin/env python3
"""Source gate for the 5 December 2026 front page.

Reads stories.json and rejects any story that does not stand on two
newsrooms' own pages dated 5 December 2026. Exit code 1 when a story that
is drawn on the page (slot lead, card or brief) is rejected.

    python3 tools/source_gate.py stories.json [report.json]

Standard library only.
"""
import json
import re
import sys
from urllib.parse import urlparse

DAY = "2026-12-05"
WEEKDAY = "saturday"
OTHER_DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "sunday"]

# Sites that re-post other newsrooms' copy, or are not newsrooms at all.
COPY_SITES = {
    "europesays.com", "devdiscourse.com", "msn.com", "news.yahoo.com", "yahoo.com",
    "tradingview.com", "facebook.com", "instagram.com", "x.com", "twitter.com",
    "reddit.com", "wikipedia.org", "youtube.com", "tiktok.com", "kitco.com",
    "krro.com", "wptf.com", "kelofm.com", "wixx.com", "northlandnewsradio.com",
    "newsbreak.com", "flipboard.com", "biztoc.com", "headtopics.com",
}

DATE_FORMS = [
    r"2026-12-05", r"\b0?5 dec(ember)?\.? 2026", r"\bdec(ember)?\.? 0?5,? 2026",
    r"\b0?5/12/2026", r"\b05\.12\.2026", r"\b2026/12/05",
]


def site_of(url):
    host = urlparse(url).netloc.lower()
    host = re.sub(r"^(www|amp|m|edition|english|en)\.", "", host)
    return host


def is_copy_site(host):
    return any(host == bad or host.endswith("." + bad) for bad in COPY_SITES)


def dated_today(text):
    low = (text or "").lower()
    return any(re.search(form, low) for form in DATE_FORMS)


def check_source(src):
    """Return the list of reasons this one source fails."""
    why = []
    url = src.get("url", "")
    host = site_of(url)
    if not url.startswith("http"):
        why.append("no URL")
    if is_copy_site(host):
        why.append("copy or non-newsroom site: " + host)
    if not src.get("own_page", False):
        why.append("not the newsroom's own page")
    if not src.get("main_subject", False):
        why.append("story is only a passing mention on this page")
    quote = (src.get("quote") or "").lower()
    # The page must carry the day: a 5 Dec stamp, a dated URL, or (for pages whose fetched
    # text shows no stamp, or a US-evening URL date) the quoted sentence naming Saturday.
    stamped = dated_today(src.get("page_date", "")) or DAY in url or DAY.replace("-", "") in url
    if not stamped and WEEKDAY not in quote and not dated_today(quote):
        why.append("page date is not 5 Dec 2026: %r" % src.get("page_date", ""))
    if not quote:
        why.append("no quote from the page")
    named = [d for d in OTHER_DAYS if re.search(r"\b" + d + r"\b", quote)]
    if named and WEEKDAY not in quote and not src.get("weekday_ok"):
        why.append("quote names %s, not Saturday" % ", ".join(named))
    return why


def check_story(story):
    """Return (verdict, reasons) for one story."""
    reasons = []
    if story.get("event_date_utc", DAY) != DAY:
        reasons.append("event date %s is not %s" % (story.get("event_date_utc"), DAY))
    if story.get("figure_conflict"):
        reasons.append("sources disagree on a figure that is shown")
    if story.get("factcheck") != "pass":
        reasons.append("independent fact-check verdict is %r" % story.get("factcheck"))
    if story.get("status") not in ("CONFIRMED", "OFFICIAL", "CLAIM", "SCHEDULED"):
        reasons.append("no status label")
    good_hosts = set()
    for src in story.get("sources", []):
        bad = check_source(src)
        if bad:
            reasons.append("%s: %s" % (src.get("outlet", "?"), "; ".join(bad)))
        else:
            good_hosts.add(site_of(src["url"]))
    if len(good_hosts) < 2:
        reasons.append("only %d clean independent source(s), 2 needed" % len(good_hosts))
    # Every number printed in the headline or deck must be backed by a recorded figure.
    shown = " ".join([story.get("headline", ""), story.get("deck", ""), story.get("keyword", "")])
    backed = " ".join(str(v) for v in story.get("figures", {}).values())
    for number in re.findall(r"\d[\d,.]*\d|\d", shown):
        if number.strip(".,") not in backed and number not in ("2026", "5"):
            reasons.append("number %s is printed but not in the checked figures" % number)
    return ("reject" if reasons else "pass"), reasons


def main(argv):
    path = argv[1] if len(argv) > 1 else "stories.json"
    data = json.load(open(path, encoding="utf-8"))
    report, failed = [], 0
    for story in data["stories"]:
        verdict, reasons = check_story(story)
        drawn = story.get("slot") in ("lead", "card", "brief")
        if verdict == "reject" and drawn:
            failed += 1
        report.append({"id": story["id"], "slot": story.get("slot"), "verdict": verdict, "reasons": reasons})
        print("%-6s %-5s %-28s %s" % (verdict.upper(), story.get("slot", "-"), story["id"], " | ".join(reasons)))
    drawn_total = sum(1 for s in data["stories"] if s.get("slot") in ("lead", "card", "brief"))
    print("drawn stories: %d, rejected among them: %d" % (drawn_total, failed))
    if len(argv) > 2:
        json.dump(report, open(argv[2], "w", encoding="utf-8"), indent=1)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
