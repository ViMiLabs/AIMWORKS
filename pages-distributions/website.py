"""Reproduce the website-only maintenance image from a pinned, published Pages ZIP."""
from collections import Counter
import hashlib
from html import escape
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).parent
LAYERS = ('pages/explore.html', 'pemfc/pages/visualizations.html', 'pemwe/pages/visualizations.html')
REPO = 'https://github.com/ViMiLabs/AIMWORKS'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def once(text, old, new):
    check(text.count(old) == 1, 'Expected one ' + old[:90])
    return text.replace(old, new, 1)


def card(text, title, body):
    marker = '<h2>' + title + '</h2>'
    check(text.count(marker) == 1, title)
    a = text.index(marker)
    return text[:a] + body + text[text.index('</article>', a):]


def metadata(site, proof):
    registry = json.loads(site.read('ontology/taxonomy_registry.json'))
    v = registry['version']
    check(v == proof['version'] and re.fullmatch(r'\d+\.\d+\.\d+', v), 'snapshot version')
    base = 'ontology/releases/' + v + '/'
    manifest = json.loads(site.read(base + 'manifest.json'))
    check(manifest['version'] == v, 'manifest version')
    for key, digest in manifest['files'].items():
        check(sha(site.read(base + key)) == digest, key)
    check(site.read(base + 'taxonomy_registry.json') == site.read('ontology/taxonomy_registry.json'), 'registry')
    tib = json.loads(site.read('reports/tib_submission_manifest.json'))
    check(tib['version'] == v and tib['version_iri'] == registry['ontology_iri'] + '/releases/' + v, 'Version IRI')
    check(tib['pre_release_ready'] and not tib['submission_ready'] and not proof['tib_submitted'], 'reassess TIB status')
    review = json.loads(site.read('evaluation/evaluation_summary.json'))
    check(review['independent_application_audit']['status'] == 'review_pending' and not review['independent_judgments_completed'], 'reassess review status')
    active = {t['iri']:t for t in registry['terms'] if t['disposition']=='active_local_class'}
    graph = json.loads(site.read('data/explorer.json'))
    status = registry['governance_status']
    overview = graph['overview']
    check(overview['taxonomyVersion'] == v and overview['taxonomyGovernanceStatus'] == status, 'Explore metadata')
    check(set(active) == {n['id'] for n in graph['nodes']}, 'local class inventory')
    check(all(t['governance_status'] == status for t in active.values()), 'heterogeneous curation')
    counts = Counter(x['module'] for x in graph['links'])
    check([len(active),len(registry['terms'])-len(active),counts['taxonomy'],counts['profiles'],len(graph['links'])] == proof['counts'], 'graph counts')
    check(overview['edgeCount'] == len(graph['links']) and overview['workflowUsageCount'] == counts['profiles'], 'overview')
    check(next(m for m in graph['modules'] if m['id']=='taxonomy')['label'] == f'H2KG {v} taxonomy', 'stale data layer')
    name = f'h2kg-release-bundle-{v}.zip'
    check(sha(site.read(base+name)) == proof['bundle_sha256'], 'immutable release')
    check(site.read(base+name+'.sha256').decode().split() == [proof['bundle_sha256'],name], 'sidecar')
    check(proof['github_release'] == REPO + '/releases/tag/v'+v and proof['published_at'], 'release record')
    return v, status, tib['version_iri'], base, graph


def layer(page, version, status, script_hash):
    label = r'(data-explorer-module value="taxonomy"[^>]*>\s*<span>\s*<strong>)[^<]*(</strong>)'
    page, n = re.subn(label, lambda m:m[1]+f'H₂KG {escape(version)} taxonomy'+m[2], page)
    check(n == 1, 'missing taxonomy label')
    page = once(page, f'<li><strong>Taxonomy version:</strong> {version}</li>',
                f'<li><strong>Published ontology version:</strong> {version}</li><li><strong>Public release status:</strong> Published</li>')
    page = once(page, f'<li><strong>Governance status:</strong> {status}</li>',
                f'<li><strong>Record-level curation status:</strong> <code>{escape(status)}</code></li>')
    page = once(page, 'The graph starts with the selected term', 'The registry keeps the curation state recorded at build time. It does not indicate an unpublished ontology or certify independent review.</p><p class="muted">The graph starts with the selected term')
    page, n = re.subn(r'assets/explorer\.js\?v=[0-9a-f]+', 'assets/explorer.js?v='+script_hash[:14], page)
    check(n == 1, 'script revision')
    return page


