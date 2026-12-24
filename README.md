# Tourism Knowledge Graph

**Report 1.3 (Draft) · Graph 1.2 · 24 December 2026**

Project repository: [https://github.com/git-bino/tourism_kge](https://github.com/git-bino/tourism_kge).

The Ulaanbaatar–Gorkhi-Terelj tourism pilot connects bilingual terminology, a knowledge model and source-qualified observations. It covers the destination rectangle and its documented Ulaanbaatar access corridor. Tourism evidence is frozen at 19 November 2026.

## Course submission

1. `Tourism_KGE_Project_Report_v1_3.pdf` is the English report, including all twelve Producer sections, the Revision History, both authors’ contributions, metadata and evaluation.
2. `Tourism_KGE_Final_KG_v1_2.ttl` is the standalone final graph. Load it once as Turtle into an RDF viewer with inference disabled to reproduce the reported direct counts. Its 9,660 triples include 82 qualified statements. It uses the N-Triples subset of Turtle to preserve source literal datatypes. No separate import is required.

S. Bolor-Erdene, Project Manager, is the designated submitter. Report 1.3 adds the Phase 6 evaluation. The tourism evidence and standalone graph are unchanged. Review of the reference mappings and PM approval are pending. The previous report remains available as project history. The versioned inputs, supporting resources and checks are listed below.

## Phase 6 evaluation
Section 10 compares all 15 question outcomes, the model and two data snapshots. Core requirements covered 41/41 types and 74/74 properties. The selected Schema.org 30.1 comparison yielded 5/10 types and 3/59 properties. Four questions had source answers. These measures use different denominators.

See [the evaluation method and rerun instructions](phase6/README.md) and [the reference decisions](phase6/results/mapping.csv).

## Resources

| Path | Contents |
| --- | --- |
| `metadata/resource-catalog.json` | Resource descriptions, versions, paths, formats, provenance, rights and current distribution status |
| `metadata/class-populations.csv` | Direct type counts for all 48 declared project classes |
| `phases/phase1/` through `phases/phase5/` | Versioned reports and phase deliverables used for this edition. Earlier standard dataset archives contain editable tables, phase sources, field dictionaries and supporting resources. |
| `phase6/` | Phase 6 computation, source selection and evidence tables |
| `phase5/` | Live model, four source RDF files, data registers, row and statement mappings, retained evidence, query code, fixtures, expected and observed results, and the original technical manifest |
| `method/` | Course Producer template and project documentation rules |
| `report_source/` | Editable report, NUM logo and conceptual ER artwork. Compile `main.tex` with XeLaTeX twice with the listed files in place. |
| `phase5_export.py` | Rebuild the standalone graph and compare it with the original four graphs |
| `SHA256SUMS` | SHA-256 hashes of all other distributed files |

## Reproduce

Use Python 3.10 or newer. The tested versions are RDFLib 7.6.0 and pySHACL 0.40.2. Run from the repository root.

```sh
python -m pip install -r phase5/requirements.txt
python phase5/code/verify_manifest.py
python phase5/code/validate.py
python phase5/code/query.py CQ15 --day 2026-12-05 --cutoff 2026-11-19
python phase5/code/query.py all
python phase5_export.py
python phase6/evaluate.py
```

The first check verifies 123 technical files. The validation register has 114 passing checks, including 50 F06 regressions and SHACL validation on the real graph. The export check reparses the standalone Turtle, compares RDF graph isomorphism and compares the complete outputs of all fifteen questions with the original graph union. The four-input queries and the single-file queries produce the same answers. `phase5/queries/qualified_evidence.rq` can also be run directly against the standalone Turtle.

Retained external evidence is source-scoped. Follow CLM → EVD → DOC → SRC, or follow a calculation to its input claims. A business registry record supports business identity within its recorded scope. Missing evidence and qualified advertisements have explicit limits. See the source register, individual document records, and each historical package’s attribution notes for reuse conditions.
