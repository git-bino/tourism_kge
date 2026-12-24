"""Generate Phase 6 evidence tables from the immutable Phase 4 and 5 resources."""
from rdflib import Graph,Namespace,RDF,RDFS,Literal,URIRef
from collections import Counter,defaultdict
from pathlib import Path
import csv,json,sys
here=Path(__file__).resolve().parent
root=here.parent
dest=Path(sys.argv[1]) if len(sys.argv)>1 else root/'evaluation-output'
dest.mkdir(exist_ok=True,parents=True)
p=root/'phase5'
def read(f):
 with (p/(f+'.csv')).open(encoding='utf-8-sig') as a:return list(csv.DictReader(a))
def save(f,h,rows):
 with open(dest/(f+'.csv'),'w',encoding='utf-8-sig') as a:
  w=csv.writer(a);w.writerow(h.split());w.writerows(rows)
base='https://example.org/tourism-kge/'
T=Namespace(base+'type/');R=Namespace(base+'relation/')
g=Graph().parse(root/'Tourism_KGE_Final_KG_v1_2.ttl')
model=Graph().parse(next((p/'model').glob('*.ttl')))
C={x['concept_id']:x for x in read('registers/Concepts') if (T[x['concept_id']],RDF.type,RDFS.Class) in model}
P={x['relation_id']:x for x in read('registers/Relations') if (R[x['relation_id']],RDF.type,RDF.Property) in model}
print(len(g),len(C),len(P))
pop={k:set(g.subjects(RDF.type,T[k])) for k in C}
save('populations','id name direct',[(k,C[k]['mn'],len(v)) for k,v in pop.items()])
# Reviewed core roles from CQ contracts. Controlled classes are counted once, never their values.
et=['1 2 3 4','1 2 6 7 33 92','1 2 3 4 5 27 38 29','1 2 6 7 33 92','9 10 11','9 10 11 12','1 13 16 21 28 96','1 2 8 14 16 97 96','13 14 15 16 17 18 19 93','2 3 4 20 21 27 28 32 38','2 3 4 22 27 29 38','2 3 4 5 20 27 28 29 32 38 92','13 16 21 23 96','1 3 4 5 13 16 23 32 96','21 24 30 92']
pr=['1 2 3 4 5 59','12 13 14 15 16 64','1 2 3 4 5 6 7 8 9 10 11 58','12 13 14 15 16 64','18 19 20 21 23 24 37 62 70','18 19 20 21 22 23 24 25 26 62 70','13 14 27 28 29 67','13 14 27 30 31 32 60 75 76 67','27 29 33 34 35 36 37 65','1 2 3 4 5 7 8 9 10 11 38 39 40','1 2 3 4 5 7 8 9 10 11 58','1 2 3 4 5 6 7 8 9 10 11 39 40 56 57 58 64','27 41 61 67','1 2 3 4 5 6 27 40 41 42 67','50 51 52 53 64 70']
Q=read('registers/CQCoverage')
for D,L,prefix,common in [(C,et,'C','25 26 89 90 91 95'),(P,pr,'R','44 45 46 47 48 49 54 63 68 69 71 72 73 77 78 79')]:
 idx=defaultdict(list);rows=[]
 for q,l in zip(Q,L):
  for n in sorted(set((l+' '+common).split()),key=int):
   k=prefix+str(n).zfill(3);x=D[k];idx[k].append(q['CQ_ID'])
   rows.append([q['CQ_ID'],q['knowledge_needed'],x['mn'],k,x.get('direction','class'),x['definition'],x.get('condition',''),q['eligibility'],'Бүрэн • загвар',q['open_evidence']])
 save('coverage_'+prefix,'CQ need role id signature justification condition eligibility fit missing_evidence',rows)
 print(prefix,len(idx),sorted(set(D)-set(idx)))
# Domain projection: count controlled IRIs as object targets, keep distinct from referents.
subject=[f'C{i:03}' for i in [1,2,3,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,24,27,30,34,97,98]]
def ancestors(k):return {str(x)[-4:] for x in g.transitive_objects(T[k],RDFS.subClassOf)}
def typ(x):
 cand={k for k in C if x in pop[k]}
 return sorted(k for k in cand if not any(k!=j and k in ancestors(j) for j in cand))[0]
