<p align="center"><img src="assets/cover.png" alt="antigravity-claude-bridge: Claude asks, Antigravity does. One local MCP server for images, research and file edits."></p>

<h1 align="center"><img src="assets/icon.png" width="36" alt="" align="top"> antigravity-claude-bridge</h1>

<p align="center">Let Claude hand work to Google Antigravity agents on your own computer: images, research, drafts, file edits.</p>

<p align="center">
  <a href="https://github.com/Andrewrusu02/antigravity-claude-bridge/actions/workflows/tests.yml"><img src="https://github.com/Andrewrusu02/antigravity-claude-bridge/actions/workflows/tests.yml/badge.svg?branch=main" alt="Test status"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-17223B" alt="Python 3.10 or later">
  <img src="https://img.shields.io/badge/dependencies-none-4FC3B5" alt="No dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-F08A5D" alt="MIT license"></a>
</p>

- **Uses the plan you already have.** It runs the official `agy` command with your own sign-in. No API key.
- **Read-only by default.** Agents can edit files only when Claude asks for it, in a project folder you name.
- **A second pair of eyes.** Claude can ask Antigravity to review its code or think through a hard problem, and decides when that is worth it.
- **Images and videos with your Gemini app too.** Claude prepares the prompt and files the result. You paste, send and download.
- **Small enough to read.** The server is one Python file, no dependencies.

> Unofficial project, not affiliated with Anthropic or Google.

## Example

> **You:** Make me a photo of a lemon on a pale blue table, soft morning light.

Claude calls `generate_image`, Antigravity makes the picture, and the file lands in your folder:

<p align="center"><img src="assets/example-lemon.jpg" width="640" alt="AI-generated photo of a lemon on a pale blue table"></p>

This image came from a real run through the bridge, which took 37 seconds. It is only resized here.

Other things to ask:

- "Ask Antigravity for a second opinion on this plan."
- "Have Antigravity's research subagent compare these three libraries."
- "Let Antigravity draft the docs in this folder, then check its work."

## Images and videos with the Gemini app

The bridge uses your Antigravity quota. For videos, or when the image quota runs out, Claude can use the Gemini app instead:

1. Claude writes the prompt, copies it to your clipboard and opens Gemini in your browser.
2. You paste it, send it and download the result.
3. Claude finds the new file in Downloads, checks it and puts a copy in your project.

You sign in to Gemini once, in your own browser. Those three clicks stay yours on purpose: Google's terms do not allow automated access to the Gemini page. Videos depend on your Gemini plan.

## Antigravity as reviewer and pair programmer

The `antigravity-reviewer` skill lets Claude call Antigravity by itself while it codes:

- **Plan check** before a change that is hard to undo
- **Review** of a finished change that is risky or large
- **Second opinion** when a bug survives two attempts
- **Parallel work** on a separate piece, in its own copy of the project

Claude stays in charge: it reproduces each finding before acting on it, and skips the call for small edits. The first review of this project found six real defects in `bridge.py`, all reproduced and fixed in version 0.3.0.

With the Claude Code plugin, a small reminder also runs when Claude is about to finish. If the change is sensitive or large and was not reviewed, it asks Claude once to decide. Claude can still say no. The reminder reads the local session only and sends nothing. To turn it off, set the environment variable `ANTIGRAVITY_REVIEW=off`.

The files Antigravity reads go to Google. To keep a project out, write `Do not send this project to Antigravity` in its `CLAUDE.md`.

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

## How it works

```mermaid
flowchart LR
    C[Claude] -->|MCP over stdio| B[bridge.py]
    B -->|headless run| A[agy, your sign-in]
    A -->|reply and images| B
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

The real image run was made with version 0.1.0. Later versions repeated the other checks, but not a complete image run.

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
