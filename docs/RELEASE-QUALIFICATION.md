# Ren'Py Vita Port Hub — Release Qualification

## Product boundary

The hub is a versioned compatibility/intake catalog and documentation index. It does not build individual VPKs, redistribute game payloads, or certify gameplay compatibility. Seven owned ports and the Harvest December external collaboration remain separate repositories.

## Automated acceptance

- Catalog schema version is an actual integer, not a boolean or coerced value.
- Repository ownership and external-maintainer attribution remain correct.
- Title IDs are unique and match the nine-character Vita package format.
- Source/runtime URLs are absolute HTTPS URLs without credentials, fragments, whitespace or Unicode control/format characters.
- Title-ID evidence paths remain repository-relative and cannot escape with traversal or backslashes.
- README owned-port links exactly match the versioned catalog.
- Compatibility stays not-assessed-by-hub unless independent, device-specific evidence is recorded.

Run the port catalog and directory integrity tests from the repository root.

## Intake and release acceptance

For each candidate, record the exact upstream game build, Ren'Py Vita runtime revision, title ID source, licensing/redistribution status, package integrity result and device evidence. A hub entry must never upgrade a port to working-on-device from static metadata alone.

## Release blockers

- Any source URL with credentials, hidden formatting controls or ambiguous origin.
- Duplicate repository or title ID.
- Ownership or collaboration misclassification.
- Missing upstream/runtime provenance or licensing review.
- A compatibility claim without a reproducible physical Vita report.

## Target

Target artifact: versioned hub catalog and documentation only. Individual VPK releases remain owned by their respective port repositories. No catalog version bump or public release is authorized by this change.
