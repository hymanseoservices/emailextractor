import os
import json
import re
import time
from urllib.parse import urljoin, urlparse
from datetime import datetime
import requests
from bs4 import BeautifulSoup
import pandas as pd

os.makedirs("results", exist_ok=True)

TASK = os.environ.get("TASK_TYPE", "backlink_extract").strip()
RAW_URLS = os.environ.get("TARGET_URLS", "").strip()
URLS = [u.strip() for u in re.split(r"[\s,]+", RAW_URLS) if u.strip().startswith("http")]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
}

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

def get_root_domain(url: str) -> str:
    try:
        host = urlparse(url).netloc.lower()
        return host.replace("www.", "")
    except Exception:
        return ""

def run_detect_pages(urls):
    out = []
    for u in urls:
        try:
            r = requests.get(u, headers=HEADERS, timeout=15)
            soup = BeautifulSoup(r.text, "html.parser")
            pages = [int(a.get_text(strip=True)) for a in soup.select("a") if a.get_text(strip=True).isdigit()]
            total = max(pages) if pages else 1
            out.append({"url": u, "total_pages": total, "status": r.status_code})
        except Exception as e:
            out.append({"url": u, "total_pages": 0, "status": str(e)})
    return out

def run_backlink_extract(urls):
    results = []
    for u in urls:
        src_domain = get_root_domain(u)
        try:
            r = requests.get(u, headers=HEADERS, timeout=20)
            soup = BeautifulSoup(r.text, "html.parser")
            for a in soup.find_all("a", href=True):
                href = urljoin(u, a["href"])
                if not href.startswith("http"):
                    continue
                target_domain = get_root_domain(href)
                if target_domain and target_domain != src_domain:
                    rel = " ".join(a.get("rel", []))
                    results.append({
                        "source_url": u,
                        "backlink_url": href,
                        "target_domain": target_domain,
                        "anchor": a.get_text(" ", strip=True)[:80],
                        "type": "NoFollow" if "nofollow" in rel else "DoFollow",
                    })
        except Exception as e:
            print(f"Error on {u}: {e}")
    # Deduplicate by backlink_url
    seen = set()
    unique = []
    for row in results:
        if row["backlink_url"] not in seen:
            seen.add(row["backlink_url"])
            unique.append(row)
    return unique

def run_email_extract(urls):
    results = []
    for u in urls:
        try:
            r = requests.get(u, headers=HEADERS, timeout=20)
            found = sorted(set(EMAIL_RE.findall(r.text)))
            results.append({
                "website": get_root_domain(u),
                "url": u,
                "emails": found,
                "count": len(found),
                "status": "Live" if r.status_code == 200 else str(r.status_code),
            })
        except Exception as e:
            results.append({"website": get_root_domain(u), "url": u, "emails": [], "count": 0, "status": f"Error: {e}"})
    return results

payload = {
    "task": TASK,
    "updated_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
    "input_count": len(URLS),
    "data": []
}

if TASK in ("detect_pages", "detect_pages_batch"):
    payload["data"] = run_detect_pages(URLS)
elif TASK == "email_extract":
    payload["data"] = run_email_extract(URLS)
else:
    payload["data"] = run_backlink_extract(URLS)

with open("results/latest.json", "w", encoding="utf-8") as f:
    json.dump(payload, f, indent=2, ensure_ascii=False)

if payload["data"]:
    pd.DataFrame(payload["data"]).to_csv("results/latest.csv", index=False)

print(f"Done! Task={TASK}, Items={len(payload['data'])}")
