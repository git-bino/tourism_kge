"""Rebuild only the Phase5 projection. Upstream RDF and registers remain input."""
from collections import defaultdict
import re
from common import *
from decisions import *

CLAIMS='aligned/claims.csv'
def restriction(n):
    if n in (62,63,64,65,66,67):
        return 'CLM-063 and CLM-064 identify legal person 2782111 across EIC and the official registry; record, project, brand and current operator remain separate.'
    if n in (3,22):
        return 'DOC-009 L64 pairs Turtle Rock and Melkhi Khad; DOC-002 L22 supplies Мэлхий хад. Same pilot landmark; no entrance inference.'
    if n in (38,39,59,60,61,68):
        return 'A self-description/account holder does not link advertiser and registered entity by a unique identifier.'
    if n in (83,84):
        return 'DOC-054 identifies product and advertiser/contact. DOC-064 supplied no readable legal name or unique operator ID.'
    if n in (56,57,58):
        return 'Source-scoped temple occurrence; time claims have different sources and date semantics.'
    if n in (69,70,71,72,73,74,75,76,77,78,79,80,81,82,87,88,89,90):
        return 'Keep the three similarly named establishments separate; preserve facility, publisher, listing, offer, point and notice roles.'
    return CONTEXT.get(n,'Use the documented source role and inherited alignment; no independent cross-source identity assertion.')

def rdf_object(text):
    if text.startswith('@'):return entity(text[1:])
    if text.startswith('='):return V[text[1:]]
    if text.startswith(('mn:','en:')):return Literal(text[3:],lang=text[:2])
    return Literal(text,datatype=XSD.string)

def ident(key,n):
    if key in ('S1-1Offer','MongolTour40','TICProduct'):
        return {'S1-1Offer':('SRC-007 tour code','S1-1'),'MongolTour40':('SRC-006 product URL path','tours/40'),'TICProduct':('SRC-028 product page itemid','10')}[key]
    if key in ('Registry2782111','RegistryAmicus'):
        return 'SRC-010 result record ID',('527025' if key=='Registry2782111' else '456650')
    if key=='Registered2782111' and n in (63,64,65,66,67):return 'MN company registration number','2782111'
    if key=='AmicusEntity' and n in (59,60,61):return 'MN company registration number','5532159'
    return '',''

def language(name):
    if not name:return ''
    if re.search('[А-Яа-яЁёӨөҮү]',name):return 'mn' if not re.search('[A-Za-z]',name) else 'mixed'
    return 'und'  # Latin spelling alone does not establish a source language.

