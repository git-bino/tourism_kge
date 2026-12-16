"""Build an isolated, fully reified RDF fixture; replay controlled graph changes via extract()."""
from decimal import Decimal
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, XSD
from common import F, P, R, ROOT, T, U, V, graph, MODEL, write_graph
from f06 import CATEGORIES

S=Namespace('https://example.org/tourism-kge/synthetic/p5-v11/')
FILE='checks/fixtures/f06_qualified.ttl'
class Fixture:
    def __init__(self):
        self.g=Graph();self.count=0
        for node,cls in ((S.doc,T.C090),(S.provider,T.C091),(U.D,T.C005),(U.TurtleRock,T.C002),
                         (U.AryabalItineraryStop,T.C002),(U.Nalaikh,T.C001),(U.SukhbaatarSquare,T.C001)):
            self.g.add((node,RDF.type,cls))
        self.g.add((S.doc,R.R069,S.provider));self.g.add((S.provider,F.type,Literal('Operator')))
        for pred in [P.lengthMeasurement,P.inventoryMember,P.inventoryClass,P.enumerationComplete,P.providerSource]:
            self.g.add((pred,RDF.type,RDF.Property))
    def emit(self,s,p,o):
        self.count+=1
        st=S['statement-'+str(self.count)];ev=S['evidence-'+str(self.count)]
        for k,val in [(RDF.type,T.C025),(R.R044,s),(R.R045,p),(R.R046,o),(R.R047,ev),(R.R048,V.C077)]:
            self.g.add((st,k,val))
        for k,val in [(RDF.type,T.C026),(R.R068,S.doc),(R.R049,Literal('2026-11-18',datatype=XSD.date)),(R.R054,Literal('Synthetic only / fact '+str(self.count)))]:
            self.g.add((ev,k,val))
        return st
    def place(self,node,cls,lat,lon):
        self.g.add((node,RDF.type,cls));p=S['point-'+node.split('/')[-1]]
        self.g.add((p,RDF.type,T.C003))
        for s,k,o in [(node,R.R001,p),(p,R.R003,Literal(Decimal(str(lat)),datatype=XSD.decimal)),(p,R.R004,Literal(Decimal(str(lon)),datatype=XSD.decimal)),(p,R.R005,Literal('WGS84'))]:
            self.emit(s,k,o)
        return p
    def distance(self,key,origin,target,metres,method=V.C046):
        node=S['distance-'+key];self.g.add((node,RDF.type,T.C027))
        for p,o in [(R.R007,origin),(R.R008,target),(R.R009,method),(R.R010,Literal(Decimal(str(metres)),datatype=XSD.decimal)),(R.R011,Literal('m'))]:
            self.emit(node,p,o)
        return node
    def inventory(self,key,kind,members):
        c=S['inventory-'+key];self.g.add((c,RDF.type,T.C029))
        self.emit(c,R.R057,U.D);self.emit(c,R.R058,Literal('Enumerated synthetic roster for '+key))
        self.emit(c,P.enumerationComplete,Literal(True))
        self.emit(c,R.R056 if kind in CATEGORIES.values() else P.inventoryClass,kind)
        for m in members:self.emit(c,P.inventoryMember,m)
    def route(self,key,path,mode):
        route=S[key];self.g.add((route,RDF.type,T.C006))
        for i,(a,b) in enumerate(zip(path,path[1:]),1):
            leg=S[key+str(i)];self.g.add((leg,RDF.type,T.C007));self.emit(route,R.R012,leg)
            for p,o in [(R.R013,a),(R.R014,b),(R.R015,Literal(i)),(R.R016,mode),(R.R064,V.C065)]:self.emit(leg,p,o)
        return route

