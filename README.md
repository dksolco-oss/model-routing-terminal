# Model Routing Terminal

Give a task to Codex or Claude Code. The app you start in leads the work. It can do the task itself or, with your approval, open the other app in a visible terminal for a specific assignment. The worker writes its result in your local project. The lead checks the result and answers in your original chat.

This SOP recreates the two-way workflow on another computer using **ChatGPT sign-in for Codex** and **Claude Pro sign-in for Claude Code**. Setup takes place on each computer. The repository contains the launcher, routing instructions and a blank handoff template. Your subscriptions, credentials and project files stay on your machine.

| Start in | Typical reason to hand off | Worker default |
|---|---|---|
| Codex | A second reading of an ambiguous requirement could change the answer | Claude Code · Claude Opus 5.5 · high effort |
| Claude Code | A bounded code change, implementation test or independent technical check | Codex CLI · GPT-6.2 Astra |

For example, the lead can compare a quote with a schedule by itself. If one exclusion changes the bid, it can hand the worker just that clause, the relevant schedule rows, and the question to resolve. For a simple lookup, it can finish in the original chat.

## 1. Prepare the computer

Use a Windows, macOS or Linux computer with an interactive terminal, Git, Python **3.10 or newer**, the Codex CLI and the Claude Code CLI. The launcher uses the Python standard library. Install both CLIs in the same operating environment as Python. Treat WSL as Linux and its logins as separate from Windows. The project and handoff must be accessible at the same local paths in both apps.

