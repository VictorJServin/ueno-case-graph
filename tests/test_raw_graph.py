"""RDF exporter contracts. Run: python tests/test_raw_graph.py"""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from rdflib import BNode, Dataset, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, XSD


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("build_raw_graph", ROOT / "tools/build_raw_graph.py")
EXPORTER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(EXPORTER)
EX = Namespace("https://example.test/")
ONTOLOGY_GRAPH = URIRef("https://w3id.org/ueno-case/id/graph/ontology")


def fixture_quads():
    default = Dataset().default_graph.identifier
    return [
        (EX.claim, EX.subject, EX.bank, EX.press),
        (EX.claim, EX.object, EX.owner, EX.press),
        (EX.claim, EX.predicate, EX.owns, EX.press),
        (EX.claim, EX.source, EX.article, EX.press),
        (EX.claim, EX.source, EX.article, EX.regulator),
        (EX.owner, EX.owns, EX.bank, EX.press),
        (EX.owner, EX.owns, EX.bank, EX.regulator),
        (EX.bank, RDFS.label, Literal("Bank", lang="en"), EX.press),
        (EX.bank, RDFS.label, Literal("Banco Ueno \u2013 investigaci\u00f3n", lang="es"), EX.press),
        (EX.bank, EX.amount, Literal("001", datatype=XSD.integer, normalize=False), EX.press),
        (EX.bank, EX.amount, Literal("001", datatype=XSD.string), EX.regulator),
        (EX.bank, EX.nickname, Literal("Bank", lang="pt"), EX.regulator),
        (EX.bank, RDF.type, EX.Bank, default),
        (BNode("evidence"), EX.supports, EX.claim, EX.regulator),
        (BNode("evidence"), EX.note, Literal("plain text"), default),
        (EX.bank, EX.enabled, Literal("false", datatype=XSD.boolean), EX.regulator),
        (EX.bank, EX.note, Literal(""), EX.press),
    ]


def dataset_from(quads):
    dataset = Dataset()
    for quad in quads:
        dataset.add(quad)
    return dataset


def decode_term(node):
    if node["kind"] == "literal":
        return Literal(node["value"], lang=node.get("language"),
                       datatype=node.get("datatype"), normalize=False)
    if node["kind"] == "blank":
        return BNode(node["id"].removeprefix("_:"))
    return URIRef(node["id"])


def decode_quads(payload):
    terms = [decode_term(node) for node in payload["nodes"]]
    graph_ids = [BNode(g[2:]) if g.startswith("_:") else URIRef(g) for g in payload["graphs"]]
    return [
        (terms[s], URIRef(payload["predicates"][p]), terms[o], graph_ids[g])
        for s, p, o, g in payload["quads"]
    ]


def n3_quads(quads):
    return {tuple(term.n3() for term in quad) for quad in quads}


class RawGraphExportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name) / "raw_graph.json"
        self.dataset = dataset_from(fixture_quads())

    def export(self, dataset=None, ontology=None):
        stats = EXPORTER.export_dataset(self.dataset if dataset is None else dataset,
                                        self.output, ontology)
        return json.loads(self.output.read_text(encoding="utf-8")), stats

    def test_every_quad_round_trips_with_named_and_default_graphs(self):
        payload, stats = self.export()
        self.assertEqual(payload["format"], "ueno-rdf-quads-v1")
        self.assertEqual(stats["quads"], 17)
        self.assertEqual(len(payload["quads"]), 17)
        self.assertEqual(n3_quads(decode_quads(payload)), n3_quads(fixture_quads()))
        self.assertEqual(set(payload["graphs"]), {
            str(EX.press), str(EX.regulator), str(self.dataset.default_graph.identifier)
        })
        self.assertEqual(stats["vertices"], len(payload["nodes"]))
        self.assertEqual(stats["resource_vertices"],
                         sum(n["kind"] != "literal" for n in payload["nodes"]))

    def test_parallel_assertions_are_not_aggregated_or_projected(self):
        payload, _ = self.export()
        recovered = decode_quads(payload)
        ownership = [q for q in recovered if q[:3] == (EX.owner, EX.owns, EX.bank)]
        self.assertEqual({q[3] for q in ownership}, {EX.press, EX.regulator})
        # The claim's subject/object/predicate/source remain separate actual statements.
        self.assertEqual(len([q for q in recovered if q[0] == EX.claim]), 5)
        self.assertFalse(any(q[0] == EX.bank and q[2] == EX.article for q in recovered))

    def test_language_datatype_and_lexical_forms_are_distinct(self):
        payload, _ = self.export()
        literals = [n for n in payload["nodes"] if n["kind"] == "literal"]
        amounts = [n for n in literals if n["value"] == "001"]
        self.assertEqual({n["datatype"] for n in amounts}, {str(XSD.integer), str(XSD.string)})
        self.assertEqual(len({n["id"] for n in amounts}), 2)
        same_text = [n for n in literals if n["value"] == "Bank"]
        self.assertEqual({n["language"] for n in same_text}, {"en", "pt"})
        self.assertEqual(len({n["id"] for n in same_text}), 2)
        self.assertTrue(any(n.get("language") == "es" and "investigaci\u00f3n" in n["value"] for n in literals))
        self.assertTrue(any(n["value"] == "" and "datatype" not in n for n in literals))
        self.assertTrue(any(n["value"] == "false" and n.get("datatype") == str(XSD.boolean) for n in literals))

    def test_labels_and_types_are_metadata_without_removing_statements(self):
        payload, _ = self.export()
        bank = next(n for n in payload["nodes"] if n["id"] == str(EX.bank))
        self.assertEqual(bank["label"], "Bank")
        self.assertEqual(bank["types"], [str(EX.Bank)])
        self.assertEqual(len([q for q in decode_quads(payload) if q[1] == RDFS.label]), 2)
        self.assertTrue(any(n["id"] == "_:evidence" and n["kind"] == "blank" for n in payload["nodes"]))

    def test_ontology_has_its_own_graph_and_does_not_mutate_input(self):
        before = n3_quads(self.dataset.quads((None, None, None, None)))
        ontology = Path(self.temp.name) / "ontology.ttl"
        ontology.write_text(
            '@prefix ex: <https://example.test/> .\n'
            '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n'
            'ex:Bank rdfs:subClassOf ex:Organization .\n'
            'ex:owns rdfs:label "Owns"@en .\n', encoding="utf-8")
        payload, stats = self.export(ontology=ontology)
        self.assertEqual(stats["quads"], 19)
        ontology_quads = [q for q in decode_quads(payload) if q[3] == ONTOLOGY_GRAPH]
        self.assertEqual(len(ontology_quads), 2)
        self.assertIn((EX.Bank, RDFS.subClassOf, EX.Organization, ONTOLOGY_GRAPH), ontology_quads)
        self.assertEqual(n3_quads(self.dataset.quads((None, None, None, None))), before)

    def test_fixed_terms_export_deterministically_regardless_of_insertion_order(self):
        self.export()
        forward = self.output.read_bytes()
        self.export(dataset_from(reversed(fixture_quads())))
        self.assertEqual(self.output.read_bytes(), forward)

    def test_blank_named_graph_is_distinct_from_same_spelling_iri(self):
        quads = [(EX.bank, EX.source, EX.article, BNode("source-voice")),
                 (EX.bank, EX.source, EX.article, URIRef("source-voice"))]
        payload, stats = self.export(dataset_from(quads))
        self.assertEqual(stats["quads"], 2)
        self.assertEqual(set(payload["graphs"]), {"_:source-voice", "source-voice"})
        self.assertEqual(n3_quads(decode_quads(payload)), n3_quads(quads))


if __name__ == "__main__":
    unittest.main(verbosity=2)
