# API and data check

Copy the lines that match into the review prompt, under `ALSO CHECK`.

- Existing response fields are not removed, renamed or given another type. Optional input does not become required without a new version.
- A new required column has a default, or is filled first. Nothing is dropped or renamed while running code still reads it.
- A migration on a full table does not lock it for long, and there is a way back.
- Writes that belong together are in one transaction. Uniqueness is a database rule, not a check before the insert.
- Webhooks, retries and repeated requests do not create or charge twice.
- Lists have a maximum size and a fixed order with a unique last key, so that pages do not skip or repeat items.
- Wrong input gets a clear 4xx answer, without raw database errors.
- Money is stored in whole cents or as a decimal, never as a float. Times are stored in UTC or with a time zone.
