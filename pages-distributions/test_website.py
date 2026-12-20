"""Regression checks for the maintenance overlay and the publisher's taxonomy labels."""
import ast
import json
import re
from typing import Any
import unittest
import zipfile

from website import ROOT, LAYERS, changes, metadata, sha


def check_layer(page, version):
    labels = re.findall(r'data-explorer-module value="taxonomy"[^>]*>\s*<span>\s*<strong>([^<]*)</strong>',page)
    if labels != [f'H₂KG {version} taxonomy']:
        raise ValueError(f'Unexpected current taxonomy labels: {labels}')


class WebsiteTests(unittest.TestCase):
    def test_publisher_with_another_registry(self):
        # Exercise the actual pure builder with empty term lists, without RDF build dependencies.
        path = ROOT.parent/'ontology_release/src/aimworks_ontology_release/docs.py'
        fn = next(node for node in ast.parse(path.read_text(encoding='utf8')).body
                  if isinstance(node,ast.FunctionDef) and node.name == '_build_explorer_dataset')
        scope = {'Any': Any}
        exec(compile(ast.Module(body=[fn],type_ignores=[]),str(path),'exec'),scope)
        for version in ('9.8.7',None):
            graph = scope[fn.name]([],{}, {'version':version} if version else None)
            label = next(m['label'] for m in graph['modules'] if m['id']=='taxonomy')
            self.assertEqual(label, 'H2KG 9.8.7 taxonomy' if version else 'H2KG taxonomy')
            self.assertEqual(graph['overview']['taxonomyGovernanceStatus'],'not recorded')

    def test_distribution(self):
        pins = json.loads((ROOT/'pins.json').read_bytes())
        proof = json.loads((ROOT/'publication-evidence.json').read_bytes())
        def checked(key):
            path = ROOT/pins[key]['file']
            self.assertEqual(sha(path.read_bytes()), pins[key]['sha256'])
            return zipfile.ZipFile(path)
        with checked('rollback') as before, checked('publish') as after:
            edits = changes(before,proof)
            self.assertEqual(set(after.namelist()),set(before.namelist())|edits.keys())
            for key in after.namelist():
                expected = edits[key] if key in edits else before.read(key)
                self.assertEqual(sha(after.read(key)),sha(expected),key)
            v, status, iri, base, graph = metadata(after,proof)
            for name in LAYERS:
                page = after.read(name).decode()
                check_layer(page,v)
                with self.assertRaises(ValueError):
                    check_layer(page.replace(f'H₂KG {v} taxonomy','H₂KG 2.3 taxonomy'),v)
                self.assertIn(f'<strong>Published ontology version:</strong> {v}',page)
                self.assertIn('<strong>Public release status:</strong> Published',page)
                self.assertIn(f'<strong>Record-level curation status:</strong> <code>{status}</code>',page)
                self.assertIn('data-explorer-data="../data/explorer.json?',page)
                embedded = page.split('id="offline-graph">',1)[1].split('</script>',1)[0]
                self.assertTrue(json.loads(embedded)==graph,name)
                self.assertIn('assets/explorer.js?v='+sha(after.read('assets/explorer.js'))[:14],page)
            self.assertNotIn('node.governance_status || "approved"',after.read('assets/explorer.js').decode())
            release = after.read('pages/release.html').decode()
            for item in (f'<h1>H₂KG {v}</h1>',proof['github_release'],proof['bundle_sha256'],
                         'Previous release: 2.3.1',iri,proof['published_at'][:10],'not been submitted'):
                self.assertIn(item,release)


if __name__ == '__main__':
    unittest.main()
