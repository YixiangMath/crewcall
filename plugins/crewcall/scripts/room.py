"""The meeting itself: who is in, one voice at a time, who answers whom, and the minutes. No HTTP here (room_server.py)."""
import json, os, re, shutil, subprocess, tempfile, threading, time, uuid

import crewlib as C
from voices import spoken as read_aloud

# what Whisper makes up from silence, and bare acknowledgements
NOISE = {"", "you", "thank you", "thanks", "thank you for watching", "thanks for watching", "bye", "okay", "ok"}
EVERYONE = ["everyone", "everybody", "anyone", "anybody", "all of you", "you all", "guys", "team", "ideas", "thoughts", "opinions"]
SKIP = re.compile(r"(ok(ay)?[, ]*)?(next|skip|move on|go on|next one|next please|that'?s all|no questions?|carry on)", re.I)
END = re.compile(r"\b(end|close|finish) (the |this )?(meeting|standup|call)\b", re.I)
FORMAT = ("Write it to be read and heard: one short headline line, then at most four lines starting with '- ', each under about fifteen words. A one-sentence "
          "answer is just the line. No file paths, links or ticket numbers out loud; put those in the channel or your log.")


class Room:
    def __init__(self, config, people, invited, voice, record=False, port=0, key=""):
        self.config, self.voice, self.record, self.port, self.key = config, voice, record, port, key
        self.owner = config["owner"]["name"]
        self.id = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:4]
        self.people = {c["name"]: c for c in people}
        self.invited = invited
        hub = next((c["name"] for c in people if c.get("role") == "hub" and c["name"] in invited), None)
        # without a hub the first lead invited runs it
        self.host = hub or next((c["name"] for c in people if c.get("role") == "lead" and c["name"] in invited), invited[0] if invited else "")
        self.leads = [c["name"] for c in people if c.get("role") == "lead" and c["name"] != self.host]
        self.topics = self._topics()
        self.lookup = self._names()
        self.everyone_words = re.compile(r"(?<!\w)(" + "|".join(re.escape(w) for w in EVERYONE + config["meeting"]["everyoneWords"]) + r")(?!\w)", re.I)
        self._voices()
        self.cv = threading.Condition()
        self.lines, self.audio, self.pending, self.current = [], {}, [], None
        self.asks, self.inside, self.cursor, self.unasked, self.owner_seen = {}, {}, {}, {}, {}
        self.removed, self.recording, self.notes = set(), [], []
        self.floor, self.phase = "", "Getting ready"
        self.owner_last, self.owner_talking_until = 0.0, 0.0
        self.voice_ready = self.ended = self.ending = self.finishing = False
        self.closing_at = self.minutes = None
        self.briefed = {}
        self.page_at = 0  # when a page that can speak last asked for news
        self.began = time.time()

    # --- names ---
    def _topics(self):
        out = {}
        for t in self.config["teams"]:
            lead = next((n for n, c in self.people.items() if c.get("role") == "lead" and c.get("team") == t["id"]), None)
            words = [w for w in t.get("topics") or [] if w.strip()]
            if lead and words:
                out[lead] = re.compile(r"(?<!\w)(" + "|".join(re.escape(w.strip()) for w in words) + r")(?!\w)", re.I)
        return out

    def _names(self):
        table = {}
        for n, c in self.people.items():
            for w in [n] + list(c.get("aliases") or []):
                table.setdefault(w.casefold(), n)
        return table

    def _voices(self):
        names = [self.host] + [n for n in self.people if n != self.host]
        pool = list(self.voice.voices)
        wanted = {n: self.people[n].get("voice") for n in names if n in self.people}
        free = [v for v in pool if v not in wanted.values()] or pool
        self.voice_of = {}
        for i, n in enumerate(names):
            self.voice_of[n] = wanted.get(n) if wanted.get(n) in pool else (free[i % len(free)] if free else None)

    def who(self, name):
        return self.lookup.get((name or "").strip().casefold())

    def called(self, text, anywhere=False):
        """who a line is for: a name at its start ("Ada, quick one"), or anywhere in it when the owner talks"""
        m = re.match(r"\s*(?:(?:ok(?:ay)?|so|and|hey)[,:]?\s+)?@?([\w'-]+)\s*[,:،]", text, re.I)
        if m and self.who(m.group(1)):
            return [self.who(m.group(1))]
        found = []
        if anywhere:
            for w in re.findall(r"[\w'-]+", text):
                # "will" and "Will": in scripts with capitals a name has one
                n = self.who(w) if w[:1].isupper() or w[:1].lower() == w[:1].upper() else None
                if n and n not in found:
                    found.append(n)
        return found

    def capital(self, text):
        return text[:1].upper() + text[1:]

    # --- lines and the speaking queue ---
    def add(self, who, text, kind, to=None, answers=None):
        with self.cv:
            line = {"id": len(self.lines) + 1, "ts": time.time(), "who": who, "text": text, "kind": kind, "to": to or None, "answers": answers,
                    "heard": None if kind == "say" else time.time()}
            self.lines.append(line)
            if kind == "say":
                self.pending.append(line["id"])
            self.cv.notify_all()
        if kind == "say":
            threading.Thread(target=self._speak, args=(line,), daemon=True).start()
        return line

    def _speak(self, line):
        with self.cv:
            while not self.voice_ready and not self.ended:
                self.cv.wait(0.5)
        try:
            wav, secs = self.voice.speak(line["text"], self.voice_of.get(line["who"]))
        except Exception as e:
            print(f"no sound for line {line['id']}: {e}", flush=True)
            wav, secs = None, max(2.0, len(line["text"]) / 15)
        with self.cv:
            self.audio[line["id"]] = (wav, secs)
            self.cv.notify_all()

    def play(self):
        """one voice at a time: a line starts when the one before it has finished and the owner isn't talking"""
        while not self.ended:
            with self.cv:
                now = time.time()
                if self.current and now >= self.current["end"]:
                    self.current = None
                    self.cv.notify_all()
                if not self.current and self.pending and now >= self.owner_talking_until and self.pending[0] in self.audio:
                    lid = self.pending.pop(0)
                    wav, secs = self.audio[lid]
                    line = self.lines[lid - 1]
                    line["heard"] = now
                    if wav and self.record:
                        self.recording.append((now, wav))
                    # a page that speaks for itself says when it is done; the time is only a limit for one that went quiet
                    aloud = self.voice.in_page and now - self.page_at < 3
                    self.current = {"id": lid, "who": line["who"], "end": now + (secs * 2 + 5 if aloud else secs + (0.4 if wav else 0)), "audio": wav is not None,
                                    "speak": {"text": read_aloud(line["text"]), "voice": self.voice_of.get(line["who"])} if aloud else None}
                    self.cv.notify_all()
                self.cv.wait(0.05)

    def spoken(self, lid):
        with self.cv:
            if self.current and self.current["id"] == lid and self.current["speak"]:
                self.current["end"] = time.time() + 0.3
                self.cv.notify_all()

    def skip(self):
        with self.cv:
            if self.current and self.current["who"] != self.host:
                self.current["end"] = time.time()
            self.cv.notify_all()

    def busy(self):
        return bool(self.current or self.pending or time.time() < self.owner_talking_until)

    # --- the owner ---
    def hush(self, on=True):
        with self.cv:
            self.owner_talking_until = time.time() + 15 if on else 0
            if on and self.current:
                self.current["end"] = time.time()
            self.cv.notify_all()

    def owner_says(self, text, kind="chat"):
        text = text.strip()
        low = text.lower().strip(" .!?")
        self.hush(False)
        if not text or (kind == "voice" and (low in NOISE or re.fullmatch(r"[\d\s,.\-]+", text))):
            return None
        self.owner_last = time.time()
        if SKIP.fullmatch(low):
            self.add(self.owner, text, kind)
            self.skip()
            return "next"
        if END.search(low) and len(low.split()) <= 8:
            self.add(self.owner, text, kind)
            self.finish()
            return "end"
        to = self.called(text, anywhere=True)
        line = self.add(self.owner, text, kind, to=to)
        with self.cv:
            here = list(self.inside)
        quote = f"“{text}”"
        if not to and self.everyone_words.search(text):
            for n in here:
                self.ask(n, "owner", f"{self.owner} asked the whole room: {quote}. " + (
                    "Answer first, briefly, then let the others add." if n == self.host else
                    "If you have a real view on it, give it in a line or two. If not, stay quiet."), line["id"])
            return "said"
        owners, why = [n for n in to if n in here], "It names you"
        if not owners and not to:
            with self.cv:
                before = [l for l in self.lines[:line["id"] - 1] if l["kind"] in ("say", "chat", "voice", "written")]
            last = before[-1] if before and before[-1]["who"] in here and time.time() - before[-1]["ts"] < 120 else None
            area = [n for n, rx in self.topics.items() if n in here and rx.search(text)]
            if last and "?" in last["text"] and not last["to"] and "?" not in text:
                owners, why = [last["who"]], "It answers your question"
            elif len(area) == 1:
                owners, why = area, "It's about your area"
            elif last and last["who"] != self.host:
                owners, why = [last["who"]], "It follows what you just said"
        if not owners:
            owners = [self.host] if self.host in here else here[:1]
            why = f"{', '.join(to)} isn't in the room" if to else "Nobody else owns it"
        for n in owners:
            self.ask(n, "owner", f"{self.owner} just said: {quote}. {why}, so answer now, before anything else"
                     + (", or hand it to the person who owns it, by name, in one line" if n == self.host and not to else "") + ". A headline and a bullet or two. "
                     "If they want to go through something one item at a time, ask one short question, then stop and wait.", line["id"])
        return "said"

    def finish(self):
        with self.cv:
            self.finishing = True
            self.cv.notify_all()

    # --- sessions ---
    def ask(self, who, kind, text, since=None):
        with self.cv:
            self.asks.setdefault(who, []).append({"kind": kind, "text": text, "since": len(self.lines) if since is None else since, "given": False, "done": False})
            self.cv.notify_all()

    def join(self, who):
        with self.cv:
            if who in self.removed:
                return
            new = who not in self.inside
            if new:
                self.inside[who] = {"waiting": False}
                self.cursor.setdefault(who, max(0, len(self.lines) - 40))  # a late joiner catches up on the last stretch
            self.cv.notify_all()
        if new:
            self.add("room", f"{who} joined", "system")
            if who == self.host or self.people[who].get("role") == "lead":
                self.ask(who, "written", f"First post your update in writing for {self.owner}'s screen: {C.RUN} room update --as {who} \"...\" with a headline line, then "
                                         f"'- Done:', '- Next:', '- Needs:' (from {self.owner} or a team; leave it out if nothing) and '- People:' (who reports to you, a few "
                                         "words each). It isn't read aloud, so don't repeat it out loud." + self._team_brief(who))
            if who == self.host:
                self.ask(who, "host", self._host_brief())

    def _team_brief(self, boss):
        team = C.under(boss, list(self.people.values()))
        if not team:
            return ""
        return " Reporting to you: " + "; ".join(f"{c['name']} ({c.get('task') or 'no task'}), last log: {C.last_log(c['name'])}" for c in team) + "."

    def _host_brief(self):
        return (f"You run this standup for {self.owner}. Open in one line. Updates are written, so don't hand out turns for them; the talking is for questions and decisions. "
                f"When {self.owner} asks about someone's area, let that person answer; take it yourself only when nobody owns it. Then go through the open questions for "
                f"{self.owner} one at a time: one short question, wait for the answer, note it as a decision. If they say skip or stay silent for about 20 seconds, leave it open "
                f"and move on. At the end read the notes back ({C.RUN} room notes) and say you're done. Only {self.owner} ends the meeting.")

    def say(self, who, text, anyway=False):
        text = text.strip()
        if not text:
            return {"ok": False, "error": "nothing to say"}
        if who in self.removed:
            return {"ok": False, "error": "you were removed from this meeting; go back to your own work"}
        self.join(who)
        to = [n for n in self.called(text) if n != who]
        with self.cv:
            now = time.time()
            mine = max([l["id"] for l in self.lines if l["who"] == who and l["kind"] == "say"] + [0])
            since = [l for l in self.lines if l["id"] > mine and l["who"] != who and l["kind"] in ("say", "chat", "voice")]
            asked = next((l for l in reversed(since) if l["to"] and now - l["ts"] < 150), None)
            given = [a for a in self.asks.get(who, []) if a["given"] and not a["done"] and a["kind"] != "written"]
            given.sort(key=lambda a: a["kind"] != "owner")
            if who != self.host and not given:
                if asked and who not in asked["to"] and not to and not anyway:
                    names = ", ".join(asked["to"])
                    return {"ok": False, "error": f"{asked['who']} asked {names}, so it's theirs to answer. If you're saying something else, start with a name (\"Ada, ...\") or add --anyway."}
                for_me = any((l["to"] and who in l["to"]) or (l["who"] == self.owner and not l["to"] and now - l["ts"] < 120) for l in since)
                if not for_me and not to:
                    return {"ok": False, "error": f"nobody asked you and you don't have the floor. Speak when {self.host} gives you the floor, when someone asks you by name, or when "
                                                  "something touches your team; then start with that person's name (\"Ada, ...\")."}
                recent = [t for t in self.unasked.get(who, []) if now - t < 180]
                if len(recent) >= 5:
                    return {"ok": False, "error": "you've said a lot in the last three minutes; let the others speak"}
                self.unasked[who] = recent + [now]
            answers = None
            if given:
                given[0]["done"] = True
                answers = given[0]["kind"]
        line = self.add(who, text, "say", to=to, answers=answers)
        if who == self.host:
            self._hand_over(text)
        if answers == "owner" or who == self.host:
            # the host speaks next, then answers to the owner, then everyone else in order
            first = lambda i: self.lines[i - 1]["who"] == self.host or (who != self.host and self.lines[i - 1]["answers"] == "owner")
            with self.cv:
                if line["id"] in self.pending:
                    self.pending.remove(line["id"])
                    at = next((k for k, i in enumerate(self.pending) if not first(i)), len(self.pending))
                    self.pending.insert(at, line["id"])
        return {"ok": True, "line": line["id"]}

    def _hand_over(self, text):
        """the host naming one person in the room gives them the floor, so a hand-over in words is enough"""
        named = [n for n in self.called(text, anywhere=True) if n != self.host and n in self.inside]
        if len(named) == 1:
            with self.cv:
                waiting = any(not a["done"] and a["kind"] != "written" for a in self.asks.get(named[0], []))
            if not waiting:
                self.call(named[0], "floor")

    def call(self, name, kind="floor"):
        who = self.who(name)
        if not who or who not in self.inside:
            return f"{name} isn't in the room right now; come back to them later, or skip them"
        with self.cv:
            self.floor = who
            self.phase = {"update": f"{who}'s update", "kudos": "Kudos round"}.get(kind, f"{who} has the floor")
            answering = any(a["kind"] == "owner" and not a["done"] for a in self.asks.get(who, [])) or any(
                l["who"] == who and l["answers"] == "owner" and time.time() - l["ts"] < 45 for l in self.lines[-8:])
        if kind == "floor" and answering:
            return None  # they are already on it; a second ask gets the same answer twice
        self.ask(who, kind, {"update": f"{self.host} asks for your update out loud, about 30 seconds, from your own context. {FORMAT}{self._team_brief(who)}",
                             "kudos": "Kudos round: in a sentence or two, one specific thing a teammate did well, by name."}.get(
                                 kind, f"{self.host} gave you the floor. Speak now, briefly. {FORMAT}"))
        return None

    def update(self, who, text):
        if not text.strip():
            return {"ok": False, "error": "nothing to post"}
        if who in self.removed:
            return {"ok": False, "error": "you were removed from this meeting"}
        self.join(who)
        with self.cv:
            for a in self.asks.get(who, []):
                if a["kind"] == "written":
                    a["done"] = True
        self.add(who, text.strip(), "written")
        return {"ok": True}

    def note(self, who, kind, text):
        with self.cv:
            same = lambda t: re.sub(r"\W+", " ", t).strip().casefold()
            if any(n["kind"] == kind and same(n["text"]) == same(text) for n in self.notes):
                return
            self.notes.append({"who": who, "kind": kind, "text": text.strip()})
        self.add("room", f"{who} noted a {kind}: {text.strip()}", "system")

    def remove(self, name, by):
        who = self.who(name)
        if who == self.host:
            return f"{self.host} runs the meeting and can't be removed"
        if not who or (who not in self.inside and who not in self.invited):
            return f"{name} isn't in this meeting"
        with self.cv:
            self.removed.add(who)
            self.inside.pop(who, None)
            self.pending = [i for i in self.pending if self.lines[i - 1]["who"] != who]
            self.asks.pop(who, None)
            self.cv.notify_all()
        self.add("room", f"{who} was removed by {by}", "system")
        self.beat()
        return None

    def leave(self, who):
        with self.cv:
            gone = self.inside.pop(who, None)
        if gone is not None:
            self.add("room", f"{who} left", "system")

    def wait(self, who, timeout):
        """what a session gets when it checks the room: new lines in the order they were heard, and anything asked of it"""
        if who in self.removed:
            return {"over": True, "removed": True}
        self.join(who)
        until, gathered = time.time() + timeout, False
        with self.cv:
            self.inside[who]["waiting"] = True
            self.cv.notify_all()
            try:
                while True:
                    if who in self.removed:
                        return {"over": True, "removed": True}
                    start, upto = self.cursor.get(who, 0), self.cursor.get(who, 0)
                    for l in self.lines[start:]:
                        if l["heard"] is None:
                            break
                        upto = l["id"]
                    seen = self.owner_seen.get(who, 0)
                    news = [l for l in self.lines[start:upto] if l["who"] != who and (l["kind"] != "system" or "noted a" in l["text"])
                            and not (l["who"] == self.owner and l["id"] <= seen)]
                    # the owner's lines reach everyone at once, even past lines still waiting to be spoken
                    news += [l for l in self.lines[upto:] if l["who"] == self.owner and l["id"] > seen]
                    asks = [a for a in self.asks.get(who, []) if not a["given"]]
                    if news and not asks and not gathered and not self.ended:
                        gathered = True
                        self.cv.wait(1.0)
                        continue
                    if self.ended or asks or news or time.time() >= until:
                        self.cursor[who] = upto
                        self.owner_seen[who] = max([seen] + [l["id"] for l in news if l["who"] == self.owner])
                        for a in asks:
                            a["given"] = True
                        first = self.briefed.get(who, 0) % 12 == 0  # the rules in full at first, and again after a while
                        self.briefed[who] = self.briefed.get(who, 0) + 1
                        return {"first": first, "over": self.ended, "minutes": self.minutes, "phase": self.phase, "floor": self.floor, "host": self.host, "owner": self.owner,
                                "language": self.config["meeting"]["language"],
                                "room": {n: ("listening" if p["waiting"] else "thinking") for n, p in self.inside.items() if n != who},
                                "lines": [{"who": l["who"], "to": l["to"], "kind": l["kind"], "text": l["text"], "at": time.strftime("%H:%M", time.localtime(l["ts"]))} for l in news],
                                "asks": [a["text"] for a in asks]}
                    self.cv.wait(min(2.0, max(0.05, until - time.time())))
            finally:
                if who in self.inside:
                    self.inside[who]["waiting"] = False

    # --- the meeting from start to minutes ---
    def run(self):
        m = self.config["meeting"]
        self.phase = f"Waiting for {self.host} to join"
        deadline, started = time.time() + m["maxMinutes"] * 60, False
        while not self.ended:
            now = time.time()
            if not started and self.host in self.inside:
                started = True
                with self.cv:
                    self.phase, self.floor = f"{self.host} is running the standup", self.host
            with self.cv:
                last = max([self.began, self.owner_last] + [l["ts"] for l in self.lines[-1:]])
                quiet = not self.busy() and now - last > m["quietMinutes"] * 60
            if self.closing_at is None and (self.finishing or now > deadline or quiet):
                if not self.inside:
                    break
                self.closing_at = now + (20 if self.finishing else 30)
                self.ask(self.host, "close", (f"{self.owner} ended the meeting" if self.finishing else "The meeting ran out of time")
                         + ". Say goodbye in one sentence now; the room closes in a few seconds and writes the minutes.")
            if self.closing_at is not None:
                said_bye = any(a["kind"] == "close" and a["done"] for a in self.asks.get(self.host, []))
                if now > self.closing_at or (said_bye and not self.busy()):
                    break
            time.sleep(0.2)
        until = time.time() + 20
        while self.busy() and time.time() < until and not self.ended:
            time.sleep(0.1)
        self.end()

    def end(self):
        with self.cv:
            if self.ending:
                return
            self.ending = True
        try:
            if any(l["kind"] != "system" for l in self.lines):
                self.minutes = self.write_minutes()
        finally:
            with self.cv:
                self.ended, self.phase, self.floor = True, "Over", ""
                self.cv.notify_all()
            self.beat()

    def write_minutes(self):
        base = C.path("meetings", time.strftime("%Y-%m-%d-%H%M", time.localtime(self.began)))
        p, i = f"{base}.md", 2
        while os.path.exists(p):
            p, i = f"{base}-{i}.md", i + 1
        came = [n for n in self.invited if any(l["who"] == n or l["text"] == f"{n} joined" for l in self.lines)]
        missed = [n for n in self.invited if n not in came]
        out = [f"# Standup · {time.strftime('%Y-%m-%d %H:%M', time.localtime(self.began))}", "",
               f"There: {', '.join(came) or 'nobody'}." + (f" Invited but missing: {', '.join(missed)}." if missed else "")]
        sound = self.write_recording(p[:-3] + ".m4a") if self.recording else None
        if sound:
            out.append(f"Recording: {os.path.basename(sound)}")
        for kind, head in (("decision", "Decisions"), ("task", "Tasks")):
            out += ["", f"## {head}"] + ([f"- {n['text']} (noted by {n['who']})" for n in self.notes if n["kind"] == kind] or ["- none"])
        written = [l for l in self.lines if l["kind"] == "written"]
        if written:
            out += ["", "## Written updates"]
            for l in written:
                out += [f"### {l['who']}", l["text"], ""]
        out += ["", "## Transcript"]
        for l in self.lines:
            if l["kind"] in ("say", "chat", "voice") and l["heard"]:
                out.append(f"- {time.strftime('%H:%M', time.localtime(l['ts']))} **{l['who']}**: " + " ".join(l["text"].split()))
        C.write(p, "\n".join(out) + "\n")
        print(f"minutes: {p}", flush=True)
        return p

    def write_recording(self, p):
        if not shutil.which("ffmpeg"):
            print("no recording: ffmpeg isn't installed", flush=True)
            return None
        with tempfile.TemporaryDirectory(prefix="crewcall-") as d:
            args, chain = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"], ""
            clips = sorted(self.recording, key=lambda c: c[0])
            for i, (_, wav) in enumerate(clips):
                f = os.path.join(d, f"{i:04d}.wav")
                with open(f, "wb") as fh:
                    fh.write(wav)
                args += ["-i", f]
                chain += f"[{i}:a]aresample=24000,aformat=sample_fmts=s16:channel_layouts=mono,apad=pad_dur=0.4[a{i}];"
            chain += "".join(f"[a{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=0:a=1[out]"
            try:
                subprocess.run(args + ["-filter_complex", chain, "-map", "[out]", "-c:a", "aac", "-b:a", "64k", p], check=True, timeout=300)
                return p
            except (subprocess.SubprocessError, OSError) as e:
                print(f"no recording: {e}", flush=True)
                return None

    # --- what others see ---
    def beat(self):
        """live.json tells the hooks a meeting is on; it holds the room's key, so only you can read it"""
        with self.cv:
            data = {"id": self.id, "port": self.port, "key": self.key, "pid": os.getpid(), "heartbeat": time.time(), "ended": self.ended, "invited": self.invited,
                    "removed": sorted(self.removed), "participants": list(self.inside), "phase": self.phase, "minutes": self.minutes}
            C.write(C.LIVE, json.dumps(data), 0o600)

    def state(self, since, page_speaks=False):
        with self.cv:
            if page_speaks:
                self.page_at = time.time()
            cur = self.current
            return {"phase": self.phase, "floor": self.floor, "ended": self.ended, "voiceReady": self.voice_ready, "minutes": self.minutes,
                    "here": {n: ("listening" if p["waiting"] else "thinking") for n, p in self.inside.items()}, "removed": sorted(self.removed),
                    "current": {"id": cur["id"], "who": cur["who"], "audio": cur["audio"], "speak": cur["speak"]} if cur else None, "hears": self.voice.hears, "queued": [self.lines[i - 1]["who"] for i in self.pending],
                    "closing": None if self.closing_at is None else max(0, round(self.closing_at - time.time())), "notes": self.notes,
                    "lines": [{"id": l["id"], "who": l["who"], "to": l["to"], "kind": l["kind"], "text": l["text"], "at": time.strftime("%H:%M", time.localtime(l["ts"]))}
                              for l in self.lines[since:] if l["heard"] is not None]}
