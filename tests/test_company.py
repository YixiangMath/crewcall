import json, os, subprocess, time, unittest

from helpers import Company


class Setup(Company):
    def test_nothing_happens_before_setup_or_outside_the_folders(self):
        for event in ("session-start", "prompt", "subagent-start", "after-bash", "stop"):
            self.assertEqual(self.hook(event), "")
        self.assertFalse(os.path.exists(self.home))
        self.found()
        for event in ("session-start", "prompt", "subagent-start", "after-bash", "stop"):
            self.assertEqual(self.hook(event, cwd=self.tmp.name), "")
            self.assertEqual(self.hook(event, cwd=self.project + "-other"), "", "a folder that only starts with the same letters is another folder")

    def test_init_writes_the_company_and_keeps_it(self):
        self.found()
        self.assertIn("Waiting on Sam", self.text("teams", "web", "report.md"))
        self.assertIn("Paper Planes", self.text("HANDBOOK.md"))
        self.assertNotIn("{{", self.text("HANDBOOK.md") + self.text("BOARD.md") + self.text("channel.md"))
        again = self.cli("init", "--owner", "X", "--folder", self.project, "--team", "web", ok=False)
        self.assertIn("already set up", again.stderr)

    def test_init_refuses_the_whole_home_folder(self):
        r = self.cli("init", "--owner", "Sam", "--folder", "~", "--team", "web", ok=False)
        self.assertNotEqual(r.returncode, 0)

    def test_off_switch(self):
        self.found()
        self.env["CREWCALL_OFF"] = "1"
        self.assertEqual(self.hook("session-start"), "")

    def test_the_command_it_prints_runs_even_with_a_space_in_the_path(self):
        self.found()
        asked = self.hook("prompt", prompt="please join the crew")
        r = subprocess.run(["sh", "-c", asked.split("\n")[1].split(" join ")[0] + " map"], capture_output=True, text=True, env=self.env)
        self.assertIn("# Team map", r.stdout, r.stderr)


class Crew(Company):
    def test_joining(self):
        self.staff()
        otto = json.loads(self.text("crew", "s4.json"))
        self.assertEqual((otto["lead"], otto["role"]), ("Grace", "engineer"))
        self.assertTrue(otto["svg"].startswith("<svg"))
        self.assertIn("| Otto | engineer | Web | Otto Web › mobile menu | Grace |", self.text("TEAM-MAP.md"))
        self.assertIn("GRACE WEB · LEAD", self.text("TEAM-MAP.md"))

    def test_joining_refuses_what_would_confuse_people(self):
        self.staff()
        for args, why in ((["--name", "ada", "--team", "web"], "taken"), (["--name", "Sam", "--team", "web"], "taken"), (["--name", "Bob Two", "--team", "web"], "one word"),
                          (["--name", "Eve", "--team", "web", "--role", "lead"], "already leads"), (["--name", "Eve", "--team", "hub", "--role", "hub"], "already the hub"),
                          (["--name", "Eve", "--team", "sales"], "Say your team"), (["--name", "Eve", "--team", "web", "--lead", "Zed"], "no Zed")):
            r = self.cli("join", "--session", "s9", *args, ok=False)
            self.assertIn(why, r.stderr)
        self.assertIn("reports to you", self.cli("join", "--session", "s2", "--lead", "Otto", ok=False).stderr)

    def test_joining_is_opt_in(self):
        self.found()
        self.assertEqual(self.hook("session-start", source="startup"), "", "no board, no map, no request to join")
        first = self.hook("prompt", prompt="fix the menu")
        self.assertIn("doesn't need to be", first)
        self.assertIn("--session s1", first)
        self.assertEqual(self.hook("prompt", prompt="and the footer"), "", "the hint comes once")
        self.assertEqual(self.hook("stop"), "", "never held")
        self.assertEqual(self.hook("subagent-start"), "", "its helpers aren't told about the crew either")
        self.assertEqual(self.hook("after-bash", tool_input={"command": "git commit -m x"}), "")

    def test_a_session_joins_when_asked(self):
        self.found()
        for words in ("Join the crew as a web engineer", "you lead web", "You're the hub", "/crewcall:join", "you are the api lead"):
            out = self.hook("prompt", "s7", prompt=words)
            self.assertIn("asked this session to join the crew", out, words)
            self.assertIn("join --session s7", out)
        for words in ("what does join do in SQL?", "you lead the way here", "/crewcall:setup", "you're the best"):
            self.assertNotIn("asked this session to join", self.hook("prompt", "s8", prompt=words), words)

    def test_without_the_hint_a_stranger_hears_nothing(self):
        self.found()
        config = json.loads(self.text("config.json"))
        config["rules"]["joinHint"] = False
        with open(os.path.join(self.home, "config.json"), "w") as fh:
            json.dump(config, fh)
        self.assertEqual(self.hook("prompt", prompt="hello"), "")

    def test_members_carry_on_as_before(self):
        self.staff()
        self.assertIn("## House rules", self.hook("session-start", "s2", source="startup"))
        self.assertIn("Team map", self.hook("subagent-start", "s2"))
        self.assertEqual(self.hook("prompt", "s2", prompt="join the crew"), "", "already on it")

    def test_the_board_comes_once_and_again_when_it_changed(self):
        self.staff()
        self.assertIn("## House rules", self.hook("session-start", source="startup"))
        self.assertIn("hasn't changed", self.hook("session-start", source="resume"))
        with open(os.path.join(self.home, "BOARD.md"), "a") as fh:
            fh.write("\n- Freeze on Friday\n")
        self.assertIn("Freeze on Friday", self.hook("session-start", source="resume"))
        self.assertIn("Freeze on Friday", self.hook("session-start", source="compact"))

    def test_the_channel_reaches_others_once(self):
        self.staff()
        self.hook("prompt", "s1"), self.hook("prompt", "s2")
        self.cli("post", "--as", "Ada", "the", "staging key moved")
        self.assertEqual(self.hook("prompt", "s1"), "", "you don't get your own posts back")
        self.assertIn("staging key moved", self.hook("prompt", "s2"))
        self.assertEqual(self.hook("prompt", "s2"), "")


