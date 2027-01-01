"""Turns this directory's hyperfine results into chart data for chart.py.

Usage: python3 collect.py [footnote...] > effect-handlers.json
       python3 chart.py effect-handlers.json effect-handlers.svg

Each footnote is a line of small print under the chart, such as the machine the benchmarks ran on.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BENCHMARKS = ['countdown', 'fibonacci_recursive', 'product_early', 'iterator',
              'generator', 'parsing_dollars', 'resume_nontail', 'handler_sieve']
NAMES = {'ante': 'Ante', 'koka': 'Koka', 'effekt': 'Effekt', 'ocaml': 'OCaml', 'libmpeff': 'libmpeff',
         'flix': 'Flix'}

benchmarks = []
for b in BENCHMARKS:
    with open(os.path.join(HERE, b + '.json')) as f:
        results = json.load(f)['results']
    benchmarks.append({'name': b, 'times': {NAMES[r['command']]: r['mean'] * 1000 for r in results}})

# run.sh skips the systems which are not built
systems = [s for s in NAMES.values() if any(s in b['times'] for b in benchmarks)]
listed = ', '.join(systems[:-1]) + ' and ' + systems[-1] if len(systems) > 1 else systems[0]

data = {
    'title': [['effect-handlers-bench', 'variable']],
    'aria': 'Effect handler benchmark run times for ' + listed,
    'highlight': 'Ante',
    'order': 'mean',
    'summary': False,
    'systems': systems,
    'benchmarks': benchmarks,
}
if sys.argv[1:]:
    data['footnote'] = sys.argv[1:]
json.dump(data, sys.stdout, indent=2, ensure_ascii=False)
