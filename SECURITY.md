# Security

## Report a vulnerability

Please do not open a public issue. Use [private vulnerability reporting](https://github.com/Andrewrusu02/antigravity-claude-bridge/security/advisories/new).

Say what an attacker could do, how to reproduce it, and which version and system you used. Do not include real keys or personal data.

This is a small project maintained in spare time, so there is no guaranteed response time.

## Supported versions

Only the latest release gets fixes.

## What counts

Examples of problems to report privately:

- Writing outside the project folder named in the call, or in the home folder
- Editing files when `allow_write` is false
- Exposing sign-in data, keys or environment variables
- Running commands through a crafted prompt, model name or file name

## Known limits

- The files an agent reads, and your prompts, go to Google.
- What an agent may do inside the project folder depends on Antigravity and on your own permission rules there.
- Problems in `agy` itself should be reported to Google.
