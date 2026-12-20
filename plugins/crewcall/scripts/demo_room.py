"""crewcall demo: a pretend standup with a pretend company, so you can see the room before setting anything up.

The people are scripted: no Claude session takes part and no model is called. Type a question and the right person answers."""
import os, shutil, tempfile, time

import crewlib as C
import voices

COMPANY = {
    "company": "Paper Planes", "owner": {"name": "You"}, "folders": [],
    "teams": [{"id": "web", "name": "Web", "topics": ["website", "page", "checkout", "button", "design", "mobile"]},
              {"id": "api", "name": "Api", "topics": ["api", "database", "payments", "backend", "speed", "server"]},
              {"id": "growth", "name": "Growth", "topics": ["launch", "newsletter", "seo", "visitors", "marketing", "users"]}],
}
CREW = [("Ada", "hub", "hub", "", "launch week", "🧭"), ("Grace", "web", "lead", "Ada", "checkout redesign", "🎨"), ("Linus", "api", "lead", "Ada", "payments", "⚙️"),
        ("Maya", "growth", "lead", "Ada", "launch plan", "📣"), ("Otto", "web", "engineer", "Grace", "mobile menu", "📱"), ("Vera", "api", "engineer", "Linus", "load test", "🧪"),
        ("Pip", "web", "engineer", "Grace", "button states", "🔘")]
UPDATES = {
    "Ada": "Launch week: three of four pieces are ready\n- Done: order agreed, checkout first\n- Next: one release on Thursday\n- Needs: your yes on the launch date",
    "Grace": "The new checkout is ready for you to try\n- Done: one page instead of three\n- Next: Otto finishes the mobile menu today\n- People: Otto on the menu, Pip on button states",
    "Linus": "Payments hold up at ten times today's traffic\n- Done: retries no longer charge twice\n- Next: Vera repeats the load test tonight\n- Needs: Grace, the final checkout page",
    "Maya": "The newsletter is written and waiting\n- Done: 1,200 people on the list\n- Next: schedule it for launch morning\n- Needs: the launch date"}
SCRIPT = [
    ("Ada", "Morning. Updates are on your screen, so let's use the time for what's stuck.", None),
    ("Linus", "Grace, I need the final checkout page before tonight's load test. When does it stop moving?", None),
    ("Grace", "Linus, it's frozen from three o'clock. Only button colours change after that.", None),
    ("Ada", "Good. Vera runs the test at six.", ("task", "Vera: load test on the frozen checkout, 18:00")),
    ("Maya", "Ada, if the test passes, can I tell the list Thursday?", None),
    ("Ada", "One question for you, then. Do we launch on Thursday if tonight's test passes?", None),
]
# the first answer whose words are in the question; the last one is for anything else
ANSWERS = {
    "Ada": [("worr risk block stuck", "Only the date. Everything else has a name on it."),
            ("", "That's the hub's job: I'll split it between Grace and Linus and report back tonight.")],
    "Grace": [("worr risk block stuck", "The mobile menu. Otto has it in review, so I'll know by three."),
              ("button colour color design", "It's a small change. Pip can have it done before lunch."),
              ("", "The page is done on desktop.\n- Otto has the mobile menu in review\n- You can try it after this call")],
    "Linus": [("worr risk block stuck", "Nothing, if tonight's load test passes. If it doesn't, I'll say so before nine."),
              ("fast slow speed database query", "Four times faster.\n- The slow part was one query, fixed yesterday\n- Vera measures it again tonight"),
              ("", "It's safe to retry now. A payment can't be taken twice.")],
    "Maya": [("worr risk block stuck", "Telling 1,200 people a date and then moving it."),
             ("visitor search seo", "About forty visitors a day come from search.\n- The launch post should double that"),
             ("", "The newsletter goes out an hour after release, so nobody lands on the old page.")]}


# portraits of the pretend people; anyone without one gets the drawn face
PHOTOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo-photos")


