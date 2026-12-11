"""Fetch public job descriptions from supported ATS APIs only."""
import json
import re
from html.parser import HTMLParser
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
    def handle_data(self, data):
        self.parts.append(data)
    def handle_starttag(self, tag, attrs):
        if tag in {"p", "li", "br", "div", "h1", "h2", "h3"}:
            self.parts.append("\n")

def endpoint(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.username or parsed.password or parsed.port not in (None, 443):
        raise ValueError("Unsupported employer URL")
    parts = parsed.path.strip("/").split("/")
    if parsed.hostname in {"boards.greenhouse.io", "job-boards.greenhouse.io"} and len(parts) == 3 and parts[1] == "jobs":
        board, _, job = parts
        if re.fullmatch(r"[A-Za-z0-9_-]+", board) and job.isdigit():
            return f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{job}", "greenhouse"
    if parsed.hostname in {"jobs.lever.co", "jobs.eu.lever.co"} and len(parts) >= 2:
        board, job = parts[:2]
        if re.fullmatch(r"[A-Za-z0-9_-]+", board) and re.fullmatch(r"[a-fA-F0-9-]{36}", job):
            host = "api.eu.lever.co" if parsed.hostname == "jobs.eu.lever.co" else "api.lever.co"
            return f"https://{host}/v0/postings/{board}/{job}?mode=json", "lever"
    raise ValueError("This employer board is unsupported. Open the listing and paste its description.")

def retrieve(url):
    api, kind = endpoint(url)
    with build_opener(NoRedirect()).open(Request(api, headers={"Accept": "application/json"}), timeout=12) as response:
        data = json.loads(response.read(2_000_000))
    if kind == "greenhouse":
        parser = Text()
        parser.feed(data["content"])
        body = "".join(parser.parts)
        title = data.get("title", "")
    else:
        title = data.get("text", "")
        body = "\n".join([data.get("descriptionPlain", ""), *[
            item.get("text", "") + "\n" + strip_html(item.get("content", "")) for item in data.get("lists", [])
        ], data.get("additionalPlain", "")])
    text = (title + "\n" + body).strip()
    if len(text) < 100:
        raise ValueError("Description unavailable; paste it manually.")
    return text[:25000]

def strip_html(value):
    parser = Text()
    parser.feed(value)
    return "".join(parser.parts)
