# Authored mixtures (experimental)

The installed SDK can compose **relative mass parts** from 2..8 caller-supplied
Core0.1 files. This is a declared composition, not a measured blend, a recipe
approved for preparation, an odor prediction or a device plan. Core components
may describe materials, observations or unknown representations: their odor IDs
are document identities, not chemical identity or purity certificates.

Install this checkout with `python -m pip install .`. From any working directory:

```sh
opensmell compose-mixture --component /caller/a.osmell 1.00 --component /caller/b.osmell 3 --odor-id urn:uuid:11111111-1111-4111-8111-111111111111 --output blend.osmell
opensmell inspect-mixture blend.osmell
opensmell extract-mixture-component blend.osmell --index 0 --output recovered-a.osmell
```

Supply distinct component odor IDs and a new mixture UUID URN. Each ordered
component retains its complete original bytes, ID, SHA-256, byte count and caller
parts string. `1.00` and `3` are relative mass quantities on the same declared
basis; no total mass, normalized fraction, solvent, density, purity, measurement,
chemical equivalence or actuator intensity is inferred. No descriptors are merged.
No external reference is resolved or fetched. Graph inputs and nested reserved
mixtures are unsupported in this first slice. Convert/select an appropriate Core
source explicitly using the existing export workflows when needed.

Python applications use:

```python
from opensmell.experimental.mixture import (
    compose_mass_parts, inspect_mass_parts, extract_component,
)
raw = compose_mass_parts([(a_bytes, "1.00"), (b_bytes, "3")], odor_id=new_uuid_urn)
view = inspect_mass_parts(raw)
assert extract_component(raw, 0) == a_bytes
```

The document uses the existing Core `mixture` representation type and the new
**unregistered experimental** scheme in [Draft RFC-0019](../rfcs/RFC-0019.md).
Ordinary Core validation checks the envelope, not this scheme. Use
`inspect-mixture` to revalidate all embedded sources, IDs, parts and hashes before
using any component; even extraction of index0 refuses a stale later component.
Hashes provide consistency, not source authentication or proof of composition.

## Independent opaque exchange

Install the existing local JavaScript reader package (Node22+) as documented in
[the reader guide](javascript-core.md). Its normal CLI can carry this unknown
representation without learning mixture semantics:

```sh
opensmell-inspect-js --core blend.osmell --copy returned.osmell
# Exit3 / partial is expected: the new scheme is deliberately unknown.
opensmell inspect-mixture returned.osmell
opensmell extract-mixture-component returned.osmell --index 1 --output recovered-b.osmell
```

The returned document and recovered sources retain exact bytes, including opaque
integers beyond JavaScript's safe numeric range. The summary is not a lossless
serialization: retain the original `.osmell`. Files can move after source paths
are removed. Future unknown outer fields remain intact through opaque exchange
and recovery; creation never rewrites the supplied sources. Changing a source or
parts intentionally requires authoring a new document; no implicit rebinding.

## Bounds and refusal

Each source is at most128KiB; the composed input/output at most1MiB. Sources must
be valid strict UTF-8 Core JSON without duplicate object members/nonfinite
numbers. Parts are positive decimal **strings**, up to12 integer and12 fractional
digits, no sign/exponent/leading zeros; no rounding or automatic normalization.
Zero, malformed parts, unsupported basis/version, duplicate IDs/source documents,
mixture/component ID collisions and nested reserved mixtures refuse. CLI creation
and extraction validate before exclusive file creation; exit1 means invalid,
exit2 I/O/collision, exit0 success. Later write failure can leave an incomplete
file; outputs are not durable transactions. No transport/hardware is opened.

The tests exercise the normal CLI, moved source recovery and the independent
Node opaque transfer. This is repository-owned interoperability evidence, not
outside adoption, scientific validation or faithful odor reproduction.
