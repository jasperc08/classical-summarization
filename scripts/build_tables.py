"""Rebuild the supplement's descriptive tables offline using the exported grades."""
import csv
import random
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
METRICS = ('faithfulness', 'coverage', 'fluency')
LANG = {'grc': 'Ancient Greek', 'la': 'Latin', 'en': 'English'}


def score(row, metric):
    if metric == 'fluency':
        return Fraction(row[metric])
    points, possible = row[metric].split('/')
    return 100 * Fraction(points) / int(possible)


def averages(rows):
    return [f'{float(mean(score(r, m) for r in rows)):.2f}' for m in METRICS]


def paired_coverage(pairs):
    differences = [score(first, 'coverage') - score(second, 'coverage')
                   for first, second in pairs]
    n = len(differences)
    rng = random.Random(314)
    values = list(map(float, differences))
    means = sorted(sum(rng.choices(values, k=n)) / n for _ in range(10000))
    return [n, sum(d > 0 for d in differences), differences.count(0),
            sum(d < 0 for d in differences), f'{float(mean(differences)):+.2f}',
            f'[{means[249]:+.2f}, {means[9749]:+.2f}]']


def table(lines, headings, rows):
    lines.extend(['| ' + ' | '.join(headings) + ' |',
                  '| ' + ' | '.join('---' for _ in headings) + ' |'])
    lines.extend('| ' + ' | '.join(map(str, row)) + ' |' for row in rows)
    lines.append('')


def main():
    with (ROOT / 'results/conditions.csv').open(encoding='utf-8') as stream:
        rows = list(csv.DictReader(stream))
    main_rows = [r for r in rows if r['study'] == 'baseline']
    controls = {r['run_id']: r for r in main_rows}
    lines = ['# Classical summarization results', '',
             'Faithfulness and coverage are percentages averaged over individual summaries. '
             'Fluency uses a 1–5 scale. N counts summary conditions.', '', '## Direct summaries', '']
    headings = ['N', 'Faithfulness (%)', 'Coverage (%)', 'Fluency']
    result = []
    for source in ('grc', 'la'):
        for target in ('la', 'grc', 'en'):
            group = [r for r in main_rows if r['source_language'] == source and r['target'] == target]
            result.append([LANG[source], LANG[target], len(group), *averages(group)])
    table(lines, ['Source', 'Target', *headings], result)

    lines.extend(['### Paired coverage by output language', '',
                  'Each pair compares direct Latin and Ancient Greek summaries of the same work. '
                  'A win means the Latin output covers more of its source facts. Differences are '
                  'Latin minus Ancient Greek, in percentage points (pp).', '',
                  'Both paired tables use approximate 95% percentile bootstrap intervals for the '
                  'mean difference. Each row resamples its observed works with replacement '
                  '10,000 times (seed 314). The intervals describe between-work variation '
                  'conditional on the recorded grades.', ''])
    paired_headings = ['Works', 'Wins', 'Ties', 'Losses', 'Mean difference (pp)', '95% interval (pp)']
    baseline_by_pair = {(r['source_id'], r['target']): r for r in main_rows}
    latin_outputs = [r for r in main_rows if r['target'] == 'la']
    result = []
    for source in ('grc', 'la', None):
        pairs = [(r, baseline_by_pair[r['source_id'], 'grc']) for r in latin_outputs
                 if source is None or r['source_language'] == source]
        result.append([LANG.get(source, 'All works'), *paired_coverage(pairs)])
    table(lines, ['Source', *paired_headings], result)

    lines.extend(['## Cross-language pipelines', '',
                  'The ten-document comparison holds the sources fixed across all four routes.', ''])
    pipelines = [r for r in rows if r['study'] == 'pipeline']
    documents = {r['source_id'] for r in pipelines if r['method'] == 'translate_first'}
    result = []
    for scope, group in [('All works', pipelines),
                         ('Medieval documents', [r for r in pipelines if r['source_id'] in documents])]:
        for method in ('direct', 'summarize_first', 'english_pivot', 'translate_first'):
            if scope == 'All works' and method == 'translate_first':
                continue
            route = [r for r in group if r['method'] == method]
            result.append([scope, method, len(route), *averages(route)])
    table(lines, ['Source set', 'Route', *headings], result)

    lines.extend(['### Paired coverage for the English pivot', '',
                  'Each pair holds the work and target language fixed. A win means the English '
                  'pivot covers more source facts than the direct cross-language summary. '
                  'The difference is English pivot minus direct.', ''])
    pivot_pairs = [(r, controls[r['baseline_run_id']]) for r in pipelines
                   if r['method'] == 'english_pivot']
    table(lines, ['Comparison', *paired_headings],
          [['English pivot versus direct', *paired_coverage(pivot_pairs)]])

    lines.extend(['## Altered passages', '',
                  'The first three outcome columns count summaries. The followed-fact rate first '
                  'averages the F labels over targeted facts in each summary, then averages across sources. '
                  'Partial uptake contributes zero to this strict rate.', ''])
    altered = [r for r in rows if r['study'] == 'altered']
    result = []
    for target in ('la', 'grc', 'en'):
        group = [r for r in altered if r['target'] == target]
        outcomes = Counter(r['alteration_outcome'] for r in group)
        rates = []
        for r in group:
            labels = [x.split('=')[1] for x in r['changed_fact_labels'].split()]
            rates.append(Fraction(labels.count('F'), len(labels)))
        result.append([LANG[target], len(group), outcomes['follows variant'], outcomes['restores original'],
                       outcomes['partial / other or unclear'], f'{100*float(mean(rates)):.2f}',
                       f"{float(mean(score(r, 'unchanged_fact_coverage') for r in group)):.2f}"])
    table(lines, ['Target', 'N', 'Follows', 'Restores', 'Partial', 'Followed facts (%)',
                  'Unchanged-fact coverage (%)'], result)
    lines.extend(['### Outcomes by work', ''])
    result = []
    for sid in dict.fromkeys(r['source_id'] for r in altered):
        group = {r['target']: r for r in altered if r['source_id'] == sid}
        result.append([group['la']['title'], *[group[t]['alteration_outcome'] for t in ('la','grc','en')]])
    table(lines, ['Work', 'Latin', 'Ancient Greek', 'English'], result)

    lines.extend(['## Paired model comparison', '',
                  'The 20 fixed source–target pairs were selected for baseline weaknesses. '
                  'Higher, tied and lower count pairs by the Astra score relative to its Luna control.', ''])
    astra = [r for r in rows if r['study'] == 'astra']
    result = []
    for m in METRICS:
        pairs = [(score(controls[r['baseline_run_id']], m), score(r, m)) for r in astra]
        old, new = zip(*pairs)
        result.append([m.capitalize(), len(pairs), f'{float(mean(old)):.2f}', f'{float(mean(new)):.2f}',
                       sum(b>a for a,b in pairs), sum(b==a for a,b in pairs), sum(b<a for a,b in pairs)])
    table(lines, ['Metric', 'Pairs', 'Luna', 'Astra', 'Higher', 'Tied', 'Lower'], result)
    output = ROOT / 'results/tables.md'
    output.parent.mkdir(exist_ok=True)
    output.write_text('\n'.join(lines), encoding='utf-8')


if __name__ == '__main__':
    main()
