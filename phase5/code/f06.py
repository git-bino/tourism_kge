"""Evidence-qualified implementations of the eight Phase5 audit questions."""
from collections import defaultdict
from math import asin, cos, isfinite, radians, sin, sqrt
from rdflib import Literal, URIRef
from rdflib.namespace import RDF, RDFS, XSD
from common import F, P, R, T, U, V, short

QUESTIONS = {'CQ01', 'CQ02', 'CQ03', 'CQ04', 'CQ10', 'CQ11', 'CQ12', 'CQ14'}
CATEGORIES = {'fuel': V.C058, 'grocery/water': V.C059, 'repair': V.C060,
              'clinic': V.C061, 'pharmacy': V.C062, 'public toilet': V.C063}
WGS84 = {'WGS84', 'WGS1984', 'EPSG:4326', 'URN:OGC:DEF:CRS:EPSG::4326'}
D = U.D

def single(values):
    return values[0] if len(values) == 1 else None

def number(term):
    try:
        x = float(term)
        return x if isfinite(x) else None
    except (TypeError, ValueError, OverflowError):
        return None

def surface_distance(a, b):
    lat, lon, lat2, lon2 = map(radians, (*a, *b))
    h = sin((lat2-lat)/2)**2 + cos(lat)*cos(lat2)*sin((lon2-lon)/2)**2
    return 12742000 * asin(sqrt(min(1, max(0,h))))

class Evidence:
    def __init__(self, observations):
        self.v = observations
        self.used = set()
        self.eligible = defaultdict(set)
        # The existing observation index enforces document, locator and knowledge cutoff.
        # Use two passes so interval boundaries can occur in any Turtle file order.
        base = defaultdict(set)
        for edge, links in observations.statement_evidence.items():
            for st, evs in links:
                if (observations.g.value(st, R.R048) in (V.C077,V.C078,V.C079)
                        and all((e, RDF.type,T.C026) in observations.g for e in evs)):
                    base[edge].add((st, evs))
        self.by_sp = defaultdict(set)
        self.visible_nodes = set()
        for s,p,o in base:
            self.by_sp[s,p].add(o)
        for edge, links in base.items():
            for st, evs in links:
                intervals = set(observations.g.objects(st,R.R050)) | self.by_sp[st,R.R050]
                interval_evs=set()
                valid=True
                for iv in intervals:
                    starts=self.by_sp[iv,R.R051]; ends=self.by_sp[iv,R.R052]
                    if not (len(starts)==1 and len(ends)==1 and
                            str(next(iter(starts)))<=observations.cutoff.isoformat()<str(next(iter(ends)))):
                        valid=False
                        break
                    for p,values in ((R.R051,starts),(R.R052,ends)):
                        for val in values:
                            for _,refs in base[iv,p,val]:interval_evs.update(refs)
                if valid:
                    self.eligible[edge].update(set(evs)|interval_evs)
                    self.visible_nodes.update((edge[0],edge[2]))

    def facts(self,s,p):
        values=[]
        for o in sorted(self.by_sp[s,p],key=str):
            if (s,p,o) in self.eligible:
                values.append(o)
                self.used.update(self.eligible[s,p,o])
        return values

    def typed(self,n,cls):
        g=self.v.g
        return any(c==cls or cls in g.transitive_objects(c,RDFS.subClassOf) for c in g.objects(n,RDF.type))

    def nodes(self,cls):
        g=self.v.g
        types={cls}|set(g.transitive_subjects(RDFS.subClassOf,cls))
        return sorted({s for t in types for s in g.subjects(RDF.type,t)},key=str)

    def label(self,n):
        return self.v.label(n)

    def trace(self):
        g=self.v.g
        return [{'evidence':str(e),'document':str(g.value(e,R.R068)),
                 'checked':str(g.value(e,R.R049)),'locators':sorted(str(x) for x in g.objects(e,R.R054)),
                 'claim_ids':sorted(self.v.claims_by_ev[e])} for e in sorted(self.used,key=str)]

def coordinate(f,point):
    if not f.typed(point,T.C003):return None
    lat=number(single(f.facts(point,R.R003)));lon=number(single(f.facts(point,R.R004)))
    if lat is None or lon is None or not (-90<=lat<=90 and -180<=lon<=180):return None
    return [lat,lon]