def inspector(js):
    js = once(js,'node.definition_status ? ', '(node.definition_status || node.governance_status) ? ')
    js = once(js,'<strong>Governance</strong><p>Status:', '<strong>Record-level curation</strong><p>Status:')
    js = once(js,'node.governance_status || "approved"', 'node.governance_status || "not recorded"')
    js = once(js,'<br>Definition status: '+chr(36)+'{escapeHtml(node.definition_status)}',
              '<br>This is not the public release status.<br>Definition status: '+chr(36)+'{escapeHtml(node.definition_status || "not recorded")}')
    return once(js,'node.migration_action || "retain"', 'node.migration_action || "not recorded"')


def release_page(s, proof, v, status, iri, base):
    date = proof['published_at'][:10]
    count, old, taxonomy, workflow, total = proof['counts']
    link = proof['github_release']
    bundle = f'../{base}h2kg-release-bundle-{v}.zip'
    s = once(s, '<title>Release |', f'<title>H₂KG {v} release |')
    s = once(s, '<h1>Release</h1>', f'<h1>H₂KG {v}</h1>')
    s = once(s, '<p class="eyebrow">H₂KG Ontology</p>', f'<p class="eyebrow">Published {date} UTC</p>')
    s = once(s, '<section class="grid">', '<section class="grid" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,21rem),1fr))">')
    s = once(s, f'<h2>H₂KG {v}</h2>', f'''<h2>Current release: H₂KG {v}</h2>
<p>Published on GitHub on <time datetime="{date}">{date}</time>. The canonical vocabulary is the taxonomy. The complete graph adds workflow context.</p>
<div class="button-row"><a class="inline-button" href="{link}">GitHub release v{v}</a><a href="{REPO}/releases/latest">Latest on GitHub</a></div>
<p style="overflow-wrap:anywhere"><strong>Version IRI</strong><br><a href="{iri}">{iri}</a></p>''')
    s = once(s, f'{count:,} active classes · {old} deprecated classes · {workflow:,} advisory workflow links',
             f'{count:,} active local classes · {old} deprecated classes<br>Explore: {taxonomy:,} taxonomy + {workflow:,} advisory workflow = {total:,} links')
    s = once(s, 'Changelog</a>', 'Release notes</a>')
    s = once(s, 'SHA-256: <code>', f'<a href="{bundle}.sha256" download>SHA-256</a>: <code>')
    s = card(s,'Release Artifacts',f'''<h2>Release and review status</h2>
<p><strong>Ontology:</strong> Published. <code>{escape(status)}</code> is the inherited registry curation state. It is not the publication status.</p>
<p><strong>Independent application audit:</strong> Pending. <a href="../evaluation/evaluation_summary.json">Review scope and machine checks</a></p>
<p><strong>ODK:</strong> Comparison build only. Promotion pending. Use the canonical distribution.</p>
<p><strong>TIB:</strong> This version has not been submitted to the Terminology Service. The metadata preflight does not establish indexing.</p>
<p><a href="../{base}manifest.json">Release inventory</a> · <a href="../{base}catalog-v001.xml">Offline import catalog</a></p>''')
    s = once(s,'<h2>FAIR Snapshot</h2>',f'''<h2>FAIR readiness at build time</h2>
<p>Internal indicators from {proof['fair']['date']}, before publication. These are not live service scores or an independent FAIR assessment.</p>
<p><a href="quality-dashboard.html#fair">Scoring criteria</a> · <a href="../data/publication-evidence.json">Build evidence</a></p>''')
    for score in proof['fair']['scores'].values():
        check(f'<strong>{score}</strong>/100' in s, 'FAIR score')
    s = once(s,'TIB Terminology Service submission','TIB metadata preflight only')
    s = once(s,'The full taxonomy is the canonical TIB artifact.', 'The full taxonomy is the proposed primary artifact for any future TIB submission.')
    s = once(s,'TIB mandatory warnings:', 'Local TIB shape warnings:')
    s = once(s,'Submission manifest</a>', 'Preflight manifest</a>')
    s = once(s,'<strong>Created:</strong>', '<strong>Ontology created:</strong>')
    s = once(s,'<strong>Modified:</strong>', '<strong>Ontology metadata modified:</strong>')
    s = once(s, 'The 2.2 correction ledger', 'The historical 2.2 correction ledger')
    s = once(s,'<h2>ODK Release Status</h2>', '<h2>ODK comparison build</h2><p>These are results from the build environment. The Pages workflow deploys a pinned website archive, not a new ODK build.</p>')
    return s


