"""Checks on the delivered graph, source registers, query branches and isolated RDF mutations."""
import hashlib
import sys
import re
from collections import Counter
from decimal import Decimal
from datetime import date
from rdflib.namespace import OWL
from rdflib.util import from_n3
from pyshacl import validate as shacl
from common import *
from query import Observations,extract,all_results,identity,CUT,notice,distance,CATEGORY
from fixture import D
from build import build

def run():
    tests=[]
    def test(name,inputs,expected,fn,limit=''):
        try:
            actual=fn()
            check='PASS' if actual==expected else 'FAIL'
        except Exception as e:
            check='FAIL';actual=repr(e)
        tests.append(dict(test_id=name,input=inputs,expected=expected,observed=actual,result=check,remaining=limit))
    g=graph();v=Observations(g,CUT);m=graph([MODEL])
    claims=keyed('aligned/claims.csv','CLM_ID');filt=rows('provenance/filtering.csv')
    extracted=keyed('provenance/extracted_claims.csv','CLM_ID');evs=keyed('provenance/evidence.csv','EVD_ID')
    doc=keyed('provenance/documents.csv','DOC_ID');src=keyed('provenance/source_register.csv','SRC_ID')
    entity_rows=rows('mapping/entity_register.csv');cross=rows('mapping/source_to_entity.csv')
    sts=rows('mapping/statement_mapping.csv');journal=rows('mapping/row_disposition.csv')
    prev=rows('aligned/statement_index.csv')
    test('INPUT-filter','97 CLM filtering rows',[45,46,6],lambda:[sum(r['input_id'].startswith('CLM-') and r['disposition']==s for r in filt) for s in ['retained','contextual-use','excluded']])
    excluded={r['input_id'] for r in rows('mapping/excluded_history.csv')}
    test('INPUT-partition','original, selected and excluded claim keys',True,lambda:set(extracted)==set(claims)|excluded and not set(claims)&excluded and len(excluded)==6)
    test('ROW-coverage','row disposition / row IRIs / primary mentions',True,lambda:len(journal)==91 and set(claims)=={r['CLM_ID'] for r in journal}=={short(n)[4:] for n in g.subjects(RDF.type,P.SourceRow)} and all(any(x['source_row']==r['CLM_ID'] and x['pilot_iri']==r['primary_referent'] for x in cross) for r in journal))
    test('ROW-prior-partition','ID join to statement index',[43,48,58],lambda:[len({r['CLM_ID'] for r in prev}),len(set(claims)-{r['CLM_ID'] for r in prev}),len(prev)])
    test('LINEAGE-original','previous 58, one-to-one preserved IRIs and graph terms',True,lambda:all(
        (st:=URIRef(r['statement_iri'])) and (g.value(st,R.R044),g.value(st,R.R045),str(g.value(st,R.R046)),g.value(st,R.R047))==
        (URIRef(r['subject_iri']),R[r['relation_id']],r['object_value'],U[r['EVD_ID']]) for r in prev) and
        {(r['old_iri'],r['pilot_iri']) for r in rows('mapping/statement_lineage.csv')}=={(r['statement_iri'],r['statement_iri']) for r in prev})
    test('ROW-raw','all original selected cells; no empty literals inferred',True,lambda:all(
        (str(g.value(P['row-'+c],F[k]))==value if value else g.value(P['row-'+c],F[k]) is None) for c,row in claims.items() for k,value in row.items()))
    test('FIELD-ledger','every field, including blanks, has a mapping decision',True,lambda:{(r['CLM_ID'],r['source_field'],r['raw']) for r in rows('mapping/field_mapping.csv')}=={(c,k,val) for c,r in claims.items() for k,val in r.items()})
    test('ID-unique','entity, mention, mapping, statement and row keys',True,lambda:all(len(table)==len({r[k] for r in table}) for table,k in [(entity_rows,'pilot_iri'),(cross,'mention_id'),(sts,'mapping_id'),(sts,'statement'),(journal,'row_iri')]))
    test('ID-crosswalk','crosswalk → entity and source EVD',True,lambda:all(r['pilot_iri'] in {x['pilot_iri'] for x in entity_rows} and r['EVD_ID']==claims[r['source_row']]['EVD_ID'] and (URIRef(r['pilot_iri']),None,None) in g for r in cross))
    test('ID-names','DOC-009 L64 and DOC-002 L22',True,lambda:all((s:=set(v.facts(U.TurtleRock,R.R059))) and x in s for x in [Literal('Turtle Rock',lang='en'),Literal('Мэлхий хад',lang='mn'),Literal('Melkhi Khad',lang='en')]))
    test('ID-legal-merge','CLM-063/064 field and record assignment',True,lambda:all(g.value(row_node(i),P.resolvedLegalEntity)==U.Registered2782111 for i in [63,64]) and str(v.facts(U.Registered2782111,R.R037)[0])==str(v.facts(U.Registry2782111,R.R037)[0])=='2782111' and U.Registered2782111 in v.facts(U.Registry2782111,R.R036))
    test('ID-separate','closure / transfer destination / Hills coordinate subject',3,lambda:len({v.facts(entity('E-101'),R.R053)[0],v.facts(U.CityToHotelTransfer,R.R014)[0],next(v.view.subjects(R.R001,U['Point-CLM-087']))}))
    test('ID-no-equivalence','candidate graph; owl:sameAs',0,lambda:len(list(g.triples((None,OWL.sameAs,None)))))
    test('STMT-term','statement ledger and literal language/datatype',True,lambda:all(g.value(URIRef(r['statement']),R.R046)==from_n3(r['term']) and g.value(URIRef(r['statement']),R.R047)==U[r['EVD_ID']] for r in sts))
    test('STMT-no-direct-promotion','every qualified subject/predicate/object',0,lambda:sum((s,p,o) in g for _,s,p,o in quoted(g)))
    test('STMT-duplicates','duplicate proposition with same exact source evidence',0,lambda:len(sts)-len({(r['target_entity'],r['property'],r['term'],r['EVD_ID']) for r in sts}))
    test('STMT-line-count','statement nodes and statement mapping match',True,lambda:{str(x) for x in g.subjects(RDF.type,T.C025)}=={r['statement'] for r in sts})
    test('PROV-97','original CLM → EVD → DOC, including excluded; DOC → SRC or internal inputs',True,lambda:len(extracted)==len(evs)==97 and all(evs[a['EVD_ID']]['CLM_ID']==c and (d:=doc[evs[a['EVD_ID']]['DOC_ID']]) and (d['SRC_ID'] in src or d['DOC_ID']=='DOC-028') and evs[a['EVD_ID']]['locator'] for c,a in extracted.items()))
    test('PROV-RDF','R047/R068/R069; typed dates and locators for all selected statements',True,lambda:all((g.value(URIRef(r['statement']),R.R047),g.value(U[r['EVD_ID']],R.R068))==(U[r['EVD_ID']],U[r['DOC_ID']]) and (r['SRC_ID']=='' or (U[r['DOC_ID']],R.R069,U[r['SRC_ID']]) in g) and g.value(U[r['EVD_ID']],R.R049).datatype==XSD.date and bool(list(g.objects(U[r['EVD_ID']],R.R054))) for r in sts))
    test('PROV-locators','91 selected observations to exact locator in retained extracts',True,lambda:all(
        any(z['EVD_ID']==a['EVD_ID'] and z['locator']==a['locator'] for z in json.loads((ROOT/('provenance/materials/'+a['DOC_ID']+'_retained.json')).read_text())['evidence']) for a in claims.values()))
    test('LEX-26','26 source terms and SKOS concept IRIs',26,lambda:sum((URIRef(a['skos_concept_iri']),RDF.type,SKOS.Concept) in g and (U[a['term_id']],P.lexicalConcept,URIRef(a['skos_concept_iri'])) in g for a in rows('aligned/lexical_terms.csv')))
    test('FIELD-dates','separate source publication, validity, evidence check; parsed ISO endpoints where present',True,lambda:all(date.fromisoformat(a[k]).isoformat()==a[k] for a in claims.values() for k in ['checked_at','valid_from_source','valid_to_source'] if a[k]))
    test('CALC-lineage','CALC-001…003; two original rows each, both coordinate components',True,lambda:all(len(list(g.objects(U[c['CALC_ID']],P.inputRow)))==2 and all(len(list(g.objects(st,R.R055)))==4 for st,*_ in quoted(g,U[c['CALC_ID']])) for c in rows('provenance/calculations.csv')))
    test('CALC-units','recompute and round three Haversine distances, km → m',3,lambda:sum(
        round(distance([float(c['latitude_1']),float(c['longitude_1'])],[float(c['latitude_2']),float(c['longitude_2'])])/1000,2)==float(c['distance_km']) and
        str(v.facts(U[c['CALC_ID']],R.R011)[0])=='m' and Decimal(c['distance_km'])*1000==Decimal(str(v.facts(U[c['CALC_ID']],R.R010)[0])) for c in rows('provenance/calculations.csv')))
    test('GEO-normalized','six latitude/longitude pairs in valid angular range; no inferred datum',True,lambda:all(-90<=float(a['latitude'])<=90 and -180<=float(a['longitude'])<=180 for a in claims.values() if a['latitude']) and not list(v.view.triples((None,R.R005,None))))
    test('SEPARATE-status','Closed/Advertised/GuestOnly appear on their intended dimensions; no delivery event',True,lambda:V.C068 in v.facts(entity('E-101'),R.R064) and V.C066 in v.facts(U.LodgeActivityOffer,R.R067) and V.C055 in v.facts(U.DeluxeGerToilet,R.R040) and not list(g.subjects(RDF.type,T.C098)))
    test('SHACL-core','PySHACL; union of all four allowlisted graphs, Phase4 shapes, no inference',True,lambda:bool(shacl(g,shacl_graph=m,inference='none',advanced=False)[0]))
    test('LOAD-sparql','fresh load; SELECT in queries/qualified_evidence.rq',len(sts),lambda:len({x.statement for x in graph().query((ROOT/'queries/qualified_evidence.rq').read_text())}))
    test('ISOLATE-synthetic','all input terms / QA fixture namespace on real dataset',0,lambda:sum(isinstance(n,URIRef) and '/synthetic/' in str(n) for tr in g for n in tr))
    test('ISOLATE-derived','AnswerAssessment instances in real query input',0,lambda:len(list(g.subjects(RDF.type,T.C089))))
    test('PATH-coverage','15 repaired CQ evidence paths',15,lambda:sum('provenance/evidence.csv' in a['source_detail'] for a in rows('registers/CQCoverage.csv')))
    test('PATH-fixtures','44 repaired historical fixture references with resolvable IDs',44,lambda:sum((ROOT/(p:=a['input_ref'].split('#')[0])).is_file() and a['test_id'] in (ROOT/p).read_text() for a in rows('registers/Tests.csv') if a['input_ref'].startswith('checks/fixtures/')))
    def case(change):
        h=graph(['checks/fixtures/cq09_identity.ttl'])
        change(h)
        return identity(h,D.advertiser,D.registry,CUT)[0]
    cases=[('positive',lambda h:None,'verified match'),('missing-bridge',lambda h:h.remove((D.bridge,None,None)),'unresolved identity'),
        ('wrong-number',lambda h:h.set((D.numberB,R.R046,Literal('TEST-999',datatype=XSD.string))),'conflicting evidence'),
        ('reverse-R036',lambda h:(h.set((D.records,R.R044,D.legal)),h.set((D.records,R.R046,D.record))),'validation failure'),
        ('wrong-type',lambda h:h.set((D.record,RDF.type,T.C016)),'validation failure'),
        ('wrong-issuer',lambda h:h.set((D.numberA,P.issuer,D.otherIssuer)),'unresolved identity'),
        ('wrong-scheme',lambda h:h.set((D.numberA,P.identifierScheme,Literal('different ID scheme'))),'unresolved identity'),
        ('unofficial',lambda h:h.set((D['doc-registry'],R.R069,D.publisher)),'unresolved identity'),
        ('missing-bridge-evidence',lambda h:h.remove((D.bridge,R.R047,None)),'unresolved identity'),
        ('late-bridge',lambda h:h.set((D['evidence-bridge'],R.R049,Literal('2026-11-20',datatype=XSD.date))),'unresolved identity')]
    for name,change,expected in cases:test('CQ09-'+name,'isolated fixture / '+name,expected,lambda change=change:case(change))
    test('CQ09-real','real TIC product / advertiser to registry via qualified statements','unresolved identity',lambda:extract(v,'CQ09')['answer'])
    for day,cut,out in [('2026-10-16',CUT,'unknown at cutoff'),('2026-10-17',CUT,'provider-stated closed'),('2027-04-19',CUT,'provider-stated closed'),('2027-04-20',CUT,'unknown at cutoff'),('2026-12-05','2026-11-18','unknown at cutoff'),('2026-12-05',CUT,'provider-stated closed')]:
        test('CQ15-'+day+'-'+cut,day+' / '+cut,out,lambda:extract(Observations(g,cut),'CQ15',day)['answer'],'2027 endpoints test interval mechanics only.' if day.startswith('2027') else '')
    for category in CATEGORY:
        test('CQ12-'+category,'real category-specific query, D','Gap',lambda:extract(v,'CQ12',category=category)['source_sufficiency'],'DR01 / DR06')
    test('CQ05-real','July 15; cutoff '+CUT,'service unconfirmed',lambda:extract(v,'CQ05')['answer'])
    test('CQ06-real','July 15; cutoff '+CUT,'last return unknown',lambda:extract(v,'CQ06')['answer'])
    test('CQ08-remove-guide','copy of real graph; remove qualified English-guide statement','Gap',lambda:no_guide(g))
    test('CQ13-activity-count','provider R027 and seven R041 edges',7,lambda:len(extract(v,'CQ13')['structured']['activities']))
    test('CQ15-conflict','isolated mutation: add opposing state on same sourced interval','conflicting notices',lambda:opposing(g))
    test('CQ15-invalid-interval','isolated mutation: reverse the dates','rejected',lambda:reversed_interval(g))
    test('CQ-contracts','15 executed full questions/contracts',15,lambda:sum(bool(r['question'] and r['answer_contract'] and r['rule'] and r['answer'] and r['reviewed_evidence']) for r in all_results(g)))
    test('CQ-coverage','real source sufficiency: source/partial/gap/unresolved',[4,8,2,1],lambda:[Counter(r['source_sufficiency'] for r in all_results(g))[k] for k in ('Source answer','Partial','Gap','Unresolved identity')])
    def reproducible():
        files=list((ROOT/'mapping').glob('*.csv'))+[ROOT/'graph/phase5.ttl']
        hashes=lambda:[hashlib.sha256(f.read_bytes()).hexdigest() for f in files]
        before=hashes();build()
        h=graph();count=len(h)
        for path in LIVE[1:]:h.parse(ROOT/path,format='turtle')
        return before==hashes() and len(h)==count
    test('REBUILD-idempotent','rebuild mappings with identical input; reload instance graphs twice',True,reproducible)
    from f06_cases import cases as f06_cases
    f06_cases(test)
    write_rows('results/validation.csv',tests)
    return tests

def no_guide(g):
    h=Graph();h+=g
    for st,*_ in quoted(h,U['S1-1Offer'],R.R031):h.remove((st,None,None))
    return extract(Observations(h,CUT),'CQ08')['source_sufficiency']
def opposing(g):
    h=Graph();h+=g
    ref=next(quoted(h,entity('E-101'),R.R064))[0]
    for p,o in list(h.predicate_objects(ref)):h.add((D.opposingNotice,p,V.C067 if p==R.R046 else o))
    return notice(Observations(h,CUT),'2026-12-05')[0]
def reversed_interval(g):
    h=Graph();h+=g;st=next(quoted(h,U.LodgeClosureInterval,R.R052))[0]
    h.set((st,R.R046,Literal('2026-01-02',datatype=XSD.date)))
    try:notice(Observations(h,CUT),'2026-12-05')
    except ValueError:return 'rejected'
    return 'accepted'
if __name__=='__main__':
    result=run()
    print(Counter(r['result'] for r in result))
    for r in result:
        if r['result']!='PASS':print(r)
    sys.exit(any(r['result']=='FAIL' for r in result))
