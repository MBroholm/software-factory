# Software Factory source and setup

- [Compose](compose.yaml) defines private n8n. The optional Ollama profile preserves
  historical model trials. The operational four-workflow deployment includes Gemini
  refinement and passed issue #23 / PR #24 through owner merge and Done.
- [Runner setup and local tests](runner/README.md) covers the private runner and service boundaries.
- [Runtime task template](templates/task.md), [prompt](prompts/refinement.md), and
  [schema](templates/refinement.schema.json) are embedded into Refine by its builder.
- The portable Refine, Reserve, Collect and Track exports are inactive in
  `factory/workflows/`. [Workflow authoring rules](AGENTS.md) govern generator changes.
- [Operations](../docs/operations.md) covers private provisioning, owner adoption and recovery.
  [Mapping](../docs/workflow-mapping.md) and [test preparation](tests/test-preparation.md)
  describe local-only generation. Environment files and mapped artifacts belong under ignored
  `factory/local/`.

For configuring a real project, start with [repository setup](../docs/real-repository-setup.md).
The operational text-statistics policy is task-specific, as is the isolated
`bounds.py` demo policy. Neither is a general policy for arbitrary future tasks.
Use the [baseline refresh and recovery guide](../docs/real-repository-setup.md)
after merges and before adopting a changed verification package.

From the repository root:

```sh
for workflow in refine reserve collect track; do
  node "factory/scripts/build-${workflow}.cjs" --check || exit 1
done
node factory/tests/check-workflow-mapping.cjs
node factory/tests/check-test-preparation.cjs
```

## Rebuild test inputs

Follow the [test preparation guide](tests/test-preparation.md). Fixture generation is offline.
Verify the designated instance and its storage, controls, credentials and destinations before
native tests. The owner manually imports the reviewed matching operational revision.

## Future server SSH access

The current Fedora editor is local. For a future server deployment, keep its binding
at `127.0.0.1:5678` and start a tunnel from your local computer using placeholder
SSH connection details (`user@server`):

```sh
ssh -N -L 5678:127.0.0.1:5678 user@server
```

Keep the SSH session running, then open <http://localhost:5678> locally. Stop the
tunnel with Ctrl+C when finished. This uses the existing loopback-only server
binding to keep the editor private; do not expose port 5678 publicly or change
services, credentials, configuration, or workflows.

## Advanced Compose packaging and retained operation

`compose.advanced.yaml` overlays `compose.yaml`; `compose.advanced-test.yaml`
adds separate isolated n8n storage and loopback port 5680. The base file and its
operational storage defaults are preserved. The operational overlay requires an
explicit existing n8n volume and reviewed image digests, including n8n; it never
silently creates a replacement encrypted database. No advanced workflow is
imported or activated by startup.

The dedicated rootless Engine is a host prerequisite. Only executor receives its
socket plus read-only host process/cgroup evidence. Runner has separate state and
GitHub role files; gateway alone receives ChatGPT sign-in. Agent/test jobs are
created dynamically through fixed executor profiles and are not Compose services.
Control-plane labels use `factory.control-deployment`; `factory.deployment` is
reserved for dynamic-job inventory, so ordinary services cannot become phantom
orphan jobs. The task root is mounted at the same absolute host/container path
because Docker resolves job bind mounts on its host.

Run the read-only merged-configuration check with the locked Python environment:

```sh
python factory/tests/advanced/check-compose.py
```

`probe-compose.py` runs a fresh uniquely named `factory-isolated` test project
using synthetic credentials, no imported workflows, and admission disabled. It
checks startup/down/restart, retained runner history and executor shutdown records.
It retains its private receipt directory and n8n volume; it does not delete data.
The test overlay shortens health polling only. This smoke check does not establish
quota enforcement, dynamic-job cleanup, retained-state integrity or owner adoption.
See `docs/operations.md` for preparation and remaining release gates.

For the prepared isolated deployment, these commands use the private
`factory/local/advanced-test/mvp-current.json` pointer:

```sh
python3 factory/scripts/compose-test.py status
python3 factory/scripts/compose-test.py up
python3 factory/scripts/compose-test.py inspect
python3 factory/scripts/compose-test.py resume --owner-record 'Reviewed current deployment'
python3 factory/scripts/compose-test.py pause
python3 factory/scripts/compose-test.py stop
```

The helper verifies the dedicated rootless context and Compose test labels.
Use `--env-file /absolute/private/compose.env --project factory-advanced-test-NAME`
to select another prepared isolated stack. Startup pauses task admission; it does
not import workflows, grant approval or bypass the reviewed resume gate. Stop
halts n8n polling before pausing and stopping control services, preserving container
identities, networks, volumes and durable job histories. Executor shutdown handles dynamic jobs; unknown stop
outcomes remain held for reconciliation.

`resume` checks the current reviewed package and executor readiness; it never
grants task approval or activates workflows. Activate the mapped reserve,
collect and track workflows in isolated n8n when ready to process approved tasks.
Specification refinement remains manual in this isolated deployment. The operational
four-workflow deployment is documented separately in the real-repository guide.

After a host reboot or executor package/configuration change, with the stack up,
runner paused, workflows inactive and guard free, run:

```sh
python3 factory/scripts/qualify-test.py
```

This collects fresh native proofs, including one real model probe, owner-qualifies
the exact package/boot, restarts services paused and returns probe quota slots.
For retained stopped workspaces from earlier interrupted cleanup, use
`python3 factory/scripts/recycle-test.py`. Both commands are restricted to the
prepared isolated deployment; neither resets workflow guards or grants approval.

Paused admission still permits independently verified merged **Your QA → Done**
tracking for a released advanced task, with valid deployment ownership, an empty
unheld slot and no unresolved broker effects. It does not permit refinement,
coding, publication or task approval. A held workflow guard still requires owner
recovery; never retry a failed write or reset the guard automatically.

Fresh deployment scope: the retired server and discarded backup are not inputs.
Legacy import/export and old n8n credential/volume migration are not prerequisites.
Current-format persistence, ownership and stale-history protection
remain required. See the advanced section of `runner/README.md` for owner commands.

Factory backup/restore and automatic database snapshots are out of scope. Retained
state includes completed task/PR history; the runner is not just a temporary
workspace for the currently active task.

After the runner downloads and validates a stopped job's immutable output, it
acknowledges the exact artifact to executor. Executor archives protected receipts
and returns that job's original quota slot for reuse. Completed histories and
output artifacts remain retained. Ambiguous/live jobs and incomplete cleanup
never become reusable slots.

Fresh native proofs can be owner-qualified once for the exact executor package,
configuration and host boot using `python -m factory.executor --qualify-readiness`
in exclusive maintenance with admission disabled. Qualification preserves the
original timestamps; it avoids repeated model probes every five minutes. Changed
package/boot/session/collection requires fresh proofs. Live daemon/gateway checks
and per-job quota/isolation enforcement still run; startup remains paused.
