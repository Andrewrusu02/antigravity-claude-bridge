# Performance and reliability check

Copy the lines that match into the review prompt, under `ALSO CHECK`.

- No query, file read or outside call runs once for each item where one call for all would work.
- Every outside call has a timeout.
- Queries, files and caches have a size limit, so that large input cannot fill the memory.
- Retries are limited, wait longer each time, and only repeat what is safe to repeat.
- Errors are not swallowed. The log says what failed, without personal data.
- Connections, files, timers and listeners are released, also after an error.
- Async code does not call blocking functions. No lock or transaction stays open during an outside call.
- New filters and sorting on growing tables have an index.
