# Contributing

Thank you for helping. The most useful thing right now is a report from macOS or Linux with the real `agy`: use the [platform report](https://github.com/Andrewrusu02/antigravity-claude-bridge/issues/new?template=platform_report.yml).

## Report a problem

Open an [issue](https://github.com/Andrewrusu02/antigravity-claude-bridge/issues/new/choose). For security problems, follow [SECURITY.md](SECURITY.md) instead.

Before you paste any output, remove keys, tokens, email addresses and folder names that contain your name.

## Change the code

1. Fork the repository and create a branch.
2. Make the change. Keep `bridge.py` in one file, without dependencies, and working on Python 3.10.
3. Add a test for each fixed bug or new behavior.
4. Run the tests. They use no quota:

   ```sh
   python -m unittest discover -s tests
   ```

   On Windows, the tests that need a stand-in for `agy` are skipped. GitHub runs them on Linux and macOS.
5. If you changed how `agy` is called, also run `python bridge.py --check`. It makes two short agent runs on your plan quota.
6. Open a pull request.

For a large change, open an issue first so that we can agree on the approach.

## Rules that must hold

- Runs are read-only unless `allow_write` is true.
- The bridge never passes `--dangerously-skip-permissions`.
- It never reads, stores or forwards sign-in data.
- It refuses to write in the home folder or a whole drive.
- Bad input gets an error reply and never stops the server.