def build_fixture():
    f=Fixture();source=f.place(U.TurtleRock,T.C002,47.91,107.42)
    f.emit(source,R.R002,V.C042)
    for lang,text in [('mn','Туршилтын хад'),('en','Fixture rock')]:f.emit(U.TurtleRock,R.R059,Literal(text,lang=lang))
    first=f.place(S.mid,T.C001,47.91,107.422)
    f.place(U.AryabalItineraryStop,T.C002,47.91,107.44)
    f.route('walk',[U.TurtleRock,S.mid,U.AryabalItineraryStop],V.C049)
    measure=f.distance('walk1',source,first,131,V.C047);f.emit(S.walk1,P.lengthMeasurement,measure)
    f.route('road',[U.SukhbaatarSquare,U.Nalaikh,U.TurtleRock],V.C050)
    attractions=[]
    for i,m in enumerate([100,200,300,300,600]):
        n=S['attraction'+str(i)];p=f.place(n,T.C002,47.91+i*.001,107.424)
        f.distance('a'+str(i),source,p,m);attractions.append(n)
    f.inventory('attractions',T.C002,attractions+[U.TurtleRock])
    p=f.place(S.lodge,T.C021,47.92,107.43);f.distance('lodge',source,p,5000)
    f.g.add((S.toilet,RDF.type,T.C020));f.emit(S.lodge,R.R038,S.toilet);f.emit(S.toilet,R.R039,V.C063)
    f.emit(S.toilet,R.R040,V.C055);f.emit(S.lodge,R.R061,Literal('summer'))
    foods=[]
    for i,m in enumerate([700,800,900,5200]):
        n=S['food'+str(i)];p=f.place(n,T.C022,47.915,107.42+i*.001)
        f.distance('f'+str(i),source,p,m);foods.append(n)
    f.emit(foods[0],P.providerSource,S.provider);f.emit(foods[0],R.R064,V.C067);f.inventory('dining',T.C022,foods)
    for i,(cat,val) in enumerate(CATEGORIES.items()):
        fac=S['facility'+str(i)];p=f.place(fac,T.C020,47.915,107.421)
        f.distance('service'+str(i),source,p,120+i);f.emit(fac,R.R039,val);f.emit(fac,R.R064,V.C065)
        if val==V.C063:f.emit(fac,R.R040,V.C056)
        members=[fac]
        if i==0:
            farther=S.farFuel;fp=f.place(farther,T.C020,47.917,107.422)
            f.distance('farFuel',source,fp,350);f.emit(farther,R.R039,val);f.emit(farther,R.R064,V.C065)
            members.append(farther)
        f.inventory('service'+str(i),val,members)
    f.g.add((S.ride,RDF.type,T.C013));f.place(S.field,T.C001,47.85,107.60)
    for p,o in [(R.R040,V.C057),(R.R041,V.C053),(R.R042,S.field)]:f.emit(S.ride,p,o)
    write_graph(f.g,FILE)

