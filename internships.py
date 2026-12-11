"""Discover active internships from the public Simplify feed."""
import json
from functools import lru_cache
from time import time
from urllib.request import urlopen
from urllib.parse import urlsplit
from ranking import tokenize

FEED = "https://raw.githubusercontent.com/SimplifyJobs/Summer2027-Internships/dev/.github/scripts/listings.json"
CATEGORIES = {"Software", "Software Engineering", "AI/ML/Data", "Quant"}

@lru_cache(maxsize=2)
def _feed(hour):
    with urlopen(FEED, timeout=20) as response:
        return json.loads(response.read(32 * 1024 * 1024))

def discover(records, resume_text, keyword="", term="Summer 2027", categories=None, degree=None):
    categories = CATEGORIES if categories is None else set(categories)
    terms = set(tokenize(resume_text))
    seen = set()
    results = []
    for row in records:
        if not row.get("active") or not row.get("is_visible", True):
            continue
        if term not in row.get("terms", []) or row.get("category") not in categories:
            continue
        if degree and row.get("degrees") and degree not in row["degrees"]:
            continue
        url = row.get("url", "")
        if urlsplit(url).scheme != "https" or url in seen:
            continue
        title = row.get("title", "")
        company = row.get("company_name", "")
        category = row["category"]
        locations = row.get("locations", [])
        searchable = " ".join([title, company, category, *locations])
        if keyword.casefold() not in searchable.casefold():
            continue
        seen.add(url)
        matched = sorted(terms & set(tokenize(title)))
        results.append(dict(title=title, company=company, category=category,
                            locations=locations, url=url, terms=matched, degrees=row.get("degrees", []),
                            score=len(matched), date=row.get("date_posted") or 0))
    return sorted(results, key=lambda r: (-r["score"], -r["date"], r["company"], r["title"]))

def live_discover(resume_text, keyword="", degree=None):
    return discover(_feed(int(time() // 3600)), resume_text, keyword, degree=degree)
