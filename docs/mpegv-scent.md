# Retained MPEG-V2010 Scent descriptions (experimental)

This installed importer supports ONE explicitly bounded historical source profile:
MPEG-V2010 SEDL/SEV namespaces, direct untimed ScentType effects. It retains the
complete exact XML and caller provenance declaration in a Generic ResourceGraph
with unregistered effect-description resources. It produces no Observation,
chemical identity, normalized intensity, plan, command or measured odor result.
It is not a full XSD validator, complete MPEG-V implementation or conformance claim
for ISO/IEC23005-3:2019. A source effect describes intent, not observed execution.

## Normal installed entry

With this checkout's wheel installed, use the authored example (in the extracted
kit these are data/authored-scent.xml and data/authored-scent-source.json):

```sh
opensmell import-mpegv-scent examples/mpegv/authored.xml --source examples/mpegv/source.json --effect authored_b --effect authored_a --output effects.osmell
opensmell inspect-mpegv-scent effects.osmell
opensmell extract-mpegv-source effects.osmell --output recovered.xml
opensmell extract-mpegv-source effects.osmell --source declaration --output recovered-source.json
```

IDs are explicit, ordered and unique. No first-effect guessing, alias lookup,
URI fetching or vocabulary/chemical equivalence inference occurs. Each projected
resource retains source attribute strings, including activate, scent URI and
optional intensity-value/intensity-range. `0.50` and `-0.0` remain lexical tokens.
Unit is explicitly unspecified; a range is source metadata, not calibration or an
automatic0..1 actuator fraction. Activate is not a render command or completion.
The authored example is new software fixture data, not a normative test vector,
external adoption, measured odor or device observation.

Python applications use import_mpegv_scent(xml_bytes, declaration_bytes,
effect_ids=[...]), inspect_mpegv_scent(graph_bytes) and
extract_mpegv_source(graph_bytes, "xml" or "declaration") from
opensmell.experimental.mpegv. All are passive and use standard-library XML parsing.
The declaration requires nonblank source_name, license and reference strings;
its unknown content and original bytes stay intact. These are caller assertions,
not license verification or authentication of the source/standard.

## Opaque exchange and moved recovery

The existing independently implemented locally installed Node22+ reader can copy
this unknown graph without learning effect semantics:

```sh
opensmell-inspect-js effects.osmell --copy returned.osmell
# Expected partial / exit3: effect resources remain unknown.
opensmell inspect-mpegv-scent returned.osmell
opensmell extract-mpegv-source returned.osmell --output returned.xml
```

Delete original input copies and move the returned file if desired. Recovery is
byte-identical, including XML comments/prefixes/whitespace and unselected unknown
elements. Entire reserved projection/source/selection is reconstructed before
summary or recovery; editing a source snapshot, selected attributes or IDs without
reimport refuses. Unknown outer graph fields stay opaque, not rewritten. Keep the
source-retaining graph: a summary is not a lossless serialization.

## Deliberately supported subset and refusals

Only root SEM in urn:mpeg:mpeg-v:2010:01-SEDL-NS and selected direct Effect children
with an xsi:type QName resolving IN SCOPE to ScentType in
urn:mpeg:mpeg-v:2010:01-SEV-NS. Prefix spelling is immaterial. Selected effects
must have an ASCII XML ID, explicit activate true/false/1/0, and a full absolute
scent term URI. Abbreviated :ALIAS:term forms refuse; no classification scheme
lookup is attempted. Empty, missing, duplicate or ambiguous choices refuse.

Selected children/text, timing (pts/duration/fade, inherited root timeScale, etc.),
unit attributes, autoExtraction and other effect extensions refuse. Unknown
UNSELECTED source content is retained without semantic validation. Only root
xsi:schemaLocation is accepted as opaque metadata, never fetched. Newer namespaces,
nested/grouped/referenced selected effects and timelines are outside this slice.
Optional intensity tokens must be bounded finite decimal/exponent strings; a
supplied range has two ordered finite values and must contain a supplied value.
Comparisons use finite Python binary64, not full XSD float canonicalization.
Original strings survive; there is no rounding in the retained attribute view.

UTF-8 only; XML256KiB, declaration64KiB, graph1MiB;1..16 selected effects,4096
XML elements,depth32,64 attributes/node and64 namespace bindings/scope. DTD,
entity declarations and external resolution refuse BEFORE the second parse.
Duplicate JSON members/nonfinite source values refuse. Commands validate before
exclusive output: exit0 success, exit1 invalid, exit2 I/O/collision. Later I/O can
leave partial output; no durable transaction, overwrite or automatic repair.

## Primary schemas and independent proof

Public ISO directory (retrieved2026-12-12):
https://standards.iso.org/ittf/PubliclyAvailableStandards/MPEG-V_schema_files/
The actual retrieved SEV/SEDL schemas declare the2010 namespace; their filenames
are not evidence for a newer edition. Exact schema/dependency URLs, lengths and
SHA256 are recorded in examples/mpegv/schema-sources.json (repository). No external
XSD is copied into the SDK, kit or this repository; keep external rights intact.

The authored XML was accepted by lxml's independent XMLSchema engine using the
unmodified public schemas and an explicit LOCAL import resolver, including
MPEG-7/MPEG-21/W3C dependencies. A schema-valid timed variant is deliberately
rejected by this importer. Schema validity of a fixture does not establish a
complete implementation or scientific/device compatibility. Reproduce the
optional installed proof with tools.verify_installed_mpegv and caller-acquired
local schema files. It does not launch PlaySEM, a renderer, endpoint or device.
The SDK itself does not load schemas, download files or promise XSD conformance.

Optional independent proof, after acquiring exactly the schema files in the
pinned source inventory and locally building/packing the SDK/reader artifacts:

```sh
python -m pip install -r examples/mpegv/requirements.txt
python -m tools.verify_installed_mpegv SDK.whl READER.tgz --schema-directory /caller/local-schemas --output new-proof
```

This explicit verifier checks every local schema hash, resolves imports only from
that local allowlist, validates the authored instance, installs SDK and npm reader
outside checkout, imports, moves/transfers/recovers exact sources and revalidates
the XML. It also confirms a schema-valid timed input refuses the narrower SDK
profile without output. It does not repair or modify any source schema. The lxml
version and schema inventory digest are recorded; no clean offline dependency
closure or newer-edition compatibility is implied. The ordinary kit CI separately
runs the SDK/Node path using authored data without downloading external XSDs.
