"""Local Phase5 dataset API. Keep the query allowlist explicit."""
import csv
import json
from pathlib import Path
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF, RDFS, SKOS, XSD, DCTERMS

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://example.org/tourism-kge/'
U, T, R, V, K, P, F = [Namespace(BASE + x + '/') for x in
    ('upstream','type','relation','value','concept','pilot','pilot/field')]
MODEL = 'model/02_Knowledge_Teleontology_v1_1.ttl'
BASE_GRAPHS = ('aligned/evidence_and_values.ttl', 'aligned/retained_examples.ttl')
LIVE = (MODEL, *BASE_GRAPHS, 'graph/phase5.ttl')

def rows(file):
    with (ROOT/file).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def keyed(file, key):
    return {r[key]:r for r in rows(file)}

def write_rows(file, records):
    recs = list(records)
    with (ROOT/file).open('w', encoding='utf-8-sig',newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(recs[0]))
        w.writeheader()
        w.writerows(recs)

def graph(files=LIVE):
    g=Graph()
    for path in files:
        g.parse(ROOT/path, format='turtle')
    return g

def write_graph(g,path):
    # Absolute N-Triples is a subset of Turtle. Stable order makes reruns comparable.
    (ROOT/path).write_text('\n'.join(sorted(g.serialize(format='nt').splitlines()))+'\n',encoding='utf8')

def short(node):
    return str(node).rsplit('/',1)[-1]

def claim_id(n):
    return f'CLM-{n:03}'

def row_node(n):
    return P['row-'+claim_id(n)]

def evidence(n):
    return U[f'EVD-{n:03}']

def entity(key):
    return (P if key.startswith('E-') else U)[key]

def quoted(g,subject=None,predicate=None,obj=None):
    selector = (R.R044,subject) if subject is not None else (R.R045,predicate) if predicate is not None else (R.R046,obj)
    nodes=g.subjects(*selector) if selector[1] is not None else g.subjects(RDF.type,T.C025)
    for st in set(nodes):
        if (st,RDF.type,T.C025) not in g: continue
        s,p,o=(g.value(st,k) for k in (R.R044,R.R045,R.R046))
        if all(a is None or a==b for a,b in zip((subject,predicate,obj),(s,p,o))):
            yield st,s,p,o
