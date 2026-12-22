"""Passive, standalone HTML view of a fully revalidated retained analysis."""
import base64
import hashlib
import html
import json
from pathlib import Path
import tempfile

from .analysis_restore import restore_analysis

MAX_BYTES = 8 * 1048576
MAX_OUTPUT_BYTES = 32 * 1048576


def render_analysis_html(raw):
    """Return UTF-8 HTML; no transport, scripts, remote assets or inferred values.

    This smaller sharing profile requires complete restorable originals. Every
    known projection is recomputed before publication; original bytes remain an
    explicit download, including unknown extensions and ALL retained sources.
    """
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise ValueError('Shareable analysis requires bytes <=8MiB')
    with tempfile.TemporaryDirectory(prefix='opensmell-analysis-html-') as tmp:
        restored = Path(tmp) / 'restored'
        restore_analysis(raw, restored)
        doc = json.loads((restored/'analysis/analysis.json').read_bytes())
        parts = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>OpenSmell — retained analysis</title>
<style>body{font:16px system-ui;margin:2rem auto;max-width:90rem;padding:0 1rem;color:#172d32;background:#fafcfc}h1,h2{color:#145c63}a{color:#145c63}table{border-collapse:collapse;font-size:.85rem}td,th{border:1px solid #aac3c5;padding:.5rem;text-align:left;vertical-align:top;white-space:pre-wrap;overflow-wrap:anywhere;max-width:32rem}th{background:#e5efef}.scroll{overflow:auto}summary{cursor:pointer;padding:1rem 0}code{overflow-wrap:anywhere}</style>
<h1>OpenSmell — retained analysis</h1>
<p><strong>Experimental, passive view. No new execution or measurement.</strong>
Receipt state and separately supplied observation values remain distinct.
Software completion does not prove electrical delivery or odor reproduction.
Joined means projection coverage, not scientific validity.</p>
<p>All known fields were independently recomputed from retained originals before
rendering. This is consistency checking, not authentication or source validity.</p>
<p>The download contains the complete supplied analysis and ALL retained sources,
including unknown fields and potentially personal data. Review before sharing.
This page uses no scripts, external assets or network.</p>''']
        def text(value):
            return html.escape(json.dumps(value, ensure_ascii=True, allow_nan=False))
        parts.append('<p>Analysis status: <strong>'+html.escape(doc['status'])+'</strong></p>')
        parts.append('<p>Original analysis SHA-256: <code>'+hashlib.sha256(raw).hexdigest()+'</code></p>')
        parts.append('<p><a download="analysis-source.json" href="data:application/json;base64,'+base64.b64encode(raw).decode()+'">Download exact original analysis (all sources)</a></p>')
        for name in ('trials','measurements','categorical','bindings'):
            rows=doc['tables'][name]
            if len(rows)>10000:raise ValueError('Sharing view supports <=10000 rows per table')
            columns=list(dict.fromkeys(k for row in rows for k in row))
            parts.append('<h2>'+name.title()+' ('+str(len(rows))+')</h2><div class="scroll"><table><thead><tr>')
            parts.extend('<th scope="col">'+html.escape(k)+'</th>' for k in columns)
            parts.append('</tr></thead><tbody>')
            for row in rows:
                parts.append('<tr>')
                parts.extend('<td>'+ (text(row[k]) if k in row else '[missing field]')+'</td>' for k in columns)
                parts.append('</tr>')
            parts.append('</tbody></table></div>')
        for name,value in [('Coverage issues',doc['coverage']),('Source and observation context',doc['observation_projection']),('Limits',doc['limits'])]:
            parts.append('<details><summary>'+name+'</summary><pre>'+text(value)+'</pre></details>')
        parts.append('</html>')
        output='\n'.join(parts).encode('utf-8')
        if len(output)>MAX_OUTPUT_BYTES:raise ValueError('Sharing view exceeds32MiB')
        return output