def copy_photos(home):
    """puts the portraits where room_server.photo_of looks for them"""
    os.makedirs(os.path.join(home, "photos"), exist_ok=True)
    for n, *_ in CREW:
        src = os.path.join(PHOTOS, f"{n}.jpg")
        if os.path.isfile(src):
            shutil.copyfile(src, os.path.join(home, "photos", f"{n}.jpg"))


def answer(who, question):
    return next(text for words, text in ANSWERS[who] if not words or any(w in question for w in words.split()))


def actors(room):
    """plays everyone; they use the same calls as real sessions do"""
    def read(who):
        r = room.wait(who, 0.1)
        return [l for l in r.get("lines", []) if l["who"] == room.owner]

    def rest(seconds):
        until = time.time() + seconds
        while time.time() < until and not room.ended:
            for who in UPDATES:
                asked = [a for a in room.asks.get(who, []) if a["kind"] in ("owner", "close") and not a["done"]]
                read(who)
                if asked and not room.ended:
                    if asked[0]["kind"] == "close":
                        room.say(who, "Thanks. The minutes are saved. Talk tomorrow.")
                    else:
                        time.sleep(0.8)
                        low = room.lines[asked[0]["since"] - 1]["text"].lower()
                        if who == "Ada" and any(w in low.split() for w in ("yes", "yes,", "yes.", "sure", "ok", "thursday", "thursday.")):
                            room.say(who, "Thursday it is. Maya, the list is yours.")
                            room.note(who, "decision", "Launch on Thursday if tonight's load test passes")
                        else:
                            room.say(who, answer(who, low))
                    with room.cv:
                        for a in asked:
                            a["done"] = True
                    until = max(until, time.time() + 3)
            time.sleep(0.2)

    def quiet():
        while room.busy() and not room.ended:
            rest(0.3)
    while not room.voice_ready and not room.ended:
        time.sleep(0.2)
    for who in UPDATES:
        room.join(who)
        rest(0.7)
        room.update(who, UPDATES[who])
        rest(0.5)
    with room.cv:
        for who in UPDATES:
            for a in room.asks.get(who, []):
                a["given"] = True
                a["done"] = a["done"] or a["kind"] == "host"
    for who, text, note in SCRIPT:
        if room.ended:
            return
        while any(a["kind"] == "owner" and not a["done"] for n in UPDATES for a in room.asks.get(n, [])) and not room.ended:
            rest(0.1)  # your question goes before the script
        room.say(who, text, anyway=True)
        with room.cv:
            # a hand-over in words asks the next person to speak; in the script they already do
            for name in UPDATES:
                for a in room.asks.get(name, []):
                    a["done"] = a["done"] or a["kind"] == "floor"
        quiet()
        if note:
            room.note(who, *note)
        rest(0.6)
    while not room.ended:
        rest(1)


def main(a):
    import room_server
    home = tempfile.mkdtemp(prefix="crewcall-demo-")
    # its own folder, so your real company never hears about the demo
    C.HOME, C.LIVE = home, f"{home}/meetings/live.json"
    copy_photos(home)
    config = C.merged(C.DEFAULTS, COMPANY)
    config["meeting"]["quietMinutes"] = 5
    people = [{"sessionId": f"demo-{n}", "name": n, "team": t, "role": r, "lead": lead, "task": task, "emoji": e} for n, t, r, lead, task, e in CREW]
    print("A pretend standup. Type in the chat: ask about the checkout, the database or the launch. Press the red button to end it.", flush=True)
    try:
        room = room_server.host(config, people, [n for n in UPDATES], voices.pick(a.voice), False, a.port, not a.no_browser, actors)
        if room.minutes:
            print("\nThe minutes it wrote:\n\n" + C.read(room.minutes))
        print("To run one with your own sessions: /crewcall:setup in Claude Code.")
    finally:
        shutil.rmtree(home, ignore_errors=True)
