"""Read-only pilot queries. All asserted domain edges below are cutoff-filtered quoted observations."""
import argparse
import math
from datetime import date
from collections import defaultdict
from common import *
import f06

CUT='2026-11-19'
BUS_DAY='2026-07-15'
LODGE_DAY='2026-12-05'
CATEGORY={'fuel':V.C058,'grocery/water':V.C059,'repair':V.C060,'clinic':V.C061,'pharmacy':V.C062,'public toilet':V.C063}

class Observations:
    def __init__(self,g,cutoff):
        self.g=g;self.cutoff=date.fromisoformat(cutoff);self.view=Graph();self.records={};self.sources=defaultdict(set)
        self.claims_by_ev=defaultdict(set)
        self.statement_evidence=defaultdict(list)
        for node in g.subjects(RDF.type,P.SourceRow):
            e=g.value(node,P.evidence); cid=str(g.value(node,F.CLM_ID))
            if e and self.known(e):
                self.records[cid]=node;self.claims_by_ev[e].add(cid)
        for st,s,p,o in quoted(g):
            evs=list(g.objects(st,R.R047))
            if evs and all(self.known(e) for e in evs):
                self.view.add((s,p,o))
                self.statement_evidence[s,p,o].append((st,tuple(evs)))
                for e in evs:self.sources[s,p,o].update(self.claims_by_ev[e])
    def known(self,e):
        x=self.g.value(e,R.R049)
        return x is not None and x.toPython()<=self.cutoff and self.g.value(e,R.R068) is not None and bool(self.g.value(e,R.R054))
    def facts(self,s,p):
        return sorted(self.view.objects(s,p),key=str)
    def fields(self,c):
        n=self.records.get(c)
        if not n:return {}
        return {short(p):str(o) for p,o in self.g.predicate_objects(n) if str(p).startswith(str(F))}
    def label(self,n):
        return str(self.g.value(n,P.displayLabel) or next(iter(self.g.objects(n,RDFS.label)),short(n)))

def identity(g,advertiser,registry,cut):
    q=(ROOT/'queries/identity_path.rq').read_text()
    bindings={'advertiser':advertiser,'registrySource':registry,'cutoff':Literal(cut,datatype=XSD.date)}
    paths=list(g.query(q,initBindings=bindings))
    # Check the identity path's endpoint types even when a reversed or mistyped edge fails the SELECT.
    for p,st,ot in [(R.R035,T.C016,T.C018),(R.R036,T.C019,T.C018)]:
        for _,s,_,o in quoted(g,predicate=p):
            if (s,RDF.type,st) not in g or (o,RDF.type,ot) not in g:
                return 'validation failure',[]
    bridges={o for st,s,p,o in quoted(g,advertiser,R.R035) if any(
        (d:=g.value(e,R.R049)) is not None and str(d)<=cut and g.value(e,R.R054) and g.value(e,R.R068)
        for e in g.objects(st,R.R047))}
    if len(bridges)>1:return 'conflicting evidence',[]
    if not paths:return 'unresolved identity',[]
    numbers={(str(r.entityNumber),str(r.recordNumber),r.system,str(r.scheme)) for r in paths}
    distinct={(r.legal,r.record) for r in paths}
    status='verified match' if len(numbers)==1 and len(distinct)==1 and all(a==b for a,b,_,_ in numbers) else 'conflicting evidence'
    return status,[{str(k):str(v) for k,v in row.asdict().items()} for row in paths]

def notice(v,day):
    d=date.fromisoformat(day);states=set(); intervals=[]
    for notice in v.view.subjects(R.R053,U.Lodge):
        for iv in v.facts(notice,R.R050):
            for a in v.facts(iv,R.R051):
                for b in v.facts(iv,R.R052):
                    if a.toPython()>=b.toPython():raise ValueError('reversed notice interval')
                    for state in v.facts(notice,R.R064):
                        intervals.append([str(a),str(b),short(state)])
                        if a.toPython()<=d<b.toPython():states.add(short(state))
    labels={'C068':'closed','C067':'open','C069':'conditional'}
    result='conflicting notices' if len(states)>1 else 'provider-stated '+labels.get(next(iter(states)),'unknown') if states else 'unknown at cutoff'
    return result,intervals