def build():
    g=Graph()
    legacy=graph(BASE_GRAPHS)
    claims=rows(CLAIMS)
    documents=keyed('provenance/documents.csv','DOC_ID')
    source_types={3:'landmark',4:'monastery',22:'landmark',45:'restaurant',59:'registered company',
                  62:'assessment project',63:'project implementer',64:'registered company',66:'registered company',67:'registered company',
                  81:'hotel',83:'day-tour product',84:'advertiser',87:'lodge',88:'lodge',89:'lodge',90:'lodge',96:'walking route'}
    alias_notes={'TurtleRock':'Мэлхий хад (DOC-002); Turtle Rock / Melkhi Khad (DOC-009)',
                 'Registered2782111':'Өндөр Улаан Трэвел ХХК (DOC-044); Өндөр-Улаан трэвел (DOC-045)'}
    for table,key,cls in [('provenance/documents.csv','DOC_ID',T.C090),('provenance/source_register.csv','SRC_ID',T.C091)]:
        for rec in rows(table):
            u=U[rec[key]]
            g.add((u,RDF.type,cls))
            for k,val in rec.items():
                if val:g.add((u,F[k],Literal(val)))
            if key=='DOC_ID' and rec['SRC_ID']:g.add((u,R.R069,U[rec['SRC_ID']]))
    previous=rows('aligned/statement_index.csv')
    calcs=keyed('provenance/calculations.csv','CALC_ID')
    by_claim=defaultdict(list)
    for s in previous:by_claim[s['CLM_ID']].append(s)
    entity_mentions=defaultdict(list)
    cross=[]; dispositions=[]; mapping=[]; lineage=[]; fields=[]
    for n,t in TYPES.items():
        g.add((entity(n),RDF.type,T[t] if t else P.ProjectMention))
    for r in claims:
        cid=r['CLM_ID']; n=int(cid[4:]); primary=PRIMARY[n]; node=row_node(n); ev=evidence(n)
        doc=documents[r['DOC_ID']]
        g.add((node,RDF.type,P.SourceRow));g.add((node,P.aboutMention,entity(primary)))
        g.add((node,P.evidence,ev));g.add((node,P.document,U[r['DOC_ID']]))
        for k,v in r.items():
            if v:
                g.add((node,F[k],Literal(v)))  # original lexical value is always lossless
            fields.append(dict(mapping_id=f'{cid}/field/{k}',source_file=CLAIMS,CLM_ID=cid,source_field=k,raw=v,
                target=str(node),property=str(F[k]),value=v,datatype='xsd:string' if v else '',
                action='preserve source cell verbatim' if v else 'no RDF term; original blank; reason unassigned',
                EVD_ID=r['EVD_ID'],locator=r['locator']))
        if n in (18,20,58,60,65,92,97,6):
            dt={'decimal':XSD.decimal,'date':XSD.date}.get(r['value_type'])
            if dt:g.add((node,P.normalizedObservation,Literal(r['clean_value'],datatype=dt)))
        if doc['published_at']:g.add((U[r['DOC_ID']],P.publishedAsRecorded,Literal(doc['published_at'])))
        for q in r['CQ_IDs'].split(';'):
            if q:g.add((node,P.relevantQuestion,Literal(q)))
        allst=[]; roles=defaultdict(set);roles[primary].add('source-row referent')
        # add independently scoped roles whose source co-mentions are useful for resolution
        extra={38:['E-106'],62:['Registered2782111'],63:['Registered2782111'],64:['Registry2782111']}
        for k in extra.get(n,[]):roles[k].add('additional source referent')
        for mode,items in [('reused',by_claim[cid]),('new',ADD.get(n,[]))]:
            for index,item in enumerate(items,1):
                if mode=='reused':
                    st=URIRef(item['statement_iri'])
                    subj,pred,obj=(legacy.value(st,t) for t in (R.R044,R.R045,R.R046))
                    lineage.append(dict(CLM_ID=cid,EVD_ID=r['EVD_ID'],old_iri=str(st),pilot_iri=str(st),
                        decision='reused unchanged',reason='Stable Phase4 statement and endpoints retained.',source='aligned/statement_index.csv'))
                else:
                    sub,pr,value=item;subj=entity(sub);pred=R[pr];obj=rdf_object(value)
                    st=P[f'S-{cid}-{index:02}']
                    for p,o in [(RDF.type,T.C025),(R.R044,subj),(R.R045,pred),(R.R046,obj),(R.R047,ev),(R.R048,V.C077)]:
                        g.add((st,p,o))
                g.add((node,P.statement,st));allst.append(str(st))
                if pred==R.R037:
                    g.add((st,P.issuer,U['SRC-010']));g.add((st,P.identifierScheme,Literal('MN business registration number')))
                if pred==R.R036:
                    g.add((st,P.officialRegister,U['SRC-010']))
                roles[short(subj)].add('qualified subject')
                if isinstance(obj,URIRef) and (str(obj).startswith(str(U)) or str(obj).startswith(str(P))):
                    roles[short(obj)].add('qualified object')
                alignment_label='' if mode=='new' else item['aligned_field']
                map_file=CLAIMS
                map_key=cid
                map_field=alignment_label if alignment_label in r else 'source_claim'
                if n==22 and mode=='new':map_field='subject_raw'
                if n==63 and pred==R.R037:map_field='raw_value'
                map_val=r[map_field]
                if alignment_label=='distance method':
                    map_file='provenance/calculations.csv';map_key=r['CALC_ID'];map_field='method'
                    map_val=calcs[map_key][map_field]
                mapping.append(dict(mapping_id=f'M-{short(st)}',source_file=map_file,source_record_key=map_key,CLM_ID=cid,source_field=map_field,
                    upstream_alignment_label=alignment_label,source_field_value=map_val,raw_value=r['raw_value'],statement=str(st),target_entity=str(subj),
                    target_class=';'.join(sorted(short(v) for h in (legacy,g) for v in h.objects(subj,RDF.type))),
                    property=str(pred),object=str(obj),term=obj.n3(),datatype=str(obj.datatype or (RDF.langString if obj.language else XSD.string)) if isinstance(obj,Literal) else 'IRI',
                    language=obj.language or '' if isinstance(obj,Literal) else '',unit=r['clean_unit'] if short(pred) in ('R010','R011') else 'degrees' if short(pred) in ('R003','R004') else '',
                    published=doc['published_at'],checked=r['checked_at'],valid_from_source=r['valid_from_source'],valid_to_source=r['valid_to_source'],
                    condition=r['conditions'],filter=r['selection'],rule=r['rule_id'] if mode=='reused' else 'qualified projection of cited source field/locator',
                    EVD_ID=r['EVD_ID'],DOC_ID=r['DOC_ID'],SRC_ID=r['SRC_ID'],locator=r['locator'],mapping=mode,check='see results/validation.csv + exact RDF term'))
        for key,kroles in sorted(roles.items()):
            e=entity(key); source_name = r['subject_raw'] if key==primary else ''
            if key=='Registered2782111' and n==62:source_name=r['raw_value']
            if key=='E-106' and n==38:source_name=r['raw_value']
            system,external=ident(key,n)
            mid=f'MN-{cid}-{key}'
            g.add((node,P.mentions,e))
            decision='keep separate'
            candidate=''
            if key=='Registered2782111' and n in (62,63,64,65,66,67):
                decision='merge representations of legal entity';candidate='DOC-044 implementer ↔ DOC-045 registered entity; CLM-063/064'
            elif key=='TurtleRock' and n in (3,22):
                decision='merge source names on inherited landmark';candidate='DOC-002 / DOC-009; CLM-003/022'
            elif key in ('TICAdvertiser','E-039','E-068','E-014','E-015','E-056','E-057'):
                decision='unresolved external identity';candidate={'TICAdvertiser':'official legal operator unknown; DOC-064','E-039':'AmicusEntity','E-068':'registered name unknown','E-014':'TurtleRock'}.get(key,'AryabalGalleryPlace')
            elif key in ('Lodge','TereljHotel','TereljHillsLodging'):
                candidate='Lodge | TereljHotel | TereljHillsLodging'
            typ=sorted(set(short(v) for h in (g,legacy) for v in h.objects(e,RDF.type)))
            detail=dict(mention_id=mid,mention_role='; '.join(sorted(kroles)),source_system=system or r['SRC_ID'],
                external_object_id=external,source_row=cid,DOC_ID=r['DOC_ID'],EVD_ID=r['EVD_ID'],source_name=source_name,
                source_language=('en' if key==primary and source_name and n in (11,13,15,17,18,19,20,21,23,24,25,26,27,31,38,39,40,41,42,43,44,45,46,56,57,58,69,70,71,72,73,74,75,76,77,78,79,80,81,82,83,84,85,86,87,88,89,90,91,96) else language(source_name)),
                source_type_as_stated=source_types.get(n,'') if key==primary else '',aliases_documented=alias_notes.get(key,''),
                pilot_iri=str(e),prior_iri=str(e) if str(e).startswith(str(U)) else '',model_type=';'.join(typ),
                candidate_match=candidate,decision=decision,reason=restriction(n),locator=r['locator'],limits=r['conditions'])
            cross.append(detail);entity_mentions[key].append(detail)
        stage=('reused + enriched' if ADD.get(n) else 'reused') if by_claim[cid] else ('mapped new qualified statement' if ADD.get(n) else 'contextual source row')
        dispositions.append(dict(CLM_ID=cid,filter_id=r['filter_id'],selection=r['selection'],initial_group='previous 43' if by_claim[cid] else 'previous 48',
            disposition=stage,row_iri=str(node),primary_referent=str(entity(primary)),legacy_statements=len(by_claim[cid]),new_statements=len(ADD.get(n,[])),
            statements=' | '.join(allst),reason=CONTEXT.get(n,restriction(n)),source_claim=r['source_claim'],conditions=r['conditions'],
            EVD_ID=r['EVD_ID'],DOC_ID=r['DOC_ID'],SRC_ID=r['SRC_ID'],locator=r['locator']))
    for term in rows('aligned/lexical_terms.csv'):
        x=U[term['term_id']]
        g.add((x,RDF.type,P.LexicalOccurrence));g.add((x,P.lexicalConcept,URIRef(term['skos_concept_iri'])))
        for k,v in term.items():
            if v:g.add((x,F[k],Literal(v)))
    for c in rows('provenance/calculations.csv'):
        subj=U[c['CALC_ID']]
        for k,v in c.items():g.add((subj,F[k],Literal(v)))
        for k in ('input_CLM_1','input_CLM_2'):g.add((subj,P.inputRow,P['row-'+c[k]]))
    for i in (63,64):
        # Both inspectable source rows remain separately addressable after resolution.
        g.add((row_node(i),P.resolvedLegalEntity,U.Registered2782111))
    ent=[]
    for k,ms in sorted(entity_mentions.items()):
        label=LABEL.get(k) or next((m['source_name'] for m in ms if m['source_name']),k)
        if k.startswith('Point-'): label='Coordinate observation '+k.removeprefix('Point-')
        if k.startswith('CALC-'): label='Marker distance '+k
        e=entity(k)
        g.add((e,P.displayLabel,Literal(label)))
        def joined(col):return ' | '.join(dict.fromkeys(m[col] for m in ms if m[col]))
        ent.append(dict(pilot_iri=str(e),display_label=label,model_types=joined('model_type'),prior_iri=joined('prior_iri'),
            raw_source_forms=joined('source_name'),documented_aliases=alias_notes.get(k,''),source_object_ids=joined('external_object_id'),source_claims=joined('source_row'),
            evidence=joined('EVD_ID'),decisions=joined('decision'),candidate=joined('candidate_match'),limits=joined('reason')))
    for st in legacy.subjects(R.R045,R.R037):
        # Also applies to the inherited official registry identifier.
        if legacy.value(st,R.R047)==evidence(59):
            g.add((st,P.issuer,U['SRC-010']));g.add((st,P.identifierScheme,Literal('MN business registration number')))
    for file,data in [('entity_register',ent),('source_to_entity',cross),('row_disposition',dispositions),
        ('statement_lineage',lineage),('statement_mapping',mapping),('field_mapping',fields)]:
        write_rows('mapping/'+file+'.csv',data)
    filt=rows('provenance/filtering.csv')
    excluded=[r for r in filt if r['input_id'].startswith('CLM-') and r['disposition']=='excluded']
    orig=keyed('provenance/extracted_claims.csv','CLM_ID');evs=keyed('provenance/evidence.csv','EVD_ID')
    for r in excluded:
        a=orig[r['input_id']];ev=evs[a['EVD_ID']];doc=documents[ev['DOC_ID']]
        r.update(raw_value=a['raw_value'],source_claim=a['claim_en'],EVD_ID=ev['EVD_ID'],DOC_ID=ev['DOC_ID'],
            SRC_ID=doc['SRC_ID'],locator=ev['locator'],checked=ev['checked_at'])
    write_rows('mapping/excluded_history.csv',excluded)
    write_graph(g,'graph/phase5.ttl')
if __name__=='__main__':build()
