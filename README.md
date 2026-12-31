<p align="center"><img src="assets/icon.png" width="128" alt=""></p>

# antigravity-claude-bridge

Let Claude hand work to Google Antigravity agents on your own computer: images, research, drafts, file edits.

The repository has two parts:

- **`bridge.py`**: a local MCP server. One file, no dependencies, Python 3.10 or later. It runs the official `agy` command in headless mode.
- **`skills/antigravity-agents`**: a skill that tells Claude when to use it, and how.

> **Status: early.** On Windows, `--check` passes with the real `agy`: model list, read-only run and file edit. `generate_image` has only been tested with a stand-in for `agy`, and macOS and Linux have not been tried with the real one. Please report what you find.
> Unofficial project, not affiliated with Anthropic or Google.

## Install

1. Install the [Antigravity CLI](https://antigravity.google/docs/cli/headless) and sign in once by running `agy`.
2. Clone this repository.
3. Connect the bridge.

   **Claude desktop app:** add this to `claude_desktop_config.json`, then restart the app. On Windows, write the path with double backslashes.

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

   **Claude Code:**

   ```sh
   claude mcp add antigravity-bridge -- python /absolute/path/to/antigravity-claude-bridge/bridge.py
   ```

4. Add the `skills/antigravity-agents` folder to your Claude skills.

If `agy` is not on your PATH, set `AGY_PATH` to its full path.

To check the connection, run `python bridge.py --check`. It makes two short agent runs on your plan quota and no images.

## Tools

| Tool | What it does |
| --- | --- |
| `ask_antigravity_agent` | Runs any agent, with an optional model and agent name |
| `generate_image` | Makes one image and saves it in your folder |
| `list_antigravity_agents` | Lists your custom agents. Name built-in subagents, such as `research`, in the prompt |
| `list_antigravity_models` | Lists your models |

## Quota and cost

The bridge removes Gemini and Google Cloud API variables from the `agy` process, so that it uses your plan sign-in. It cannot see or change your credit setting. To stay within the plan, run `/settings` in `agy` and turn **Use AI Credits** off.

## Safety

- Runs use `plan` mode by default. Edits need `allow_write` and an existing project folder. Your home folder and whole drives are refused.
- It always passes `--sandbox` and never passes `--dangerously-skip-permissions`.
- Shell commands follow your own Antigravity permission rules. To block them, add deny rules in the [permissions settings](https://antigravity.google/docs/cli/permissions).
- It does not read, store or forward your sign-in.
- Your prompts, and the files an agent reads, go to Google.

## Terms

As of December 2026, the [Antigravity terms](https://antigravity.google/terms) allow calling the unmodified CLI as a tool or subagent from another harness. They forbid using its credentials elsewhere, using it as a raw model proxy, and sharing one plan between people. Older forum replies say otherwise, and terms change, so check them yourself.

## Test

```sh
python -m unittest discover -s tests
```

The tests run on macOS and Linux and use no quota.

## License

MIT