def dashboard(s, proof):
    s = once(s, 'Current Release Status', 'Validation snapshot before publication')
    s = once(s,'This summary shows the current release state using a public-first FAIR interpretation together with the current ODK governance and QC state.',
             'The following checks describe the build, not current hosting. The local TIB preflight is not a submission or an indexing decision.')
    s = once(s,'Official TIB mandatory warnings/violations:', 'Local mandatory TIB shape findings:')
    s = once(s,'Release build freshness','Build-time timestamp check')
    s = once(s,'Report timestamps differ by more than five minutes, so the page may be mixing build generations.',
             'The builder flagged different report timestamps. This historical warning is not a live check of the published files.')
    s = card(s,'Report Freshness',f'''<h2>Build evidence</h2>
<p>Assessment date: {proof['fair']['date']}. See the <a href="../data/publication-evidence.json">indicator summary and report digests</a>, <a href="../reports/tib_submission_validation.json">local TIB checks</a> and <a href="../evaluation/evaluation_summary.json">independent review status</a>.</p>''')
    s = once(s,'<h2>FAIR Signals</h2>', '<h2 id="fair">FAIR indicators before publication</h2>')
    s = once(s,'<h2>ODK / ROBOT QC</h2>','<h2>ODK / ROBOT build checks</h2><p>Comparison only. The canonical files remain authoritative. The building tools are not run by Pages.</p>')
    s,n = re.subn(r'<li><strong>ROBOT warnings</strong>.*?</li>', '<li><strong>Final ROBOT summary:</strong> '+str(proof['odk']['warnings'])+' warnings in the qualified shadow build. <a href="../data/publication-evidence.json">Scope and provenance</a></li>', s)
    check(n == 1, 'ROBOT status')
    s = card(s,'Publication Assets',f'''<h2>Published assets</h2>
<p>H₂KG {proof['version']} was published {proof['published_at'][:10]}. <a href="release.html">Release files and checksums</a> · <a href="{proof['github_release']}">GitHub release</a>.</p>
<p>Publication is separate from TIB indexing, independent application review and ODK promotion.</p>''')
    return s



def changes(site, proof):
    v, status, iri, base, graph = metadata(site, proof)
    for name, digest in proof['odk']['artifacts'].items():
        check(sha(site.read('odk/artifacts/'+name)) == digest, 'ODK '+name)
    def read(name):
        return site.read(name).decode()
    script = inspector(read('assets/explorer.js'))
    edits = {'assets/explorer.js':script,
             'pages/release.html':release_page(read('pages/release.html'),proof,v,status,iri,base),
             'pages/quality-dashboard.html':dashboard(read('pages/quality-dashboard.html'),proof),
             'data/publication-evidence.json':json.dumps(proof,indent=2,ensure_ascii=False)+'\n'}
    for key in LAYERS:
        edits[key] = layer(read(key),v,status,sha(script.encode()))
    key = 'pages/ontology-overview.html'
    edits[key] = once(read(key), 'The current release snapshot contains 2261 schema terms and preserves the original h2kg identifiers by default.',
                     f'The snapshot contains 2,261 schema terms, including {len(graph["nodes"]):,} active local classes. The schema count includes properties.')
    for profile in ('pemfc','pemwe'):
        key = profile+'/pages/scope-and-faq.html'
        edits[key] = once(read(key), 'No. H₂KG imports QUDT and PROV-O', 'No. H₂KG uses scoped QUDT and PROV-O modules')
    key = 'pages/developer-guide.html'
    edits[key] = once(read(key), '<h1>Developer Guide</h1>', '<h1>Developer Guide</h1><p>Pages deploys a checksum-pinned archive. Website maintenance does not rebuild or replace <a href="release.html">published ontology distributions</a>.</p>')
    return {name:data.encode() for name,data in edits.items()}


def build(source, target):
    import io
    pins = json.loads((ROOT/'pins.json').read_bytes())
    proof = json.loads((ROOT/'publication-evidence.json').read_bytes())
    check(sha(source.read_bytes()) == pins['rollback']['sha256'], 'input archive pin')
    buf = io.BytesIO()
    with zipfile.ZipFile(source) as site, zipfile.ZipFile(buf,'w') as dest:
        edits = changes(site,proof)
        names = set(site.namelist())
        check(set(edits)-names == {'data/publication-evidence.json'},'unexpected inventory')
        for name in sorted(names | edits.keys()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            data = edits[name] if name in edits else site.read(name)
            dest.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=7)
    digest = sha(buf.getvalue())
    if target.exists():
        check(sha(target.read_bytes()) == digest, 'output changed; refusing overwrite')
    else:
        with target.open('xb') as f:
            f.write(buf.getvalue())
    print(digest, target)


if __name__ == '__main__':
    pins = json.loads((ROOT/'pins.json').read_bytes())
    build(ROOT/pins['rollback']['file'],ROOT/pins['publish']['file'])
