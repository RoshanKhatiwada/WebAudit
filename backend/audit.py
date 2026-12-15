from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlsplit
from .fetch import fetch_public

def origin(url):
    parts = urlsplit(url)
    return parts.scheme, parts.hostname, parts.port or (443 if parts.scheme == "https" else 80)

def analyse(html, url=None, check_links=False):
    soup = BeautifulSoup(html, "html.parser")
    checks = []
    def add(label, passed, detail, group):
        checks.append({"label": label, "passed": bool(passed), "detail": detail, "group": group})

    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    meta = soup.find("meta", attrs={"name": lambda x: isinstance(x, str) and x.lower() == "description"})
    description = (meta.get("content") or "").strip() if meta else ""
    headings = soup.find_all("h1")
    images = soup.find_all("img")
    missing_alt = [img for img in images if not img.has_attr("alt")]
    links = soup.find_all("a", href=True)
    empty_links = [a for a in links if not (a.get_text(" ", strip=True) or a.get("aria-label") or a.get("aria-labelledby") or a.find("img", alt=True) and a.find("img", alt=True).get("alt"))]
    lang = soup.html.get("lang", "") if soup.html else ""
    viewport = soup.find("meta", attrs={"name": "viewport"})
    canonical = soup.find("link", rel="canonical", href=True)
    add("Page title", bool(title), f"{len(title)} characters" if title else "Missing title element", "SEO")
    add("Meta description", bool(description), f"{len(description)} characters" if description else "Missing description", "SEO")
    add("Single H1 heading", len(headings) == 1, f"{len(headings)} H1 elements found (editorial heuristic)", "Structure")
    add("Document language", bool(lang), lang or "Add a lang attribute to html", "Accessibility")
    add("Image alt attributes", not missing_alt, f"{len(missing_alt)} of {len(images)} images lack alt attributes; empty alt may be valid for decorative images", "Accessibility")
    add("Link labels", not empty_links, f"{len(empty_links)} potentially unnamed links (heuristic)", "Accessibility")
    add("Mobile viewport", bool(viewport and viewport.get("content")), "Viewport present" if viewport else "Missing viewport metadata", "Structure")
    add("Canonical link", bool(canonical), "Canonical link declared" if canonical else "No canonical link declared (optional depending on page)", "SEO")
    probes = []
    if url and check_links:
        seen = set()
        for anchor in links:
            href = str(anchor.get("href", "")).strip()
            if not href or href.startswith("#"):
                continue
            try:
                target = urljoin(url, href).split("#", 1)[0]
                if target in seen or origin(target) != origin(url):
                    continue
            except ValueError:
                continue
            seen.add(target)
            if len(probes) >= 4:
                break
            try:
                # Do not follow redirects from link probes: report them as unverified.
                _, status, _ = fetch_public(target, method="HEAD", redirects=0)
                result = "Potentially broken" if status in (404, 410) else "Responded" if 200 <= status < 300 else "Unverified"
                probes.append({"url": target, "status": status, "result": result})
            except ValueError:
                probes.append({"url": target, "status": None, "result": "Unverified"})
    passed = sum(check["passed"] for check in checks)
    return {"title": title or "Untitled document", "url": url, "score": round(100 * passed / len(checks)), "checks": checks, "links": probes, "counts": {"images": len(images), "links": len(links), "headings": len(soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]))}}
