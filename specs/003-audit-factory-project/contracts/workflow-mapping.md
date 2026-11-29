# Workflow Mapping Contract

- The operational mapper requires an explicit `--env` file with `FACTORY_TARGET=operational` for the current workflow set. Preserve selection of all workflows or one named workflow and the `--check` option. The isolated fixture preparer uses `--isolated --env` for all four test copies, supports `--check`, and enforces test-specific controls, credentials, and loopback destinations.
- Write test outputs under `factory/local/mapped/test/` and operational outputs under `factory/local/mapped/operational/`. Each target retains its workflow JSON filenames and full manifest filename. The operational mapper also retains its selected-workflow manifest filename. A run for one target leaves the other target untouched.
- Verify generation against matching versioned inputs. Preserve inactive outputs, environment-specific mappings, source and mapped fingerprints, restricted file permissions, and manifests free of secrets.
- `--check` verifies the expected files in the current target directory without writing. A file found only at a former path cannot satisfy verification. Fixture manifests identify offline preparation and preserve the distinction from verified live isolation.
- Regenerate and verify copies in the new target directory before choosing an import bundle. Treat old local copies as superseded. Retain any copies needed for provenance privately and document optional owner cleanup.
- Mapping performs local generation and verification. Operational import remains manual after owner review of the matching revision.
