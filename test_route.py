"""Offline launcher checks. Run with python -B -m unittest -v."""

import argparse
import base64
import json
import os
from pathlib import Path
import shlex
from subprocess import CompletedProcess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import route


class HandoffTests(unittest.TestCase):
    def test_both_interactive_commands(self):
        original = Path.cwd()
        with TemporaryDirectory() as temp:
            project = Path(temp).resolve()
            handoff = project / "worker's $5 ; task.md"
            handoff.touch()
            try:
                for agent in ("codex", "claude"):
                    with self.subTest(agent=agent):
                        args = argparse.Namespace(agent=agent, project=project, handoff=handoff,
                                                  model=None, here=True)
                        login = ("Logged in using ChatGPT" if agent == "codex" else
                                 json.dumps(dict(loggedIn=True, authMethod="claude.ai",
                                                 apiProvider="firstParty", subscriptionType="pro")))
                        with (patch.dict(os.environ, {}, clear=True),
                              patch.object(route.sys.stdin, "isatty", return_value=True),
                              patch.object(route.sys.stdout, "isatty", return_value=True),
                              patch.object(route, "cli", return_value=[agent]),
                              patch.object(route.subprocess, "run", side_effect=[
                                  CompletedProcess([], 0, login, ""), CompletedProcess([], 0)
                              ]) as run):
                            self.assertEqual(route.route(args), 0)
                        auth, worker = [call.args[0] for call in run.call_args_list]
                        self.assertIn("status", auth)
                        self.assertEqual(worker[0], agent)
                        self.assertIn(route.MODELS[agent], worker)
                        self.assertTrue(worker[-1].endswith(str(handoff)))
                        self.assertFalse({"exec", "-p", "--print"} & set(worker))
            finally:
                os.chdir(original)

    def test_paths_and_auth_fail_closed(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "work"
            project.mkdir()
            outside = root / "outside.md"
            outside.touch()
            inside = project / "inside.md"
            inside.touch()
            with self.assertRaises(ValueError):
                route.checked_paths(project, outside)
            with patch.dict(os.environ, {"MRT_READ_ONLY_ROOTS": str(project)}):
                with self.assertRaises(ValueError):
                    route.checked_paths(project, inside)
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-only"}):
            with self.assertRaises(ValueError):
                route.check_login("codex", ["codex"])
        with patch.dict(os.environ, {}, clear=True):
            for agent, reply in [("claude", '{"loggedIn":true,"subscriptionType":"pro"}'),
                                 ("codex", "Logged in using an API key")]:
                with patch.object(route.subprocess, "run", return_value=CompletedProcess([], 0, reply, "")):
                    with self.assertRaises(ValueError):
                        route.check_login(agent, [agent])

    def test_visible_terminal_arguments(self):
        argv = ["python", "worker's folder/a;b.py", "--here"]
        for platform in ("win32", "darwin", "linux"):
            with (self.subTest(platform=platform),
                  patch.object(route.sys, "platform", platform),
                  patch.dict(os.environ, {"DISPLAY": ":0"}),
                  patch.object(route.shutil, "which", side_effect=lambda name: name),
                  patch.object(route.subprocess, "run") as run,
                  patch.object(route.subprocess, "Popen") as popen):
                route.open_terminal(argv, "handoff")
                if platform == "win32":
                    args = run.call_args.args[0]
                    self.assertEqual(args[:4], ["wt.exe", "--window", "new", "new-tab"])
                    command = base64.b64decode(args[-1]).decode("utf-16-le")
                    self.assertIn("'worker''s folder/a;b.py'", command)
                elif platform == "darwin":
                    self.assertEqual(shlex.split(run.call_args.args[0][-1]), argv)
                else:
                    self.assertEqual(popen.call_args.args[0], ["gnome-terminal", "--", *argv])
