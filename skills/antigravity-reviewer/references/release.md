# Release check

Copy the lines that match into the review prompt, under `ALSO CHECK`.

- The version is the same in every file that names it. The lockfile matches.
- Each new environment variable is in the example file and the deployment settings, and a missing required one stops the start with a clear message.
- The package contains every new file it needs, and no secrets, `.git` folder or local data.
- CI actions and base images are pinned and have the least access. Outside pull requests cannot reach secrets.
- Debug mode is off, and containers do not run as root.
- Database changes run before the code that needs them, and the previous version still works with them.
- Start command, port, health check and shutdown match the deployment settings.
- Install and update instructions match what the release really does.
