"""The static web demo (web-demo/) must stay the same demo as `crewcall demo`."""
import json, os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

from helpers import ROOT, SCRIPTS

import crewlib as C
import demo_room as demo
import voices
from room import Room

sys.path.insert(0, os.path.join(ROOT, "web-demo"))
import build  # noqa: E402

# the owner types, or someone in the room speaks; both rooms must send each question to the same person with the same answer
STEPS = [["owner", "how fast is the database?"], ["owner", "Grace, any worries?"], ["owner", "what about seo and visitors"],
         ["owner", "everyone, anything blocking?"], ["owner", "hello there"], ["owner", "can Pip change the button colour?"],
         ["owner", "Maya: is the newsletter ready"], ["owner", "Is the API slow?"], ["owner", "ok next"], ["owner", "Linus and Grace, are we on track?"],
         ["say", "Linus", "Grace, when does the checkout page stop moving?"], ["owner", "at three"],
         ["say", "Ada", "One question for you, then. Do we launch on Thursday?"], ["owner", "yes, Thursday"],
         ["owner", "what will the mobile menu look like"], ["owner", "end the meeting"]]

NODE = """
const {Room, answer, spoken, TEXT} = require(process.argv[1]);
const {D, steps, texts} = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const r = new Room(D, TEXT); r.voiceReady = true;
for (const n of D.invited) r.join(n);
const out = [];
for (const [kind, a, b] of steps) {
  if (kind === 'say') { r.add(a, b, 'say'); continue; }
  r.asks = {};
  const result = r.ownerSays(a);
  const who = Object.keys(r.asks).filter(n => r.asks[n].some(x => x.kind === 'owner')).sort();
  out.push([result, who, who.map(n => answer(D, n, a.toLowerCase())), r.finishing]);
}
console.log(JSON.stringify({out, spoken: texts.map(spoken)}));
"""


class WebDemo(unittest.TestCase):
    def test_the_built_page_is_up_to_date(self):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "web-demo", "build.py"), "--check"], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_what_the_actors_say_still_comes_from_demo_room(self):
        source = C.read(os.path.join(SCRIPTS, "demo_room.py"))
        words = "(" + ", ".join(json.dumps(w) for w in build.YES["words"]) + ")"
        for text in (json.dumps(build.GOODBYE), json.dumps(build.YES["say"]), json.dumps(build.YES["decision"]), f'who == "{build.YES["who"]}"', words):
            self.assertIn(text, source)

    def test_the_shim_makes_no_requests(self):
        shim = C.read(os.path.join(ROOT, "web-demo", "shim.js"))
        for word in ("http://", "XMLHttpRequest", "WebSocket", "sendBeacon", "import("):
            self.assertNotIn(word, shim)
        self.assertIn("reply({}, 404);  // never the network", shim)

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_the_browser_room_answers_like_the_python_one(self):
        D = build.data()
        tmp = tempfile.mkdtemp(prefix="crewcall-test-")
        self.addCleanup(shutil.rmtree, tmp, True)
        with mock.patch.object(C, "HOME", tmp):
            r = Room(D["config"], D["people"], D["invited"], voices.Text())
            r.voice_ready = True
            for n in D["invited"]:
                r.join(n)
            want = []
            for kind, a, *b in STEPS:
                if kind == "say":
                    r.add(a, b[0], "say")
                    continue
                r.asks.clear()
                result = r.owner_says(a)
                who = sorted(n for n, x in r.asks.items() if any(y["kind"] == "owner" for y in x))
                want.append([result, who, [demo.answer(n, a.lower()) for n in who], r.finishing])
            r.ended = True
        texts = [t for _, t in D["updates"]] + [s[1] for s in D["script"]] + [t for a in D["answers"].values() for _, t in a] + ["See https://x.y/z and `code` in web#12 **now**"]
        js = subprocess.run(["node", "-e", NODE, os.path.join(ROOT, "web-demo", "shim.js")], input=json.dumps({"D": D, "steps": STEPS, "texts": texts}),
                            capture_output=True, text=True, timeout=60)
        self.assertEqual(js.returncode, 0, js.stderr)
        got = json.loads(js.stdout)
        for step, w, g in zip([s for s in STEPS if s[0] == "owner"], want, got["out"]):
            self.assertEqual(w, g, step[1])
        self.assertEqual(got["spoken"], [voices.spoken(t) for t in texts])
