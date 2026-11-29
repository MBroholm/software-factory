# Software Factory source and setup

- [Compose](compose.yaml) defines private n8n. The optional Ollama profile preserves
  historical model trials. Operational refinement uses Gemini.
- [Runner setup and local tests](runner/README.md) covers the private runner and service boundaries.
- [Runtime task template](templates/task.md), [prompt](prompts/refinement.md), and
  [schema](templates/refinement.schema.json) are embedded into Refine by its builder.
- The portable Refine, Reserve, Collect and Track exports are inactive in
  `factory/workflows/`. [Workflow authoring rules](AGENTS.md) govern generator changes.
- [Operations](../docs/operations.md) covers private provisioning, owner adoption and recovery.
  [Mapping](../docs/workflow-mapping.md) and [test preparation](tests/test-preparation.md)
  describe local-only generation. Environment files and mapped artifacts belong under ignored
  `factory/local/`.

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

## SSH access

To open the operational n8n editor on the Ubuntu host, keep its server binding
at `127.0.0.1:5678` and start a tunnel from your local computer using placeholder
SSH connection details (`user@server`):

```sh
ssh -N -L 5678:127.0.0.1:5678 user@server
```

Keep the SSH session running, then open <http://localhost:5678> locally. Stop the
tunnel with Ctrl+C when finished. This uses the existing loopback-only server
binding to keep the editor private; do not expose port 5678 publicly or change
services, credentials, configuration, or workflows.
