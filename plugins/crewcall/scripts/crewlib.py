"""What every Crewcall script shares: where the company lives, its config, its people and its files.

Standard library only, Python 3.9+. Nothing here runs a model or touches the network."""
import glob, hashlib, json, os, re, shlex, tempfile, time

HOME = os.path.expanduser(os.environ.get("CREWCALL_HOME") or "~/.crewcall")
SCRIPTS = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(os.path.dirname(SCRIPTS), "templates")
CLI = os.path.join(HOME, "crewcall")
RUN = shlex.quote(CLI)  # how it is written in instructions
LIVE = os.path.join(HOME, "meetings", "live.json")
ROLES = ("hub", "lead", "engineer")
ACTIVE_DAYS = 7

DEFAULTS = {
    "version": 1,
    "company": "My company",
    "owner": {"name": "Boss"},
    "folders": [],
    "teams": [],
    "rules": {"log": True, "report": True, "autoLog": True, "autoLogCommits": True, "logBlocking": False, "joinHint": True, "longTurnSeconds": 120},
    "meeting": {"port": 47620, "voice": "auto", "language": "English", "maxMinutes": 45, "quietMinutes": 10, "record": False,
                "everyoneWords": []},
}


def merged(base, over):
    out = dict(base)
    for k, v in (over or {}).items():
        out[k] = merged(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def path(*parts):
    return os.path.join(HOME, *parts)


def read(p, default=""):
    try:
        with open(p, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return default


def write(p, text, mode=0o644):
    """atomic, so a hook never reads half a file"""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), prefix=".tmp-")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.chmod(tmp, mode)
    os.replace(tmp, p)


