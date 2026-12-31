<p align="center"><img src="assets/cover.png" alt="antigravity-claude-bridge: Claude codes, Antigravity reviews. A supervisor for Claude: security checks, code review and second opinions."></p>

<h1 align="center"><img src="assets/icon.png" width="36" alt="" align="top"> antigravity-claude-bridge</h1>

<p align="center">Give Claude a supervisor. Google Antigravity checks its code for security and quality before Claude calls it done, on your own computer.</p>

<p align="center">
  <a href="https://github.com/Andrewrusu02/antigravity-claude-bridge/actions/workflows/tests.yml"><img src="https://github.com/Andrewrusu02/antigravity-claude-bridge/actions/workflows/tests.yml/badge.svg?branch=main" alt="Test status"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-17223B" alt="Python 3.10 or later">
  <img src="https://img.shields.io/badge/dependencies-none-4FC3B5" alt="No dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-F08A5D" alt="MIT license"></a>
</p>

- **A different model checks the work.** Gemini misses different things than Claude does.
- **Security first.** Reviews look for missing permission checks, injection, unsafe file paths and exposed data, then for bugs. They also suggest up to three improvements.
- **It runs by itself.** It calls Antigravity for risky or large changes, and skips typos and small edits.
- **Findings are checked, not trusted.** Claude reproduces each one before it changes your code.
- **Read-only by default.** Agents can edit files only when Claude asks for it, in a project folder you name.
- **Uses the plan you already have.** It runs the official `agy` command with your own sign-in. No API key.
- **Small enough to read.** The server is one Python file, no dependencies.