def is_wgs(f,p):
    values=f.facts(p,R.R005)
    return bool(values) and all(str(x).upper().replace(' ','') in WGS84 for x in values)

def in_destination(f,p):
    crd=coordinate(f,p)
    if crd and is_wgs(f,p):return 47.85<=crd[0]<=48.05 and 107.30<=crd[1]<=107.60
    if D in f.facts(p,R.R006):return True
    return None

def entry(f):
    pts=f.facts(U.TurtleRock,R.R001)
    names=f.facts(U.TurtleRock,R.R059)
    entries=[]
    for p in pts:
        if f.facts(p,R.R002)!=[V.C042] or not is_wgs(f,p):continue
        coords=coordinate(f,p)
        if not coords or in_destination(f,p) is not True:continue
        local=f.facts(p,R.R059)
        labels={lang:sorted({str(x) for x in local+names if isinstance(x,Literal) and x.language==lang}) for lang in ('mn','en')}
        entries.append(dict(iri=str(p),coordinates=coords,labels=labels,role='VisitorAccess',datum='WGS84'))
    if len(entries)>1:return None,entries,'Conflicting documented visitor entries; a unique origin remains unresolved.'
    if not entries:return None,entries,'The visitor entry requires an explicit role, WGS84 datum and coordinates.'
    if not all(entries[0]['labels'].values()):return None,entries,'The entry lacks the required Mongolian/English labels.'
    return URIRef(entries[0]['iri']),entries,''

def metric(f,start,end,method):
    """Use only exact endpoint pairs, correct metric and recognized units."""
    values=set()
    for obj in f.nodes(T.C027):
        if f.facts(obj,R.R007)!=[start] or f.facts(obj,R.R008)!=[end]:continue
        if f.facts(obj,R.R009)!=[method]:continue
        x=number(single(f.facts(obj,R.R010)));unit=str(single(f.facts(obj,R.R011)))
        if x is not None and x>=0 and unit in ('m','km'):values.add(x*(1000 if unit=='km' else 1))
    return values

def place_distance(f,origin,place):
    if origin is None:return None,'missing origin',None
    pts=f.facts(place,R.R001)
    if len(pts)!=1:return None,'missing or ambiguous venue point',None
    p=pts[0];inside=in_destination(f,p)
    if inside is False:return None,'outside D',None
    if inside is None:return None,'unverified D membership',None
    metres=metric(f,origin,p,V.C046)|metric(f,p,origin,V.C046)
    if len(metres)>1:return None,'conflicting documented distances',None
    if metres:return metres.pop(),'sourced straight-line metres',p
    z=coordinate(f,p)
    if z and is_wgs(f,p):return surface_distance(coordinate(f,origin),z),'Haversine R=6371000 m',p
    return None,'distance unavailable',None

