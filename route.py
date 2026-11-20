"""Run a scoped Codex or Claude Code handoff in a visible terminal."""

import argparse
import base64
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys


HERE = Path(__file__).resolve()
MODELS = {"codex": "gpt-6.2-astra", "claude": "claude-opus-5-5"}
CODEX_AUTH = ["-c", "forced_login_method=chatgpt", "-c", "model_provider=openai"]


def cli(agent):
    if os.name == "nt":
        exe = shutil.which(agent + ".exe")
        if exe:
            return [exe]
        # PowerShell recognizes .ps1 shims even when .PS1 is absent from PATHEXT.
        shim = next((Path(folder) / (agent + ".ps1") for folder in os.get_exec_path()
                     if folder and (Path(folder) / (agent + ".ps1")).is_file()), None)
        shell = shutil.which("powershell.exe")
        if shim and shell:
            return [shell, "-NoLogo", "-NoProfile", "-File", str(shim.resolve())]
    else:
        exe = shutil.which(agent)
        if exe:
            return [exe]
    raise ValueError(f"{agent} CLI not found on PATH. See README setup.")


def check_login(agent, cmd):
    env_names = (["CODEX_API_KEY", "OPENAI_API_KEY", "OPENAI_BASE_URL"] if agent == "codex"
                 else ["ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL",
                       "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK",
                       "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY"])
    if any(os.environ.get(key) for key in env_names):
        raise ValueError(f"{agent} has an API, token or provider override. Use a subscription-only terminal.")
    args = CODEX_AUTH + ["login", "status"] if agent == "codex" else ["auth", "status"]
    result = subprocess.run(cmd + args, capture_output=True, text=True, errors="replace", timeout=30)
    if result.returncode == 0:
        if agent == "codex" and "Logged in using ChatGPT" in result.stdout + result.stderr:
            return "ChatGPT"
        if agent == "claude":
            try:
                data = json.loads(result.stdout)
            except json.JSONDecodeError:
                data = {}
            if (isinstance(data, dict) and data.get("loggedIn") is True
                    and data.get("authMethod") == "claude.ai"
                    and data.get("apiProvider") == "firstParty"
                    and data.get("subscriptionType") == "pro"):
                return "Claude Pro"
    required = "ChatGPT" if agent == "codex" else "Claude Pro"
    raise ValueError(f"{agent} did not confirm {required}. Check the CLI login and plan.")


def checked_paths(project, handoff):
    project = project.expanduser().resolve(strict=True)
    handoff = handoff.expanduser().resolve(strict=True)
    if not project.is_dir() or not handoff.is_file() or not handoff.is_relative_to(project):
        raise ValueError("Select a local project and a handoff file inside it.")
    roots = [Path(value).expanduser().resolve() for value in
             os.environ.get("MRT_READ_ONLY_ROOTS", "").split(os.pathsep) if value]
    for path in (project, handoff):
        if (any(part.casefold().startswith(("onedrive", "sharepoint")) for part in path.parts)
                or any(path.is_relative_to(root) for root in roots)):
            raise ValueError("Copy the assignment to a local working folder outside protected storage.")
    return project, handoff


def open_terminal(argv, title):
    if sys.platform == "win32" and shutil.which("wt.exe"):
        # Encode PowerShell literals so spaces and terminal delimiters survive both parsers.
        literals = ["'" + value.replace("'", "''") + "'" for value in argv]
        command = "& " + " ".join(literals)
        encoded = base64.b64encode(command.encode("utf-16-le")).decode("ascii")
        subprocess.run(["wt.exe", "--window", "new", "new-tab", "--title", title,
                        "powershell.exe", "-NoProfile", "-NoExit", "-EncodedCommand", encoded], check=True)
    elif sys.platform == "darwin":
        script = ('on run argv\ntell application "Terminal"\nactivate\n'
                  'do script (item 1 of argv)\nend tell\nend run')
        subprocess.run(["osascript", "-", shlex.join(argv)], input=script, text=True, check=True)
    elif sys.platform.startswith("linux") and (os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY")):
        for name, flag in [("gnome-terminal", "--"), ("x-terminal-emulator", "-e"), ("xterm", "-e")]:
            if shutil.which(name):
                subprocess.Popen([name, flag, *argv])
                return
        raise ValueError("Open a visible terminal tab yourself and run the same command with --here.")
    else:
        raise ValueError("Open a visible terminal tab yourself and run the same command with --here.")


def route(args):
    project, handoff = checked_paths(args.project, args.handoff)
    model = args.model or MODELS[args.agent]
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", model):
        raise ValueError("Use an exact CLI model ID or alias.")
    if not args.here:
        open_terminal([sys.executable, str(HERE), "send", args.agent, "--project", str(project),
                       "--handoff", str(handoff), "--model", model, "--here"], args.agent + " handoff")
        return 0
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError("This handoff needs a visible, interactive terminal.")
    os.chdir(project)
    cmd = cli(args.agent)
    plan = check_login(args.agent, cmd)
    print(f"{plan} login verified. Starting {args.agent} with {model}.", flush=True)
    prompt = ("Complete only the assignment in the following local handoff. Save the specified "
              "result, report it in this terminal, and leave final review to the lead agent. "
              "Do not delegate further. Handoff file: " + str(handoff))
    flags = (CODEX_AUTH + ["-m", model, "-a", "on-request"] if args.agent == "codex"
             else ["--model", model, "--effort", "high", "--permission-mode", "default"])
    return subprocess.run(cmd + flags + [prompt]).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    subs.add_parser("doctor", help="Check both subscription logins without making a model request.")
    subs.add_parser("rules", help="Print routing instructions with paths for this computer.")
    send = subs.add_parser("send", help="Open one approved, interactive handoff.")
    send.add_argument("agent", choices=MODELS)
    send.add_argument("--project", required=True, type=Path)
    send.add_argument("--handoff", required=True, type=Path)
    send.add_argument("--model", help="Override the default with the model agreed for this assignment.")
    send.add_argument("--here", action="store_true", help="Use this already visible terminal.")
    args = parser.parse_args()
    if args.command == "rules":
        template = HERE.with_name("routing-rules.md").read_text(encoding="utf-8")
        print(template.replace("{{LAUNCHER}}", str(HERE)).replace("{{PYTHON}}", sys.executable))
        return 0
    if args.command == "doctor":
        failures = 0
        for agent in MODELS:
            try:
                print(f"{agent}: {check_login(agent, cli(agent))} login verified")
            except (ValueError, OSError, subprocess.SubprocessError) as exc:
                print(f"{agent}: {exc}", file=sys.stderr)
                failures += 1
        return int(bool(failures))
    return route(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