It can also make [images and videos](#images-and-videos).

> Unofficial project, not affiliated with Anthropic or Google.

## What it does while Claude codes

| When | What Antigravity does |
| --- | --- |
| Before a design or migration that is hard to undo | **Plan check**: looks for the strongest reason it could fail |
| After a change to sign-in, permissions, secrets, user input, shell commands, file paths, uploads, payments, deletion, personal data, database queries, concurrency or a release | **Review**, however few lines changed |
| After a change of about 50 lines or more | **Review** |
| After a new or clearly changed screen, form or user flow | **Review**, with the UX and UI check |
| When a bug survives two attempts | **Second opinion**: likely causes, and a quick check for each |
| When a separate piece can be built at the same time | **Parallel work**, in its own copy of the project |

You can also ask for it:

- "Have Antigravity review this change."
- "Ask Antigravity for a security check of the upload code."
- "Ask Antigravity for a second opinion on this bug."
- "Check this migration plan with Antigravity before you write it."

### Extra checks

Claude picks the lines that fit the change and adds them to the review.

| Check | Looks at |
| --- | --- |
| [Security](skills/antigravity-reviewer/references/security.md) | Access, injection, secrets, uploads, sessions, packages |
| [UX and UI](skills/antigravity-reviewer/references/ux-ui.md) | Loading and error states, accessibility, mobile, clarity |
| [SEO](skills/antigravity-reviewer/references/seo.md) | Metadata, indexing, canonical links, redirects, structured data |
| [API and data](skills/antigravity-reviewer/references/api-data.md) | Compatibility, migrations, transactions, repeated requests |
| [Performance](skills/antigravity-reviewer/references/performance.md) | Repeated queries, timeouts, memory, retries, indexes |
| [Tests](skills/antigravity-reviewer/references/tests.md) | Real results, failure cases, weakened checks, dead code |
| [Release](skills/antigravity-reviewer/references/release.md) | Versions, packaging, CI, containers, deployment order |

Antigravity reads code. For screens, Claude checks the real page when it can open it. If your project has a code map from [graphify](https://github.com/Graphify-Labs/graphify), Claude can use it to find what else a change affects.

### A real example

This project is reviewed the same way. In version 0.4.0, Antigravity read a new helper script and reported that a file name with a curly quote could run a PowerShell command. Claude reproduced it, fixed it and added a test before the release. An earlier review found six real defects in `bridge.py`, all reproduced and fixed in version 0.3.0.

### Its limits

A review lowers the risk, but does not prove that code is secure. It uses your plan quota and often takes one to three minutes. Claude checks each finding, because reviewers also report things that are not real.

### Make it more reliable

Claude makes the call, so it can miss a case. With the Claude Code plugin, a small reminder runs when Claude is about to finish. If the change is sensitive, large or adds a form, and was not reviewed, it asks Claude once to decide. Claude can still say no. The reminder reads the local session only and sends nothing. It sees changes made with the edit tools, not files written by terminal commands. To turn it off, set the environment variable `ANTIGRAVITY_REVIEW=off`.

In our small tests, Claude called more often when the user's own instructions allowed it. You can add this to `~/.claude/CLAUDE.md`:

```
I want Antigravity to review and support your programming. You decide when to call it,
following the antigravity-reviewer skill, without asking me first. You may let it read the
project code it needs, which goes to Google. Never send secrets or personal data.
```

To keep a project out, write `Do not send this project to Antigravity` in its `CLAUDE.md`.

## Install

First install the [Antigravity CLI](https://antigravity.google/docs/cli/headless) and sign in once by running `agy`. You also need Python 3.10 or later.

### Claude Code

Run these inside Claude Code. They install the server and the skills together:

```
/plugin marketplace add Andrewrusu02/antigravity-claude-bridge
```

```
/plugin install antigravity-bridge@antigravity-claude-bridge
```

If your system has `python3` but no `python`, set the environment variable `ANTIGRAVITY_BRIDGE_PYTHON=python3` before you start Claude Code.

### Claude desktop app

1. Clone this repository.
2. Add this to `claude_desktop_config.json`, then restart the app. On Windows, write the path with double backslashes.

   ```json
   {
     "mcpServers": {
       "antigravity-bridge": {
         "command": "python",
         "args": ["/absolute/path/to/antigravity-claude-bridge/bridge.py"]
       }
     }
   }
   ```

3. Add the folders in `skills` to your Claude skills. They tell Claude when to use the bridge, and how.

### Check that it works

From a clone of this repository:

```sh
python bridge.py --check
```

It makes two short agent runs on your plan quota and no images. If `agy` is not on your PATH, set `AGY_PATH` to its full path.

## Tools

| Tool | What it does |
| --- | --- |
| `ask_antigravity_agent` | Runs any agent, with an optional model and agent name |
| `generate_image` | Makes one image and saves it in your folder |
| `list_antigravity_agents` | Lists your custom agents. Name built-in subagents, such as `research`, in the prompt |
| `list_antigravity_models` | Lists your models |

## Images and videos

Ask for "a photo of a lemon on a pale blue table, soft morning light". Claude calls `generate_image`, Antigravity makes the picture, and the file lands in your folder:

<p align="center"><img src="assets/example-lemon.jpg" width="420" alt="AI-generated photo of a lemon on a pale blue table"></p>

This image came from a real run, which took 37 seconds. It is only resized here.

The Gemini app is for videos, and for images if you ask for it, for example when the Antigravity quota runs out:

1. Claude writes the prompt, copies it to your clipboard and opens Gemini in your browser.
2. You paste it, send it and download the result.
3. Claude finds the new file in Downloads, checks it and puts a copy in your project.

You sign in to Gemini once, in your own browser. Those three clicks stay yours on purpose: Google's terms do not allow automated access to the Gemini page. Videos depend on your Gemini plan.

### How many images can I make?

Google does not publish a number. `agy usage` shows what is left for the Gemini and Claude/GPT models, but has no line for images. In our tests, image generation ran out while the Gemini models still had most of their quota, so images seem to have a separate, smaller limit. When it runs out, Claude tells you when it resets and asks what to do.

To keep Antigravity from using your AI credits after the quota ends, leave AI credit overages off in its settings.

## How it works

```mermaid
flowchart LR
    C[Claude] -->|MCP over stdio| B[bridge.py]
    B -->|headless run| A[agy, your sign-in]
    A -->|findings, replies, files| B
    B --> C
```

## Safety

- Runs use `plan` mode by default. Edits need `allow_write` and an existing project folder. Your home folder and whole drives are refused.
- It always passes `--sandbox` and never passes `--dangerously-skip-permissions`.
- Shell commands follow your own Antigravity permission rules. To block them, add deny rules in the [permissions settings](https://antigravity.google/docs/cli/permissions).
- It does not read, store or forward your sign-in.
- Your prompts, and the files an agent reads, go to Google.

## Quota and cost

The bridge removes Gemini and Google Cloud API variables from the `agy` process, so that it uses your plan sign-in. It cannot see or change your credit setting. To stay within the plan, run `/settings` in `agy` and turn **Use AI Credits** off.

## What has been tested

| | Windows | macOS | Linux |
| --- | --- | --- | --- |
| Automated tests, no real `agy` | Core tests | All | All |
| Real `agy`: models, read-only run, file edit, image | Yes, with 1.6.7 | Not yet | Not yet |

The last complete image run used version 0.3.0. The server code has not changed since, apart from its version number. A full run of the Gemini app helper with a requested image or video is still untested.

If you try it on macOS or Linux, please send a [platform report](https://github.com/Andrewrusu02/antigravity-claude-bridge/issues/new?template=platform_report.yml).

To run the tests, which use no quota:

```sh
python -m unittest discover -s tests
```

## Terms

As of December 2026, the [Antigravity terms](https://antigravity.google/terms) allow calling the unmodified CLI as a tool or subagent from another harness. They forbid using its credentials elsewhere, using it as a raw model proxy, and sharing one plan between people. Older forum replies say otherwise, and terms change, so check them yourself.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Report security problems privately, as described in [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
