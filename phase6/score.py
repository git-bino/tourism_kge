from extract import *
import csv,hashlib,collections,pathlib
assert hashlib.sha256(open('schemaorg-current-https.ttl','rb').read()).hexdigest()=='7f15ca89398c4f235f478a4b3b8d1f975d63c5a860b77c8a8fce01f791b7ae2f'
base=pathlib.Path(__file__).resolve().parents[1]/'phase5'
model=r.Graph().parse(base/'model/02_Knowledge_Teleontology_v1_1.ttl')
root='https://example.org/tourism-kge/'
def table(n,k):
 with open(base/'registers'/(n+'.csv'),encoding='utf-8-sig') as f:return {x[k]:x for x in csv.DictReader(f)}
C=table('Concepts','concept_id');R=table('Relations','relation_id')
# Analyst judgments for the selected tourism task, not OWL axioms.
match={
'Place':('C001','Газарзүйн нэртэй газрыг физик байршлаар нь төлөөлнө.'),
'TouristAttraction':('C002','Жуулчны сонирхон үзэх газар гэсэн үүрэг ижил.'),
'GeoCoordinates':('C003','Байршлын солбицлыг нэг объектод хадгална. Цэгийн үүргийг төсөл нэмж бүртгэдэг.'),
'TouristTrip':('C008','Үзмэрүүдээр зочлох төлөвлөсөн дарааллыг төлөөлнө. Аяллын зар C014-өөс ялгасан.'),
'Restaurant':('C034','Газар дээр нь хоолоор үйлчлэх ресторан.'),
'geo':('R001','Place → GeoCoordinates салбар нь Place → Point-той таарна. GeoShape салбарыг шаардаагүй.'),
'latitude':('R003','GeoCoordinates → Number салбар. Point → decimal нь өргөргийн тоон утгыг хадгална.'),
'longitude':('R004','GeoCoordinates → Number салбар. Point → decimal нь уртрагийн тоон утгыг хадгална.')}
near={
'BusStop':('C009','Ерөнхий тээврийн буудал. Автобусны тусгай ангийг дангаараа ялгахгүй.'),
'BusTrip':('C010 C012','Үйлчилгээ, хөдлөлтийг тусад нь загварчилсан. Нэг тодорхой рейсийн анги дутуу.'),
'FoodEstablishment':('C022','Хоолны газар нь физик цэг. Бизнесийн этгээдийг дангаараа төлөөлөхгүй.'),
'LodgingBusiness':('C021','Байрлах байгууламж ба байрлуулдаг бизнесийн үүрэг ялгаатай.'),
'GasStation':('C020 R039','Ерөнхий байгууламжийг ангиллаар ялгадаг. Тусгай анги байхгүй.'),
'arrivalBusStop':('R024','Буух буудал нь үйлчилгээтэй холбогдоно. Тодорхой BusTrip-ийн эцсийн буудал гэж батлахгүй.'),
'departureBusStop':('R023','Суух цэг нь заавал тухайн рейсийн эхлэх буудал байх албагүй.'),
'amenityFeature':('R038','Байгууламж руу заана. LocationFeatureSpecification утгын төрөл дүйхгүй.'),
'publicAccess':('R040','Нэвтрэх нөхцөлийн ангиллыг Boolean утга руу хөрвүүлэх дүрэм хэрэгтэй.'),
'availableLanguage':('R031','Хөтөчтэй аяллын хэл. Байр, үзмэрийн үйлчилгээний хэлтэй эзэн нь зөрнө.'),
'busNumber':('R037','Ерөнхий таних дугаар автобусны дугаар болохыг заахгүй.'),
'telephone':('R029','Холбоо барих бичвэр утас мөн эсэхийг тусгайлан заахгүй.'),
'containedInPlace':('R006','Point → Region. Place → Place чиглэлийн тусгай шинж алга.'),
'geoWithin':('R006','Цэг бүсэд байх нь ерөнхий геометрийн харьцааны хязгаарлагдмал тохиолдол.'),
'openingHoursSpecification':('R061','Улирлын чөлөөт текст долоо хоногийн хуваарийг бүтэцтэй хадгалахгүй.'),
'specialOpeningHoursSpecification':('R050 R064','Төлөв болон хугацаа тусдаа. Нэг OpeningHoursSpecification руу чиглэхгүй.')}
rows=[]
for t in types+props:
 k='Type' if t in types else 'Property'
 assert (s[t],r.RDF.type,r.RDFS.Class if k=='Type' else r.RDF.Property) in g
 repl=ids(g.objects(s[t],s.supersededBy))
 if repl: status='Excluded'; local='';why='supersededBy → '+', '.join(repl)
 elif t in match:status='Match';local,why=match[t]
 elif t in near:status='Partial';local,why=near[t]
 else:status='No direct match';local='';why=t+' утга, чиглэлийг илэрхийлэх тусгай шинж төслийн 83 шинж дотор олдоогүй.'
 notes=[]
 for x in local.split():
  a=x.startswith('C');item=(C if a else R)[x]
  assert (r.URIRef(root+('type/' if a else 'relation/')+x),r.RDF.type,r.RDFS.Class if a else r.RDF.Property) in model
  notes.append(item['key']+' '+item.get('direction',''))
 rows.append([k,t,status,local,' | '.join(notes),why,str(s[t]),' '.join(sorted(set(ids(g.objects(s[t],s.domainIncludes)))&set(types))),' '.join(ids(g.objects(s[t],s.rangeIncludes)))])
with open('mapping.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow('kind term status project_id project_signature reason_mn source selected_domain range'.split());w.writerows(rows)
for k in ['Type','Property']:
 c=collections.Counter(x[2] for x in rows if x[0]==k);n=sum(c.values())-c['Excluded'];print(k,dict(c),c['Match'],n,round(c['Match']/n*100,2))
