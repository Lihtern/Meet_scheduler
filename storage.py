from __future__ import annotations
import os, sys, json, shutil

def user_data_root(app_name: str = "MeetScheduler") -> str:
    if sys.platform.startswith("win"):
        base = os.getenv("APPDATA") or os.path.expanduser("~/AppData/Roaming")
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.path.expanduser("~/.local/share")
    path = os.path.join(base, app_name)
    os.makedirs(path, exist_ok=True)
    return path

BASE_DIR = os.path.dirname(os.path.abspath(sys.argv[0]))
DATA_DIR = user_data_root("MeetScheduler")

LINKS_FILE = os.path.join(DATA_DIR, "links.json")
SCHEDULE_FILE = os.path.join(DATA_DIR, "schedule.json")
TEMPLATES_FILE = os.path.join(DATA_DIR, "templates.json")
TWO_WEEK_FILE = os.path.join(DATA_DIR, "two_week_templates.json")
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")

def _migrate():
    for name in ("links.json","schedule.json","templates.json","two_week_templates.json","settings.json"):
        src = os.path.join(BASE_DIR, name)
        dst = os.path.join(DATA_DIR, name)
        if os.path.exists(src) and not os.path.exists(dst):
            try: shutil.copy2(src, dst)
            except Exception: pass
_migrate()

def safe_load(path, default):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(default, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

def safe_save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)