def load_json(p, default=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def load_config():
    """the config with defaults filled in, or None when no company is set up here"""
    raw = load_json(path("config.json"))
    return merged(DEFAULTS, raw) if isinstance(raw, dict) else None


def in_scope(config, cwd):
    """hooks only act for sessions working under one of the company's folders"""
    if not cwd:
        return False
    here = os.path.realpath(os.path.expanduser(cwd))
    for f in config["folders"]:
        root = os.path.realpath(os.path.expanduser(f))
        if here == root or here.startswith(root.rstrip(os.sep) + os.sep):
            return True
    return False


def safe_id(sid):
    return sid if sid and re.fullmatch(r"[A-Za-z0-9_-]{1,80}", sid) else ""


def valid_name(name):
    return bool(re.fullmatch(r"[^\W\d_][\w'-]{0,23}", name or ""))


# --- people ---

def cards(active_only=True):
    """every crew card, oldest first; a card goes quiet after a week without its session"""
    out = []
    for f in glob.glob(path("crew", "*.json")):
        c = load_json(f)
        if not isinstance(c, dict) or not valid_name(c.get("name")):
            continue
        try:
            c["seen"] = os.path.getmtime(f)
        except OSError:
            continue
        if active_only and time.time() - c["seen"] > ACTIVE_DAYS * 86400:
            continue
        out.append(c)
    return sorted(out, key=lambda c: (c.get("joined", 0), c["name"]))


def card_of(sid):
    c = load_json(path("crew", f"{sid}.json")) if safe_id(sid) else None
    return c if isinstance(c, dict) and valid_name(c.get("name")) else None


def save_card(card):
    write(path("crew", f"{card['sessionId']}.json"), json.dumps({k: v for k, v in card.items() if k != "seen"}, ensure_ascii=False, indent=2) + "\n")


def find(name, people=None):
    """a card by first name or alias, any case"""
    want = (name or "").strip().casefold()
    for c in people if people is not None else cards():
        if want == c["name"].casefold() or want in [a.casefold() for a in c.get("aliases") or []]:
            return c
    return None


def hub_of(people):
    return next((c for c in people if c.get("role") == "hub"), None)


def under(boss, people):
    """everyone below `boss`: people whose lead is boss, and whoever reports to them"""
    out, todo = [], [boss]
    while todo:
        b = todo.pop(0)
        for c in people:
            if c["name"] != boss and c not in out and (c.get("lead") or "").casefold() == b.casefold():
                out.append(c)
                todo.append(c["name"])
    return out


def team_name(config, team):
    if team == "hub":
        return "Hub"
    return next((t.get("name") or t["id"].title() for t in config["teams"] if t["id"] == team), (team or "").title())


def title_of(config, card):
    """the session title everyone recognises: hub, LEAD in capitals, engineer › task"""
    emoji, name, task = card.get("emoji") or "", card["name"], card.get("task") or ""
    full = f"{name} {team_name(config, card.get('team'))}"
    if card.get("role") == "hub":
        text = f"◆ {full.upper()}" + (f" · {task}" if task else "")
    elif card.get("role") == "lead":
        text = f"{full.upper()} · LEAD" + (f" · {task}" if task else "")
    else:
        text = full + (f" › {task}" if task else "")
    return f"{emoji} {text}".strip()


def team_map(config, people=None):
    people = cards() if people is None else people
    order = ["hub"] + [t["id"] for t in config["teams"]]
    rank = {"hub": 0, "lead": 1}
    rows = sorted(people, key=lambda c: (order.index(c["team"]) if c.get("team") in order else 99, rank.get(c.get("role"), 2), c["name"]))
    hub = hub_of(people)
    out = ["# Team map", "", "To reach someone, message the session with that title. Generated from crew/; don't edit.", "",
           "| Name | Role | Team | Session title | Reports to |", "|---|---|---|---|---|"]
    for c in rows:
        boss = config["owner"]["name"] if c.get("role") == "hub" else c.get("lead") or (hub["name"] if hub else config["owner"]["name"])
        out.append(f"| {c['name']} | {c.get('role', '')} | {team_name(config, c.get('team'))} | {title_of(config, c)} | {boss} |")
    if not rows:
        out.append("| nobody yet | | | | |")
    return "\n".join(out) + "\n"


# --- writing it down ---

def stamp():
    return time.strftime("%m-%d %H:%M")


def append_line(p, line, header=None):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    new = not os.path.exists(p)
    with open(p, "a", encoding="utf-8") as fh:
        if new and header:
            fh.write(header)
        fh.write(" ".join(line.split()) + "\n")


def log_path(name):
    return path("logs", f"{name}.md")


def add_log(name, text):
    append_line(log_path(name), f"- {stamp()} · {text}", f"# {name} · work log\n\n")


def add_post(config, card, text):
    append_line(path("channel.md"), f"- {stamp()} · {card['name']} ({team_name(config, card.get('team'))}): {text}", "# The company channel\n\n")


def last_log(name):
    lines = [l for l in read(log_path(name)).splitlines() if l.startswith("- ")]
    return lines[-1][2:220] if lines else "no log yet"


# --- faces: drawn from the name, so joining costs no tokens ---

COATS = ["#4f7cff", "#e4572e", "#17a398", "#f2a541", "#8f5bd7", "#d1477a", "#3c8d5a", "#5b6ee1", "#c8553d", "#2d93ad"]


def face(name, role="engineer"):
    h = hashlib.sha256(name.casefold().encode()).digest()
    coat, ink = COATS[h[0] % len(COATS)], "#1d2433"
    eyes = [f'<circle cx="25" cy="31" r="3" fill="{ink}"/><circle cx="39" cy="31" r="3" fill="{ink}"/>',
            f'<rect x="22" y="28" width="6" height="6" rx="2" fill="{ink}"/><rect x="36" y="28" width="6" height="6" rx="2" fill="{ink}"/>',
            f'<path d="M22 32q3-5 6 0M36 32q3-5 6 0" stroke="{ink}" stroke-width="2.4" fill="none" stroke-linecap="round"/>',
            f'<circle cx="25" cy="31" r="5" fill="none" stroke="{ink}" stroke-width="2"/><circle cx="39" cy="31" r="5" fill="none" stroke="{ink}" stroke-width="2"/><path d="M30 31h4" stroke="{ink}" stroke-width="2"/><circle cx="25" cy="31" r="1.6" fill="{ink}"/><circle cx="39" cy="31" r="1.6" fill="{ink}"/>'][h[1] % 4]
    mouth = [f'<path d="M27 40q5 4 10 0" stroke="{ink}" stroke-width="2.4" fill="none" stroke-linecap="round"/>',
             f'<path d="M28 41h8" stroke="{ink}" stroke-width="2.4" stroke-linecap="round"/>',
             f'<path d="M27 39h10q-1 6-5 6t-5-6z" fill="{ink}"/>'][h[2] % 3]
    top = [f'<path d="M32 17v-7" stroke="{ink}" stroke-width="2.4"/><circle cx="32" cy="8" r="3.4" fill="{coat}"/>',
           f'<path d="M18 22q14-14 28 0z" fill="{coat}"/>',
           f'<path d="M16 25q1-11 16-11t16 11q-8-6-16-6t-16 6z" fill="{ink}"/>',
           f'<path d="M20 18l4-7 4 6 4-8 4 8 4-6 4 7z" fill="{coat}"/>'][h[3] % 4]
    if role == "hub":
        top = '<path d="M20 19l-2-10 8 5 6-8 6 8 8-5-2 10z" fill="#f2c14e"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" fill="{coat}" opacity=".22"/>'
            f'<path d="M12 64q2-14 20-14t20 14z" fill="{coat}"/><rect x="16" y="18" width="32" height="32" rx="12" fill="#fff7ec"/>{top}{eyes}{mouth}</svg>')


def live_meeting():
    """the meeting that is running now (its host beats every two seconds), else None"""
    m = load_json(LIVE)
    if not isinstance(m, dict) or m.get("ended") or time.time() - m.get("heartbeat", 0) > 30:
        return None
    return m


def write_launcher():
    """~/.crewcall/crewcall always runs the plugin version that is installed now"""
    cli = os.path.join(SCRIPTS, "crewcall.py")
    text = f'#!/bin/sh\n# Written by Crewcall; it follows plugin updates.\nexec python3 "{cli}" "$@"\n'
    if read(CLI) != text:
        write(CLI, text, 0o755)