def cases(test):
    from query import CUT, Observations, extract
    model=graph([MODEL]);fixture=graph([FILE])
    def modify(g,s,p,old,new=None,when=None):
        for st in set(g.subjects(R.R044,s)):
            if (st,R.R045,p) in g and (st,R.R046,old) in g:
                if when:
                    g.set((g.value(st,R.R047),R.R049,Literal(when,datatype=XSD.date)))
                elif new is not None:g.set((st,R.R046,new))
                else:g.remove((st,None,None))
    def check(key,q,exp,project,mutation=None,category='fuel',cutoff=CUT):
        def evaluate():
            g=Graph();g+=model;g+=fixture
            if mutation:mutation(g)
            r=extract(Observations(g,cutoff),q,category=category,dataset_label='isolated synthetic RDF')
            return project(r)
        test('F06-'+key,'checks/fixtures/f06_qualified.ttl / '+key,exp,evaluate)
    status=lambda r:r['source_sufficiency']
    ranks=lambda r:[x['rank'] for x in r['structured']['qualified_ranks']]
    labels=lambda r:[x['iri'] for x in r['structured']['qualified_ranks']]
    positive='Source answer'
    p0=S['point-TurtleRock']
    check('01-entry','CQ01',([47.91,107.42],positive),lambda r:(r['structured']['entries'][0]['coordinates'],status(r)))
    check('01-marker','CQ01','Partial',status,lambda g:modify(g,p0,R.R002,V.C042,V.C041))
    check('01-no-datum','CQ01','Partial',status,lambda g:modify(g,p0,R.R005,Literal('WGS84')))
    check('01-missing-label','CQ01','Partial',status,lambda g:modify(g,U.TurtleRock,R.R059,Literal('Fixture rock',lang='en')))
    check('01-cutoff','CQ01','Gap',status,cutoff='2026-11-17')
    check('02-continuity','CQ02',([str(S.walk1),str(S.walk2)],131.0,None),
          lambda r:([x['leg'] for x in r['structured']['routes'][0]['legs']],r['structured']['routes'][0]['legs'][0]['length_m'],r['structured']['routes'][0]['length_m']))
    check('02-wrong-mode','CQ02','Partial',status,lambda g:modify(g,S.walk1,R.R016,V.C049,V.C050))
    check('02-planned','CQ02','Partial',status,lambda g:modify(g,S.walk2,R.R064,V.C065,V.C064))
    check('02-broken-junction','CQ02','Partial',status,lambda g:modify(g,S.walk2,R.R013,S.mid,U.Nalaikh))
    check('02-duplicate-seq','CQ02','Partial',status,lambda g:modify(g,S.walk2,R.R015,Literal(2),Literal(1)))
    check('02-late-leg','CQ02','Partial',status,lambda g:modify(g,S.walk1,R.R064,V.C065,when='2026-11-20'))
    check('03-third-tie','CQ03',[1,2,3,3],ranks)
    check('03-no-entry','CQ03',[],ranks,lambda g:modify(g,p0,R.R002,V.C042,V.C045))
    check('03-unknown-inventory','CQ03',[],ranks,lambda g:modify(g,S['inventory-attractions'],P.enumerationComplete,Literal(True),Literal(False)))
    check('03-wrong-metric','CQ03','Haversine R=6371000 m',
          lambda r:next(x['method'] for x in r['structured']['qualified_ranks'] if x['iri']==str(S.attraction0)),
          lambda g:modify(g,S['distance-a0'],R.R009,V.C046,V.C047))
    check('04-correct-road','CQ04',positive,status)
    check('04-missing-via','CQ04','Partial',status,lambda g:(modify(g,S.road1,R.R014,U.Nalaikh,S.mid),modify(g,S.road2,R.R013,U.Nalaikh,S.mid)))
    check('04-cycling','CQ04','Partial',status,lambda g:modify(g,S.road1,R.R016,V.C050,V.C051))
    check('04-reversed-start','CQ04','Partial',status,lambda g:modify(g,S.road1,R.R013,U.SukhbaatarSquare,U.TurtleRock))
    check('10-inclusive-5km','CQ10',([5000.0],['summer']),lambda r:([x['distance_m'] for x in r['structured']['qualified_ranks']],r['structured']['qualified_ranks'][0]['season']))
    check('10-outside-radius','CQ10',[],ranks,lambda g:modify(g,S['distance-lodge'],R.R010,Literal(Decimal('5000')),Literal(Decimal('5000.01'))))
    check('10-public-only','CQ10',[],ranks,lambda g:modify(g,S.toilet,R.R040,V.C055,V.C056))
    check('10-wrong-amenity','CQ10',[],ranks,lambda g:modify(g,S.toilet,R.R039,V.C063,V.C058))
    check('11-top-three','CQ11',[str(S.food0),str(S.food1),str(S.food2)],labels)
    check('11-open-or-unknown','CQ11',[['C067'],['unknown'],['unknown']],lambda r:[x['provider_stated_operating_state'] for x in r['structured']['qualified_ranks']])
    check('11-nonprovider','CQ11',['unknown'],lambda r:r['structured']['qualified_ranks'][0]['provider_stated_operating_state'],
          lambda g:g.set((S.provider,F.type,Literal('directory'))))
    check('11-outside-D','CQ11',[str(S.food1),str(S.food2)],labels,
          lambda g:modify(g,S['point-food0'],R.R003,Literal(Decimal('47.915')),Literal(Decimal('47.84'))))
    for i,cat in enumerate(CATEGORIES):
        check('12-nearest-'+str(i),'CQ12',[str(S['facility'+str(i)])],labels,category=cat)
    check('12-planned','CQ12',[str(S.farFuel)],labels,lambda g:modify(g,S.facility0,R.R064,V.C065,V.C064))
    check('12-public-access','CQ12',[],ranks,lambda g:modify(g,S.facility5,R.R040,V.C056,V.C055),category='public toilet')
    check('12-scope','CQ12',[],ranks,lambda g:modify(g,S['inventory-service0'],R.R057,U.D,S.other))
    check('12-different-category','CQ12',[str(S.farFuel)],labels,lambda g:modify(g,S.facility0,R.R039,V.C058,V.C059))
    check('14-beginner-site-boundary','CQ14',[str(S.ride)],lambda r:[x['offer'] for x in r['structured']['matches']])
    check('14-site-outside','CQ14','Partial',status,lambda g:modify(g,S['point-field'],R.R003,Literal(Decimal('47.85')),Literal(Decimal('47.849'))))
    check('14-office-only','CQ14','Partial',status,lambda g:modify(g,S.ride,R.R042,S.field))
    check('14-wrong-activity','CQ14','Partial',status,lambda g:modify(g,S.ride,R.R041,V.C053,V.C054))
    check('14-cutoff','CQ14','Partial',status,lambda g:modify(g,S.ride,R.R042,S.field,when='2026-11-20'))
    check('11-third-tie','CQ11',[1,2,3,3],ranks,
          lambda g:modify(g,S['distance-f3'],R.R010,Literal(Decimal('5200')),Literal(Decimal('900'))))
    check('11-unrelated-operator','CQ11',['unknown'],lambda r:r['structured']['qualified_ranks'][0]['provider_stated_operating_state'],
          lambda g:modify(g,S.food0,P.providerSource,S.provider,S.otherProvider))
    check('12-nearest-tie','CQ12',[1,1],ranks,
          lambda g:modify(g,S['distance-farFuel'],R.R010,Literal(Decimal('350')),Literal(Decimal('120'))))
    check('12-single-unlocated-blocks-rank','CQ12',[],ranks,
          lambda g:modify(g,S.farFuel,R.R001,S['point-farFuel']))
    check('12-covered-no-match','CQ12',(positive,[]),lambda r:(status(r),r['structured']['qualified_ranks']),
          lambda g:modify(g,S.facility5,R.R040,V.C056,V.C055),category='public toilet')
    check('03-different-evidence-basis','CQ03',[],ranks,
          lambda g:[g.set((st,R.R048,V.C080)) for st in list(g.subjects(R.R044,p0)) if g.value(st,R.R045)==R.R005])
    check('01-direct-edge-only','CQ01',False,lambda r:bool(r['structured']['entries']),
          lambda g:(modify(g,p0,R.R002,V.C042),g.add((p0,R.R002,V.C042))))
    check('01-sourced-proof','CQ01',True,lambda r:all(x['locators'] and x['document']==str(S.doc) and x['checked']=='2026-11-18' for x in r['structured']['rdf_evidence_examined']) and bool(r['structured']['rdf_evidence_examined']))
if __name__=='__main__':build_fixture()
