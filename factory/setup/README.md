# Initialize the refinement control table

Create `factory_control` manually in n8n's Data Tables UI so each column has the required
type. Test and operational instances each use their own table. Current source
uses this table only in Refine. Reserve, Collect and Track coordinate through
the runner. The existing table name and `global` key are retained for continuity;
no new row or data migration is needed. See [adoption](../../docs/operations.md#runner-coordination-update--2026-12-09).

With schedules paused, check whether the table already exists. Inspect and reuse an existing
table rather than adding another row or replacing diagnostic context. Never clear an existing
failure hold as part of setup. Duplicate rows block refinement and maintenance readiness.

For a new table, add these five user columns and exactly one initial row:

Use the literal text `setup` for the two unused context fields in the initial
UI-created row. n8n stores blank cells as null, which the strict guard rejects.
The first successful acquisition replaces both setup values with the real
execution ID and ISO timestamp before any remote work. This applies only to a
pristine, never-acquired row; do not overwrite diagnostic context on used rows.

| Column | Required type | Initial value |
|---|---|---|
| `key` | String | `global` |
| `busy` | Boolean | `false` |
| `execution_id` | String | `setup` |
| `issue_number` | Number | `null` |
| `started_at` | String | `setup` |

The owner tried CSV import and found no option to specify column types. CSV setup was
removed because the workflow requires a Boolean and a nullable Number, as well as String
fields. Do not use Number for `started_at`: the workflow stores ISO-8601 text there.
Leave built-in IDs/timestamps to n8n.

After saving, confirm exactly one row exists and use a read-only Data Table node to inspect
its JSON output. The five user fields must be:

```json
{
  "key": "global",
  "busy": false,
  "execution_id": "setup",
  "issue_number": null,
  "started_at": "setup"
}
```

If blank String cells become null, explicitly save empty strings in those two cells and
recheck. Keep workflows inactive until the read output has the required types and values.
Return to [fresh setup, step 5](../../docs/compose-setup.md#4-create-n8n-credentials-and-control-table) after creating the table.
Use [operations](../../docs/operations.md) for later maintenance and recovery.

Copy the resulting table ID to `FACTORY_CONTROL_TABLE_ID` in `.env`, then regenerate the local workflow JSON using
[the mapping guide](../../docs/workflow-mapping.md). Table creation does not activate workflows.


For later runtime maintenance, use regular `manage.py pause` (unpublish/drain and
pause the idle runner), `manage.py resume` (preview) and `resume --apply` (validate
and restore the recorded versions). `pause --plan` previews without applying.
That API-driven path needs the private owner n8n API key described in
[operations](../../docs/operations.md#owner-invoked-scheduling-maintenance). First
setup without a saved pause receipt still leaves initial publishing manual and
needs no maintenance API key just to validate/resume the runner. A normal runtime
update needs no workflow import; intentional graph edits retain owner review and
manual adoption.
