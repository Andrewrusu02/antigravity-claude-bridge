# Tests and maintenance check

Copy the lines that match into the review prompt, under `ALSO CHECK`.

- Each new behaviour has a test that would fail without the change.
- Tests check real results, not only that a mock was called.
- Failure, limits and missing permission are tested, not only the normal case.
- No existing check was deleted, skipped or loosened to make the tests pass.
- Tests do not depend on the clock, fixed waits, random values, the network or each other.
- The real code has no special case for tests, and no hard-coded test data.
- A rule, status or limit is defined in one place, and every place that uses it was updated.
- No dead code, unused option or half-removed old path is left from the change.