def service(v,question,day):
    d=Literal(date.fromisoformat(day));reverse=question=='CQ06'
    expected=('Melkhii Khad','119 Kindergarten') if reverse else ('119 Kindergarten','Melkhii Khad')
    applicable={}
    for service,_,calendar in v.view.triples((None,R.R018,None)):
        if (calendar,R.R019,d) not in v.view:continue
        direction={str(x) for x in v.facts(service,R.R020)}
        if ('return' if reverse else 'outbound') not in direction:continue
        for board in v.facts(service,R.R023):
            for drop in v.facts(service,R.R024):
                if not all(v.facts(x,R.R021) for x in [board,drop]):continue
                if not all(label in {str(t) for t in v.facts(x,R.R059)} for x,label in zip((board,drop),expected)):continue
                for version in v.facts(service,R.R062):
                    departures=[]
                    for dep in v.view.subjects(R.R022,service):
                        if (dep,R.R023,board) in v.view and 'Asia/Ulaanbaatar' in map(str,v.facts(dep,R.R026)):
                            departures.extend(str(t) for t in v.facts(dep,R.R025))
                    # Closure of a published timetable cannot be inferred merely from a list of times.
                    complete=any(v.known(e) for e in v.g.objects(service,P.completeTimetableEvidence))
                    applicable[str(version)]=max(departures) if departures and complete else None
    if not reverse:return (', '.join(sorted(applicable)) or 'service unconfirmed'),applicable
    if not applicable or None in applicable.values():return 'last return unknown',applicable
    times=set(applicable.values());return (next(iter(times)) if len(times)==1 else 'conflicting timetables'),applicable

def point(v,p):
    a=v.facts(p,R.R003);b=v.facts(p,R.R004)
    return [float(a[0]),float(b[0])] if len(a)==len(b)==1 else []
def distance(a,b):
    lat,lon,lat2,lon2=map(math.radians,a+b)
    h=math.sin((lat2-lat)/2)**2+math.cos(lat)*math.cos(lat2)*math.sin((lon2-lon)/2)**2
    return 6371000*2*math.asin(math.sqrt(h))
