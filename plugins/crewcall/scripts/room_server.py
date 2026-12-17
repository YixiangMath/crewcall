"""Hosts a standup: the page in your browser, the API the sessions use, and the voices. Everything stays on 127.0.0.1.

Every request needs the meeting's key. Without it any web page open in your browser could post into the room in your name."""
import hmac, json, os, re, secrets, signal, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

import crewlib as C
import voices
from room import Room

LARGEST = 8 * 1024 * 1024
PAGE = os.path.join(C.SCRIPTS, "room.html")
CSP = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data:; media-src 'self'; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


def photo_of(name):
    if re.fullmatch(r"[\w'-]{1,24}", name or ""):
        for ext in ("jpg", "jpeg", "png"):
            p = C.path("photos", f"{name}.{ext}")
            if os.path.isfile(p):
                return p
    return None


class Handler(BaseHTTPRequestHandler):
    room = None

    def log_message(self, *a):
        pass

    def reply(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        for k, v in (("Content-Type", kind), ("Content-Length", str(len(data))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                     ("Referrer-Policy", "no-referrer"), ("Content-Security-Policy", CSP)):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def allowed(self, in_link=False):
        """the right host name (a rebinding trick fails here) and the meeting's key"""
        host = self.headers.get("Host", "")
        if host not in (f"127.0.0.1:{self.room.port}", f"localhost:{self.room.port}"):
            return False
        key = self.headers.get("X-Crewcall-Key") or (parse_qs(urlparse(self.path).query).get("k", [""])[0] if in_link else "")
        return hmac.compare_digest(key.encode(), self.room.key.encode())

    def do_GET(self):
        room, url = self.room, urlparse(self.path)
        if url.path == "/":
            with open(PAGE, "rb") as fh:
                return self.reply(200, fh.read(), "text/html; charset=utf-8")
        # sound and pictures are loaded by the page's own tags, which can't send a header
        if not self.allowed(in_link=url.path.startswith(("/audio/", "/photo/"))):
            return self.reply(403, {"error": "open the room with the link Crewcall printed"})
        if url.path == "/api/crew":
            faces = {n: {"title": C.title_of(room.config, c), "role": c.get("role"), "svg": c.get("svg") or C.face(n, c.get("role")), "photo": bool(photo_of(n)),
                         "team": [x["name"] for x in C.under(n, list(room.people.values()))]} for n, c in room.people.items()}
            order = [room.host] + [n for n in room.invited if n != room.host]
            return self.reply(200, {"company": room.config["company"], "owner": room.owner, "ownerPhoto": bool(photo_of(room.owner)), "host": room.host,
                                    "order": order, "people": faces, "hears": room.voice.hears, "voice": room.voice.name,
                                    "language": room.config["meeting"]["language"]})
        if url.path == "/api/state":
            q = parse_qs(url.query)
            since = q.get("since", ["0"])[0]
            return self.reply(200, room.state(int(since) if since.isdigit() else 0, "speaks" in q))
        if url.path.startswith("/audio/"):
            lid = url.path.rsplit("/", 1)[1]
            wav = room.audio.get(int(lid), (None,))[0] if lid.isdigit() else None
            return self.reply(200, wav, "audio/wav") if wav else self.reply(404, {})
        if url.path.startswith("/photo/"):
            p = photo_of(unquote(url.path.rsplit("/", 1)[1]))
            if p:
                with open(p, "rb") as fh:
                    return self.reply(200, fh.read(), "image/png" if p.endswith("png") else "image/jpeg")
        self.reply(404, {})

    def do_POST(self):
        room, path = self.room, urlparse(self.path).path
        size = int(self.headers.get("Content-Length", 0) or 0)
        if size > LARGEST:
            return self.reply(413, {"error": "too large"})
        body = self.rfile.read(size)
        if not self.allowed():
            return self.reply(403, {"error": "wrong key"})
        if path == "/api/voice":
            return self.heard(body)
        try:
            d = json.loads(body or b"{}")
            assert isinstance(d, dict)
        except (ValueError, AssertionError):
            return self.reply(400, {"error": "send a JSON object"})
        mine = {"/api/chat": lambda: {"result": room.owner_says(str(d.get("text", "")), "voice" if d.get("said") else "chat")},
                "/api/spoken": lambda: room.spoken(d.get("id")), "/api/hush": lambda: room.hush(True), "/api/unhush": lambda: room.hush(False),
                "/api/next": room.skip, "/api/end": room.finish, "/api/owner-remove": lambda: {"error": room.remove(str(d.get("who", "")), room.owner)}}
        if path in mine:
            return self.reply(200, mine[path]() or {"ok": True})
        who = room.who(str(d.get("as", "")))
        if not who:
            return self.reply(400, {"error": f"nobody called {d.get('as') or '(no name)'} is on the crew"})
        text = str(d.get("text", ""))
        if path == "/api/wait":
            return self.reply(200, room.wait(who, min(float(d.get("timeout", 90)), 300)))
        if path == "/api/say":
            return self.reply(200, room.say(who, text, bool(d.get("anyway"))))
        if path == "/api/update":
            return self.reply(200, room.update(who, text))
        if path == "/api/note":
            if d.get("kind") not in ("task", "decision") or not text.strip():
                return self.reply(200, {"ok": False, "error": "a note is a task or a decision, with text"})
            room.note(who, d["kind"], text)
            return self.reply(200, {"ok": True})
        if path == "/api/leave":
            room.leave(who)
            return self.reply(200, {"ok": True})
        if path == "/api/notes":
            return self.reply(200, {"ok": True, "notes": room.notes})
        if path in ("/api/call", "/api/remove"):
            if who != room.host:
                return self.reply(200, {"ok": False, "error": f"only {room.host} does that"})
            err = room.call(str(d.get("to", "")), d.get("kind", "floor")) if path == "/api/call" else room.remove(str(d.get("to", "")), who)
            return self.reply(200, {"ok": not err, "error": err})
        self.reply(404, {})

    def heard(self, wav):
        room = self.room
        try:
            with room.cv:  # the models load for half a minute; what you say meanwhile waits for them
                room.cv.wait_for(lambda: room.voice_ready or room.ended, 180)
            names = ", ".join([room.owner] + list(room.people))
            text = room.voice.transcribe(wav, f"A standup with {names}.") if room.voice.hears else ""
        except Exception as e:
            room.hush(False)
            return self.reply(500, {"error": str(e)[:200]})
        result = room.owner_says(text, "voice")
        if result and room.record:
            room.recording.append((time.time(), wav))
        self.reply(200, {"text": text, "result": result})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = sys.platform != "win32"


def open_server(port):
    """the port from the config, or the next free one"""
    for p in range(port, port + 20):
        try:
            return Server(("127.0.0.1", p), Handler)
        except OSError:
            continue
    sys.exit(f"Ports {port} to {port + 19} are all in use. Pick another with --port.")


def invite(config, people, spec):
    if spec == "all":
        return [c["name"] for c in people]
    if spec == "leads":
        return [c["name"] for c in people if c.get("role") in ("hub", "lead")]
    out = []
    for n in filter(None, (x.strip() for x in spec.split(","))):
        c = C.find(n, people)
        if not c:
            sys.exit(f"Nobody called {n} is on the crew. crewcall map shows who is.")
        out.append(c["name"])
    return out


def host(config, people, invited, voice, record, port, browser, alongside=None):
    """run one meeting to its end; `alongside` gets the room once it is open (the demo's actors use it)"""
    key = secrets.token_urlsafe(24)
    srv = open_server(port)
    room = Room(config, people, invited, voice, record, srv.server_address[1], key)
    Handler.room = room
    link = f"http://127.0.0.1:{room.port}/#{key}"

    def bye(*_):
        raise SystemExit(0)  # through the finally below, so the minutes are written
    for s in (signal.SIGINT, signal.SIGTERM):
        signal.signal(s, bye)

    def beats():
        while not room.ended:
            room.beat()
            time.sleep(2)
    room.beat()
    for f in (srv.serve_forever, beats, room.play):
        threading.Thread(target=f, daemon=True).start()
    print(f"The room is open: {link}\nInvited: {', '.join(invited)}. Sound: {voice.name}.", flush=True)
    if browser:
        webbrowser.open(link)

    def warm_up():
        nonlocal voice
        try:
            voice.start(C.path("meetings", "voice.log"))
        except Exception as e:
            print(f"The natural voices didn't start, so this meeting uses your system's: {e}", flush=True)
            voice = room.voice = voices.builtin()
            voice.start(None)
        with room.cv:
            room.voice_ready = True
            room._voices()
            room.cv.notify_all()
    threading.Thread(target=warm_up, daemon=True).start()
    if alongside:
        threading.Thread(target=alongside, args=(room,), daemon=True).start()
    try:
        room.run()
        time.sleep(3)  # the page and the waiting sessions see the end
    finally:
        room.end()
        voice.stop()
        srv.shutdown()
    print("The meeting is over.", flush=True)
    return room


def main(a):
    config = C.load_config()
    m = C.live_meeting()
    if m:
        sys.exit(f"A standup is already live on port {m['port']}. End it first.")
    people = C.cards()
    invited = invite(config, people, a.invite)
    if not invited:
        sys.exit("Nobody to invite yet. Open a Claude Code session in one of the company's folders and let it join, or try crewcall demo.")
    meeting = config["meeting"]
    host(config, people, invited, voices.pick(a.voice or meeting["voice"], meeting["language"]), meeting["record"] if a.record is None else a.record, a.port or meeting["port"], not a.no_browser)
