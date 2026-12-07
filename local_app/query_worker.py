"""Isolated, time-bounded SELECT/ASK execution; never exposes SPARQL Update."""
import json
import sys
import pyoxigraph as ox
from rdflib.plugins.sparql.parser import parseQuery
from rdflib.plugins.sparql.parserutils import CompValue


def validate(query):
    if not isinstance(query, str) or not query.strip() or len(query) > 16000:
        raise ValueError('Provide a SELECT or ASK query under 16,000 characters.')
    tree = parseQuery(query)
    if tree[1].name not in ('SelectQuery', 'AskQuery'):
        raise ValueError('Only SELECT and ASK are available.')

    def walk(value):
        if isinstance(value, CompValue):
            if value.name in ('ServiceGraphPattern', 'DatasetClause'):
                raise ValueError('Remote SERVICE and FROM datasets are disabled.')
            for child in value.values():
                walk(child)
        elif isinstance(value, (list, tuple)) or type(value).__name__ == 'ParseResults':
            for child in value:
                walk(child)
    walk(tree)


def execute(store, query, limit=150):
    validate(query)
    result = store.query(query, use_default_graph_as_union=True)
    if isinstance(result, ox.QueryBoolean):
        return {'boolean': bool(result), 'columns': [], 'rows': [], 'truncated': False}
    columns = [v.value for v in result.variables]
    rows = []
    for row in result:
        if len(rows) >= limit:
            return {'columns': columns, 'rows': rows, 'truncated': True}
        rows.append({v: None if row[v] is None else row[v].value[:2000] for v in columns})
    return {'columns': columns, 'rows': rows, 'truncated': False}


if __name__ == '__main__':
    try:
        request = json.load(sys.stdin)
        print(json.dumps(execute(ox.Store.read_only(sys.argv[1]), request['query']), ensure_ascii=True))
    except Exception as exc:
        print(json.dumps({'error': str(exc)[:800]}))
        sys.exit(1)