1. Install Git and Python if needed. On Windows, install Windows Terminal for automatic launch. On macOS, the launcher uses Terminal.app. Linux can use GNOME Terminal, a compatible `x-terminal-emulator`, or xterm. An operator-opened tab also works on all three systems. [Git downloads](https://git-scm.com/downloads) · [Python downloads](https://www.python.org/downloads/) · [Windows Terminal](https://learn.microsoft.com/windows/terminal/install)
2. Install the official Codex and Claude Code CLIs using the instructions for your OS. Reopen the terminal and check that `codex --version` and `claude --version` both succeed. [Codex CLI installation](https://developers.openai.com/codex/cli/) · [Claude Code installation](https://code.claude.com/docs/en/setup)
3. Open Codex, choose **Sign in with ChatGPT**, and complete the browser login. Open Claude Code, use `/login` and choose the Claude account with your **Pro** subscription. Complete each prompt yourself. [Codex authentication](https://developers.openai.com/codex/auth/) · [Claude Code authentication](https://code.claude.com/docs/en/authentication)
4. Clone this private repository into a stable local tools directory using an authorized GitHub account. Run the following commands from its parent directory.

~~~sh
git clone https://github.com/dksolco-oss/model-routing-terminal.git
cd model-routing-terminal
~~~

Run the login check from the clone. Use the same Python command for the remaining steps.

| Windows PowerShell | macOS or Linux |
|---|---|
| `python -B route.py doctor` | `python3 -B route.py doctor` |

Expected output:

~~~text
codex: ChatGPT login verified
claude: Claude Pro login verified
~~~

The check reads each CLI's authentication status without submitting a model request. Startup in the worker terminal checks again. A live run still needs an available model, remaining allowance and a valid session. Review your account's extra-usage settings before approving a model that may use credits.

## 2. Teach both apps the routing rules

Cloning the repository alone does not configure a new chat. From the clone, run `python -B route.py rules` on Windows or `python3 -B route.py rules` on macOS/Linux. This prints a short instruction block with the actual Python and launcher paths on **this** computer.

1. Back up each existing instruction file before changing it. Add the printed block **once** to both apps. For all projects, use the user files below. For a single project, use the project-specific files instead.

   | Scope | Codex | Claude Code |
   |---|---|---|
   | User-wide | `AGENTS.md` in your Codex home, normally `~/.codex/AGENTS.md` | `~/.claude/CLAUDE.md` |
   | One project | `AGENTS.md` in the project root | `CLAUDE.md` in the project root |

2. If an instruction file is generated, edit its canonical source and run that setup's scoped installer. If Claude's project file already imports the same `AGENTS.md`, add the block to the shared file once. Keep existing permission rules, hooks, protected folders and email approvals. Each agent or its operator can maintain its own side.
3. Start a fresh chat in each app in your intended project. Ask **“Which app leads here, when would you hand off, and where is the launcher? Just explain.”** Both should name the current app as lead and give the correct launcher path. If a block is missing, check the active profile and project instructions before testing.

The installation is local. Generate a fresh block on each computer, and regenerate it if the clone or Python installation moves. Machines with centrally managed agent instructions should use their existing deployment process. [Codex instruction files](https://developers.openai.com/codex/guides/agents-md/) · [Claude Code instruction files](https://code.claude.com/docs/en/memory)

## 3. Run a real handoff

1. **Assign the work in your preferred app.** The lead chooses whether to keep it or use the other agent. Before opening a worker, it states the assignment, reason, model, subscription and expected effort. Your approval covers that specific handoff. You can authorize it in the original request.
2. **Give the worker a written assignment.** The lead saves a uniquely named Markdown file in the local project. Include the sources, allowed edits, result filename, and how to recognize success. Start from the [handoff template](handoff-template.md).
3. **Launch the worker.** The lead runs the launcher with the worker name, absolute project directory and absolute handoff file. The new terminal opens in the project and shows the verified login type and selected model. You handle permission prompts there.
4. **Return the result.** The worker writes the designated file. The lead reads it, checks the evidence and answers in the original chat. If the lead has already returned control to you, tell it **“Check the handoff result.”** Result files are the handoff mechanism. There is no always-running coordinator.

Launcher examples below assume you are in the clone and have already created the example handoff file. Substitute your actual project and file. Change the worker argument to use the other direction.

**Windows PowerShell**

~~~powershell
python -B route.py send claude --project 'C:\Work\Demo' --handoff 'C:\Work\Demo\handoff-001.md'
~~~

**macOS or Linux**

~~~sh
python3 -B route.py send codex --project "$HOME/work/demo" --handoff "$HOME/work/demo/handoff-001.md"
~~~

**Terminal behavior.** The default opens a visible worker terminal on every handoff. On Windows it opens a new Windows Terminal window and leaves PowerShell available after the agent exits. For one window with several tabs, open the worker tab yourself and run the same command there with `--here`. This also works if automatic terminal launch is unavailable, including a visible SSH terminal. After the lead verifies the saved result, you can close the worker tab or keep it for follow-up. Closing it early can interrupt the assignment.

**Model choice.** Defaults match the reference setup. The `--model` option passes an explicitly agreed model ID or alias to the selected CLI. Confirm availability for that account first. If your approved model is unavailable, stop and agree on a replacement and any credit usage before retrying. Never substitute a paid reviewer silently.

**Local boundaries.** Both paths must exist, and the resolved handoff file must be inside the project. The launcher refuses paths with OneDrive or SharePoint directory prefixes. For other protected locations, set `MRT_READ_ONLY_ROOTS` to absolute paths separated by `;` on Windows or `:` on macOS/Linux. Apply the variable to the worker terminal too. Path checks cover the launch location. Existing agent permissions, local hooks and project rules govern what the worker may subsequently access. Store actual assignments and results in the project, outside this tools repository.

## 4. Acceptance test on each computer

Use a new empty local scratch directory. Start the lead in that directory. Pick a fresh identifier for each attempt so a previous result cannot pass the test. Each direction uses a small amount of both subscriptions. Run one direction at a time.

| Test | Copy into a fresh lead chat | Expected worker output |
|---|---|---|
| Codex → Claude Pro | **Use a visible Claude Pro handoff for this test. Pick a fresh ID. Ask Claude to calculate 37 × 19 and write one line, ID=answer, to a new result file in this folder. I approve this handoff. Read the result yourself, check it and report here.** | The chosen ID followed by `=703` |
| Claude Code → Codex | **Use a visible Codex handoff on my ChatGPT subscription for this test. Pick a fresh ID. Ask Codex to calculate 271 × 43 and write one line, ID=answer, to a new result file in this folder. I approve this handoff. Read the result yourself, check it and report here.** | The chosen ID followed by `=11653` |

**Pass each direction only when** the correct worker opens visibly, its startup check names the expected subscription, that worker creates the fresh result file, and the originating lead reads it and independently confirms the exact contents. A launcher exit code or open window alone is insufficient. Record the date, OS, CLI versions, selected models and outcome locally.

To check the launcher without spending subscription allowance, run `python -B -m unittest -v` (or `python3 -B -m unittest -v`) from the clone. These offline checks exercise authentication failures, allowed paths, interactive CLI arguments and terminal command construction.

The original Windows workflow passed real handoffs in both directions. The portable package has been checked on Windows against both live CLI login-status commands. Its macOS and Linux launch paths require the above acceptance test on the destination machine.

## 5. Troubleshooting and maintenance

| Symptom | Action |
|---|---|
| Repository access denied | Check that Git is authenticated to a GitHub account with access to this private repository. |
| CLI missing or Windows script policy error | Run the CLI directly from the intended terminal. Install the supported native CLI or follow your organization's shell policy. Open a fresh terminal after changing PATH. |
| Sign-in timed out, wrong plan, or API billing shown | Stop before submitting work. Sign in again with the correct subscription, run `doctor`, and relaunch with the written handoff path. A new login session may have lost the old prompt. |
| API or gateway override detected | Use a clean terminal/profile for subscription use. Keep any API credentials required by unrelated projects in their own environment. |
| macOS asks for Terminal automation permission, or Linux has no recognized emulator | Review the OS prompt, or open a terminal tab and launch with `--here`. The worker needs interactive input and output. |
| Worker is idle or result is missing | Check its visible terminal for a trust, login, model or file-write prompt. Verify the exact result path. Resume the same assignment before creating another worker. |
| Lead responds before the worker finishes | Return to that same lead chat after the file is saved and say **“Check the handoff result.”** |
| Multiple terminal windows accumulate | Close verified, finished workers. Use an operator-opened tab with `--here` on the next handoff. |
| Model or CLI interface changed | Check the provider's CLI help, confirm an approved model, rerun `doctor`, then test both directions in scratch. |

**Update:** pull the repository changes, review the diff, regenerate the instruction block if it changed, and repeat the acceptance tests. **Remove:** remove only the Model Routing Terminal block from each instruction source, refresh any generated installs, then retire the tools clone. Project deliverables and subscription sign-ins are independent of the launcher.
