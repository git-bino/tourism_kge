import rdflib as r
s=r.Namespace('https://schema.org/')
g=r.Graph().parse('schemaorg-current-https.ttl')
types='Place TouristAttraction GeoCoordinates BusStop BusTrip TouristTrip LodgingBusiness FoodEstablishment Restaurant GasStation'.split()
def ids(it):return sorted(str(x).split('/')[-1] for x in set(it))
props=ids(p for t in types for p in g.subjects(s.domainIncludes,s[t]) if (p,r.RDF.type,r.RDF.Property) in g)
if __name__=='__main__':
 print(len(props))
 for t in types:print(t,str(g.value(s[t],r.RDFS.comment))[:145])
 for p in props:print(p,','.join(set(ids(g.objects(s[p],s.domainIncludes)))&set(types)),','.join(ids(g.objects(s[p],s.rangeIncludes))),ids(g.objects(s[p],s.supersededBy)))
