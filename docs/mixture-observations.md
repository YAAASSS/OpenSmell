# Declare a mixture / Observation association

This experimental installed SDK entry connects a caller-authored mass-parts
composition to one explicitly selected existing Observation. It records a
**caller-declared association**, not proof that the mixture was presented,
measured, prepared or chemically identified. The original Observation's stimulus,
target, results and provenance remain unchanged, even if they concern something
else. No implicit join or reinterpretation of those original results occurs.

Install this checkout with `python -m pip install .`. First supply a composition
from [the mass-parts workflow](mixtures.md) and a Generic ResourceGraph containing
a supported Observation with resolved stimulus and (if declared) target.
Choose its exact ID from your source; no first-row/chemical-name guessing:

```sh
opensmell associate-mixture --mixture /caller/blend.osmell --graph /caller/observations.osmell --observation-id YOUR_OBSERVATION_ID --output associated.osmell
opensmell inspect-mixture-association associated.osmell
opensmell extract-association-source associated.osmell --source graph --output recovered-observations.osmell
opensmell extract-association-source associated.osmell --source mixture --output recovered-mixture.osmell
opensmell extract-mixture-component recovered-mixture.osmell --index 0 --output component.osmell
opensmell observation-table recovered-observations.osmell --output original-table.json
```

The recovered graph/mixture are exact original files. The ordinary observation
table of the recovered graph is unchanged. The association graph adds two
**unknown/unregistered** resources after the original resources: the retained
mixture and a separate edge to the selected Observation. It is not a new reading
of the results. Unknown root fields of the original graph stay in its complete
snapshot; the original snapshot is authoritative for exact lexical source data.
The derived resource view may format numbers differently. No file paths or
external reference resolution are required after composition.

Python applications can operate entirely on bytes:

```python
from opensmell.experimental.mixture_observation import (
    associate_mixture, inspect_mixture_association, extract_association_source,
)
raw = associate_mixture(mixture_bytes, graph_bytes, observation_id=chosen_id)
summary = inspect_mixture_association(raw)
assert extract_association_source(raw, "graph") == graph_bytes
```

## Independent opaque exchange

Locally install [the Node22+ reader package](javascript-core.md). Its graph CLI:

```sh
opensmell-inspect-js associated.osmell --copy returned.osmell
# Expected partial / exit3: the association resources are intentionally unknown.
opensmell inspect-mixture-association returned.osmell
opensmell extract-association-source returned.osmell --source graph --output returned-source.osmell
```

The whole returned document retains exact bytes, including unknown large integer
source tokens. The existing independent reader validates its graph scope and
transfers opaque resources; it does not validate this new association convention.
Use the installed association inspector before interpreting the edge. A summary
is not a replacement serialization. Keep the `.osmell`, move it if needed and
recover sources after original input paths are deleted.

## Refusal and limits

The graph source is max2MiB, mixture max1MiB, association max8MiB. Strict JSON,
original supported resource validation and all existing mixture limits apply.
Exactly one explicit supported Observation is selected. Its stimulus and optional
target must resolve to the correct known resource types; unrelated references are
not reinterpreted. Nested associated source graphs and generated ID collisions
refuse. Every retained mixture/component/graph and every derived resource is
reconstructed and checked before any extraction. Changed hashes, source IDs,
parts, edge target, projection or unsupported version refuse before output.
Intentional edits require new composition. No stale automatic repair occurs.

Commands use exclusive output files: exit0 success, exit1 invalid, exit2 I/O or
collision. Later I/O failure may leave partial output, not a durable transaction.
Hashes establish consistency, not authenticity. The convention extends
[Draft RFC-0019](../rfcs/RFC-0019.md); no schema, registry, mapper, transport,
firmware, measurement acquisition or stable maturity changes. Repository-owned
Python/Node proofs are not independent adoption or physical/olfactory validation.

## Reproduce the repository-owned installed proof

From this checkout, build the wheel and local npm package, then supply those
artifacts to the verifier (no registry publication):

```sh
python -m pip wheel . --no-deps --wheel-dir artifacts
npm pack ./packages/javascript --ignore-scripts --pack-destination artifacts
python -m tools.verify_installed_mixture_association artifacts/opensmell-0.1.0-py3-none-any.whl artifacts/opensmell-graph-reader-0.1.0-experimental.0.tgz --output installed-association-proof
```

This explicit verifier uses existing repository fixtures and authored IDs/parts,
installs Python and Node artifacts outside the checkout, removes copied inputs,
moves/transfers the association and recovers exact source/component bytes. It
also refuses changed associations and collisions. Its selected fixture ID is
verification setup, not an implicit selection feature of the installed API.
Inherited Python dependencies are not a new clean offline target.
