# Eight repaired competency queries · Phase5 v1.1 Draft

The public entry point is `python code/query.py CQ01` (replace the ID as needed). JSON includes the answer, evidence sufficiency, structured candidates/results, unresolved conditions and the dated RDF evidence inspected. Candidate evidence and accepted premises can occur together in that trace. A new Phase5 input uses the same reified statement structure as the retained pilot. The query layer adds no direct tourism assertions. The fixed real cutoff is 2026-11-19.

| CQ | Input joins and decision |
|---|---|
| 01 | TurtleRock → R001 Point; one documented VisitorAccess role R002, WGS84 datum R005 and valid R003/R004 coordinates in D. MN/EN source names R059 come from the point or its explicitly linked landmark. Multiple qualifying points are reported as a conflict. |
| 02 | A Route has ordered R012 segments. Every leg has an unambiguous sequence, origin, destination, walking mode and Operational state. Require connected endpoints from TurtleRock to an identified Aryabal destination. Partial routes retain individual issues and source dates. |
| 03 | For the scoped attraction roster, exclude TurtleRock, resolve points in D and rank straight-line metres from the CQ01 entry. Return up to three places plus all ties at the cutoff. A roster member whose eligibility or distance is unresolved blocks a final ranking. |
| 04 | The ordered motor legs must begin at SukhbaatarSquare, pass Nalaikh as an intermediate place and end at TurtleRock. Route length is returned when every leg has a documented road-length measurement bound to that leg and exact endpoints. |
| 10 | Lodging → R038 amenity → R039 Toilet and R040 GuestOnly. Locate the lodging inside D and at most 5,000 m from the CQ01 entry. Return documented matches, co-reported seasons, closure notices and unresolved candidates. A sourced guest-amenity description without structured toilet-category evidence can remain a candidate. |
| 11 | Rank the scoped FoodVenue roster inside D at ≤5,000 m; keep third-position ties. Venue coordinates are required for a computed distance. A lodging proxy remains separately identified. Return provider-attributed operating states or unknown. |
| 12 | For a category-specific documented search in D, select the nearest operational facility, retaining ties. Public toilets additionally require explicit public access. Missing coverage and an evidenced search with no qualifying match have distinct results. Run the same code with fuel, grocery/water, repair, clinic, pharmacy and public toilet. |
| 14 | Join explicit R040 Beginner and R041 HorseRiding on the same offer, then R042 performance site → point in D. A provider address, a general activity or a policy about a different offer cannot supply the site or policy. |

## Input bindings and scope

The reserved `upstream/` reference keys U.TurtleRock, U.AryabalItineraryStop / U.AryabalGalleryPlace, U.SukhbaatarSquare, U.Nalaikh and U.D identify the question's target objects. A source-to-pilot identity mapping must justify use of a target key. No tourism evidence was created for the latter anchors in the real release. The execution respects R047 evidence with a located document and a check date at or before the cutoff. The F06 layer uses SourceStated, Corroborated or Calculated bases. When a statement has an explicit half-open validity interval, both bounds must be available and include the as-of date. The full real dataset is validated before release.

D is the inclusive WGS84 rectangle 47.85–48.05 N, 107.30–107.60 E. A documented R006 membership can also establish the location when its underlying coordinates are unavailable. A sourced R007/R008 distance must join the exact points, use the straight method R009 and recognized metre/kilometre units. With known WGS84 coordinates the fallback is Haversine with radius 6,371,000 m. Computed rankings use unrounded values, tolerate 0.0000001 m of numeric noise and round only presentation. Distinct eligible points for a venue require adjudication before ranking.

For ranked collections, R057 supplies D and R058 records search limitations. R056 identifies the requested service category. The query input additionally represents an explicitly enumerated, source-backed roster, using technical predicates under `https://example.org/tourism-kge/pilot/`. Each is a qualified statement with its own evidence, subject, property and object.

| Technical predicate | Subject → object | Purpose |
|---|---|---|
| inventoryClass | Coverage → type/C002 or type/C022 | Scope a documented attraction or food-venue inventory. |
| inventoryMember | Coverage → resource | Identify each member of the scoped list. A member's domain type and eligibility are checked separately. |
| enumerationComplete | Coverage → xsd:boolean | A true value records a source-backed enumeration of this particular collection. Absence keeps the inventory open. Record the membership and closure at the same observation date; revise the roster as one version. |
| lengthMeasurement | Segment → Distance | Distinguish a measurement for this leg from a parallel route or an entire itinerary. R007/R008 identify the endpoint points; walking and motor legs require the corresponding R009 method. |
| providerSource | FoodVenue → Source | Identify the venue’s own provider source before applying a provider-stated R064 operating state. The evidence document for the state must link to the same source. |

These predicates are query inputs for new, documented observations. Their examples are confined to the synthetic graph. They do not modify the Phase4 ontology or claim that D has a complete tourism inventory. Additional sources with different field conventions need a mapping to these inputs.

## Reproduce the audit finding

```sh
python code/validate.py
python code/query.py CQ03
python code/query.py CQ12 --category 'public toilet'
```

Filter `results/validation.csv` by IDs beginning with F06-. All such cases call the public extraction function on the isolated RDF fixture or a single controlled mutation. The fixture source is `code/f06_cases.py`; the serialized evidence graph is `checks/fixtures/f06_qualified.ttl`. The live loader never includes this file. The positive results demonstrate algorithm behavior; the real cutoff answers and gaps are in `results/cq_matrix.csv`.
