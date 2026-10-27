"""Bounded, robots-aware public-web collector for Eleptical retrieval.

This is deliberately a small, same-host crawler. It is not a whole-Internet
mirror and does not determine copyright or grant training rights. Output is for
local retrieval/research by default; do not fine-tune on it unless rights and
content have been independently reviewed.
"""
from __future__ import annotations
import argparse, hashlib, json, re, time
from collections import deque
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse, urldefrag
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

UA = "ElepticalResearchBot/0.1 (+https://github.com/vivekshende812/JARVIS)"
SKIP_HINTS = ("/login", "/signin", "/signup", "/account", "/checkout", "/cart", "/search?", "/admin", "/logout")

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]; self.links=[]; self.skip=0; self.in_title=False; self.title=[]
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag in ("script","style","noscript","svg","iframe","form"):
            self.skip += 1
        if tag == "title": self.in_title=True
        if tag == "a" and attrs.get("href"): self.links.append(attrs["href"])
        if tag in ("p","div","article","section","li","h1","h2","h3","br"):
            self.parts.append("\n")
    def handle_endtag(self, tag):
        if tag in ("script","style","noscript","svg","iframe","form") and self.skip:
            self.skip -= 1
        if tag == "title": self.in_title=False
        if tag in ("p","div","article","section","li","h1","h2","h3"):
            self.parts.append("\n")
    def handle_data(self, data):
        if self.skip: return
        text=data.strip()
        if text:
            self.parts.append(text+" ")
            if self.in_title: self.title.append(text)

def canonical(url: str) -> str | None:
    url, _ = urldefrag(url.strip())
    p=urlparse(url)
    if p.scheme not in ("http","https") or not p.hostname or p.username or p.password:
        return None
    if p.path.lower().endswith((".pdf",".zip",".png",".jpg",".jpeg",".gif",".webp",".mp4",".mp3",".exe",".dmg")):
        return None
    return url

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", action="append", required=True, help="Public page URL; repeat for multiple seed URLs")
    ap.add_argument("--output", default="data/eleptical_public_web.jsonl")
    ap.add_argument("--max-pages", type=int, default=20)
    ap.add_argument("--delay", type=float, default=2.0)
    ap.add_argument("--max-bytes", type=int, default=1_000_000)
    args=ap.parse_args()
    if not 1 <= args.max_pages <= 100 or not 0.5 <= args.delay <= 30 or not 10_000 <= args.max_bytes <= 5_000_000:
        raise SystemExit("Limits: max-pages 1..100, delay 0.5..30 seconds, max-bytes 10KB..5MB")
    seeds=[]
    for raw in args.seed:
        u=canonical(raw)
        if not u: raise SystemExit(f"Unsupported seed URL: {raw}")
        seeds.append(u)
    allowed_hosts={urlparse(u).hostname.lower() for u in seeds}
    robots={}
    def permitted(url):
        host=urlparse(url).hostname.lower()
        if host not in allowed_hosts: return False
        if host not in robots:
            scheme=urlparse(url).scheme
            rp=RobotFileParser()
            robots_url=f"{scheme}://{host}/robots.txt"
            try:
                req=Request(robots_url,headers={"User-Agent":UA})
                with urlopen(req,timeout=10) as res:
                    rp.parse(res.read(512_000).decode("utf-8","replace").splitlines())
            except Exception:
                # Fail closed when robots policy cannot be checked.
                return False
            robots[host]=rp
        return robots[host].can_fetch(UA,url)
    queue=deque(seeds); seen=set(); hashes=set(); rows=[]; last_request={}
    while queue and len(rows)<args.max_pages:
        url=queue.popleft()
        if url in seen: continue
        seen.add(url)
        if any(hint in url.lower() for hint in SKIP_HINTS) or not permitted(url): continue
        host=urlparse(url).hostname.lower()
        wait=args.delay-(time.monotonic()-last_request.get(host,0))
        if wait>0: time.sleep(wait)
        try:
            req=Request(url,headers={"User-Agent":UA,"Accept":"text/html,application/xhtml+xml"})
            with urlopen(req,timeout=15) as res:
                last_request[host]=time.monotonic()
                final_url=canonical(res.geturl())
                ctype=res.headers.get("Content-Type","").lower()
                if not final_url or urlparse(final_url).hostname.lower() not in allowed_hosts: continue
                if "text/html" not in ctype and "application/xhtml+xml" not in ctype: continue
                body=res.read(args.max_bytes+1)
                if len(body)>args.max_bytes: continue
            parser=TextExtractor()
            parser.feed(body.decode("utf-8","replace"))
            text=re.sub(r"[ \t]+"," ", "".join(parser.parts))
            text=re.sub(r"\n\s*\n+", "\n\n", text).strip()
            text=re.sub(r"\s+"," ",text)
            if len(text)<200: continue
            digest=hashlib.sha256(text.encode()).hexdigest()
            if digest in hashes: continue
            hashes.add(digest)
            rows.append({
                "repo":"public-web", "path":final_url, "source_url":final_url,
                "license":"unknown", "license_status":"unverified",
                "content":text[:20000], "title":" ".join(parser.title)[:300],
                "content_sha256":digest, "collected_by":"ElepticalResearchBot/0.1",
                "robots_checked":True, "purpose":"retrieval_only_pending_rights_review"
            })
            for href in parser.links:
                target=canonical(urljoin(final_url,href))
                if target and urlparse(target).hostname.lower() in allowed_hosts and target not in seen:
                    queue.append(target)
        except (HTTPError, URLError, TimeoutError, OSError, ValueError):
            continue
    output=Path(args.output); output.parent.mkdir(parents=True,exist_ok=True)
    with output.open("w",encoding="utf-8") as stream:
        for row in rows: stream.write(json.dumps(row,ensure_ascii=False)+"\n")
    print(json.dumps({"pages_saved":len(rows),"hosts":sorted(allowed_hosts),"output":str(output),
                      "note":"Bounded crawl only; unknown rights mean retrieval/review only, not training permission."},indent=2))

if __name__=="__main__": main()
