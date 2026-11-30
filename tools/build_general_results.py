#!/usr/bin/env python3
"""Build general-results.json from the Secretary of State AllOfficeResults CSV.

Usage: python3 -I tools/build_general_results.py AllOfficeResults.csv general-results.json
Covers U.S. House, State Senate, State House and statewide offices, summed over precincts.
"""
import csv, json, re, sys, collections

STATEWIDE = {'Secretary Of State': 'Secretary of State',
             'Treasurer Of State': 'Treasurer of State',
             'State Comptroller (Auditor Of State)': 'State Comptroller'}

ORDINALS = {w: i + 1 for i, w in enumerate(
    ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth'])}

def label(row):
    cat, office = row['OfficeCategory'], row['Office']
    m = re.search(r'District (\d+)', office)
    if cat == 'US Representative':
        w = re.search(r'(\w+) District', office)
        n = ORDINALS.get(w.group(1).lower()) if w else None
        return 'CD %d' % n if n else None
    if cat == 'State Senator' and m: return 'SD %02d' % int(m.group(1))
    if cat == 'State Representative' and m: return 'HD %03d' % int(m.group(1))
    return STATEWIDE.get(cat)

def norm(s):
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z ]', '', s.lower())).strip()

def main(src, dst):
    votes = collections.defaultdict(int)
    meta = {}
    with open(src, encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            off = label(r)
            if not off: continue
            k = (off, r['NameonBallot'])
            votes[k] += int(r['TotalVotes'] or 0)
            meta[k] = (r['PoliticalParty'], r['Winner'] == 'Yes')
    totals = collections.Counter()
    for (off, _), v in votes.items(): totals[off] += v
    out = {}
    for (off, name), v in sorted(votes.items()):
        if re.search(r'\(W/I\)', name): continue
        party, won = meta[(off, name)]
        key = norm(name)
        if key in out: print('duplicate key', key, off, out[key]['office'], file=sys.stderr)
        out[key] = {'name': name, 'office': off, 'party': party, 'votes': v,
                    'pct': round(100 * v / totals[off], 1) if totals[off] else 0, 'won': won}
    with open(dst, 'w') as f: json.dump(out, f, separators=(',', ':'))
    print(len(out), 'candidates;', sum(c['won'] for c in out.values()), 'winners')

main(*sys.argv[1:3])
