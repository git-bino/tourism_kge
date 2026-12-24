# Phase 6 evaluation · Report 1.3

The evaluation of 24 December 2026 uses the published graph 1.2 and the 19 November tourism evidence cutoff. The matching judgements are AI-assisted and await independent review. Report section 10.1 lists all question outcomes, 10.2 covers the pilot requirements, 10.3 compares Schema.org and 10.4 measures connectivity.

## Recalculate from the repository root

Install the existing Phase 5 dependencies. Use a clean output directory. These commands write generated CSV files outside the tracked results. Run Python with assertions enabled.

```sh
python -m pip install -r phase5/requirements.txt
python phase6/evaluate.py evaluation-output
```

The offline run uses the checked-in reference decisions. It verifies the declared project IDs, counts the selected rows and computes the connectivity tables from RDF. It reads saved query outcomes. The root README explains how to rerun the queries and tests.

## Rebuild the external comparison

The [Schema.org 30.1 release](https://schema.org/docs/releases.html) was published on 16 September 2026. See Phase 2 records SRC-011 and DOC-020, 034, 035, 048. The new comparison uses the [pinned Turtle file](https://schema.org/version/30.1/schemaorg-current-https.ttl) with SHA-256 `7f15ca89398c4f235f478a4b3b8d1f975d63c5a860b77c8a8fce01f791b7ae2f`. The first command below enters the output directory from the preceding step. The download requires network access.

```sh
cd evaluation-output
python ../phase6/download.py
python ../phase6/score.py
python -c "from pathlib import Path as P; assert P('mapping.csv').read_bytes() == P('../phase6/results/mapping.csv').read_bytes()"
cd ..
```

The comparison follows course lecture L18 slides 435–436. The ten types in `extract.py` cover visitor destinations, transport, lodging, food and fuel in CQ01–12. The script selects distinct properties with a direct domainIncludes link to these types. Seven superseded names are excluded. The 59 remaining properties include terms outside the pilot questions. A matching property requires comparable meaning, direction and at least one compatible domain and range branch. The selected branch of geo is GeoCoordinates. Latitude and longitude use the numeric coordinate branch.

The dictionaries in `score.py` record decisions. Code verifies identifiers and counts these decisions. It cannot independently establish semantic equivalence. The comparison measures overlap within this selected scope. It does not establish an OWL alignment, a historical reuse fraction or the completeness of Schema.org. The earlier UKC lexical checks use a different inventory.

## Reading the results

| Data under results/ | Interpretation |
| --- | --- |
| coverage_C.csv, coverage_R.csv | Core requirements chosen for each CQ, plus common evidence roles. Deduplicate by id. The et, pr and common lists are selected judgements about the existing model. |
| mapping.csv | Ten types and 66 property candidates. Filter by kind. Divide Match by all rows except Excluded. Partial receives no credit. The reason field is in Mongolian. Term URLs are identifiers. Use the pinned file for version-specific definitions. |
| aligned_edges.csv, final_edges.csv | Distinct qualified domain triples in Phase 4 and the final graph. An object IRI includes controlled values. D marks literal targets. Both edge files mask R029 contact values after deduplication and counting. Statement IDs remain available for verification. |
| signatures.csv | Applicable property IDs by source type, including inherited properties. O means object and D means data. Legacy R017 is excluded. |
| aligned_matrix.csv, final_matrix.csv | Rows are 27 eligible source types. The diagonal records literal counts. Same-type object links are counted separately in same_object. |
| aligned_EC_PC.csv, final_EC_PC.csv | Divide links by OP and values by DP by type, then sum each column. Empty ratios have zero denominators. Report three decimals only after summation. See L18 slides 439–443. Slide 441 supplies the PC definition because slide 443 has inconsistent notation. |
| populations.csv, outcomes.csv | Direct type counts without inference and the evidence status of each CQ. |

The original terminal validation outputs are in phase5/results/. Source rights remain with the respective owners. Schema.org data is retrieved separately under its [terms](https://schema.org/docs/terms.html).
