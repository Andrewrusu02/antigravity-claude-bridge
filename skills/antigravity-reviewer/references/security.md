# Security check

Pick the groups that match the change. Copy only their lines into the review prompt, under `ALSO CHECK`. This is for defending the user's own code: do not test systems that are not theirs.

**Access**
- Every request checks who the user is, and that this user may touch this exact record, not only that they are signed in.
- The check is on the server. A hidden button is not a check.
- Ids, prices, roles and owner fields sent by the client are not trusted.

**Input**
- Values reach queries as parameters, and commands as argument lists without a shell.
- Paths built from input stay inside the intended folder, also with `..`, absolute paths and links.
- Text from users is escaped where it is shown. HTML from users is cleaned.
- Uploads have a size limit, a checked type, and a name chosen by the server.
- Addresses from users that the server fetches cannot reach internal services.
- Data from outside is never loaded with a format that can run code.

**Secrets and personal data**
- No keys or passwords in code, logs, error messages, addresses or anything sent to the browser.
- Passwords are stored with a slow, salted password hash.
- Responses contain only the fields that the caller needs.

**Sessions**
- Sign-in cookies are HttpOnly, Secure and SameSite. Requests that change data are protected against forgery.
- Session and reset tokens are random and expire. Signed tokens, such as JWTs, have their signature, algorithm and expiry checked.
- Sign-in, reset and code entry limit repeated attempts, and do not reveal whether an account exists.

**Failure and concurrency**
- An error denies access instead of allowing it.
- Money, stock and single-use codes stay correct when two requests arrive at once, or one stops halfway.

**Dependencies and settings**
- New packages have the right name, not a lookalike, and are pinned or in the lockfile.
- Debug mode, open cross-origin rules, public storage and default passwords are off in production.
