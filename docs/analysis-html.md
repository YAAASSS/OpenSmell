# Share a retained analysis as standalone HTML (experimental)

Install the SDK, then render the complete analysis.json from analyze-experiment:

```sh
opensmell render-analysis analysis/analysis.json --output review.html
```

Open review.html in a browser or move that file alone to a recipient. Reading
needs no SDK, scripts, external assets or network. The original analysis download
inside the page preserves its exact bytes and all retained originals/unknown
extensions. Save that download as analysis-source.json to independently revalidate:

```sh
opensmell restore-analysis analysis-source.json --output-directory restored
```

The page includes trial receipt states, supplied numerical and categorical
values, bindings, missing/null unit distinctions, coverage issues, source context
and limits. Zero is never substituted for absence. Partial/stopped/unknown and
unattempted states are retained alongside supplied values, never promoted into
successful measurements. Joined denotes projection coverage, not scientific
validity. Software completion does not prove electrical delivery or odor outcome.

Before HTML publication, the existing independent restorer checks complete
original plans/manifest/input snapshots, recompiles the dossier, recomputes
analysis and compares every known field. Missing originals, contradictory tables
or stale snapshots refuse. Unknown outer fields remain in the exact original
download; they are not promoted into the recomputed view. This is consistency,
not authentication, source validity or authorization. All source text is escaped;
metadata selects no executable, remote content, file path or HTML attribute.

**Sharing includes ALL retained source data**, not a redacted report. This can
include participant records and caller metadata. Review the content and rights
before forwarding. No data are uploaded by this command. Hashes identify the
supplied bytes, not signatures. No execution is replayed, resumed or retried.

This bounded view accepts complete restorable trial-analysis0.1 bytes <=8MiB,
<=10000 rows per table and HTML <=32MiB. Larger analyses may still use the existing
restore-analysis entry (256MiB); the sharing view never truncates. No averaging,
normalization, confidence interval, statistical test or causal interpretation.

Creation is exclusive: existing files/symlinks refuse. Validation precedes public
output; temporary fixed-name files are used privately for independent restoration.
Later I/O errors may leave a partial NEW HTML file. Exit0 rendered (including
partial analysis coverage),1 invalid/unsupported,2 I/O/collision. No overwrite.
The SDK equivalent is synchronous and returns UTF-8 bytes:

```python
from opensmell.experimental.analysis_html import render_analysis_html
page_bytes = render_analysis_html(analysis_bytes)
```

The ordinary developer kit carries this guide as ANALYSIS_HTML.md. Its extracted
installed gate renders Python/Node receipts and stopped partial cases, moves the
HTML, recovers exact analysis bytes from the download, and checks collision
preservation. This is software interoperability evidence, not outside adoption.