def route_query(f,q,available):
    walking=q=='CQ02'
    target_mode=V.C049 if walking else V.C050
    start=U.TurtleRock if walking else U.SukhbaatarSquare
    targets={U.AryabalItineraryStop,U.AryabalGalleryPlace} if walking else {U.TurtleRock}
    accepted=[];partial=[]
    for route in f.nodes(T.C006):
        legs=f.facts(route,R.R012)
        if not legs:continue
        parsed=[];issues=[]
        for leg in legs:
            left=single(f.facts(leg,R.R013));right=single(f.facts(leg,R.R014))
            seq=single(f.facts(leg,R.R015))
            try:
                n=seq.toPython()
                if type(n) is not int:raise ValueError()
            except (ValueError,AttributeError): n=None
            if (not f.typed(leg,T.C007) or left is None or right is None or
                    not all(f.typed(x,T.C001) for x in (left,right)) or n is None):issues.append('missing or ambiguous leg endpoints/sequence')
            if f.facts(leg,R.R016)!=[target_mode]:issues.append('wrong or unresolved mode')
            if f.facts(leg,R.R064)!=[V.C065]:issues.append('operational status unresolved')
            parsed.append((n,left,right,leg))
        parsed.sort(key=lambda x:(x[0] is None,x[0] or 0,str(x[3])))
        path=[parsed[0][1]]+[x[2] for x in parsed]
        if start not in path and not targets.intersection(path):continue
        if path[0]!=start or path[-1] not in targets:issues.append('route endpoints do not match question')
        if not walking and U.Nalaikh not in path[1:-1]:issues.append('Nalaikh not an intermediate place')
        if any(a[2]!=b[1] or a[0] is None or b[0]!=a[0]+1 for a,b in zip(parsed,parsed[1:])):issues.append('noncontinuous direction or leg sequence')
        distances=[];detail=[]
        for seq,left,right,leg in parsed:
            measures=set()
            if left is not None and right is not None:
                # Endpoints alone cannot distinguish parallel roads. An explicit leg binding is required.
                for measurement in f.facts(leg,P.lengthMeasurement):
                    if not f.typed(measurement,T.C027):continue
                    fp=single(f.facts(measurement,R.R007));tp=single(f.facts(measurement,R.R008))
                    if fp not in f.facts(left,R.R001) or tp not in f.facts(right,R.R001):continue
                    if f.facts(measurement,R.R009)!=[V.C047 if walking else V.C048]:continue
                    val=number(single(f.facts(measurement,R.R010)));unit=str(single(f.facts(measurement,R.R011)))
                    if val is not None and val>=0 and unit in ('m','km'):measures.add(val*(1000 if unit=='km' else 1))
            length=next(iter(measures)) if len(measures)==1 else None
            distances.append(length)
            leg_evidence=sorted({e for (s,p,o),evidence in f.eligible.items() if s==leg and p in (R.R013,R.R014,R.R015,R.R016,R.R064) for e in evidence},key=str)
            detail.append(dict(sequence=seq,leg=str(leg),origin=str(left) if left else None,destination=str(right) if right else None,length_m=length,
                               evidence=[str(e) for e in leg_evidence],checked_dates=sorted({str(f.v.g.value(e,R.R049)) for e in leg_evidence})))
        record=dict(route=str(route),legs=detail,length_m=sum(distances) if None not in distances else None,unresolved=sorted(set(issues)))
        (partial if issues else accepted).append(record)
    data=dict(routes=accepted,candidates=partial,source_readings={c:r['source_claim'] for c,r in available.items()})
    if accepted:return 'Source answer','Documented '+('walking' if walking else 'motor-road')+' route(s): '+', '.join(f.label(URIRef(r['route'])) for r in accepted)+'.',data,''
    gap='A continuous operational '+('walking route from Turtle Rock to Aryabal' if walking else 'motor route from Sukhbaatar Square via Nalaikh to Turtle Rock')+' is unresolved.'
    if walking and 'CLM-096' in available:gap+=' The M2 plan orders points 8 and 9.'
    if not walking and 'CLM-097' in available:gap+=' The retained 2020 account describes cycling.'
    return 'Partial' if available or partial else 'Gap',gap,data,gap

def coverage(f,q,cat):
    # Closure applies to the documented collection only. Membership and scope are themselves sourced.
    records=[]
    for c in f.nodes(T.C029):
        if D not in f.facts(c,R.R057):continue
        if q=='CQ12':
            if f.facts(c,R.R056)!=[cat]:continue
        elif f.facts(c,P.inventoryClass)!=[T.C002 if q=='CQ03' else T.C022]:continue
        notes=f.facts(c,R.R058)
        if not notes or f.facts(c,P.enumerationComplete)!=[Literal(True)]:continue
        records.append(dict(iri=str(c),note=[str(x) for x in notes],members=[str(x) for x in f.facts(c,P.inventoryMember)]))
    return records

def reported_state(f,obj,provider_only=False):
    states=[]
    for s,p,o in sorted(f.eligible,key=lambda t:tuple(map(str,t))):
        if s!=obj or p!=R.R064:continue
        evs=f.eligible[s,p,o]
        if provider_only:
            def is_provider(ev):
                doc=f.v.g.value(ev,R.R068); sources=f.v.g.objects(doc,R.R069)
                own_sources=set(f.facts(obj,P.providerSource))
                return any(src in own_sources and any(str(x).strip().casefold() in ('operator','hotel','provider','accommodation provider','tour operator','lodging provider') for x in f.v.g.objects(src,F.type)) for src in sources)
            evs={e for e in evs if is_provider(e)}
        if evs:
            f.used.update(evs);states.append(short(o))
    return sorted(set(states)) or ['unknown']

