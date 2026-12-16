"""Generate one entirely synthetic RDF identity path. Mutations are applied only in memory."""
from common import *
D=Namespace('https://example.org/tourism-kge/synthetic/p5/')
def fixture():
    g=Graph()
    for n,t in [(D.advertiser,T.C016),(D.legal,T.C018),(D.record,T.C019),(D.publisher,T.C091),(D.registry,T.C091)]:
        g.add((n,RDF.type,t))
    for key,s,p,o,source in [('bridge',D.advertiser,R.R035,D.legal,D.publisher),
                             ('records',D.record,R.R036,D.legal,D.registry),
                             ('numberA',D.legal,R.R037,Literal('TEST-001',datatype=XSD.string),D.publisher),
                             ('numberB',D.record,R.R037,Literal('TEST-001',datatype=XSD.string),D.registry)]:
        st=D[key];ev=D['evidence-'+key];doc=D['doc-'+short(source)]
        for a,b in [(RDF.type,T.C025),(R.R044,s),(R.R045,p),(R.R046,o),(R.R047,ev),(R.R048,V.C077)]:g.add((st,a,b))
        for a,b in [(RDF.type,T.C026),(R.R068,doc),(R.R049,Literal('2026-11-19',datatype=XSD.date)),(R.R054,Literal('Isolated synthetic fixture / '+key))]:g.add((ev,a,b))
        g.add((doc,RDF.type,T.C090));g.add((doc,R.R069,source))
        if p==R.R037:g.add((st,P.issuer,D.registry));g.add((st,P.identifierScheme,Literal('synthetic business ID')))
        if p==R.R036:g.add((st,P.officialRegister,D.registry))
    return g
if __name__=='__main__':write_graph(fixture(),'checks/fixtures/cq09_identity.ttl')
