import json
import os
from pathlib import Path
from secrets import token_urlsafe


def pixel_settings():
    names = ("SECRET_KEY", "PIXEL_ADMIN_PASSWORD", "PIXEL_CLIENT_PASSWORD")
    settings = {name: os.environ.get(name) for name in names}
    if os.environ.get("PIXEL_PUBLIC") == "1":
        if any(not settings[name] or len(settings[name]) < (32 if name == "SECRET_KEY" else 16) for name in names):
            raise RuntimeError("Set SECRET_KEY and both PIXEL passwords before public deployment.")
        if settings["PIXEL_ADMIN_PASSWORD"] == settings["PIXEL_CLIENT_PASSWORD"]:
            raise RuntimeError("Use different passwords for the demo accounts.")
        return settings
    path = Path(__file__).resolve().parent / "instance" / "settings.json"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        local = {name: token_urlsafe(32 if name == "SECRET_KEY" else 18) for name in names}
        with path.open("x", encoding="utf-8") as file:
            json.dump(local, file, indent=2)
        path.chmod(0o600)
    local = json.loads(path.read_text(encoding="utf-8"))
    return {name: settings[name] or local[name] for name in names}


class Config:
    SETTINGS = pixel_settings()
    SECRET_KEY = SETTINGS["SECRET_KEY"]
    PIXEL_ADMIN_PASSWORD = SETTINGS["PIXEL_ADMIN_PASSWORD"]
    PIXEL_CLIENT_PASSWORD = SETTINGS["PIXEL_CLIENT_PASSWORD"]
    SESSION_COOKIE_SECURE = os.environ.get("PIXEL_PUBLIC") == "1"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SITE_NAME = "Веб-студия «Пиксель»"