def spatial(f,q,category,available):
    origin,entries,entry_gap=entry(f);typ=CATEGORIES[category]
    classes={'CQ03':T.C002,'CQ10':T.C021,'CQ11':T.C022,'CQ12':T.C020}
    covers=[] if q=='CQ10' else coverage(f,q,typ)
    roster={URIRef(x) for c in covers for x in c['members']}
    resources=sorted(roster,key=str) if covers else f.nodes(classes[q])
    data=dict(verified_entries=entries,coverage=covers,bounded_inventory=bool(covers),qualified_ranks=[],candidates=[],unresolved_candidates=[])
    if q=='CQ12':data['category']=category
    matches=[];unknown=[]
    for obj in resources:
        if obj not in roster and obj not in f.visible_nodes:continue
        if obj==U.TurtleRock or not f.typed(obj,classes[q]):
            if obj in roster and obj!=U.TurtleRock:unknown.append(dict(iri=str(obj),reason='unresolved member type'))
            continue
        record=dict(iri=str(obj),label=f.label(obj))
        if q=='CQ10':
            amenities=f.facts(obj,R.R038)
            toilets=[a for a in amenities if V.C055 in f.facts(a,R.R040) and V.C063 in f.facts(a,R.R039)]
            guest=[a for a in amenities if V.C055 in f.facts(a,R.R040)]
            if not guest:continue
            notices=[]
            for notice in f.nodes(T.C024):
                if obj not in f.facts(notice,R.R053):continue
                for iv in f.facts(notice,R.R050):
                    bounds=[[str(x) for x in f.facts(iv,p)] for p in (R.R051,R.R052)]
                    if all(len(side)==1 for side in bounds) and bounds[0][0]<bounds[1][0]:
                        notices.append(dict(notice=str(notice),start=bounds[0][0],end_exclusive=bounds[1][0],states=[short(x) for x in f.facts(notice,R.R064)]))
            record.update(guest_amenities=list(map(str,guest)),season=[str(x) for x in f.facts(obj,R.R061)] or ['unknown'],season_notices=notices,operating_state=reported_state(f,obj))
            if not toilets:
                unknown.append(dict(iri=str(obj),reason='structured toilet category unconfirmed'));data['candidates'].append(record);continue
        if q=='CQ11':record['provider_stated_operating_state']=reported_state(f,obj,True)
        if q=='CQ12':
            categories=f.facts(obj,R.R039);states=f.facts(obj,R.R064)
            if typ not in categories or states!=[V.C065] or (typ==V.C063 and f.facts(obj,R.R040)!=[V.C056]):
                if obj in roster and (not categories or not states or (V.C065 in states and len(states)>1) or (typ==V.C063 and not f.facts(obj,R.R040))):
                    unknown.append(dict(iri=str(obj),reason='category, access or operating state unresolved'))
                continue
        data['candidates'].append(record.copy())
        m,why,pt=place_distance(f,origin,obj)
        if m is None:
            if why!='outside D':unknown.append(dict(iri=str(obj),reason=why))
            continue
        if q in ('CQ10','CQ11') and m>5000+1e-7:continue
        record.update(point=str(pt),distance_m=round(m,3),method=why)
        matches.append((m,record))
    matches.sort(key=lambda x:(x[0],x[1]['iri']))
    if q=='CQ10':take=len(matches)
    else:take=min(1 if q=='CQ12' else 3,len(matches))
    ranked=[]
    for i,(m,row) in enumerate(matches):
        if i>=take and m>matches[take-1][0]+1e-7:break
        row['rank']=next(j+1 for j,(x,_) in enumerate(matches) if abs(x-m)<=1e-7);ranked.append(row)
    data['unresolved_candidates']=unknown
    if q=='CQ03' and 'CLM-050' in available:data['historical_marker_metres']=[str(x) for x in f.facts(U['CALC-001'],R.R010)]
    if q=='CQ11' and all(x in available for x in ('CLM-016','CLM-087')):
        a=coordinate(f,U['GEO-001']);b=coordinate(f,U['Point-CLM-087'])
        if a and b:data['marker_to_lodging_m']={'metres':round(surface_distance(a,b),1),'method':'Haversine R=6371000 m; compatible datum assumed','input_claims':['CLM-016','CLM-087'],'use_limit':'landmark marker and lodging proxy only'}
    supported=origin is not None and (q=='CQ10' and bool(ranked) or bool(covers) and not unknown)
    if supported:
        data['qualified_ranks']=ranked
        msg=', '.join(x['label']+' ('+str(x['distance_m'])+' m)' for x in ranked)
        return 'Source answer',('Documented matches: '+msg if q=='CQ10' else 'Nearest in the documented collection: '+(msg or 'no qualifying match'))+'.',data,('Some candidates remain unverified.' if unknown else '')
    data['provisional_matches']=ranked
    gaps=[entry_gap] if entry_gap else []
    if q!='CQ10' and not covers:gaps.append('A bounded, documented inventory is missing.')
    if unknown:gaps.append('Some candidate positions or eligibility conditions remain unresolved.')
    if not gaps:gaps.append('No qualifying guest-toilet facility is established.')
    detail=''
    if q=='CQ03' and data.get('historical_marker_metres'):
        detail='The documented Turtle–Aryabal marker distance is '+', '.join(data['historical_marker_metres'])+' m. '
    elif q in ('CQ10','CQ11') and data['candidates']:
        detail='Documented candidates: '+', '.join(r['label'] for r in data['candidates'])+'. '
    elif q=='CQ12':detail='Nearest '+category+' is unresolved. '
    status='Gap' if (q=='CQ12' and not matches) or (not available and not data['candidates']) else 'Partial'
    return status,detail+' '.join(gaps),data,' '.join(gaps)

