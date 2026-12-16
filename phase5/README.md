# Tourism Knowledge Graph · Phase5 v1.1
**Draft for research-team review • 10 December 2026.** The pilot covers Gorkhi–Terelj and the documented Ulaanbaatar access corridor. The reference tourism evidence cutoff is **19 November 2026**. Sources were assessed from the retained records. New tourism pages were not collected.

## Open the graph
Use Python 3.10+ in the extracted directory. The reference run used Python 3.12, RDFLib 7.6.0 and pySHACL 0.40.2. The delivered TTL and CSV files are already built. Only installing dependencies may require network access.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python code/verify_manifest.py
python code/query.py CQ09
python code/query.py CQ15 --day 2026-12-05 --cutoff 2026-11-19
python code/query.py CQ06 --day 2026-07-15 --cutoff 2026-11-19
python code/query.py CQ12 --category 'public toilet'
python code/query.py all
```

For a generic RDF viewer, import these four Turtle files into the **same graph**. The ontology also contains its SHACL shapes.

1. `model/02_Knowledge_Teleontology_v1_1.ttl` — unchanged Phase4 schema and question/rule vocabulary.
2. `aligned/evidence_and_values.ttl` — evidence, value projections and inherited propositions.
3. `aligned/retained_examples.ttl` — sourced propositions and one upstream missing-field assessment.
4. `graph/phase5.ttl` — source-row records, source/document metadata, lexical occurrences, resolution links and new qualified propositions.

Run `queries/qualified_evidence.rq` on the union, or run it from Python:

```sh
python -c "import sys; sys.path.insert(0,'code'); from common import graph,ROOT; print(len(set(r.statement for r in graph().query((ROOT/'queries/qualified_evidence.rq').read_text()))))"
```

The expected distinct count is **82**. A statement can have several evidence locators. Use the statement identifier for counting. Only the four listed graphs enter the real query API. The file `queries/identity_path.rq` accepts RDF bindings supplied by `code/query.py`. The eight F06 questions dispatch to code/f06.py; the remaining branches use code/query.py. Their answers use a transient, cutoff-filtered view of qualified propositions. The persisted source graphs keep qualification intact. Output is a bounded assessment of this pilot. The F06 branch computes positive and partial answers from qualifying evidence. See `documentation/f06_queries.md` for the input bindings, cutoffs, roster, tie and eligibility rules. The released real graph has the same 82 domain statements. Its evidence sufficiency remains four source answers, eight partials, two gaps and one unresolved identity.

## Rebuild and check
```sh
python code/build.py
python code/fixture.py
python code/f06_cases.py
python code/validate.py
python -c "import sys; sys.path.insert(0,'code'); from query import save_results; save_results()"
python code/verify_manifest.py
```

The build regenerates the Phase5 Turtle and six mapping tables plus excluded history. New keys derive from frozen assignments in `code/decisions.py`. Append new statement slots within a claim; preserve their indices on edits. The sorted Turtle projection contains no blank nodes. The inherited model contains SHACL blank nodes; parse it once per fresh graph. The validation script writes the actual results to `results/validation.csv`; any failed test gives a nonzero exit code. All commands after installation run locally.

## Review a claim
- Start with `mapping/row_disposition.csv`. Filter `initial_group` to **previous 48** or **previous 43**. Statement IDs, primary referent, explanation, selection and exact locator follow the claim key.
- `mapping/statement_lineage.csv` has one row for each of the 58 inherited statement IRIs. `mapping/statement_mapping.csv` has all 82 typed propositions with their literal/IRI terms, evidence and dates. `mapping/field_mapping.csv` covers all 33 source columns, including explicit dispositions for empty cells. Join by CLM_ID for the document, dates and restrictions.
- `mapping/entity_register.csv` lists source-addressable pilot referents. `mapping/source_to_entity.csv` identifies the roles of source mentions and proposition endpoints. A role-only endpoint can have a blank source-name cell; the assigned display label stays separate from the source spelling. Crosswalk IDs are internal. The three prefixes for concept entries, types and controlled individuals remain distinct.
- Follow CLM → EVD → DOC → SRC in `provenance/`, then open the corresponding JSON in `provenance/materials/`. Internal DOC-028 follows CALC → both input claims → their evidence → their external sources. Six excluded rows are traceable through `mapping/excluded_history.csv`.
- `results/cq_matrix.csv` preserves all questions, contracts, run parameters, expressibility, sufficiency and gaps. `results/cq_answers.json` gives structured outputs and located evidence. These are query products, excluded from graph loading. `checks/fixtures/` is also excluded.
- `documentation/data_dictionary.md` defines the Phase5 schema, mappings and missing-value policy. `documentation/input_inventory.csv` identifies inspected inputs by SHA-256. `documentation/handoff_mn.md` records release decisions and open work.

## Scope of historical files
The copied provenance, original aligned tables and original supporting RDF retain upstream wording and dates. Historical notes in these files may refer to a former workbook, registration business-only JSON projections or earlier working directories unavailable in this edition. Use the document-level retained extracts and actual files listed here. `registers/CQCoverage.csv` and `registers/Tests.csv` are Phase5 working copies with the two audit path errors repaired. The latter contains the **historical** 80 cases, separate from the Phase5 run. The prior derived query examples and v1.0 handoff were inspected for comparison and excluded from the live graph. The manifest covers all distributed members except itself. Source-specific reuse limits remain in the source register and extracts.
