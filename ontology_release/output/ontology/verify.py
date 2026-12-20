"""Verify the extracted H2KG distribution locally. No HTTP, updates or ontology writes."""
from pathlib import Path
import hashlib,json,sys
from xml.etree import ElementTree as ET
def check(ok,message):
    if not ok: raise ValueError(message)
def offline(event,args):
    if event=='socket.connect':raise RuntimeError('No network is needed')
sys.addaudithook(offline)
from rdflib import Graph,OWL,RDF,PROV,RDFS,URIRef,Namespace
root=Path(__file__).resolve().parent
def read(k):return (root/k).read_bytes()
def sha(k):return hashlib.sha256(read(k)).hexdigest()
manifest=json.loads(read('manifest.json'))
for path,checksum in manifest['files'].items():
    check((root/path).resolve().is_relative_to(root) and sha(path)==checksum,'file mismatch: '+path)
catalog={x.attrib['name']:x.attrib['uri'] for x in ET.parse(root/'catalog-v001.xml').getroot()}
spec=json.loads(read('imports/contract.json'))
check(set(catalog)==set(spec['modules']) and len(catalog)==2,'import set')
for iri,path in catalog.items():
    check(path in manifest['files'] and sha(path)==spec['modules'][iri]['sha256'],'module checksum')
    data=Graph().parse(root/path,format='turtle')
    check((URIRef(iri),RDF.type,OWL.Ontology) in data and not list(data.objects(None,OWL.imports)),'scope')
taxonomy=Graph().parse(root/'h2kg-v2-taxonomy.ttl')
check(set(map(str,taxonomy.objects(None,OWL.imports)))==set(catalog),'unknown dependency')
p=Graph().parse(root/'imports/prov.ttl')
x=Namespace('urn:h2kg:example:')
# Operational check of the selected generation, use, inverse and disjointness rules.
def infer(facts):
    g=Graph()
    for s,prop,o in facts:
        g.add((s,prop,o))
        for inverse in p.objects(prop,OWL.inverseOf):g.add((o,inverse,s))
        for inverse in p.subjects(OWL.inverseOf,prop):g.add((o,inverse,s))
        for c in p.objects(prop,RDFS.domain):g.add((s,RDF.type,c))
        for c in p.objects(prop,RDFS.range):g.add((o,RDF.type,c))
    for a,b in p.subject_objects(OWL.disjointWith):
        if set(g.subjects(RDF.type,a)) & set(g.subjects(RDF.type,b)):return None
    return g
g=infer([(x.analysis,PROV.used,x.input),(x.output,PROV.wasGeneratedBy,x.analysis)])
check(g is not None and (x.analysis,PROV.generated,x.output) in g,'generation inverse')
for resource,c in [(x.analysis,PROV.Activity),(x.input,PROV.Entity),(x.output,PROV.Entity)]:
    check((resource,RDF.type,c) in g,'type propagation')
check(infer([(x.analysis,PROV.used,x.analysis)]) is None,'type conflict should fail')
check((x.analysis,PROV.generated,x.input) not in g,'input not asserted as output')
print('H2KG',manifest['version'],'verified:',len(manifest['files']),'files; scoped imports and provenance tests passed.')