def evaluate(v,q,available,category):
    f=Evidence(v)
    if q in ('CQ02','CQ04'):
        status,msg,data,gap=route_query(f,q,available)
    elif q in ('CQ03','CQ10','CQ11','CQ12'):
        status,msg,data,gap=spatial(f,q,category,available)
    elif q=='CQ01':
        origin,entries,gap=entry(f)
        references=set(f.facts(U.TurtleRock,R.R001))
        references.update(p for cid,p in [('CLM-016',U['GEO-001']),('CLM-094',U['GEO-005'])] if cid in available)
        points={str(p):{'coordinates':coordinate(f,p),'roles':[short(t) for t in f.facts(p,R.R002)]} for p in sorted(references,key=str)}
        data=dict(entries=entries,context_points=points)
        if origin:
            x=entries[0];status='Source answer';msg='Documented visitor access: '+', '.join(x['labels']['mn']+x['labels']['en'])+'; WGS84 '+str(x['coordinates'])+'.'
        else:status='Conflict' if len(entries)>1 else 'Partial' if available or entries or points else 'Gap';msg=gap
    else:
        accepted=[];candidates=[]
        for offer in f.nodes(T.C013):
            if V.C057 not in f.facts(offer,R.R040):continue
            riding=V.C053 in f.facts(offer,R.R041)
            sites=f.facts(offer,R.R042)
            locations=[(site,p) for site in sites for p in f.facts(site,R.R001) if in_destination(f,p) is True]
            record=dict(offer=str(offer),label=f.label(offer),horse_riding_stated=riding,sites=list(map(str,sites)),
                        in_D=[{'site':str(s),'point':str(p)} for s,p in locations])
            candidates.append(record)
            if riding and locations:accepted.append(record)
        data=dict(matches=accepted,candidates=candidates)
        status='Source answer' if accepted else 'Partial' if candidates or available else 'Gap'
        gap='' if accepted else 'The same offer needs an explicit beginner policy, horse-riding activity and a documented riding site in D.'
        msg='Beginner horse-riding offers in D: '+', '.join(r['label'] for r in accepted)+'.' if accepted else gap
        if not accepted and candidates:
            msg='Documented beginner-policy candidate(s): '+', '.join(r['label'] for r in candidates)+'. '+gap
    data['rdf_evidence_examined']=f.trace()
    return status,msg,data,gap
