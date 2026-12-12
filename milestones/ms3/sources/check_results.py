#!/usr/bin/env python3
"""Validate actual HSPICE listings against generated MS3 manifests.

Timing is measured from the ideal input's 50% crossing to the last output
50% crossing in the transition window. All outputs, including glitches on
bits with unchanged endpoint values, are included. Fixed-weight sweep only.
"""
import argparse
from bisect import bisect_left, bisect_right
import hashlib
import json
import math
from pathlib import Path
import re

from prepare import ROOT, SUPPLY


def number(s):
    m = re.fullmatch(r'([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)(meg|[fpnumkgt]?)', s.lower())
    if not m:
        raise ValueError(f'Not a finite SPICE number: {s!r}')
    v = float(m[1]) * {'':1, 'f':1e-15, 'p':1e-12, 'n':1e-9,
        'u':1e-6, 'm':1e-3, 'k':1e3, 'meg':1e6, 'g':1e9, 't':1e12}[m[2]]
    if not math.isfinite(v):
        raise ValueError(f'Nonfinite measurement: {s}')
    return v


def measurements(text):
    result = {}
    for name, value in re.findall(r'^\s*(s\d{4}_\w+)\s*=\s*(\S+)', text, re.M | re.I):
        if name.lower() in result:
            raise ValueError(f'Duplicate measurement {name}')
        result[name.lower()] = number(value)
    return result


def check_samples(text, states):
    got = measurements(text)
    failures = []
    required = 0
    for i, state in enumerate(states):
        for pin, bit in state['expected'].items():
            required += 1
            key = f's{i:04}_{pin.lower()}'
            v = got.get(key)
            good = v is not None and ((-.1*SUPPLY <= v <= .1*SUPPLY) if bit == 0
                                     else (.9*SUPPLY <= v <= 1.1*SUPPLY))
            if not good:
                failures.append(dict(sample=key, expected=bit, voltage_V=v))
    if len(got) != required:
        failures.append(dict(error='Measurement count mismatch', got=len(got), required=required))
    return failures


def waveforms(text):
    """Read real HSPICE .PRINT voltage tables, including split/page tables."""
    lines = text.splitlines()
    columns = {}
    for i, line in enumerate(lines):
        if not re.match(r'^\s*time\s+voltage\b', line, re.I):
            continue
        names = lines[i+1].lower().split()
        for ln in lines[i+2:]:
            tokens = ln.split()
            if not tokens or tokens[0] == 'y':
                break
            if len(tokens) != len(names) + 1:
                break
            try:
                row = [number(t) for t in tokens]
            except ValueError:
                break
            for j, name in enumerate(names):
                samples = columns.setdefault(name, {})
                if row[0] in samples and samples[row[0]] != row[j+1]:
                    raise ValueError(f'Conflicting duplicate waveform sample: {name}')
                samples[row[0]] = row[j+1]
    return {name: sorted(samples.items()) for name, samples in columns.items()}


def crossings(samples, start, end, threshold=.45):
    times = [t for t, _ in samples]
    lo = max(1, bisect_left(times, start))
    hi = min(len(samples), bisect_right(times, end) + 1)
    result = []
    for i in range(lo, hi):
        t0, v0 = samples[i-1]; t1, v1 = samples[i]
        if v0 == v1:
            continue
        if (v0 < threshold <= v1) or (v0 >= threshold > v1):
            t = t0 + (threshold-v0)*(t1-t0)/(v1-v0)
            if start <= t < end:
                result.append(t)
    return result


def check_timing(text, batch):
    waves = waveforms(text)
    for pin in ('z2', 'z1', 'z0'):
        samples = waves.get(pin, [])
        if len(samples) < 2 or samples[0][0] > 0 or samples[-1][0] < batch['transitions'][-1]['end_s'] * (1-1e-8):
            raise ValueError(f'Missing/incomplete waveform: {pin}')
        if any(b[0]-a[0] > 1.01e-12 for a,b in zip(samples,samples[1:])):
            raise ValueError(f'Waveform has missing samples or exceeds 1 ps output spacing: {pin}')
    results = []
    for item in batch['transitions']:
        launch, end = item['launch_s'], item['end_s']
        edges = {pin:crossings(waves[pin], launch, end) for pin in ('z2','z1','z0')}
        all_edges = [(t,pin) for pin, ts in edges.items() for t in ts]
        if item['output_changes'] and not all_edges:
            raise ValueError(f'Missed output transition: {item}')
        if all_edges:
            last, pin = max(all_edges)
            results.append(dict(before=item['before'], after=item['after'],
                slot=item['slot'], output_changes=item['output_changes'],
                last_crossing_output=pin.upper(), delay_ps=(last-launch)*1e12,
                crossing_count=sum(map(len,edges.values()))))
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build', type=Path, default=ROOT/'build')
    ap.add_argument('--runs', type=Path, required=True)
    ap.add_argument('--functional-only', action='store_true')
    ap.add_argument('--output', type=Path, help='Write the check outside the saved run')
    args = ap.parse_args()
    manifest = json.loads((args.build/'manifest.json').read_text())
    report = dict(passed=False, evidence_kind='HSPICE transistor-model simulation',
                  checked=[], failures=[], timing=[])
    for name, digest in manifest['decks_sha256'].items():
        p = args.runs/name
        if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            report['failures'].append(dict(file=name, error='Run input missing or differs from manifest'))
    jobs = [(n, data['states'], None) for n,data in manifest['functional'].items()]
    if not args.functional_only:
        jobs += [(b['name'], b['states'], b) for b in manifest['timing']]
    for name, states, batch in jobs:
        try:
            path = args.runs/(name+'.lis')
            text = path.read_text()
            if not re.search(r'job (?:concluded|ended)', text, re.I) or re.search(r'\*\*\s*error|job aborted', text, re.I):
                raise ValueError('Simulator did not finish successfully')
            failed = check_samples(text, states)
            if failed:
                report['failures'].append(dict(deck=name, samples=failed))
            if batch and not failed:
                report['timing'] += [dict(deck=name, **r) for r in check_timing(text, batch)]
            report['checked'].append(dict(deck=name, states=len(states),
                listing_sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        except (OSError, ValueError) as exc:
            report['failures'].append(dict(deck=name, error=str(exc)))
    report['passed'] = not report['failures']
    changing = [r for r in report['timing'] if r['output_changes']]
    if changing:
        report['worst_output_changing_transition'] = max(changing,key=lambda r:r['delay_ps'])
    if report['timing']:
        report['worst_including_same_output_glitches'] = max(report['timing'],key=lambda r:r['delay_ps'])
    args.runs.mkdir(parents=True, exist_ok=True)
    output = args.output or args.runs/'checked_results.json'
    output.write_text(json.dumps(report,indent=2)+'\n')
    print(f'{"PASS" if report["passed"] else "FAIL"}: {len(report["checked"])} listings checked; {len(report["failures"])} failures. {output}')
    raise SystemExit(0 if report['passed'] else 1)


if __name__ == '__main__':
    main()
