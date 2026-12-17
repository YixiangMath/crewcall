import json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "plugins", "crewcall", "scripts")
sys.path.insert(0, SCRIPTS)


class Company(unittest.TestCase):
    """a throwaway company in a temp folder; nothing here touches ~/.crewcall"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="crewcall-test-")
        self.addCleanup(self.tmp.cleanup)
        self.home = os.path.join(self.tmp.name, "home dir")
        self.project = os.path.join(self.tmp.name, "code")
        os.makedirs(self.project)
        self.env = dict(os.environ, CREWCALL_HOME=self.home, CREWCALL_DEBUG="1")
        self.env.pop("CREWCALL_OFF", None)

    def cli(self, *args, ok=True):
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "crewcall.py"), *args], capture_output=True, text=True, env=self.env, timeout=60)
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def hook(self, event, sid="s1", cwd=None, **more):
        data = {"session_id": sid, "cwd": cwd or self.project, **more}
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "hook.py"), event], input=json.dumps(data), capture_output=True, text=True, env=self.env, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr, "")
        errors = os.path.join(self.home, ".state", "errors.log")
        self.assertFalse(os.path.exists(errors), open(errors).read() if os.path.exists(errors) else "")
        return r.stdout

    def found(self):
        self.cli("init", "--owner", "Sam", "--company", "Paper Planes", "--folder", self.project, "--team", "web:Web:page, checkout", "--team", "api:Api:database, payments")

    def staff(self):
        self.found()
        self.cli("join", "--session", "s1", "--name", "Ada", "--team", "hub", "--role", "hub", "--task", "launch")
        self.cli("join", "--session", "s2", "--name", "Grace", "--team", "web", "--role", "lead")
        self.cli("join", "--session", "s3", "--name", "Linus", "--team", "api", "--role", "lead")
        self.cli("join", "--session", "s4", "--name", "Otto", "--team", "web", "--task", "mobile menu")

    def text(self, *parts):
        with open(os.path.join(self.home, *parts), encoding="utf-8") as fh:
            return fh.read()

    def state(self, sid, **change):
        p = os.path.join(self.home, ".state", f"{sid}.json")
        data = {}
        if os.path.exists(p):
            with open(p) as fh:
                data = json.load(fh)
        data.update(change)
        with open(p, "w") as fh:
            json.dump(data, fh)