class Logs(Company):
    def setUp(self):
        super().setUp()
        self.staff()

    def long_turn(self, sid):
        self.hook("prompt", sid)
        self.state(sid, turn=time.time() - 500)

    def config(self, **rules):
        config = json.loads(self.text("config.json"))
        config["rules"].update(rules)
        with open(os.path.join(self.home, "config.json"), "w") as fh:
            json.dump(config, fh)

    def test_a_long_turn_logs_itself_from_its_last_message(self):
        self.hook("prompt", "s4")
        self.assertEqual(self.hook("stop", "s4", last_assistant_message="Fixed the mobile menu. It opens now."), "", "short turns owe nothing")
        self.assertFalse(os.path.exists(os.path.join(self.home, "logs", "Otto.md")))
        self.long_turn("s4")
        msg = "## Done\n\nThe **mobile menu** opens on small screens now. I checked it in Safari.\n\nShould I also fix the footer?"
        self.assertEqual(self.hook("stop", "s4", last_assistant_message=msg), "", "nothing held")
        log = self.text("logs", "Otto.md")
        self.assertIn("· The mobile menu opens on small screens now.", log)
        self.assertNotIn("Waiting on Sam", log, "engineers ask their lead, not Sam")
        self.assertEqual(self.hook("prompt", "s4"), "", "nothing owed")

    def test_a_lead_ending_on_a_question_waits_until_sam_answers(self):
        self.long_turn("s2")
        self.hook("stop", "s2", last_assistant_message="Checkout is ready for review.\n\nShip it Monday or after the sale?")
        self.assertIn("· Waiting on Sam: Ship it Monday or after the sale?", self.text("logs", "Grace.md"))
        self.assertIn("Ship it Monday or after the sale? (Grace", self.cli("brief", "--keep").stdout)
        self.hook("prompt", "s2", prompt="Monday")
        self.assertNotIn("after the sale? (Grace", self.cli("brief", "--keep").stdout, "answered, even in a short turn that logged nothing")

    def test_without_a_message_it_reads_the_transcript(self):
        transcript = os.path.join(self.tmp.name, "t.jsonl")
        with open(transcript, "w") as fh:
            fh.write(json.dumps({"type": "user", "message": {"content": "go"}}) + "\n")
            fh.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "Moved the checkout to the new API."}]}}) + "\n")
            fh.write("not json\n")
        self.long_turn("s4")
        self.hook("stop", "s4", transcript_path=transcript)
        self.assertIn("Moved the checkout to the new API.", self.text("logs", "Otto.md"))

    def test_a_missing_line_is_a_note_next_time_not_a_wall(self):
        self.config(autoLog=False)
        self.long_turn("s4")
        self.assertEqual(self.hook("stop", "s4", last_assistant_message="Did a lot of things today."), "")
        note = self.hook("prompt", "s4")
        self.assertIn("left nothing in your work log", note)
        self.assertIn("needn't hold anything up", note)
        self.assertEqual(self.hook("prompt", "s4"), "", "said once")

    def test_log_blocking_brings_back_the_old_rule(self):
        self.config(autoLog=False, logBlocking=True)
        self.long_turn("s4")
        self.assertIn("work log", json.loads(self.hook("stop", "s4"))["reason"])
        self.assertEqual(self.hook("stop", "s4", stop_hook_active=True), "", "never asked twice in a row")
        self.cli("log", "--as", "Otto", "menu opens")
        self.assertEqual(self.hook("stop", "s4"), "")
        self.long_turn("s2")
        self.cli("log", "--as", "Grace", "reviewed")
        os.utime(os.path.join(self.home, "teams", "web", "report.md"), (1, 1))
        self.assertIn("report.md", json.loads(self.hook("stop", "s2"))["reason"])

    def test_a_lead_is_reminded_of_the_report_softly(self):
        self.long_turn("s2")
        self.cli("log", "--as", "Grace", "reviewed")
        os.utime(os.path.join(self.home, "teams", "web", "report.md"), (1, 1))
        self.assertEqual(self.hook("stop", "s2"), "")
        self.assertIn("report.md", self.hook("prompt", "s2"))

    def test_commits_log_themselves_in_the_repo_they_ran_in(self):
        repo = os.path.join(self.project, "shop app")
        os.makedirs(repo)
        git = lambda *a: subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)
        git("init", "-q", "-b", "main")
        git("commit", "-q", "--allow-empty", "-m", "Fix the menu")
        for cmd in (f'cd "{repo}" && git commit -m x', f"git -C '{repo}' commit -m x", f'cd "{repo}" && git commit -m x'):
            self.hook("after-bash", "s4", tool_input={"command": cmd})
        log = self.text("logs", "Otto.md")
        self.assertEqual(log.count("commit shop app@main"), 1, log)
        self.hook("after-bash", "s4", tool_input={"command": f'cd "{repo}" && ls && git push origin main'})
        self.assertIn("pushed shop app@main", self.text("logs", "Otto.md"))
        self.hook("after-bash", "s4", tool_input={"command": "echo git is nice; git status"})
        self.assertEqual(self.text("logs", "Otto.md").count("\n- "), 2)


if __name__ == "__main__":
    unittest.main()
