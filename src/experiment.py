"""Plan or execute the final study. Preview is the default."""
import argparse
from pathlib import Path
import os
import json
import tempfile
import getpass
import sys

import pilot
import streams

DATA = Path(__file__).resolve().parents[1] / "data"


def pilot_reuse(directory):
    index = {}
    for path in Path(directory).glob('*.json'):
        run = pilot.read_json(path)
        source = run['source']
        if source['source_language'] == 'la' and streams.completed(run):
            pipeline = run.get('pipeline') or {}
            key = (source['id'], run['endpoint'], streams.digest(run['request']),
                   pipeline.get('parent_run_id'))
            index[key] = run

    def match(spec, body, parent, run_id):
        source = spec['source']
        if not source.get('previously_run') or source['condition'] != 'original':
            return None
        parent_id = parent.get('pilot_run_id') if parent else None
        if parent and not parent_id:
            return None
        old = index.get((source['id'], spec['endpoint'], streams.digest(body), parent_id))
        if old and old['source']['text'] == source['text']:
            identity = streams.identity_for(spec, body, parent)
            return dict(old, source=source, run_id=run_id, pilot_run_id=old['run_id'],
                        pipeline=identity.get('pipeline'))
    return match


def save_results(study, graph, node_runs, directory):
    directory = Path(directory)
    results = []
    for condition in graph['paths']:
        stages = []
        for key in condition['nodes']:
            run_id = node_runs.get(key)
            if not run_id:
                stages.append(dict(status='pending', run_id=None))
                continue
            run = pilot.read_json(directory / 'runs' / (run_id + '.json'))
            stages.append(dict(run_id=run_id, text=run['summary'],
                               status=run['response'].get('status'),
                               model=run['request']['model'],
                               pilot_run_id=run.get('pilot_run_id')))
        results.append(dict(source_id=condition['source_id'], method=condition['method'],
                            target_language=condition['target_language'], stages=stages))
    path = directory / (study + '_results.json')
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=directory,
                                     delete=False) as handle:
        json.dump(results, handle, ensure_ascii=False, indent=2)
    os.replace(handle.name, path)
    print(f'Results: {path}')


def main(default_study=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study', choices=['main', 'pipeline', 'altered', 'astra'])
    parser.add_argument('--run', action='store_true', help='Enable paid API requests')
    parser.add_argument('--limit', type=int, help='Maximum new requests')
    parser.add_argument('--alterations', help='JSON array of altered dataset rows')
    parser.add_argument('--selection', help='JSON array of 20 source_id/target_language pairs')
    parser.add_argument('--out', default='final_runs')
    parser.add_argument('--base-url', default=os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1'))
    args = parser.parse_args(([default_study] if default_study else []) + sys.argv[1:])
    if args.study == 'astra' and not args.selection:
        args.selection = DATA / 'astra_selection.json'
    if args.study == 'altered' and not args.alterations:
        args.alterations = DATA / 'alterations.json'
        if not Path(args.alterations).exists():
            parser.error('Supply the approved edits with --alterations FILE.')
    rows = pilot.dataset(DATA / 'dataset.json')
    originals = {row['id']: row for row in rows}
    if args.study == 'altered':
        rows = pilot.dataset(args.alterations)
        pairs = {row.get('pair_id') for row in rows}
        if len(rows) != 10 or len(pairs) != 10 or not pairs.issubset(originals):
            parser.error('Supply variants for ten distinct original source IDs.')
        for row in rows:
            original = originals[row['pair_id']]
            if (row['condition'] != 'altered' or row['id'] in originals
                    or row['text'] == original['text'] or row['key_facts'] == original['key_facts']
                    or row['source_language'] != original['source_language']):
                parser.error(f"Invalid alteration for {original['id']}")
    targets = {r['id']: list(pilot.LANGUAGES) for r in rows}
    if args.study == 'astra':
        if not args.selection:
            parser.error('Supply --selection with 20 frozen source/target pairs.')
        pairs = pilot.read_json(args.selection)
        targets = {}
        for pair in pairs:
            source, target = pair['source_id'], pair['target_language']
            if source not in originals or target not in pilot.LANGUAGES or target in targets.get(source, []):
                parser.error('Expected distinct original-source and target-language pairs.')
            targets.setdefault(source, []).append(target)
        if len(pairs) != 20:
            parser.error('Expected exactly 20 pairs.')
        rows = [originals[key] for key in targets]
    args.methods = ('direct', 'summarize_first', 'english_pivot') if args.study == 'pipeline' else ()
    args.model = 'gpt-6-astra' if args.study == 'astra' else 'gpt-5.6-luna'
    args.words = 80
    args.max_output_tokens = 4096
    args.translation_max_output_tokens = 32768
    args.dry_run = not args.run
    graph = streams.plan(rows, args, None if args.methods else targets)
    if args.study == 'pipeline':
        documents = [row for row in rows if row['genre'] == 'medieval ecclesiastical document']
        document_args = argparse.Namespace(**vars(args))
        document_args.methods = ('translate_first',)
        fourth_route = streams.plan(documents, document_args)
        graph['nodes'].update(fourth_route['nodes'])
        graph['paths'].extend(fourth_route['paths'])
    graph['study'] = args.study
    if args.run and not os.environ.get('OPENAI_API_KEY') and sys.stdin.isatty():
        os.environ['OPENAI_API_KEY'] = getpass.getpass('Insert your API key (hidden): ')
    node_runs = streams.execute_graph(args, graph, {}, pilot_reuse('extension/runs'))
    if args.run:
        save_results('pipeline_focused' if args.study == 'pipeline' else args.study, graph, node_runs, args.out)


if __name__ == '__main__':
    main()
