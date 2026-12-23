# OpenSmell

**An open interoperability layer for digital olfaction.**

[![Tests](https://github.com/YAAASSS/OpenSmell/actions/workflows/tests.yml/badge.svg)](https://github.com/YAAASSS/OpenSmell/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/Python-3.10--3.13-blue)](#python-reference-implementation)
[![License](https://img.shields.io/badge/License-Apache--2.0-blue)](LICENSE)
[![Status](https://img.shields.io/badge/status-experimental%20pre--alpha-orange)](#current-status)

OpenSmell provides a device-independent way to **represent, exchange, validate,
and request the rendering of digital olfactory information** across software,
data sources, scientific models, and heterogeneous devices.

<p align="center">
  <img src="docs/images/opensmell-architecture.png"
       alt="OpenSmell interoperability architecture"
       width="100%">
</p>

> **OpenSmell does not define how an odor must physically be reproduced.**
> It provides an interoperability layer between systems that produce, store,
> transform, interpret, or render olfactory information.

### The interoperability problem

Digital olfaction already spans odor datasets, chemical information, machine-
learning models, electronic noses, research software, and scent-display
 hardware. These systems may use different representations, vocabularies, data
models, and device interfaces. OpenSmell explores a common layer that lets them
exchange olfactory information **without requiring one universal physical smell
reproduction technology**.

```text
Dataset A ─┐
Model B   ─┼──► different representations ──► OpenSmell ──► applications / devices
Sensor C  ─┘
```

### 30-second example

An `.osmell` document can carry multiple representations of the same conceptual
odor. Applications use the representations they understand and preserve the
ones they do not.

```python
import opensmell

odor = opensmell.load("examples/coffee.osmell")

print(odor.id)
print(odor.metadata.labels.get("en"))
for representation in odor.representations:
    print(representation.type, representation.scheme.id)
```

OpenSmell can therefore transport semantic, perceptual, chemical, mixture, or
future representations while keeping physical rendering decisions outside the
Core format.

### Current implementation at a glance

| Area | Status |
| --- | --- |
| OpenSmell Core 0.1 format and JSON Schema | Implemented |
| Python reference implementation | Implemented |
| Forward-compatible schemes and extension preservation | Implemented |
| Experimental ResourceGraph interoperability | Implemented and tested |
| Portable Python/JavaScript interoperability vectors | Implemented |
| Experimental rendering and device architecture | Documented through RFC-0013 |
| Device Protocol 0.1 and serial transport | Implemented experimentally |
| Local Explorer application | English interface, offline previews and explicit ESP32 control; [guide](apps/local_demo/README.md) |
| JavaScript graph reader SDK | Locally installable CJS/ESM API and CLI for limited inspection/intact transfer; [package guide](packages/javascript/README.md). Browser [demo](apps/graph_viewer_js/README.md) uses the same engine. |
| Automated Python test suite | **1,931 passed for the JS/Python exchange**, including 167 targeted tests; [verification record](docs/js-python-exchange.md#verification-actually-performed) |
| Physical hardware validation | **ESP32/3-channel LED control path validated experimentally** |

> [!IMPORTANT]
> OpenSmell is an **early-stage experimental project**. The current public
> software release, `v0.1.0`, is pre-alpha and must not be treated as a stable
> standard. Experimental graph, rendering, device, and protocol APIs may change.

### What OpenSmell is — and is not

OpenSmell is an interoperability framework. It is **not** an electronic nose, a
chemical analysis platform, an odor-prediction model, a physical scent
diffuser, or a claim that arbitrary smells can already be perfectly digitized
and reproduced. Those technologies may produce or consume information through
OpenSmell, but they remain separate systems.

### Explore the project

- [Why OpenSmell?](#why-opensmell)
- [Core principle](#core-principle)
- [What OpenSmell 0.1 provides](#what-opensmell-01-provides)
- [`.osmell` documents](#osmell-documents)
- [Python reference implementation](#python-reference-implementation)
- [Local demonstration interface](#local-demonstration-interface)
- [Architecture](#architecture)
- [RFCs](#rfcs)
- [Roadmap](#roadmap)
- [Relationship with existing work](#relationship-with-existing-work)
- [Contributing](#contributing)

---

## Why OpenSmell?

Digital olfaction is an emerging field involving technologies such as:
- electronic noses and chemical sensors;
- machine-learning models for odor perception;
- digital odor databases;
- scent displays and olfactory interfaces;
- VR/AR olfactory experiences;
- remote odor reproduction;
- odor digitization research.
Several projects and standards already address parts of this ecosystem.
However, these systems may represent odors differently and may rely on
different hardware, models, vocabularies, measurement protocols, or delivery
technologies.
OpenSmell explores a simple question:
> **Can digital odor information be represented and exchanged independently
> from the technology that eventually interprets or renders it?**
The project aims to investigate and implement this interoperability layer.

---

## Core principle

> **OpenSmell must not assume how an odor is physically reproduced.**
A future olfactory display might use:
- a small number of odor primaries;
- hundreds of chemical cartridges;
- predefined scent cartridges;
- dynamically generated mixtures;
- technologies that do not exist yet.
OpenSmell should therefore describe olfactory information without forcing
every device to use the same physical reproduction mechanism.
Conceptually:

```text
Scientific data / Models / Sensors
               │
               ▼
       Digital odor information
               │
               ▼
           ┌───────────┐
           │ OpenSmell │
           └───────────┘
               │
        ┌──────┼──────┐
        ▼      ▼      ▼
 Application  Mapper  Storage
               │
               ▼
         Device adapter
               │
               ▼
        Olfactory device
```

OpenSmell focuses primarily on the interoperability layer, not on the physical
diffuser itself.

---

## What OpenSmell 0.1 provides

The current reference implementation includes:
- a JSON-based `.osmell` document format;
- JSON Schema validation;
- Python data models;
- `.osmell` loading and serialization;
- multiple representations per odor;
- representation scheme validation;
- a scheme registry;
- semantic descriptor representations;
- chemical SMILES representations;
- builders for creating OpenSmell objects;
- forward-compatible handling of unknown schemes;
- preservation of unknown extension fields;
- document-level lossless round trips;
- an experimental OdorNet adapter;
- experimental semantic annotation modeling based on real OdorNet data;
- an experimental Keller/Vosshall adapter for quantitative perceptual
  measurements;
- optional PubChem chemical identity enrichment;
- an experimental Geraniol `.osmell` fixture and deterministic regeneration path
  from a locally prepared external OdorNet + PubChem enrichment dataset;
- a deterministic multi-source (-)-beta-pinene fixture linking independent
  OdorNet categorical annotations and Keller/Vosshall perceptual observations
  through exact chemical identity evidence without merging their semantics;
- a second real [diphenyl ether fixture](docs/diphenyl-ether-example.md), using
  the same Local Explorer import workflow and unchanged mapping policies;
- a standalone [JavaScript Graph Reader](apps/graph_viewer_js/README.md), with
  independent browser inspection, explicit scope and original-byte downloads
  verified against Python Local Explorer for both real examples;
- structured experimental scientific provenance separating source, source-local
  record identity, and derivation;
- experimental rendering requests, rendering plans, a structural
  `RenderingMapper` contract, semantic and perceptual channel mapping, device
  capabilities, and device adapters;
- experimental Device Protocol 0.1 with transport-independent adapters;
- optional serial transport using PySerial;
- a physically validated three-channel ESP32/LED control-path prototype;
- experimental deterministic resource identification based on canonical source
  identity and UUIDs;
- cross-language Python/JavaScript identifier interoperability tests;
- an experimental generic resource model with `Stimulus`,
  `ObservationTarget`, `Observation`, versioned `ResultScheme`, and
  scheme-defined `Result` objects;
- an experimental flat `ResourceGraph` with Resource-ID references and
  unresolved-reference preservation;
- an experimental JSON ResourceGraph serialization format;
- dataset-scale ResourceGraph round-trip validation across human
  psychophysics, biological physiology, and electronic olfaction;
- automated tests and CI;
- an RFC-based design process.
The current implementation deliberately keeps these experimental graph concepts
outside OpenSmell 0.1 Core.
OpenSmell 0.1 does **not** attempt to solve physical odor reproduction.

---

## Representation model

An OpenSmell odor may contain multiple representations of the same conceptual
odor.
For example:

```text
                         Odor
                          │
             ┌────────────┼────────────┐
             ▼            ▼            ▼
         Semantic     Perceptual    Chemical
             │            │            │
             └────────────┼────────────┘
                          ▼
                      OpenSmell
```

Different applications can use the representations they understand.
OpenSmell 0.1 recognizes the following broad representation type names:

```text
semantic
perceptual
chemical
mixture
```

These are broad categories only.
The actual interpretation of a representation is defined by its **scheme**.
Unknown representation types and unknown schemes are allowed so that
OpenSmell can evolve without requiring every implementation to understand
every possible representation.

---

## Representation schemes

Every representation identifies a scheme.
A scheme defines how the representation's `data` field should be interpreted.
Example:

```json
{
  "type": "semantic",
  "scheme": {
    "id": "org.opensmell.semantic.descriptors",
    "version": "0.1"
  },
  "data": {
    "descriptors": [
      {
        "value": "coffee",
        "language": "en"
      },
      {
        "value": "roasted",
        "language": "en"
      }
    ]
  }
}
```

Here:

```text
type
```

identifies the broad representation family.

```text
scheme
```

defines the specific rules used to interpret the data.
This separation allows OpenSmell to transport representations produced by
different scientific models, datasets, organizations, and future
technologies.

---

## Built-in schemes

### `org.opensmell.semantic.descriptors`

Version:

```text
0.1
```

Representation type:

```text
semantic
```

This scheme represents an odor using human-readable semantic descriptors.
Example:

```json
{
  "type": "semantic",
  "scheme": {
    "id": "org.opensmell.semantic.descriptors",
    "version": "0.1"
  },
  "data": {
    "descriptors": [
      {
        "value": "coffee",
        "language": "en"
      },
      {
        "value": "roasted",
        "language": "en"
      },
      {
        "value": "bitter",
        "language": "en"
      }
    ]
  }
}
```

This representation describes an odor.
It does **not** specify how a physical device should reproduce it.

### `org.opensmell.chemical.smiles`

Version:

```text
0.1
```

Representation type:

```text
chemical
```

This scheme associates molecular structure information with an OpenSmell odor
using SMILES.
Example:

```json
{
  "type": "chemical",
  "scheme": {
    "id": "org.opensmell.chemical.smiles",
    "version": "0.1"
  },
  "data": {
    "smiles": "O=C1OC2=CC=CC=C2C=C1"
  }
}
```

OpenSmell Core verifies that the SMILES value is a non-empty string.
It does not attempt to prove chemical validity.
A chemical representation also does not imply that the represented molecule
alone is sufficient to reproduce the perceived odor.

---

## Experimental representation schemes

Experimental RFCs currently investigate richer representation schemes that
are deliberately kept outside the normative OpenSmell 0.1 Core.

### Semantic annotations

RFC-0004 investigates:

```text
org.opensmell.semantic.annotations
```

The model distinguishes categorical states such as:

```text
present
absent
unknown
```

This distinction is important for datasets where missing information must not
automatically be interpreted as absence.
The model has been tested using OdorNet data.

### Quantitative perceptual measurements

RFC-0005 investigates:

```text
org.opensmell.perceptual.measurements
```

The model represents quantitative perceptual measurements while preserving an
important distinction:

```text
measurement absent ≠ measured value 0
```

The model has been tested against the Keller/Vosshall DREAM Olfaction
Prediction Challenge dataset.
These schemes remain experimental and are not automatically part of
OpenSmell 0.1 Core.

---

## `.osmell` documents

OpenSmell 0.1 uses UTF-8 JSON.
The recommended file extension is:

```text
.osmell
```

Example:

```json
{
  "opensmell": "0.1",
  "odor": {
    "id": "urn:uuid:550e8400-e29b-41d4-a716-446655440000",
    "metadata": {
      "labels": {
        "en": "Coumarin",
        "fr": "Coumarine"
      },
      "description": "Example odor with chemical and semantic representations."
    },
    "representations": [
      {
        "type": "chemical",
        "scheme": {
          "id": "org.opensmell.chemical.smiles",
          "version": "0.1"
        },
        "data": {
          "smiles": "O=C1OC2=CC=CC=C2C=C1"
        }
      },
      {
        "type": "semantic",
        "scheme": {
          "id": "org.opensmell.semantic.descriptors",
          "version": "0.1"
        },
        "data": {
          "descriptors": [
            {
              "value": "sweet",
              "language": "en"
            },
            {
              "value": "vanilla-like",
              "language": "en"
            }
          ]
        }
      }
    ]
  }
}
```

The same odor can therefore carry chemical and semantic information without
requiring either representation to be derived from the other.

---

## Extensibility and forward compatibility

OpenSmell is designed so that information unknown to one implementation can
still be transported.
Conceptually:

```text
Known scheme + valid data
        │
        ▼
      ACCEPT
Known scheme + invalid data
        │
        ▼
      REJECT
Unknown scheme
        │
        ▼
      ACCEPT
        │
        ▼
Preserve opaque data
```

The Python implementation can preserve unknown extension fields at the
following levels:

```text
Document
├── extra
└── Odor
    ├── extra
    ├── Metadata
    │   └── extra
    └── Representation
        ├── extra
        └── Scheme
            └── extra
```

This allows newer or experimental information to survive a read/write cycle
even when the implementation does not understand its meaning.
Official OpenSmell fields always take precedence over extension fields.
Applications that require preservation of document-level extension fields
should use the complete `Document` API rather than discarding the root
document structure.

---

## Python reference implementation

OpenSmell currently provides a Python reference implementation.
Supported versions:

```text
Python 3.10+
```

### Installation for development

Clone the repository:

```bash
git clone https://github.com/YAAASSS/OpenSmell.git
cd OpenSmell
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it.
Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Install OpenSmell with development dependencies:

```bash
python -m pip install -e ".[dev]"
```

---

## Local demonstration interface

From the repository root, with OpenSmell installed:

```bash
python -m apps.local_demo
```

The English-language **Local Explorer** opens at `http://127.0.0.1:8765`, with
the two official logos. It loads the bundled beta-pinene fixture offline,
displays source data and declared provenance, and uses the existing semantic
and perceptual mappers to compare LED command previews. Run it from a repository
checkout: `apps.local_demo` is not installed as an SDK package. Use
`python -m apps.local_demo --port 8766 --no-browser` for another local port.

Preview requires no serial dependency. For optional ESP32 control, install
`python -m pip install -e ".[serial]"` in the same environment, choose a port,
**Connect**, then explicitly **Send to device**. Received capabilities and the
freshness of the selected preview are checked before sending. Loading,
importing and recalculating never send render commands.

Import supports a restricted experimental Generic ResourceGraph profile, not
Core 0.1 documents merely because their filename ends in `.osmell`. The two
policies are application examples, not universal odor-to-channel conversions.
**Command accepted** acknowledges a request; the remaining duration is an
estimate with no completion telemetry. **Disconnect** releases the port and
does not stop an accepted command.

For beta-pinene, the user confirmed physical LED behavior for both policies at
5 seconds and refusal at 31 seconds against the advertised 30-second limit. This is separate
from automated tests and simulated browser checks, and does not validate odor
reproduction. The application remains an **experimental pre-alpha**. See the
[launch, import, mapping and validation guide](apps/local_demo/README.md), the
[ESP32 guide](hardware/esp32/README.md) and the
[milestone documentation audit and import-size fix](docs/local-explorer-milestone.md).

A [second real example, diphenyl ether](docs/diphenyl-ether-example.md), can be
opened through **Import graph**. It preserves one selected observation and both
source branches with file fingerprints. Its Semantic and Perceptual plans differ
from beta-pinene using the same bindings. In addition to software/browser checks,
the user subsequently gave an [overall positive ESP32 confirmation](docs/diphenyl-ether-example.md#hardware-validation--user-confirmation)
for both policies in the proposed 5-second workflow. Expected command levels
are not physical measurements, and this report does not demonstrate odor reproduction.

### Independent JavaScript reader and file exchange

For use in another Node.js project, pack the [experimental reader SDK](packages/javascript/README.md)
with `npm pack ./packages/javascript --ignore-scripts` and install the local tarball.
Import `inspectBytes` from `@opensmell/graph-reader`, or use the installed
`opensmell-inspect-js file.osmell --copy transfer.osmell` command. CommonJS and
ESM share the same independent limited engine; this package is not published to npm.
It reads experimental Generic ResourceGraph 0.1, not Core or CSV batch bundles.
The [installed exchange walkthrough](docs/javascript-sdk.md) continues into Python planning.


From the repository root, run `node apps/graph_viewer_js/server.cjs` and open
`http://127.0.0.1:8766` (Node.js 22 or later, no package installation). The static
server does not analyze files: the browser independently reads the known graph
profile, separates the source branches and follows known structural references.
Unknown content remains opaque. Download the original-byte `.osmell` copy and
import it into Local Explorer to calculate the unchanged plans in Python.

The [exchange guide](docs/js-python-exchange.md) records tests, actual screenshots,
verified hashes and a 40-second filming outline. Byte identity is distinct from
correct interpretation and from generic JSON reserialization. Both tools are
developed within OpenSmell; this is not third-party certification. Physical LED
confirmation of this new transferred-file workflow remains a separate user step.

## Loading an odor

The simple API returns the odor contained in an OpenSmell document:

```python
import opensmell
odor = opensmell.load("examples/coffee.osmell")
print(odor.id)
```

Access metadata:

```python
print(odor.metadata.labels["en"])
```

Access representations:

```python
representation = odor.representations[0]
print(representation.type)
print(representation.scheme.id)
print(representation.scheme.version)
```

---

## Lossless document loading

Applications such as editors, converters, proxies, or interoperability tools
may need to preserve information they do not understand.
For those applications, OpenSmell provides:

```python
import opensmell
document = opensmell.load_document(
    "examples/coffee.osmell"
)
opensmell.dump(
    document,
    "coffee-copy.osmell"
)
```

`load_document()` returns the complete OpenSmell document model rather than
only its odor.
This allows document-level extension fields to survive the round trip.
The original API remains available:

```python
odor = opensmell.load("examples/coffee.osmell")
```

so existing code does not need to migrate to `Document` unless document-level
preservation is required.

---

## Creating OpenSmell objects

OpenSmell includes builders for common representations.
Example:

```python
from opensmell import builders
semantic = builders.semantic_descriptors(
    "coffee",
    "roasted",
    language="en",
)
chemical = builders.chemical_smiles(
    "CCO"
)
odor = builders.odor(
    representations=[
        semantic,
        chemical,
    ]
)
```

An identifier can be generated automatically for newly created odor objects.
The resulting odor can be serialized:

```python
import opensmell
opensmell.dump(
    odor,
    "example.osmell"
)
```

---

## Validation

OpenSmell currently performs two levels of validation.

### Core validation

The complete document is first required to belong to the strict JSON data
domain and is then validated against the OpenSmell 0.1 JSON Schema.

The reference implementation rejects non-standard JSON numeric values such as
`NaN`, `Infinity`, and `-Infinity`, including non-finite values produced while
parsing numeric input. Serialization likewise rejects values that cannot be
represented as strict JSON.

Schema validation then verifies structural requirements such as:
- OpenSmell version;
- odor identifier;
- representations;
- scheme identifiers and versions;
- metadata structure;
- required JSON types.

### Scheme validation

If OpenSmell recognizes a representation scheme, its data is validated using
the corresponding scheme validator.
Conceptually:

```text
.osmell
   │
   ▼
JSON Schema validation
   │
   ▼
Representation schemes
   │
   ├── known ──────► validate scheme data
   │
   └── unknown ────► preserve opaque data
   │
   ▼
Python objects
```

For registered schemes, OpenSmell also verifies that the representation type
matches the type expected by the scheme.
Unknown schemes are not rejected merely because the implementation does not
recognize them.
Experimental scheme validators may exist without being registered as
normative OpenSmell 0.1 schemes.

---

## Scheme Registry

The Python implementation contains a Scheme Registry.
It maps:

```text
scheme ID + version
```

to scheme-specific validation behavior.
For example:

```text
org.opensmell.semantic.descriptors
                 +
                0.1
                 │
                 ▼
           Scheme Registry
                 │
                 ▼
 semantic descriptor validator
```

This avoids hard-coding every future representation into the core parser.

---

## OdorNet adapter

OpenSmell includes an experimental adapter for importing records from OdorNet.
OdorNet provides molecular structures together with olfactory category labels.
The adapter can convert an OdorNet record into OpenSmell representations.
Conceptually:

```text
OdorNet record
     │
     ├── SMILES
     │      │
     │      ▼
     │  chemical representation
     │
     └── odor annotations
            │
            ▼
       semantic representation
            │
            ▼
        OpenSmell Odor
```

The adapter does not make OdorNet part of the OpenSmell Core specification.
OdorNet is an external source of olfactory information.
The adapter is located at:

```text
src/opensmell/adapters/odornet.py
```

OpenSmell experiments preserve the distinction between positive, negative,
and unresolved OdorNet annotation states rather than assuming that missing
information means absence.

---

## Keller/Vosshall adapter

OpenSmell has also been tested against quantitative human olfactory
measurements from the Keller/Vosshall DREAM Olfaction Prediction Challenge
dataset.
The experimental adapter is located at:

```text
src/opensmell/adapters/keller_vosshall.py
```

This work motivated RFC-0005 and the distinction between:

```text
semantic annotation
        ≠
quantitative perceptual measurement
```

It also preserves the distinction between:

```text
measurement not performed
        ≠
measured value 0
```

The Keller/Vosshall dataset remains an external scientific dataset and is not
part of the OpenSmell source distribution or Core specification.

---

## Provenance experiment

RFC-0003 introduced provenance as an experimental direction. Subsequent
implementation work now uses a structured experimental provenance model that
separates three concerns:

```text
source
  -> where the information came from

record
  -> which source-local record was used

derivation
  -> which import or transformation produced the OpenSmell resource
```

For example, an imported OdorNet resource can identify OdorNet as its source,
the normalized source SMILES as the source-local record identity, and the
adapter operation as the derivation. Keller/Vosshall observations can likewise
identify the source dataset, the original source row, and the importer that
created the OpenSmell observation.

Chemical identity evidence such as a PubChem InChIKey remains separate from
provenance. Matching two resources by exact InChIKey can support cross-dataset
identity without claiming that their semantic annotations, measurements, or
provenance are equivalent.

Structured provenance is implemented experimentally and tested, but it remains
outside OpenSmell 0.1 Core.

---

## PubChem enrichment

OpenSmell contains an optional PubChem enrichment utility.
It can resolve a SMILES structure to chemical identity information such as:

```text
PubChem title
IUPAC name
canonical/connectivity SMILES
InChIKey
```

Conceptually:

```text
SMILES
  │
  ▼
PubChem
  │
  ├── Title
  ├── IUPAC name
  ├── canonical/connectivity SMILES
  └── InChIKey
```

PubChem enrichment is intentionally separate from OpenSmell Core.
OpenSmell does not require PubChem, network access, or any particular external
chemical database to parse an `.osmell` document.

---

## OdorNet dataset enrichment tool

The repository contains a development tool:

```text
tools/enrich_odornet.py
```

It can enrich a local OdorNet dataset with PubChem chemical identity
information.
The tool supports:
- persistent caching;
- interruption and resume;
- duplicate SMILES avoidance;
- request throttling;
- retries for temporary network/server failures;
- periodic checkpoints;
- enriched CSV generation.
Generated datasets and PubChem caches are local development artifacts and are
excluded from Git.
The tool is not part of the OpenSmell Core protocol.

---

## Experimental resource identification

RFC-0006 investigates a resource identification model for future OpenSmell
resource graphs.
The current experimental design distinguishes:

```text
Scheme identifier
OpenSmell Resource ID
External/source identifier
Reference
```

These concepts serve different purposes and should not be conflated.

### Resource IDs

The current experimental candidate uses canonical lowercase UUID strings.
Two generation modes are investigated:

```text
UUIDv4
```

for newly created resources without deterministic source identity, and:

```text
UUIDv5
```

for deterministic imports of resources with stable source identity.
RFC-0006 remains experimental and does not change the unrestricted
non-empty-string `odor.id` rule of OpenSmell 0.1.

### Deterministic source identity

Dataset imports can derive an experimental Resource ID from:

```text
dataset
resource type
source identity
```

Source identity may be atomic:

```json
"113L_038"
```

or composite:

```json
{
  "stimulus": "1001_3.12e-13",
  "target": "111L_001"
}
```

Composite structural keys are deliberately restricted to:

```text
^[a-z][a-z0-9_.-]\*$
```

while values may contain Unicode scalar strings.
This restriction resulted from cross-language interoperability experiments
showing that unconstrained Unicode object-key ordering can produce different
canonical byte sequences in different runtimes.
No implicit Unicode normalization is currently performed.
Therefore canonically equivalent Unicode strings with different code-point
sequences remain distinct source identities.

---

## Identifier interoperability experiments

The experimental identifier implementation is located under:

```text
src/opensmell/experimental/
```

The repository contains Python and JavaScript interoperability tooling.
Golden and torture vectors test:
- deterministic canonical serialization;
- UTF-8 generation octets;
- UUIDv5 generation;
- quotes and backslashes;
- JSON control-character escaping;
- Unicode values;
- CJK text;
- emoji;
- Unicode normalization differences;
- composite identity ordering;
- delimiter-boundary ambiguity;
- invalid surrogate code points.
The current torture-vector suite contains 17 vectors.
Python and JavaScript reproduce identical canonical text, UTF-8 octets, and
UUIDv5 values for all current vectors.
These results are experimental evidence for RFC-0006, not a declaration that
the identification model is final.

---

## Burton 2022 identity experiment

OpenSmell also uses the Burton 2022 dataset distributed through Pyrfume as a
real-world stress test for resource identity, graph structure, physiological
Result data, and ResourceGraph serialization.
This dataset contains physiological mouse olfactory-bulb response data.
It is intentionally **not** treated as human perceptual measurement data.
The experiment distinguishes:

```text
Molecule
   │
   ▼
Stimulus
   │
   ▼
Observation ─────► ObservationTarget
   │
   ▼
Result
```

The deterministic identity experiment generated:

```text
Molecules:          186
Stimuli:            227
Targets:          1,008
Observations:    187,748
------------------------
Total IDs:       189,169
```

with:

```text
Unique generation names: 189,169
Unique Resource IDs:     189,169
Observed name collisions:      0
Observed UUID collisions:      0
```

The materialized experimental ResourceGraph deliberately does not invent a
generic Chemical resource class for the 186 referenced molecule identities.
Its dataset-scale JSON round-trip therefore contains:

```text
Materialized resources:       188,983
Stimulus resources:               227
Observation targets:            1,008
Observations:                  187,748
Result objects:               187,748
Unresolved molecule IDs:          186
Source-less stimuli:                 1
Stimuli without conditions:          2
DeltaF values:                 187,748
Zero DeltaF:                   184,356
Non-zero DeltaF:                 3,392
Compact JSON bytes:         81,220,605
```

The complete graph survived:

```text
ResourceGraph -> JSON -> ResourceGraph
```

with resource order, structural references, unresolved references, Result
schemes, Result data, and DeltaF values preserved. A second serialization was
also stable.
The experiment preserves unresolved source references rather than inventing
missing metadata or silently discarding them.
The Burton dataset remains external to OpenSmell and is excluded from the
source distribution.

---

## Architecture

The current architecture can be summarized as:

```text
External data / research
│
├── OdorNet
├── Keller/Vosshall
├── Burton / Pyrfume
├── UCI Gas Sensor Array Drift
├── OpenPOM
├── chemical databases
├── scientific datasets
└── future models
        │
        ▼
┌──────────────────────────────────────────┐
│                OpenSmell                 │
│                                          │
│  Core 0.1                                │
│  .osmell / JSON Schema                   │
│  models / parser / serializer            │
│  Scheme Registry / validation / builders │
│                                          │
│  Experimental interoperability           │
│  Resource identity                       │
│  Generic ResourceGraph                   │
│  Molecule / Annotation resources         │
│  Structural reference discovery          │
│  Dataset adapters / bridges              │
└──────────────────────────────────────────┘
        │
        ▼
  RenderRequest
        │
        ▼
  RenderingMapper
        │
        ├── SemanticChannelMapper
        └── PerceptualChannelMapper
        │
        ▼
  RenderingPlan
        │
        ▼
DeviceCapabilities / DeviceAdapter
        │
        ▼
Device Protocol JSON 0.1
        │
        ▼
 DeviceTransport
        │
        ├── MemoryDeviceTransport
        └── SerialDeviceTransport
                    │
                    ▼
              physical device
```

The experimental resource architecture separates resource identity, graph
transport, structural references, and scheme-defined interpretation. The
rendering architecture separately converts selected graph information into a
device-specific plan.

OpenSmell does not assume that a semantic descriptor, molecule, annotation, or
other resource corresponds directly to a physical device channel. Mapping is
explicitly device- or application-specific.

The rendering and device layers are experimental and are not part of OpenSmell
0.1 Core. Current serial work validates software interoperability and physical
actuation paths; it does not demonstrate faithful odor reproduction.

---

## Project structure

```text
OpenSmell/
├── .github/workflows/tests.yml
├── apps/local_demo/       # Local Explorer and its launch/validation guide
├── packages/javascript/ # Locally packable limited reader SDK (CJS/ESM/CLI)
├── apps/graph_viewer_js/  # Browser consumer of the JavaScript reader SDK
├── docs/
│   ├── images/            # Official logos
│   └── local-explorer-milestone.md
├── examples/
│   ├── *.osmell
│   ├── geraniol.osmell
│   ├── generate_geraniol_osmell.py
│   ├── geraniol_esp32_render.py
│   ├── *_conformance_vectors.json
│   ├── *_interop_vectors.json
│   └── rendering / OdorNet demonstrations
├── rfcs/
│   ├── RFC-0001.md ... RFC-0008.md
│   ├── RFC-0009.md   # Molecule Resource Type
│   ├── RFC-0010.md   # Generic Annotation Resource
│   ├── RFC-0011.md   # Structural Reference Discovery
│   ├── RFC-0012.md   # Rendering and Device Interoperability Architecture
│   └── RFC-0013.md   # Multi-Source and Multi-Mapper Interoperability
├── schema/
│   ├── opensmell-0.1.schema.json
│   ├── experimental-resource-graph-0.1.schema.json
│   ├── experimental-generic-resource-graph-0.1.schema.json
│   ├── experimental-molecule-0.1.schema.json
│   └── experimental-annotation-0.1.schema.json
├── spec/opensmell-0.1.md
├── src/opensmell/
│   ├── adapters/
│   ├── enrichment/
│   ├── experimental/
│   │   ├── identifiers.py
│   │   ├── graph.py / graph_serialization.py
│   │   ├── generic_graph.py
│   │   ├── molecule.py / annotation.py
│   │   ├── reference_discovery.py
│   │   ├── odor_graph_bridge.py
│   │   ├── odornet_enriched_adapter.py
│   │   ├── rendering.py
│   │   ├── semantic_channel_mapper.py
│   │   ├── perceptual_channel_mapper.py
│   │   ├── provenance.py
│   │   ├── device_capabilities.py
│   │   ├── device_adapter.py
│   │   ├── render_pipeline.py
│   │   ├── device_protocol.py
│   │   ├── device_transport.py
│   │   ├── protocol_device_adapter.py
│   │   ├── serial_device_transport.py
│   │   └── simulated_diffuser.py
│   ├── schemas/
│   ├── schemes/
│   ├── builders.py
│   ├── models.py
│   ├── parser.py
│   ├── serializer.py
│   └── validation.py
├── hardware/
│   └── esp32/
│       ├── README.md
│       ├── esp32_physical_render.py
│       └── opensmell_device_protocol_0_1/
│           └── opensmell_device_protocol_0_1.ino
├── tests/
├── tools/
├── LICENSE
├── pyproject.toml
└── README.md
```

Some experimental tools and adapters operate on external scientific datasets.
Those datasets are not part of the OpenSmell source distribution and are
excluded from Git where required.

---

## Running tests

Install development dependencies and run:

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

Serial support is optional for normal OpenSmell users:

```bash
python -m pip install -e ".[serial]"
```

The JavaScript/Python exchange passed **1,931 Python tests**, including **167
targeted tests**, **33 new JavaScript reader tests**, **8 existing JavaScript
import tests**, and the CI interoperability commands. The
[exchange record](docs/js-python-exchange.md#verification-actually-performed)
separates independent data interpretation, byte preservation, real-browser
checks and the untested physical transfer workflow.

Previously, the second real Local Explorer example passed **1,927 Python tests**, including
**163 targeted tests**, plus **8 JavaScript import tests** and the existing
CI interoperability checks. Its [verification record](docs/diphenyl-ether-example.md#verification-and-its-limits)
distinguishes historical software/browser checks from the subsequent physical
confirmation supplied by the user. The documentation-only confirmation update
did not rerun the unchanged suites locally.

Previously, the Local Explorer import-size fix passed **1,909 Python tests**, including
**138 targeted tests**, plus **8 JavaScript import tests** and the remaining
CI interoperability checks. The [verification record](docs/local-explorer-milestone.md#import-size-fix-and-verification)
separates this run from the earlier implementation's 1,890 tests and the
documentation-only audit. The [application guide](apps/local_demo/README.md)
lists focused verification commands.
Exact counts are not treated as a stable project property because the suite grows
as experimental interoperability work is added.

The audited suite includes rendering-pipeline regression tests, the
multi-source (-)-beta-pinene interoperability fixture, and structured provenance
tests. Physical ESP32 validation is intentionally manual and is not part of the
normal automated test suite.

The suite covers Core and experimental behavior, including parsing,
serialization, builders, JSON Schema consistency, known and unknown schemes,
extension preservation, lossless document round trips, dataset adapters,
deterministic resource identity, ResourceGraph serialization, portable
conformance vectors, Python/JavaScript interoperability, Molecule and Annotation
resources, structural reference discovery, semantic and perceptual rendering
mappers, the structural `RenderingMapper` contract, device capabilities, device
adapters, structured experimental provenance, the experimental JSON device
protocol, transport boundaries, and serial protocol integration.

GitHub Actions runs the Python suite against Python 3.10, 3.11, 3.12, and 3.13.
Cross-language interoperability checks use Node.js where applicable.

Some dataset-scale experiments are development tools rather than normal unit
tests because the underlying external datasets are not distributed with
OpenSmell.

Three complete experimental RFC-0007 ResourceGraph JSON round trips have
succeeded:

```text
UCI Gas Sensor Array Drift
  resources:          14,144
  JSON bytes:     61,600,816
Keller/Vosshall
  resources:          56,015
  JSON bytes:     47,993,421
Burton 2022
  resources:         188,983
  JSON bytes:     81,220,605
```

Combined:

```text
Materialized resources: 259,142
Compact JSON bytes:     190,814,842
```

These experiments cover electronic olfaction, human psychophysics, and
biological physiology. Additional RFC-0008 experiments validate extensible
resource types, unknown-resource preservation, Molecule and Annotation
resources, and structural reference discovery.

---

## Physical ESP32 prototype

OpenSmell now includes an experimental physical endpoint validation using an
ESP32 and an LED as an observable stand-in actuator.

The generic hardware validation can be run with:

```powershell
python hardware\esp32\esp32_physical_render.py --port COM8
```

Replace `COM8` with the serial port assigned to the ESP32.

The firmware is located at:

```text
hardware/esp32/opensmell_device_protocol_0_1/
    opensmell_device_protocol_0_1.ino
```

The tested prototype exposes Device Protocol 0.1 over newline-delimited UTF-8
JSON at 115200 baud. It advertises device ID `opensmell-esp32-led-3ch-001`,
channels `0`, `1`, and `2`, normalized intensity `0.0` through `1.0` per
channel, and rendering durations from `0.1` through `30.0` seconds.

The three channels have been exercised simultaneously. The same physical
endpoint has also accepted plans produced through both the semantic and
perceptual mapping paths. These experiments validate multi-channel control and
the software/device boundary; they do not demonstrate physical odor
reproduction.

A valid render request is acknowledged without blocking for the complete
rendering duration, after which timed actuator execution continues
independently. The physical device validates channel, intensity, and duration
independently of client-side checks.

The current ESP32 firmware also bounds each newline-delimited serial message to
`1024` bytes. Oversized frames are discarded through their terminating newline
and rejected with `message_too_large`, allowing the following frame to be
processed normally. This limit is specific to the experimental ESP32 prototype
and is **not** a universal Device Protocol 0.1 limit.

Oversized-frame rejection and subsequent frame resynchronization have been
validated on the physical ESP32.

A longer demonstration uses the committed Geraniol example:

```powershell
python examples\geraniol_esp32_render.py --port COM8
```

The demonstrated path is:

```text
geraniol.osmell
    -> Core OpenSmell Odor
    -> ResourceGraph
    -> SemanticChannelMapper
    -> RenderingPlan
    -> Device Protocol 0.1
    -> SerialDeviceTransport
    -> ESP32
    -> LED
```

For this demonstration only, application policy maps:

```text
floral -> channel 0
```

This mapping is not a universal OpenSmell channel meaning. The LED validates
the software-to-hardware control path; it does **not** reproduce Geraniol or
any other physical odor.

A second, multi-source demonstration uses (-)-beta-pinene. It preserves an
OdorNet categorical annotation branch and a Keller/Vosshall quantitative
observation branch as distinct scientific information linked through exact
chemical identity evidence. A semantic mapper and a perceptual mapper can then
independently produce RenderingPlans for the same three-channel ESP32 endpoint.
The demonstration does not assert that OdorNet descriptors are equivalent to
Keller/Vosshall measurements, or that either plan reproduces (-)-beta-pinene.

See `hardware/esp32/README.md`, RFC-0012, and RFC-0013 for the prototype
boundaries, validation evidence, and remaining open questions.

---

## Relationship with existing work

OpenSmell does not assume that digital olfaction begins with this project.
Existing research, standards, datasets, models, and olfactory interfaces
already address important parts of the problem.
Relevant work includes:

### MPEG-V / ISO/IEC 23005

MPEG-V defines representations and control mechanisms for sensory effects,
including olfactory effects.
OpenSmell should investigate interoperability with MPEG-V rather than
duplicate existing standardization work.

### OWidgets

OWidgets explored device-independent olfactory experience design and
communication with scent-delivery devices.
Its work on mapping, scheduling, and uniform device interfaces is relevant
prior art for OpenSmell.

### OpenPOM

OpenPOM provides open-source machine-learning tools related to perceptual odor
mapping.
Future OpenSmell representations could potentially transport outputs from
models of this kind.

### OdorNet

OdorNet provides molecular olfactory labels and datasets.
OpenSmell currently includes an experimental adapter for converting OdorNet
records into OpenSmell representations.
OdorNet remains an external data source rather than part of the OpenSmell
specification.

### Keller/Vosshall

The Keller/Vosshall DREAM Olfaction Prediction Challenge dataset contains
quantitative human olfactory measurements.
OpenSmell uses this dataset experimentally to test the distinction between
categorical semantic information and quantitative perceptual measurements.
The dataset remains external to OpenSmell.

### Pyrfume / Burton 2022

Pyrfume provides structured olfactory datasets.
The Burton 2022 archive is used experimentally to investigate molecules,
stimuli, biological observations, source identifiers, and deterministic
resource identity.
The physiological DeltaF responses in this dataset are not treated as human
perceptual measurements.

### D2Smell

D2Smell is ongoing research into the digitization and remote reproduction of
smell.
Future results from projects such as D2Smell may help define useful perceptual
or renderable representations.

### Scentree

Scentree is an open-source olfactory display project and represents the type
of hardware that could eventually be explored through an OpenSmell device
adapter.
OpenSmell's objective is therefore **interoperability**, not claiming
invention of digital smell transmission.

---

## RFCs

Significant architectural decisions are documented and explored through RFCs.
Current RFCs:

```text
RFC-0001  OpenSmell Vision and Scope
RFC-0002  Odor Representation Model
RFC-0003  Representation Provenance
RFC-0004  Semantic Annotation Model
RFC-0005  Quantitative Perceptual Measurement Model
RFC-0006  Resource Identification and Deterministic Source Identity
RFC-0007  Stimulus and Observation Resource Model
RFC-0008  Generic Resource Graph and Extensible Resource Types
RFC-0009  Molecule Resource Type
RFC-0010  Generic Annotation Resource
RFC-0011  Structural Reference Discovery and Graph Navigation
RFC-0012  Experimental Rendering and Device Interoperability Architecture
RFC-0013  Multi-Source and Multi-Mapper Interoperability
RFC-0014  Local Simulated Execution Lifecycle
RFC-0015  Offline Planning Profiles and Artifacts
RFC-0016  Recoverable Core source in graph projections
RFC-0017  Selected-record CSV import context
```

RFCs allow experimental concepts to be investigated without prematurely
making them part of the OpenSmell Core specification.

RFC-0003 investigates provenance without making provenance a normative Core
0.1 field. RFC-0004 preserves present, absent, and unknown semantic annotation
states. RFC-0005 investigates quantitative perceptual measurements. RFC-0006
investigates deterministic resource identity and cross-language generation.
RFC-0007 introduced Stimulus/Observation resources and the first experimental
ResourceGraph. RFC-0008 generalizes that graph so unknown future resource types
can be preserved. RFC-0009 adds an experimental Molecule resource. RFC-0010
adds a generic Annotation resource. RFC-0011 adds registered structural
reference discovery and graph navigation without scanning arbitrary opaque
JSON. RFC-0012 documents the experimental rendering, device, protocol, and
transport architecture and records the physical ESP32/LED validation without
making those layers part of Core 0.1. RFC-0013 documents the multi-source and
multi-mapper experiment, including the separation of shared chemical identity
from semantic or measurement equivalence.

All of these RFCs remain experimental Draft work unless explicitly incorporated
into a future OpenSmell specification. Experimental RFCs do not automatically
modify OpenSmell 0.1 Core.

---

## Roadmap

See the [current development status and short backlog](docs/development-status.md)
for bounded maintenance priorities and verification evidence. The
[autonomous maintenance runbook](docs/autonomous-development.md) describes
continuity, publication and unattended-work limits.

### Current product milestone — usable developer kit

[Analyze supplied quantitative observations with the installed Node SDK](docs/node-trial-analysis.md),
using explicit trial associations and Node software receipts. Existing0.1 analysis
artifacts retain originals and can be independently revalidated by Python.

[Start an editable Scent workspace from the installed Node package](docs/node-scent-workspace.md),
then passively prepare and separately run the supplied software simulator.
No repository fixtures or Python are required in that path.

[Share a revalidated trial analysis as standalone HTML](docs/analysis-html.md),
with exact original-source download and distinct software receipt/observation
states. Recipients need only a browser to read the view.

The installed [Node Scent source entry](docs/node-scent-experiments.md#import-caller-xml-with-node-passive)
now imports explicit raw untimed XML/declarations into retained graphs, then
prepares ordinary dossiers and software trials without Python in that path.
Original sources survive independent Python reconstruction; policies remain
explicit and source-bound. No physical or olfactory result is implied.

The optional source kit now links [Node-prepared Scent comparisons to the actual
native dry-load software sketch](examples/developer_kit/NATIVE_SCENT.md), with
separate mock PWM/deadline traces and no physical execution.


The [independent Node Scent experiment consumer](docs/node-scent-experiments.md)
loads moved retained Scent dossiers, revalidates XML/projection/literal policies,
and produces its own software receipts without Python in the consumer.


The optional ESP32 source kit can [prepare a movable manual trial packet](examples/developer_kit/BOARD_BUILD.md#prepare-a-movable-manual-trial-packet-without-running-the-board)
from compiled board artifacts and an SDK plan, with exact bytes, declared duties
and an unfilled operator record. It does not flash or run a board.

The active direction covers the installed SDK/CLI, interoperable data, reusable
adapters and a reproducible ESP32 bench. Local Explorer remains a demo client.
See [the deliverables and exit criteria](docs/development-status.md#active-direction--developer-kit-and-concrete-prototype-2026-11-10).

The [standalone Node scientific consumer](docs/node-sensor-predictions.md) uses
the retained sensor baseline model without Python or scikit-learn in the
consumer, preserving sources and comparing predictions across implementations.

The [explicit numeric/trial association](docs/numeric-trial-analysis.md) links a
retained numeric Observation to an existing trial through caller-selected IDs,
preserving acquired values and execution states separately in a movable bundle.

The [explicit numeric sample bridge](docs/lsl-numeric-observations.md) turns a
retained capture and caller-owned selection policy into an SDK graph, moved CSV
and recoverable exact source. Numeric values remain separate from odor ratings.

The optional [numeric LSL capture](docs/lsl-numeric.md) records an explicitly
selected numeric stream with raw timestamps and complete metadata, then exports
a moved record without LSL. Its independent software fixture demonstrates the
path without claiming synchronized clocks, calibrated sensors or odor outcomes.

The optional [scientific sensor baseline](docs/sensor-baseline.md) consumes
explicit retained train/test graph+CSV pairs through scikit-learn, fits only on
training data and retains sources, model parameters, predictions and historical
class metrics for moved reanalysis. It adds no SDK dependency or odor prediction.

The installed [selected sensor import](docs/sensor-import.md) accepts explicit
UCI270 batch lines, preserves selected source bytes and a complete-input
fingerprint, and exchanges the graph with the independent Node reader. Sensor
features stay separate from odor ratings, inferred chemistry and actuator plans;
whole unselected source files are not embedded or recoverable. The installed
`sensor-feature-table` view then exports original feature tokens and provenance
for external CSV analysis without guessing feature units or changing generic
opaque-scheme inspection.

The [quantitative comparison](docs/quantitative-comparison.md) composes explicit
Core selections from different supplied observations into one source-retaining
graph for normal installed planning/dossiers and Python/Node software execution.
The kit entry `try_kit.py --comparison` retains an editable reference workspace;
explicit `--simulate` adds both software receipts and passive historical analysis.

The installed [Node quantitative dossier consumer](docs/javascript-experiment.md)
checks moved Python-prepared Core quantitative dossiers and runs them through an
explicit software client without Python in the Node consumer, retaining trial IDs
and original bytes and halting the tail on Stop/refusal/uncertainty.

The installed [Node quantitative planner](docs/javascript-planning.md) compiles
one explicit Core perceptual selection to normal offline-plan bytes without
Python, preserving original source/provenance and checked by Python's existing
frame/lifecycle boundary before separately chosen software execution.

The installed [`prepare-keller-reference` entry](docs/installed-keller-reference.md)
prepares a caller-supplied exact pinned scientific workbook into selected CSV and
source provenance, then reuses the cohort/table/explicit-plan commands. It does
not download the source, evaluate formulas or choose a device.

The installed [`export-observation-core` entry](docs/observation-core.md) selects
one supplied observation result into Core with a caller-owned odor ID and exact
recoverable graph context, then reuses the quantitative planning path.

The installed [`plan-core` quantitative path](docs/core-perceptual-planning.md)
selects one perceptual representation under an explicit unit/scale/normalization
policy, preserving exact Core bytes without inventing a measured observation.

The installed [`analyze-experiment` entry](docs/trial-analysis.md) joins explicit
caller observation IDs to Python or Node trial receipts and exports loss-preserving JSON/CSV for
external analysis. Execution completion never creates a measurement.

The installed [`run-experiment` entry](docs/run-experiment.md) consumes one verified
prepared dossier in caller order, with explicit software transport selection and
retained trial IDs/receipts. It also exposes a transport-neutral SDK entry.

The [transport-neutral sequence SDK](docs/transport-sequences.md) runs explicit
offline plans with a caller-owned transport factory. Its installed manual serial
entry reuses the same bounded lifecycle runner; software/owned-PTY proofs are
separate from physical validation.

The optional [native source kit](examples/developer_kit/NATIVE_BENCH.md) can
compile the actual dry-load sketch from an extracted archive using a supplied
local C++ compiler, then use the installed SDK. Pinned dependency headers/license
are included explicitly; build never launches an endpoint or accesses hardware.

The [quantitative native recipe](examples/developer_kit/NATIVE_QUANTITATIVE.md)
joins an explicit CH0 Core policy and moved dossier to the installed Node CLI/API
against that compiled sketch. Software completion, Stop, unarmed refusal and link
loss remain separate from its deterministic mock PWM trace and physical results.

The [extracted ESP32 build entry](examples/developer_kit/BOARD_BUILD.md) separately
compiles the explicit dry-load target using a supplied PlatformIO frontend and
retains source/binary hashes and logs for a future manual record, without upload.

The [first Windows PowerShell path](examples/developer_kit/WINDOWS_NATIVE.md)
uses the same kit with an explicit local MinGW compiler and a native `.exe`.
It keeps compilation separate from installed SDK trials and physical hardware.

For concrete electrical preparation beyond the LED reference, the
[opt-in dry resistive-load bench](hardware/esp32/DRY_LOAD.md) supplies a proposed
5 V MOSFET/resistor BOM, wiring and a distinct five-second firmware target with
manual enable. Compilation/native SDK proofs are separate from its **NOT RUN**
physical evidence record; no actuator/odor compatibility is claimed.

For a minimal path with only the installed wheel and normal dependencies, start
with the [wheel-only software workspace](docs/wheel-starter.md):

```sh
opensmell init-workspace my-first-workspace
```

This creates declared synthetic data, an explicit software mapping profile and
an English walkthrough, without launching a device. The installed
`opensmell simulate-device` endpoint is selected separately through normal
software execution commands. No checkout examples, Node or optional scientific
runtime is needed; no physical output is claimed.

For quantitative CSV data, the [installed quantitative workspace](docs/quantitative-starter.md)
adds a complete synthetic selection/cohort/table/per-trial dossier walkthrough:

```sh
opensmell init-quantitative-workspace my-quantitative-workspace
```

Follow its generated English README to prepare distinct explicit policies, then
separately choose installed simulator completion, Stop and uncertain link closure.
Initialization only copies declared synthetic inputs; missing ratings, zero,
refused rows and provenance remain distinct. No checkout fixtures or Node needed.

With the current checkout installed (`python -m pip install .`):

```sh
opensmell validate examples/geraniol.osmell examples/multisource_beta_pinene.osmell
opensmell inspect examples/multisource_beta_pinene.osmell --json
```

The installed commands also work outside the checkout on your own files;
`python -m opensmell` is an equivalent entry point. They report structure,
unknown contracts, supplied provenance and unresolved known references without
connecting a device. `opensmell plan` additionally generates semantic or perceptual
plans from explicit mapping/capability profiles. See the complete examples in the
[CLI installation and scripting guide](docs/cli.md).
This feature is on development main, not a newly published PyPI release.

A [portable local trial kit](docs/developer-kit.md) packages the Python wheel,
JavaScript tarball, declared synthetic data, explicit profile and Node endpoint.
`python -m tools.build_developer_kit --output dist/opensmell-developer-kit.zip`
builds it without a tag or release. Extract and follow `START_HERE.md` to run the
installed CSV → graph → JavaScript transfer → Python plan → software observations
path outside this repository. Successful interoperability CI retains the same ZIP
as an experimental artifact; the default kit does not bundle Python third-party dependencies.
An optional [clean offline target](docs/offline-kit.md) includes pinned wheels,
source/license context and an installer for CPython3.12/Linux x86_64, verified
without inherited Python packages or an external network interface.
The kit also accepts [caller-owned CSV cohorts](docs/caller-cohort-trial.md),
source declarations, selected rows and explicit profiles. Custom mode generates
passive plans with per-record refusals; software trials require `--simulate`.
The same kit entry also accepts [caller-owned graphs](docs/caller-graph-trial.md)
with explicit resource/profile selection, retaining original-byte snapshots,
limited JS inspection and plans/refusals before any optional software trial.

The installed [offline frame exporter](docs/protocol-frame-export.md) converts
an explicit plan artifact to Device Protocol 0.1 line data after target-capability
checks. A fresh-wheel proof feeds those exact bytes to the actual-sketch native
ESP32 LED harness. No transport opens and no physical execution is inferred.

The installed [native replay entry](docs/native-frame-replay.md) also accepts a
developer-owned export and an explicitly selected trusted native harness, then
retains request/reply and fake-output observations in a new transcript. It never
chooses a serial device or establishes physical execution.

The installed [selected perceptual importer](docs/perceptual-csv-import.md),
`opensmell import-keller`, consumes a declared prepared Keller/Vosshall-shaped CSV
observation. It preserves subjective rating units/scale, missing versus zero,
stimulus dilution, source-local subject and source/license/preparation context,
with a separate categorical Result. The kit includes a clearly synthetic example;
fresh installed Python/JavaScript and actual-sketch native trials connect two
distinct observations to passive plans and fake-output transcripts. No external
corpus or physical outcome is established by that synthetic trial.
The same installed entry also has a pinned publisher-source preparation trial:
one usable plan and two retained planning refusals. Its extraction, attribution
and unresolved familiarity-scale limitation are documented in that guide;
external dataset bytes are not bundled.

The installed [observation-table export](docs/observation-analysis.md) also
projects perceptual measurements for optional Pandas analysis, retaining exact
source/context, scales/units, separate categorical payloads and explicit partial
coverage. No imputation, normalization or device action occurs.

The opt-in [firmware lifecycle experiment](docs/firmware-lifecycle.md) connects
both installed clients to the actual compiled LED sketch: correlated completion,
Stop and lost-link uncertainty, with fake-output/refusal/restart evidence. Its
separate ESP32 build target preserves the default acceptance-only firmware.
Native software observations and cross-compilation do not establish physical
LED/actuator compatibility; the new manual board bench remains NOT RUN.

The installed [explicit Core planning entry](docs/core-planning.md),
`opensmell plan-core`, maps one selected Core semantic representation using a
supplied profile, including files without chemical data. Exact Core bytes and
unknown representations remain retained; normal export/send preflight rejects
an altered intermediate projection. Planning remains passive.

An [optional Lab Streaming Layer example](docs/lsl-markers.md) connects the
installed SDK's software lifecycle snapshots to a separate real pylsl receiver.
Caller trial IDs and completion/Stop/refusal/uncertainty remain distinct. Its
markers and timestamps describe software callbacks, never physical odor onset.

The installed [trial-table preparation](docs/experiment-table.md),
`opensmell prepare-experiment`, compiles caller-selected resources and durations
from CSV into a portable passive dossier. Exact inputs, ordered row annotations
and normal offline plans are retained; invalid rows refuse the whole preparation.
Execution remains a separate explicit choice through the existing software entry.

The installed [bounded sequence entry](docs/software-sequence.md),
`opensmell run-sequence`, runs explicit plans in order with per-step provenance
and receipts. The SDK advances only after correlated completion and aborts later
steps on refusal, Stop or uncertainty. Python, independent Node and the actual
native sketch are software proofs; no physical sequence or odor result is claimed.

The installed [adapter-author trial](docs/lifecycle-trial.md),
`opensmell lifecycle-trial`, accepts an explicit offline plan, trusted software
command and expected identity, and checkpoints the complete completion/Stop/
uncertainty walkthrough. The same normal entry works with the native sketch and
both reference endpoints outside the checkout; no client editing is needed.

The installed [reference-graph export](docs/reference-graph.md) opens known
structural relationships in NetworkX via GraphML, preserving exact source bytes,
parallel references, missing targets and opaque resources. It is passive and
partial; graph reachability is not chemical equivalence or odor evidence.

The optional [RDKit molecular workflow](docs/rdkit-molecule.md) consumes one
explicitly selected declared SMILES through the installed SDK, preserves the
original graph, and produces a re-readable SDF with separate computed results.
Chemical parsing and canonicalization remain RDKit interpretations, not odor
predictions or a promotion of the opaque Molecule contract.

The [linked scientific trial](docs/scientific-plan-trial.md) additionally verifies
the explicit observation/stimulus/molecule link and retains a separate passive
SDK plan with exact source/profile snapshots. Chemical calculations never choose
channels; mismatched links are refused before export.

### OpenSmell 0.1 foundation

Completed:
- [x] `.osmell` JSON representation and Core JSON Schema
- [x] Python data models, parser, serializer, builders, and validation
- [x] representation Scheme Registry and built-in schemes
- [x] unknown scheme support and extension preservation
- [x] lossless Document model
- [x] OpenSmell 0.1 specification
- [x] Python packaging and multi-version CI
- [x] RFC process
- [x] OdorNet, Keller/Vosshall, and PubChem experiments

### Interoperability research completed or in progress

- [x] semantic annotation model and OdorNet annotation round trip
- [x] quantitative perceptual measurement model and Keller/Vosshall round trip
- [x] deterministic resource identity and Python/JavaScript identifier tests
- [x] RFC-0007 Stimulus/Observation ResourceGraph experiments
- [x] dataset-scale UCI, Keller/Vosshall, and Burton graph round trips
- [x] RFC-0007 structural schema and portable conformance vectors
- [x] Python/JavaScript ResourceGraph interoperability
- [x] RFC-0008 Generic ResourceGraph and ResourceTypeRegistry
- [x] unknown future resource preservation
- [x] RFC-0008 generic graph schema and portable conformance vectors
- [x] RFC-0009 Molecule resource, schema, conformance, and real-data validation
- [x] RFC-0010 Annotation resource, schema, conformance, and real-data validation
- [x] RFC-0011 structural reference discovery and cross-language vectors
- [x] Core Odor to ResourceGraph bridge experiment
- [x] enriched OdorNet ResourceGraph adapter
- [x] rendering request / plan model
- [x] semantic channel mapper
- [x] perceptual channel mapper and structural `RenderingMapper` contract
- [x] device capability and adapter boundaries
- [x] simulated and multi-device rendering experiments
- [x] experimental JSON device protocol 0.1
- [x] protocol-backed device adapter
- [x] transport abstraction and in-memory transport
- [x] optional serial transport using PySerial
- [x] serial protocol integration without physical hardware
- [x] physical three-channel ESP32/LED validation of the serial/device control path
- [x] Geraniol `.osmell` to ResourceGraph to mapper to ESP32/LED demonstration
- [x] structured scientific provenance for OdorNet and Keller/Vosshall resources
- [x] deterministic multi-source (-)-beta-pinene graph and cross-language verification
- [x] semantic and perceptual multi-mapper rendering to the same ESP32 endpoint
- [x] document multi-source and multi-mapper interoperability through RFC-0013

### Reproducible execution experiment

Run `python -m apps.local_demo --simulate` to try a five-second plan, device-reported
completion and correlated Stop without physical hardware. See the
[Local Explorer walkthrough](apps/local_demo/README.md#try-execution-and-stop-without-hardware).
The lifecycle profile is experimental (available in the installed SDK); physical
ESP32 support is not implied. The separately selected firmware-source experiment
above is software-tested and does not change the default Device Protocol0.1.

A second implementation runs in a separate Node.js process:
`python -m apps.local_demo --simulate-node`. The [adapter starter and live
reference checker](examples/lifecycle_adapter/README.md) show how to implement a
software endpoint and inspect completion/Stop/lost-link exchanges.

Bring your own trusted software endpoint into that same UI with
`python -m apps.local_demo --software-device-id YOUR_DEVICE_ID --software-command EXECUTABLE ARGUMENTS`.
The [custom adapter walkthrough](apps/local_demo/README.md#connect-your-own-software-adapter)
shows explicit startup, identity/capability checks, five-second completion, Stop
and evidence export. This software-only mode is not a sandbox or physical certification.

Local Explorer also offers **View evidence** and **Download evidence JSON** for
the latest send: source/provenance, mapping, plan, observed exchanges and last
execution state. Export before another send or server shutdown. These are client
records, not measured olfactory results. See the [evidence guide](apps/local_demo/README.md#inspect-and-export-one-execution).

### Recover an experiment from its complete analysis

Use `opensmell restore-analysis received-analysis.json --output-directory restored`
to recover exact original dossier/source/plan/receipt bytes and recompute the
analysis without the original paths. The [passive recovery guide](docs/analysis-restore.md)
covers ordinary and per-trial dossiers, incomplete receipts and refusal when
original plans are missing. Restoration never replays a command or creates data.

### Analyze a retained Scent comparison with supplied observations

The [persistent workspace recipe](docs/scent-workspace.md) retains five explicit
source/policy/Observation/binding inputs, keeps software execution separate, and
uses installed analyze-experiment for moved passive reanalysis. Unknown receipt
states, zero and missing/null units stay visible; no measurement is generated.

### Run a retained Scent policy comparison

Use `opensmell export-scent-plan` to connect a prepared Scent policy to the existing
frame, sequence and experiment dossier entries. The [comparison recipe](docs/scent-comparison.md)
retains two explicit policies on one source and verifies A/B/A software receipts
with the Python/Node reference endpoints. No measurement or odor result is inferred.

### Plan an explicitly configured Scent application

The installed [Scent planning bridge](docs/scent-planning.md) retains an imported
source and a literal application policy, with explicit effect/URI/source binding
and capability checks. Use `opensmell prepare-scent-plan`; included Python/Node
examples demonstrate separately observed software completion. No source intensity,
timing or chemical/perceptual equivalence is inferred.

### Import a retained MPEG-V2010 Scent description

The installed [bounded Scent importer](docs/mpegv-scent.md) selects explicit flat,
untimed2010 effects and retains exact XML/provenance for Python/Node opaque
exchange and moved recovery. Use `opensmell import-mpegv-scent`; no vocabulary,
chemical identity, timing conversion, actuator mapping or full conformance is
inferred. The source subset is independently exercised against public ISO XSDs.

### Try a complete authored mixture workspace

Use `opensmell init-mixture-workspace inputs`, then
`opensmell prepare-mixture-workspace inputs --output-directory prepared`.
The [installed starter](docs/mixture-workspace.md) includes wholly authored sources,
explicit choices, exact recovery and an editable persistent result. The extracted
kit exposes the same path via `try_kit.py --mixture`, with separate optional Node
opaque transfer. No measurements, chemical identities or device actions are inferred.

### Associate a declared mixture with an Observation

The installed [association workflow](docs/mixture-observations.md) retains an
explicit mixture and original Observation graph, adding a separate declared edge
without rewriting stimulus or results. Use `opensmell associate-mixture`; copied
Node bytes can be revalidated and both originals recovered after moving the file.
The relation is caller-declared, never evidence of presentation or measurement.

### Author an explicit mixture

The installed [experimental mass-parts composition](docs/mixtures.md) retains
2..8 supplied Core sources intact, with caller-declared relative mass parts,
whole-document revalidation and exact component recovery after Python/Node
opaque exchange. Use `opensmell compose-mixture`; no odor or device mapping is
inferred. The scheme remains unregistered and RFC-0019 remains Draft.

### Next investigations

- [x] validate the current serial/device path on physical ESP32 hardware
- [x] document rendering and device interoperability through RFC-0012
- [x] create portable Device Protocol 0.1 conformance artifacts
- [x] extend CI across the existing independent JavaScript verifiers
- [x] investigate provenance integration with resource graphs
- [ ] define resource type namespace/version governance
- [ ] investigate streaming or partial loading for large ResourceGraphs
- [ ] investigate normative serialization and canonicalization requirements
- [ ] investigate mixture and renderable representations
- [ ] investigate MPEG-V interoperability
- [x] add installed CLI validation/inspection for Core and generic ResourceGraphs
- [x] generate offline semantic/perceptual plans with explicit profiles through CLI/SDK
- [ ] extend installed workflow with data import/Core bridging and reusable lifecycle adapters
- [ ] publish project documentation through opensmell.org
- [ ] define the OpenSmell 0.2 roadmap

The roadmap is intentionally incremental. New concepts should demonstrate a
real interoperability need through experiments and real data before being
incorporated into OpenSmell Core.

---

## What OpenSmell is not

OpenSmell is currently **not**:
- a physical smell generator;
- an electronic nose;
- a chemical analysis platform;
- an odor prediction model;
- a finished networking protocol;
- a replacement for MPEG-V;
- a standardized set of universal odor primaries;
- a universal database of odor molecules;
- a claim that arbitrary smells can currently be perfectly digitized and
  reproduced.
OpenSmell is an experimental interoperability framework intended to connect
technologies that address parts of those problems.

---

## Current status

OpenSmell is currently in **pre-alpha experimental development**.

The first public development release is:

```text
v0.1.0
```

Development on `main` has progressed substantially beyond that release. The
current repository contains experimental work through RFC-0013, including the
Generic ResourceGraph, Molecule and Annotation resources, structural reference
discovery, dataset bridges, structured scientific provenance, rendering plans,
the structural `RenderingMapper` contract, semantic and perceptual mappers,
device capabilities, device adapters, an experimental JSON device protocol,
transport-independent protocol adapters, and optional serial transport.

Local Explorer adds an English local interface for data exploration, preview
and explicit ESP32 control without changing the SDK or firmware. The
[second real example](docs/diphenyl-ether-example.md) adds diphenyl ether using
the same import and policies. Verification passed **1,927 Python tests**,
including 163 targeted tests, plus 8 JavaScript import tests and the existing
CI interoperability checks. Those implementation results are historical for the
documentation-only update recording the user's subsequent overall positive
ESP32 confirmation for both policies in the proposed 5-second workflow.
The [earlier milestone record](docs/local-explorer-milestone.md) retains the
historical software results, user-confirmed beta-pinene physical checks and
documentation-audit checks.

Dataset-scale ResourceGraph experiments span human psychophysics, biological
physiology, and electronic olfaction.

The format and APIs may still change before a stable `1.0` specification. Do
not rely on the current experimental graph, rendering, device, or protocol APIs
for production systems.

The physical device-boundary milestone now uses a three-channel ESP32 with LED
stand-in actuators. The experiments validated serial communication, device
discovery and capabilities, plan delivery, device-side validation, timed
physical output, and simultaneous multi-channel control. The Geraniol example
still exercises the Core-to-semantic-mapper path.

The later (-)-beta-pinene experiment adds a heterogeneous multi-source graph,
structured provenance, exact cross-dataset chemical identity evidence, and two
materially different mapping policies: semantic and perceptual. Both paths can
produce plans for the same three-channel endpoint while their source semantics
remain separate.

These demonstrations validate interoperability and physical control paths.
They do not establish descriptor equivalence, perceptual equivalence, chemical
reproduction, or faithful odor reproduction.

The rendering/device architecture and physical validation evidence are
documented by RFC-0012. Multi-source and multi-mapper interoperability is
documented by RFC-0013. Experimental concepts will only be considered for a
future OpenSmell Core after sufficient independent evidence.

---

## Project namespace

The project controls:

```text
opensmell.org
```

The OpenSmell 0.1 JSON Schema therefore uses the identifier:

```text
https://opensmell.org/schema/opensmell-0.1.schema.json
```

The domain is intended to provide a stable namespace for future
specifications, schemas, RFCs, and documentation.
The project website and documentation infrastructure are not yet deployed.

---

## Contributing

OpenSmell is being developed openly.
Contributions, technical discussions, prior-art references, experiments, and
criticism of the architecture are welcome.
Areas of particular interest include:
- digital olfaction research;
- olfactory perception;
- odor representation;
- machine learning for olfaction;
- scent display hardware;
- interoperability;
- sensory standards;
- VR/AR olfactory interfaces;
- serialization and protocol design.
Because OpenSmell is experimental, proposals should preferably be supported
by concrete interoperability requirements, existing research, real datasets,
or reproducible experiments.

### Milestone review checklist

At each milestone, review the following before publication:

- **Tests:** inspect affected code and the required checks in
  [the CI workflow](.github/workflows/tests.yml). Run relevant checks locally;
  for documentation-only changes, check links, paths, commands and diffs
  without needlessly rerunning unchanged suites. Record what ran now, what is
  historical and what remains unverified. CI still runs the configured Python
  matrix and interoperability jobs on pushes and pull requests.
- **README and guides:** update features, launch commands, optional dependencies,
  links and limitations together. Attribute physical observations to their
  source; distinguish simulated tests, accepted commands, observed execution,
  estimated time and device telemetry. Preserve experimental status.
- **RFCs:** check the relevant contracts against implementation. Separate RFC
  requirements from application policy, add justified implementation evidence
  using the existing RFC structure and status, and record functional gaps
  separately. Propose a new Draft RFC only when a new architectural decision
  or interoperability contract needs one; do not change a contract to conceal
  an implementation mismatch.
- **Publication:** inspect the branch, working tree, remotes and every outgoing
  commit after refreshing remote references. Keep unrelated changes separate.
  Publish only when authorized, respect branch protections, and use a normal
  push. Verify the expected commit on the remote and report the final working
  tree and CI state accurately; a local commit alone is not publication.

---

## License

OpenSmell is licensed under the Apache License 2.0.
See the [LICENSE](LICENSE) file for details.
External scientific datasets used for experiments retain their respective
licenses and are not automatically covered by the OpenSmell license.

---

## Project

OpenSmell is developed as an independent open-source experiment into
interoperability for digital olfaction.
Repository:

```text
YAAASSS/OpenSmell
```

Project namespace:

```text
opensmell.org
```

---

**OpenSmell — an open interoperability layer for digital olfaction.**

### Compare two supplied observations in the developer kit

The [persistent comparison entry](docs/quantitative-comparison.md#use-your-own-observation-graph-through-the-same-entry)
accepts an explicit caller graph/profile and two Observation/result/odor-ID
selections, or directly imports two selected prepared quantitative CSV records
with a source declaration and explicit result/odor choices. Use try_kit.py --comparison to retain sources, choices and a fixed
A/B/A dossier. Optional --simulate records separate Python/Node software receipts
and passive historical-data analysis. A workspace can move and be reanalyzed;
completion and repeated commands do not produce new measurements.

### Select from a larger prepared CSV

The installed [streaming selector](docs/csv-selection.md) scans an explicit local
prepared CSV with bounded memory and retains chosen logical records plus a whole
input fingerprint and row mapping. Use
`opensmell select-keller-csv large.csv --source source.json --rows 10002 1 --output-directory selected`.
The resulting small CSV/declaration reuse the existing cohort, Node and Core paths.
The unembedded large original is not recoverable from the selection.

### Prepare trials with explicitly different policies

The installed [per-trial profile entry](docs/trial-profiles.md) prepares a portable
dossier with a caller-chosen profile for each trial ID. Use
`opensmell prepare-experiment trials.csv --graph cohort.osmell --trial-profiles policies.json --output-directory experiment`.
Normal dossier execution rechecks every binding before a separate transport choice;
the existing shared-profile mode remains available.

### Import selected quantitative observations together

The installed [quantitative cohort entry](docs/perceptual-cohort.md) imports explicit
prepared CSV records in caller order, retains accepted/unmeasured/refused outcomes
and recovers the whole exact source. Use `opensmell import-keller-cohort CSV --rows 2 1 3 4 --source SOURCE.json --output cohort.osmell`.
The graph works with observation tables and explicit Core/Node planning workflows;
matching participant/CID declarations never trigger automatic joins or averaging.

### Installed JavaScript Core inspection

The locally packable [JavaScript Core reader](docs/javascript-core.md) inspects
Core0.1 envelopes and quantitative fields with exact original-byte transfer.
Use `opensmell-inspect-js --core FILE --copy NEW_FILE` after local npm installation.
Unknown representations and unsafe numeric tokens remain preserved; this limited
experimental inspection is separate from Python planning and source verification.

### Installed software adapter SDK

A locally packable [JavaScript lifecycle client](docs/javascript-lifecycle.md) now
consumes explicit plans and observes the existing Python/Node software adapters.
Use `npm pack ./packages/lifecycle-client --ignore-scripts` for installation in
your own project. This remains the experimental software profile, without npm
publication or physical-device compatibility claims.

Use the [experimental lifecycle SDK](docs/lifecycle-sdk.md) from another Python
application without Local Explorer. After installing this checkout,
`python -m opensmell.experimental.lifecycle_demo` demonstrates completion, Stop
and lost-link uncertainty. The same installed client can verify the independent
Node reference endpoint. No physical odor result is implied.

### Reproducible prototype bench

Build the classic ESP32 LED firmware with
`pio run --project-dir hardware/esp32 --environment esp32-led`.
The [bench guide](hardware/esp32/BENCH.md) includes the pinned toolchain,
a native execution of the real sketch, proposed components, wiring and a manual
results sheet. Compilation and host simulation do not establish physical odor
output.


### Import Core files into the developer kit

After installing this checkout, use
`opensmell bridge-core examples/geraniol.osmell --output geraniol-graph.osmell`.
The [complete walkthrough](docs/core-interchange.md) validates and plans the
exported graph, exercises software adapters, and recovers the exact original
with `extract-core`. The experimental projection requires one supported SMILES
representation; an embedded source snapshot preserves unknown content.


### Start with your own data

The installed `opensmell import-odornet` command imports an explicitly selected
OdorNet-shaped CSV record with a source/license manifest. Follow the
[complete CSV-to-plan walkthrough](docs/csv-import.md) or the
[developer quickstart](docs/developer-quickstart.md). The bundled runnable example
is synthetic and labeled as such; no upstream dataset is redistributed.

### Import an explicit data cohort

Use `opensmell import-odornet-batch` to retain accepted and rejected records
together, then `extract-csv-record` to export accepted Core documents for the
existing graph/planning SDK. The [batch guide](docs/csv-batch.md) supplies a
reproducible mixed-result example. Unknown data and per-record source context
remain explicit.