def extract(v,q,day=None,category='fuel',dataset_label='executed on real pilot'):
    qs=keyed('registers/CQCoverage.csv','CQ_ID')[q]
    import re
    inputs=list(dict.fromkeys(re.findall(r'CLM-\d+',qs['source_chain'])))
    if q in ('CQ03','CQ10','CQ11','CQ12'):inputs=list(dict.fromkeys(inputs+['CLM-016','CLM-094']))
    available={c:v.fields(c) for c in inputs if c in v.records}
    evidence={c:{k:r[k] for k in ('EVD_ID','DOC_ID','locator','source_claim','checked_at','conditions')} for c,r in available.items()}
    a=v.view;data={}; status='Partial'; answer=''
    gap=qs['open_evidence']
    if q in f06.QUESTIONS:
        status,answer,data,gap=f06.evaluate(v,q,available,category)
        for item in data['rdf_evidence_examined']:
            for c in item['claim_ids']:
                if c not in evidence:
                    row=v.fields(c)
                    evidence[c]={k:row.get(k,'') for k in ('EVD_ID','DOC_ID','locator','source_claim','checked_at','conditions')}
    elif q in ('CQ05','CQ06'):
        answer,data=service(v,q,day or BUS_DAY);status=('Partial' if available else 'Gap') if q=='CQ05' else 'Gap'
        if data and answer not in ('last return unknown','conflicting timetables'):status='Source answer'
    elif q=='CQ07':
        offers=[]
        for offer in a.subjects(R.R014,U.TereljHotel):
            if U.UlaanbaatarCity in v.facts(offer,R.R013) and V.C052 in v.facts(offer,R.R028):
                for actor in a.subjects(R.R027,offer):
                    contacts=[str(x) for x in v.facts(actor,R.R029)]
                    if contacts:offers.append({'provider':v.label(actor),'offer':short(offer),'origin':'Ulaanbaatar','destination':'Terelj Hotel','contact':contacts})
        data={'offers':offers};status='Source answer' if offers else 'Gap'
        answer='Terelj Hotel advertises a chauffeured city transfer. '+offers[0]['contact'][0] if offers else 'No evidenced matching transfer.'
    elif q=='CQ08':
        offers=[]
        for product in a.subjects(R.R030,U.TurtleRock):
            if not (U.AryabalItineraryStop in v.facts(product,R.R030) and any(str(x)=='en' for x in v.facts(product,R.R031)) and
                any(float(x)==1 for x in v.facts(product,R.R032)) and all(U.UlaanbaatarCity in v.facts(product,p) for p in (R.R013,R.R014))):continue
            for provider in a.subjects(R.R027,product):
                offers.append({'product':v.label(product),'provider':v.label(provider),'included_places':[short(x) for x in v.facts(product,R.R030)],
                    'external_stop': 'Chinggis Khaan Statue' if U.StatueComplexStop in v.facts(product,R.R030) and 'CLM-086' in available else ''})
        data={'products':offers};status='Source answer' if offers else 'Gap'
        answer='; '.join(x['provider']+' / '+x['product']+' — UB day trip, Turtle Rock, Aryabal and English guide. External stop: '+x['external_stop'] for x in offers) or 'No evidenced matching product.'
    elif q=='CQ09':
        actor=list(a.subjects(R.R027,U.TICProduct))
        answer,paths=identity(v.g,actor[0],U['SRC-010'],v.cutoff.isoformat()) if len(actor)==1 else ('unresolved identity',[])
        status='Unresolved identity' if answer=='unresolved identity' else answer
        data={'advertiser':list(map(str,actor)),'paths':paths,'official_registry':str(U['SRC-010'])}
    elif q=='CQ13':
        activities=[]
        if U.LodgeActivityOffer in v.facts(entity('E-102'),R.R027):
            for value in v.facts(U.LodgeActivityOffer,R.R041):
                if value not in (V.C053,V.C054):activities.append(next((str(x) for x in v.g.objects(value,RDFS.label) if x.language=='en'),short(value)))
        data={'activities':activities,'season_interval':notice(v,LODGE_DAY)[1],'offer':str(U.LodgeActivityOffer)}
        answer='Terelj Lodge advertises '+', '.join(activities)+'. Timing requires provider arrangements.' if activities else 'No evidenced activity list.'
        status='Source answer' if activities else 'Gap'
    elif q=='CQ15':
        answer,intervals=notice(v,day or LODGE_DAY);data={'intervals_start_inclusive_end_exclusive':intervals}
        status='Gap' if answer=='unknown at cutoff' else 'Conflict' if answer=='conflicting notices' else 'Source answer'
    if q not in f06.QUESTIONS and not evidence and status=='Partial':status='Gap'
    return dict(CQ_ID=q,question=qs['question'],answer_contract=qs['answer_format'],conditions=qs['conditions'],eligibility=qs['eligibility'],
        model_expressibility=qs['model_coverage'],query_ref=('code/f06.py#evaluate/'+q if q in f06.QUESTIONS else 'code/query.py#extract/'+q)+(' + queries/identity_path.rq' if q=='CQ09' else ''),
        travel_day=(day or BUS_DAY) if q in ('CQ05','CQ06') else (day or LODGE_DAY) if q=='CQ15' else '',
        cutoff=v.cutoff.isoformat(),run=dataset_label,source_sufficiency=status,answer=answer,
        structured=data,reviewed_evidence=evidence,remaining_gap=gap,rule=qs['rule_id'])

def all_results(g):
    v=Observations(g,CUT)
    return [extract(v,f'CQ{i:02}') for i in range(1,16)]

def save_results():
    g=graph();answers=all_results(g)
    (ROOT/'results/cq_answers.json').write_text(json.dumps(answers,indent=2,ensure_ascii=False)+'\n')
    write_rows('results/cq_matrix.csv',({**r,'structured':json.dumps(r['structured'],ensure_ascii=False),
        'reviewed_evidence':' | '.join(c+' > '+f['EVD_ID']+' > '+f['DOC_ID']+' > '+f['locator'] for c,f in r['reviewed_evidence'].items())} for r in answers))
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('cq',nargs='?',default='all')
    parser.add_argument('--day');parser.add_argument('--cutoff',default=CUT);parser.add_argument('--category',choices=CATEGORY,default='fuel')
    args=parser.parse_args();v=Observations(graph(),args.cutoff)
    questions=list(keyed('registers/CQCoverage.csv','CQ_ID')) if args.cq=='all' else [args.cq.upper()]
    print(json.dumps([extract(v,q,args.day,args.category) for q in questions],ensure_ascii=False,indent=2))
