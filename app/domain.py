from urllib.parse import urlparse


def normalize_domain(url: str | None) -> str | None:
    if not url:
        return None
    u = url.strip()
    if not u:
        return None
    if "://" not in u:
        u = "http://" + u
    try:
        host = urlparse(u).hostname or ""
    except Exception:
        return None
    host = host.lower()
    if host.startswith("www."):
        host = host[4:]
    return host or None


def build_cache_key(domain: str | None, name: str | None) -> str | None:
    if domain:
        return domain
    if name and name.strip():
        return f"name:{name.strip().lower()}"
    return None
