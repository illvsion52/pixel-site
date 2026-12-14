from urllib.parse import urlsplit, urlunsplit

from flask import request


def pixel_redirect_target(value, allow_same_origin=False):
    if not value or value != value.strip() or "\\" in value:
        return None
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        return None
    try:
        parsed = urlsplit(value)
        origin = urlsplit(request.host_url)
    except ValueError:
        return None
    if parsed.scheme or parsed.netloc:
        if not allow_same_origin or (parsed.scheme, parsed.netloc) != (origin.scheme, origin.netloc):
            return None
    elif not value.startswith("/") or value.startswith("//"):
        return None
    path = parsed.path or "/"
    if not path.startswith("/") or path.startswith("//"):
        return None
    return urlunsplit(("", "", path, parsed.query, parsed.fragment))
