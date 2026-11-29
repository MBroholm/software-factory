# Daily health checklist

1. Open the private n8n editor via [SSH](../factory/README.md#ssh-access).
   Check the four published workflows and their recent scheduled executions.
2. Confirm production concurrency is one. Check the shared control row for
   holds and inspect the holding execution when a poll reports `skipped_held`.
3. Inspect the runner's service and durable slot from the dedicated runner
   account. Correlate any active attempt with its supervised unit, issue,
   branch and latest execution. Follow the [operations guide](operations.md).
4. Review GitHub for Waiting for you, Stuck, Building and Your QA. Answer matching
   questions on the issue, recover failures with the existing attempt evidence,
   and review the exact linked PR before deciding whether to merge.
5. Record failures and interventions without private logs or credentials.
   Follow [recovery](operations.md#interrupted-runner-submission) for uncertain
   submission or publication. Keep the hold until effects are reconciled.
