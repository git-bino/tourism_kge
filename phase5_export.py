"""Export the four input graphs as one Turtle file, then verify export and query equivalence."""
from pathlib import Path
import sys
from rdflib import Graph
from rdflib.compare import isomorphic, to_canonical_graph

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / "phase5" / "code"))
from common import graph
from query import all_results

def main():
    original = graph()
    # Stable blank-node names make an export repeatable, including the SHACL lists.
    stable = Graph()
    for prefix, namespace in original.namespaces():
        stable.bind(prefix, namespace)
    for triple in to_canonical_graph(original):
        stable.add(triple)
    path = root / "Tourism_KGE_Final_KG_v1_2.ttl"
    # Explicit literal datatypes preserve the original lexical forms. The
    # N-Triples subset is also valid Turtle and permits direct line comparisons.
    triples = stable.serialize(format="nt").splitlines()
    path.write_text("\n".join(sorted(triples)) + "\n", encoding="utf-8")
    restored = Graph().parse(path, format="turtle")
    assert len(original) == len(restored) == 9660
    assert isomorphic(original, restored)
    assert all_results(original) == all_results(restored)
    print(f"{len(restored):,} triples, graph isomorphism, 15/15 matching query answers.")

if __name__ == "__main__":
    main()
