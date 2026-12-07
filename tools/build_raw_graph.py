"""Export actual RDF quads, including literals and named graphs, for the graph explorer."""
import hashlib
import json
from pathlib import Path

from rdflib import BNode, Dataset, Literal, URIRef
from rdflib.namespace import RDF, RDFS


def export_dataset(dataset, output, ontology_path=None):
    # Work on a copy: ontology links belong to their own named graph.
    data = Dataset()
    for s, p, o, g in dataset.quads((None, None, None, None)):
        data.add((s, p, o, g))
    if ontology_path and Path(ontology_path).exists():
        data.graph(URIRef('https://w3id.org/ueno-case/id/graph/ontology')).parse(str(ontology_path), format='turtle')
    quads = sorted(data.quads((None, None, None, None)), key=lambda q: tuple(x.n3() for x in q))
    terms = sorted({q[i] for q in quads for i in (0, 2)}, key=lambda x: x.n3())
    indices = {term: index for index, term in enumerate(terms)}
    predicates = sorted({str(q[1]) for q in quads})
    def graph_id(term):
        return term.n3() if isinstance(term, BNode) else str(term)
    graphs = sorted({graph_id(q[3]) for q in quads})
    pi = {value: index for index, value in enumerate(predicates)}
    gi = {value: index for index, value in enumerate(graphs)}
    labels, types = {}, {}
    for s, p, o, _ in quads:
        if p == RDFS.label and (s not in labels or getattr(o, 'language', None) == 'en'):
            labels[s] = str(o)
        if p == RDF.type:
            types.setdefault(s, set()).add(str(o))
    nodes = []
    for term in terms:
        if isinstance(term, Literal):
            record = {'id': 'literal:' + hashlib.sha256(term.n3().encode()).hexdigest(), 'kind': 'literal', 'value': str(term)}
            if term.language:
                record['language'] = term.language
            if term.datatype:
                record['datatype'] = str(term.datatype)
        else:
            record = {'id': term.n3() if isinstance(term, BNode) else str(term), 'kind': 'blank' if isinstance(term, BNode) else 'resource'}
            if term in labels:
                record['label'] = labels[term]
            if term in types:
                record['types'] = sorted(types[term])
        nodes.append(record)
    result = {'format': 'ueno-rdf-quads-v1', 'nodes': nodes, 'predicates': predicates, 'graphs': graphs,
              'quads': [[indices[s], pi[str(p)], indices[o], gi[graph_id(g)]] for s, p, o, g in quads]}
    Path(output).write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    return {'vertices': len(nodes), 'resource_vertices': sum(n['kind'] != 'literal' for n in nodes), 'quads': len(quads)}


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trig', default='site/data/graph.trig')
    parser.add_argument('--ontology', default='site/data/ontology.ttl')
    parser.add_argument('--output', default='site/data/raw_graph.json')
    args = parser.parse_args()
    graph = Dataset()
    graph.parse(args.trig, format='trig')
    print(json.dumps(export_dataset(graph, args.output, args.ontology)))