def props(k):
 keys={C[j]['key'] for j in ancestors(k)}|{'Resource'}
 return {i:('D' if x['range'] in 'string decimal language date integer time langString anyURI'.split() else 'O') for i,x in P.items() if i!='R017' and keys.intersection(x['domain'].split('|'))}
save('signatures','class property kind',[(k,i,v) for k in subject for i,v in props(k).items()])
def run(name,graph):
 vals=defaultdict(list)
 for s in graph.subjects(RDF.type,T.C025):
  assert graph.value(s,R.R047)
  a,b,c=[graph.value(s,R[i],any=False) for i in ['R044','R045','R046']]
  if str(c).strip().lower() in ['','unknown','n/a']:continue
  vals[a,b,c].append(str(s))
 counts=Counter();edges=[];ctrl=0
 for (a,b,c),ids in sorted(vals.items(),key=lambda v:tuple(x.n3() for x in v[0])):
  k=typ(a);j='D' if isinstance(c,Literal) else typ(c);i=str(b)[-4:]
  assert k in subject and props(k)[i]==('D' if j=='D' else 'O'),(k,i,j)
  counts[k,j]+=1;ctrl+=int(j!='D' and j not in subject)
  # Mask contact strings only after counting and deduplication.
  display = "[contact withheld]" if i == "R029" else c.n3()
  edges.append([k,a,i,display,j,'|'.join(sorted(ids))])
 save(name+'_edges','X subject property object Y statements',edges)
 cols=sorted(set(subject)|{j for k,j in counts if j!='D'})
 save(name+'_matrix','X '+' '.join(cols)+' same_object',[[k]+[counts[k,'D' if j==k else j] for j in cols]+[counts[k,k]] for k in subject])
 rows=[]
 for k in subject:
  d=counts[k,'D'];o=sum(v for (x,y),v in counts.items() if x==k and y!='D');t=Counter(props(k).values());op,dp=t['O'],t['D']
  rows.append([k,C[k]['mn'],o,op,o/op if op else '',d,dp,d/dp if dp else ''])
 save(name+'_EC_PC','id name links OP EC values DP PC',rows)
 print(name,len(vals),len(set(a for a,b,c in vals)|{c for a,b,c in vals if not isinstance(c,Literal)}),len(set(b for a,b,c in vals)),ctrl,[sum(r[i] or 0 for r in rows) for i in [2,4,5,7]])
 return set(vals)
before=run('aligned',Graph().parse(p/'aligned/evidence_and_values.ttl').parse(p/'aligned/retained_examples.ttl'));after=run('final',g)

assert len(before)==58 and len(after)==82 and before.issubset(after)
assert len(C)==48 and len(P)==83 and len(g)==9660
answers=json.loads((p/'results/cq_answers.json').read_text())
assert len(set(x['CQ_ID'] for x in answers))==len(answers)==15
states=Counter(x['source_sufficiency'] for x in answers)
assert states=={'Source answer':4,'Partial':8,'Gap':2,'Unresolved identity':1}
save('outcomes','CQ status',[(x['CQ_ID'],x['source_sufficiency']) for x in answers])
print(states)
def results(n):
 with (dest/(n+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
for prefix,num in [('C',41),('R',74)]:
 assert len({x['id'] for x in results('coverage_'+prefix)})==num
for tag,ec,pc in [('aligned',5.232,12.500),('final',12.636,14.833)]:
 data=results(tag+'_EC_PC')
 assert len(data)==27
 assert [round(sum(float(x[k] or 0) for x in data),3) for k in ('EC','PC')]==[ec,pc]
with (here/'results/mapping.csv').open(encoding='utf-8-sig') as f: mapping=list(csv.DictReader(f))
for kind,n,d in [('Type',5,10),('Property',3,59)]:
 items=[x for x in mapping if x['kind']==kind and x['status']!='Excluded']
 assert len(items)==len({x['term'] for x in items})==d
 for x in items:
  for key in x['project_id'].split():assert key in C or key in P
 assert sum(x['status']=='Match' for x in items)==n
 print(kind,n,d,round(100*n/d,2))
print('Phase 6 checks passed.')
