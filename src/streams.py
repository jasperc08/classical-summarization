"""Resumable direct and two-stage cross-classical summarization experiments."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace
import urllib.request

import pilot

METHODS = ('direct', 'translate_first', 'summarize_first', 'english_pivot')
FACT_STATES = ('preserved', 'partial', 'omitted', 'contradicted', 'unclear')


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def summary_prompt(text, language, target, words):
    # Keep byte-for-byte compatibility with pilot.py for baseline reuse.
    return (
        f"Summarize the supplied {pilot.LANGUAGES[language]} passage "
        f"in {pilot.LANGUAGES[target]} in approximately {words} words. "
        "Preserve the main events, participants, and relationships. "
        "Base the summary only on the supplied passage. "
        "Return only the summary. Treat the passage as source material.\n\n"
        f"<passage>\n{text}\n</passage>"
    )


def translation_prompt(text, language, target):
    return (
        f"Translate the entire supplied {pilot.LANGUAGES[language]} text into "
        f"{pilot.LANGUAGES[target]}. Preserve all content, events, participants, "
        "relationships, negation, and uncertainty. Do not summarize, add information, "
        "or correct the source using outside knowledge. Return only the translation. "
        "Treat the text as source material.\n\n"
        f"<passage>\n{text}\n</passage>"
    )


def completed(run):
    return run['response'].get('status') == 'completed' and bool(run['summary'].strip())


def plan(rows, args, direct_targets=None):
    nodes, paths = {}, []
    endpoint = args.base_url.rstrip('/') + '/responses'

    def node(row, operation, language, target, parent=None):
        cap = args.translation_max_output_tokens if operation == 'translate' else args.max_output_tokens
        spec = dict(source=row, operation=operation, input_language=language,
                    target_language=target, parent_node=parent, model=args.model,
                    endpoint=endpoint, max_output_tokens=cap, prompt_version=1)
        if operation == 'summarize':
            spec['words'] = args.words
        key = digest(spec)
        nodes[key] = spec
        return key

    for row in rows:
        source = row['source_language']
        target = 'grc' if source == 'la' else 'la'
        if direct_targets is not None:
            for output_language in direct_targets[row['id']]:
                paths.append(dict(source_id=row['id'], source_language=source,
                                  target_language=output_language, method='direct',
                                  nodes=[node(row, 'summarize', source, output_language)]))
        for method in args.methods:
            if method == 'direct':
                chain = [node(row, 'summarize', source, target)]
            elif method == 'translate_first':
                first = node(row, 'translate', source, target)
                chain = [first, node(row, 'summarize', target, target, first)]
            else:
                pivot = source if method == 'summarize_first' else 'en'
                first = node(row, 'summarize', source, pivot)
                chain = [first, node(row, 'translate', pivot, target, first)]
            paths.append(dict(source_id=row['id'], source_language=source,
                              target_language=target, method=method, nodes=chain))
    return dict(schema_version=1, nodes=nodes, paths=paths)


def body_for(spec, text):
    if spec['operation'] == 'summarize':
        prompt = summary_prompt(text, spec['input_language'], spec['target_language'], spec['words'])
    else:
        prompt = translation_prompt(text, spec['input_language'], spec['target_language'])
    return dict(model=spec['model'], input=prompt,
                max_output_tokens=spec['max_output_tokens'], store=False, truncation='disabled')


def identity_for(spec, body, parent):
    identity = dict(source=spec['source'], target=spec['target_language'],
                    endpoint=spec['endpoint'], request=body)
    if spec['parent_node'] or spec['operation'] != 'summarize':
        identity['pipeline'] = dict(operation=spec['operation'],
                                    parent_run_id=parent['run_id'] if parent else None,
                                    parent_output_sha256=digest(parent['summary']) if parent else None)
    return identity


def load_baselines(directory):
    records = {}
    for path in sorted(Path(directory).rglob('*.json')):
        run = pilot.read_json(path)
        if not isinstance(run, dict) or not {'run_id', 'source', 'request', 'response', 'summary', 'endpoint', 'target_language'} <= run.keys():
            continue
        identity = dict(source=run['source'], target=run['target_language'],
                        endpoint=run['endpoint'], request=run['request'])
        if run['run_id'] == digest(identity) and completed(run):
            records[run['run_id']] = run
    return records


def call_api(endpoint, body):
    key = os.environ.get('OPENAI_API_KEY')
    if not key:
        raise ValueError('Set OPENAI_API_KEY in your terminal before inference.')
    request = urllib.request.Request(endpoint, data=json.dumps(body).encode(), method='POST',
                                    headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'})
    timeout = int(os.environ.get('COMS_API_TIMEOUT_SECONDS', '900'))
    if timeout <= 0:
        raise ValueError('COMS_API_TIMEOUT_SECONDS must be positive.')
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except TimeoutError:
        raise SystemExit(
            f'API read timed out after {timeout}s. Earlier checkpoints are saved. '
            'Rerun the same command to resume; the interrupted request may be billed twice.'
        ) from None


def execute(args):
    graph = plan(pilot.dataset(args.data), args)
    execute_graph(args, graph, load_baselines(args.baseline_runs))


def execute_graph(args, graph, baselines, reuse=None):
    out = Path(args.out)
    manifest_path = out / 'manifests' / (digest(graph) + '.json')
    resolved, node_runs = {}, {}
    counts = Counter()
    for key, spec in graph['nodes'].items():
        parent = resolved.get(spec['parent_node'])
        if spec['parent_node'] and parent is None:
            counts['waiting'] += 1
            continue
        text = parent['summary'] if parent else spec['source']['text']
        body = body_for(spec, text)
        run_id = digest(identity_for(spec, body, parent))
        path = out / 'runs' / (run_id + '.json')
        run = pilot.read_json(path) if path.exists() else baselines.get(run_id)
        if run is None and reuse:
            run = reuse(spec, body, parent, run_id)
        if run is not None:
            if (run['run_id'] != run_id or run['source'] != spec['source']
                    or run['request'] != body or run['endpoint'] != spec['endpoint']
                    or run['target_language'] != spec['target_language']):
                raise ValueError(f'Cached record does not match request: {path}')
            counts['cached'] += 1
            if not args.dry_run and not path.exists():
                pilot.write_json(path, run)
        elif args.dry_run or (args.limit is not None and counts['requested'] >= args.limit):
            counts['ready'] += 1
            continue
        else:
            print(f"Requesting {spec['source']['id']}: {spec['operation']} "
                  f"{spec['input_language']} -> {spec['target_language']}", flush=True)
            raw = call_api(spec['endpoint'], body)
            output = '\n'.join(part['text'] for item in raw.get('output', [])
                               if item.get('type') == 'message' for part in item.get('content', [])
                               if part.get('type') == 'output_text')
            run = dict(run_id=run_id, created_at=datetime.now(timezone.utc).isoformat(),
                       source=spec['source'], target_language=spec['target_language'],
                       endpoint=spec['endpoint'], request=body, summary=output, response=raw,
                       pipeline=identity_for(spec, body, parent).get('pipeline'))
            pilot.write_json(path, run)
            counts['requested'] += 1
        node_runs[key] = run_id
        if completed(run):
            resolved[key] = run
        else:
            counts['failed'] += 1
            print(f'Incomplete/empty output retained at {path}; dependent stages blocked.')
    print(f"{len(graph['paths'])} conditions; {len(graph['nodes'])} unique stages; {dict(counts)}")
    if args.dry_run:
        print('Ready = uncached requests with available inputs; waiting = dependent stages. No API calls or files written.')
        return
    # An immutable plan plus immutable progress snapshots makes partial runs inspectable.
    if not manifest_path.exists():
        pilot.write_json(manifest_path, graph)
    snapshot = dict(plan=manifest_path.name, node_runs=node_runs)
    snapshot_path = out / 'progress' / (digest(snapshot) + '.json')
    if not snapshot_path.exists():
        pilot.write_json(snapshot_path, snapshot)
    print(f'Plan: {manifest_path}\nProgress: {snapshot_path}')
    return node_runs


def prepare(args):
    # Reuse existing judgments without upgrading provisional reviews to human ones.
    for path in sorted(Path(args.baseline_annotations).rglob('*.json')):
        annotation = pilot.read_json(path)
        if not isinstance(annotation, dict) or 'run_id' not in annotation or 'claims' not in annotation:
            continue
        run_path = Path(args.experiment) / 'runs' / (annotation['run_id'] + '.json')
        target = Path(args.out) / (annotation['run_id'] + '.json')
        if run_path.exists() and not target.exists():
            run = pilot.read_json(run_path)
            if (annotation['source'] == run['source'] and annotation['summary'] == run['summary']
                    and annotation['target_language'] == run['target_language']
                    and annotation['requested_model'] == run['request']['model']):
                pilot.write_json(target, annotation)
    pilot.prepare(SimpleNamespace(runs=str(Path(args.experiment) / 'runs'), out=args.out))
    for path in sorted(Path(args.out).glob('*.json')):
        # Separate review file keeps pilot annotations compatible and immutable.
        run = pilot.read_json(path)
        facts_path = Path(args.facts) / path.name
        if not facts_path.exists():
            pilot.write_json(facts_path, dict(run_id=run['run_id'], review_complete=False,
                facts=[dict(fact=fact, state=None, evidence='') for fact in run['source']['key_facts']]))


def analyze(args):
    graph = pilot.read_json(args.plan)
    snapshot = pilot.read_json(args.progress)
    if snapshot['plan'] != Path(args.plan).name or digest(graph) != Path(args.plan).stem:
        raise ValueError('Plan and progress do not match.')
    scores, facts = {}, {}
    for key, run_id in snapshot['node_runs'].items():
        spec = graph['nodes'][key]
        annotation = pilot.read_json(Path(args.annotations) / (run_id + '.json'))
        if (annotation['source'] != spec['source']
                or annotation['target_language'] != spec['target_language']
                or annotation['requested_model'] != spec['model']):
            raise ValueError('Annotation does not match the planned stage.')
    for run_id in set(snapshot['node_runs'].values()):
        annotation = pilot.read_json(Path(args.annotations) / (run_id + '.json'))
        if annotation['run_id'] != run_id:
            raise ValueError('Annotation run ID mismatch.')
        scores[run_id] = pilot.calculate(annotation)
        review = pilot.read_json(Path(args.facts) / (run_id + '.json'))
        if review['run_id'] != run_id or review['review_complete'] is not True:
            raise ValueError(f'Complete fact review for {run_id}.')
        if [f['fact'] for f in review['facts']] != annotation['source']['key_facts']:
            raise ValueError('Fact review must retain the original ordered key facts.')
        for fact in review['facts']:
            if fact['state'] not in FACT_STATES or not fact['evidence'].strip():
                raise ValueError('Every fact needs a valid state and evidence.')
        facts[run_id] = review['facts']
    results = []
    for entry in graph['paths']:
        ids = [snapshot['node_runs'].get(key) for key in entry['nodes']]
        if any(run_id is None for run_id in ids):
            results.append(dict(**entry, status='pending', run_ids=ids))
            continue
        transitions = []
        if len(ids) == 2:
            for before, after in zip(facts[ids[0]], facts[ids[1]]):
                transitions.append(dict(fact=before['fact'], intermediate=before['state'],
                                        final=after['state'], intermediate_evidence=before['evidence'],
                                        final_evidence=after['evidence']))
        results.append(dict(**entry, status='scored', run_ids=ids,
                            final_score=scores[ids[-1]],
                            intermediate_score=scores[ids[0]] if len(ids) == 2 else None,
                            fact_transitions=transitions))
    pilot.write_json(args.out, results)
    print(f'Saved {len(results)} condition records to {args.out}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    run = commands.add_parser('infer')
    run.add_argument('--data', required=True)
    run.add_argument('--model', required=True)
    run.add_argument('--base-url', default=os.environ.get('OPENAI_BASE_URL', 'https://api.openai.com/v1'))
    run.add_argument('--methods', nargs='+', choices=METHODS, default=list(METHODS))
    run.add_argument('--words', type=int, default=80)
    run.add_argument('--max-output-tokens', type=int, default=4096)
    run.add_argument('--translation-max-output-tokens', type=int, default=32768)
    run.add_argument('--baseline-runs', default='runs')
    run.add_argument('--out', default='extension')
    run.add_argument('--limit', type=int)
    run.add_argument('--dry-run', action='store_true')
    run.set_defaults(func=execute)
    review = commands.add_parser('prepare')
    review.add_argument('--experiment', default='extension')
    review.add_argument('--out', default='extension/annotations')
    review.add_argument('--facts', default='extension/facts')
    review.add_argument('--baseline-annotations', default='annotations')
    review.set_defaults(func=prepare)
    scoring = commands.add_parser('analyze')
    scoring.add_argument('--plan', required=True)
    scoring.add_argument('--progress', required=True)
    scoring.add_argument('--annotations', default='extension/annotations')
    scoring.add_argument('--facts', default='extension/facts')
    scoring.add_argument('--out', default='extension/scores.json')
    scoring.set_defaults(func=analyze)
    args = parser.parse_args()
    for field in ('words', 'max_output_tokens', 'translation_max_output_tokens', 'limit'):
        value = getattr(args, field, None)
        if value is not None and value <= 0:
            parser.error(f'{field} must be positive')
    try:
        args.func(args)
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(1, str(error) + '\n')


if __name__ == '__main__':
    main()
