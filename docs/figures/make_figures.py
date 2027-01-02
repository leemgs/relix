#!/usr/bin/env python3
"""Regenerate the SVG result charts in docs/figures/ from results/*.json and results/*.csv.

Run from anywhere: python3 docs/figures/make_figures.py  (standard library only).
Every value is read at run time from the result files the experiment drivers write; means over
series/thresholds are computed here and marked "산출 / computed" in the chart source line.
The paper figures in docs/figs/ (make_figures.py under scripts/experiments/) are not touched."""
import csv, json, os, sys, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, '..', '..', 'results')
sys.path.insert(0, HERE)
import svgchart as S
# ---- extra chart types built on svgchart's frame (same styles, same a11y) ----
from svgchart import _wrap, _fmt, E, PAL


def _tw(s, px=11):
    return sum(px * (1.0 if ord(c) > 0x2e80 else 0.62 if c.isupper() or c.isdigit() else 0.56) for c in s)


def limit_bars(title, labels, values, limit, limit_label, unit='', source=None, w=720, h=320, colors=None):
    """Vertical bars plus a dashed reference line (e.g. a word limit)."""
    n = len(values); top, bot, left = 56, 60, 40; ph = h - top - bot
    mx = max(max(values), limit) * 1.08 or 1; bw = (w - left - 20) / n
    Y = lambda v: top + ph - ph * v / mx
    out = [f'<line class="ax" x1="{left}" y1="{top+ph}" x2="{w-10}" y2="{top+ph}"/>']
    for i, (lab, v) in enumerate(zip(labels, values)):
        x = left + i * bw + bw * 0.15; y = Y(v); c = (colors or PAL)[i % len(colors or PAL)]
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw*0.7:.1f}" height="{top+ph-y:.1f}" rx="4" fill="{c}"><title>{E(str(lab))}: {_fmt(v)}{E(unit)}</title></rect>')
        out.append(f'<text class="v" x="{x+bw*0.35:.1f}" y="{y-5:.1f}" text-anchor="middle">{_fmt(v)}{E(unit)}</text>')
        out.append(f'<text class="l" x="{x+bw*0.35:.1f}" y="{top+ph+18}" text-anchor="middle">{E(str(lab))}</text>')
    ly = Y(limit); lw = _tw(limit_label)
    out.append(f'<line x1="{left}" y1="{ly:.1f}" x2="{w-10}" y2="{ly:.1f}" stroke="#dc2626" stroke-width="1.5" stroke-dasharray="6 4"/>')
    out.append(f'<line x1="{w-lw-44:.1f}" y1="38" x2="{w-lw-18:.1f}" y2="38" stroke="#dc2626" stroke-width="1.5" stroke-dasharray="6 4"/>')
    out.append(f'<text class="s" x="{w-12}" y="42" text-anchor="end" style="fill:#dc2626">{E(limit_label)}</text>')
    desc = f'{title}: ' + ', '.join(f'{l} {_fmt(v)}{unit}' for l, v in zip(labels, values)) + f'; {limit_label}'
    return _wrap(w, h, title, ''.join(out), source, desc)


def diverging(title, labels, values, unit='%', source=None, w=720, labw=250, neg='#2563eb', pos='#dc2626', legend=None):
    """Horizontal bars around a zero line; negative to the left, positive to the right."""
    row = 30; top = 50 + (18 if legend else 0); h = top + row * len(values) + 40
    mx = max(abs(v) for v in values) or 1; pw = (w - labw - 30) / 2; zx = labw + pw
    out = [f'<line class="ax" x1="{zx:.1f}" y1="{top-6}" x2="{zx:.1f}" y2="{top+row*len(values)}"/>']
    if legend:
        out.append(f'<rect x="{labw}" y="{top-24}" width="12" height="12" rx="2" fill="{neg}"/><text class="s" x="{labw+16}" y="{top-14}">{E(legend[0])}</text>')
        out.append(f'<rect x="{zx+10:.1f}" y="{top-24}" width="12" height="12" rx="2" fill="{pos}"/><text class="s" x="{zx+26:.1f}" y="{top-14}">{E(legend[1])}</text>')
    for i, (lab, v) in enumerate(zip(labels, values)):
        y = top + i * row; bl = (pw - 40) * abs(v) / mx; c = neg if v < 0 else pos
        x = zx - bl if v < 0 else zx
        out.append(f'<text class="l" x="{labw-8}" y="{y+17}" text-anchor="end">{E(str(lab))}</text>')
        out.append(f'<rect x="{x:.1f}" y="{y+4}" width="{max(bl,1):.1f}" height="{row-10}" rx="4" fill="{c}"><title>{E(str(lab))}: {v:+g}{E(unit)}</title></rect>')
        tx = x - 6 if v < 0 else x + bl + 6; anc = 'end' if v < 0 else 'start'
        out.append(f'<text class="v" x="{tx:.1f}" y="{y+18}" text-anchor="{anc}">{v:+g}{E(unit)}</text>')
    desc = f'{title}: ' + ', '.join(f'{l} {v:+g}{unit}' for l, v in zip(labels, values))
    return _wrap(w, h, title, ''.join(out), source, desc)


def grouped_hbars(title, labels, series, unit='', source=None, w=720, labw=200):
    """series: dict name -> values (one bar per series per label)."""
    names = list(series); k = len(names); bh = 12; gap = 10; grp = k * bh + gap
    top = 60; h = top + grp * len(labels) + 30
    mx = max(v for s in series.values() for v in s) or 1; pw = w - labw - 70; out = []
    for j, nm in enumerate(names):
        out.append(f'<rect x="{labw+j*160}" y="36" width="12" height="12" rx="2" fill="{PAL[j%len(PAL)]}"/><text class="s" x="{labw+j*160+16}" y="46">{E(nm)}</text>')
    for i, lab in enumerate(labels):
        y0 = top + i * grp
        out.append(f'<text class="l" x="{labw-8}" y="{y0+k*bh/2+4:.1f}" text-anchor="end">{E(str(lab))}</text>')
        for j, nm in enumerate(names):
            v = series[nm][i]; bl = pw * v / mx; y = y0 + j * bh
            out.append(f'<rect x="{labw}" y="{y}" width="{max(bl,1):.1f}" height="{bh-2}" rx="2" fill="{PAL[j%len(PAL)]}"><title>{E(str(lab))} · {E(nm)}: {_fmt(v)}{E(unit)}</title></rect>')
            out.append(f'<text class="s" x="{labw+bl+4:.1f}" y="{y+bh-3}">{_fmt(v)}</text>')
    desc = f'{title}: ' + '; '.join(f'{lab} ' + ', '.join(f'{nm} {_fmt(series[nm][i])}' for nm in names) for i, lab in enumerate(labels))
    return _wrap(w, h, title, ''.join(out), source, desc)


def bullets(title, rows, source=None, w=720, labw=230):
    """rows: (label, value, target, scale_max, unit, note). Bar = value, tick = target."""
    row = 44; top = 48; h = top + row * len(rows) + 30; pw = w - labw - 120; out = []
    for i, (lab, v, t, mx, unit, note) in enumerate(rows):
        y = top + i * row; c = PAL[i % len(PAL)]
        out.append(f'<text class="l" x="{labw-8}" y="{y+16}" text-anchor="end">{E(str(lab))}</text>')
        out.append(f'<rect class="card" x="{labw}" y="{y+4}" width="{pw}" height="16" rx="4"/>')
        out.append(f'<rect x="{labw}" y="{y+4}" width="{max(pw*v/mx,1):.1f}" height="16" rx="4" fill="{c}"><title>{E(str(lab))}: {_fmt(v)}{E(unit)}</title></rect>')
        if t is not None:
            tx = labw + pw * t / mx
            out.append(f'<line x1="{tx:.1f}" y1="{y}" x2="{tx:.1f}" y2="{y+24}" stroke="#dc2626" stroke-width="2.5"><title>target {_fmt(t)}{E(unit)}</title></line>')
        out.append(f'<text class="v" x="{labw+pw+8}" y="{y+17}">{_fmt(v)}{E(unit)}</text>')
        if note: out.append(f'<text class="s" x="{labw}" y="{y+36}">{E(note)}</text>')
    desc = f'{title}: ' + '; '.join(f'{r[0]} {_fmt(r[1])}{r[4]}' + (f' (target {_fmt(r[2])}{r[4]})' if r[2] is not None else '') for r in rows)
    return _wrap(w, h, title, ''.join(out), source, desc)


def steps(title, items, source=None, w=720, per=4):
    """Numbered step boxes in rows of `per`, with arrows; items: (head, sub)."""
    cw = (w - 24 - (per - 1) * 22) / per; rows = (len(items) + per - 1) // per; h = 50 + rows * 96 + 28; out = []
    for i, (hd, sub) in enumerate(items):
        r, c = divmod(i, per); x = 12 + c * (cw + 22); y = 44 + r * 96; col = PAL[i % len(PAL)]
        out.append(f'<rect class="card" x="{x:.1f}" y="{y}" width="{cw:.1f}" height="80" rx="10"/>')
        out.append(f'<circle cx="{x+20:.1f}" cy="{y+22}" r="12" fill="{col}"/><text class="v" x="{x+20:.1f}" y="{y+26}" text-anchor="middle" style="fill:#fff">{i+1}</text>')
        out.append(f'<text class="v" x="{x+40:.1f}" y="{y+27}">{E(hd)}</text>')
        for k, line in enumerate(str(sub).split('\n')[:3]):
            out.append(f'<text class="s" x="{x+12:.1f}" y="{y+48+k*14}">{E(line)}</text>')
        if c < per - 1 and i < len(items) - 1:
            out.append(f'<text class="v" x="{x+cw+11:.1f}" y="{y+44}" text-anchor="middle">→</text>')
    desc = f'{title}: ' + '; '.join(f'{i+1} {hd}' for i, (hd, _) in enumerate(items))
    return _wrap(w, h, title, ''.join(out), source, desc)


def heatmap(title, rlabels, clabels, grid, rtitle='', ctitle='', fmt='{:.2f}', source=None, w=720, labw=140):
    """grid[r][c] in [0,1]; darker = higher. Cell text shows the value."""
    nr, nc = len(rlabels), len(clabels); top = 74; cw = (w - labw - 30) / nc; ch = 36; h = top + nr * ch + 40; out = []
    out.append(f'<text class="s" x="{labw + (w-labw-30)/2:.1f}" y="44" text-anchor="middle">{E(ctitle)}</text>')
    out.append(f'<text class="s" x="12" y="{top-8}">{E(rtitle)}</text>')
    for j, cl in enumerate(clabels):
        out.append(f'<text class="l" x="{labw + j*cw + cw/2:.1f}" y="{top-8}" text-anchor="middle">{E(str(cl))}</text>')
    for i, rl in enumerate(rlabels):
        y = top + i * ch
        out.append(f'<text class="l" x="{labw-8}" y="{y+ch/2+4:.1f}" text-anchor="end">{E(str(rl))}</text>')
        for j in range(nc):
            v = grid[i][j]; a = max(0, min(1, v)); lo, hi = (219, 234, 254), (30, 58, 138)
            col = '#%02x%02x%02x' % tuple(round(lo[k] + (hi[k] - lo[k]) * a) for k in range(3))
            tc = '#ffffff' if a > 0.5 else '#1f2937'
            out.append(f'<rect x="{labw + j*cw + 1:.1f}" y="{y+1}" width="{cw-2:.1f}" height="{ch-2}" rx="4" fill="{col}"><title>{E(rtitle)} {E(str(rl))}, {E(ctitle)} {E(str(clabels[j]))}: {fmt.format(v)}</title></rect>')
            out.append(f'<text class="v" x="{labw + j*cw + cw/2:.1f}" y="{y+ch/2+4:.1f}" text-anchor="middle" style="fill:{tc}">{fmt.format(v)}</text>')
    desc = f'{title}: ' + '; '.join(f'{rtitle} {rl}: ' + ', '.join(fmt.format(x) for x in grid[i]) for i, rl in enumerate(rlabels))
    return _wrap(w, h, title, ''.join(out), source, desc)


def stacked_flow(title, labels, values, source=None, w=720, colors=None):
    """100% bar whose legend wraps onto as many lines as the label lengths need."""
    tot = sum(values) or 1; x = 12; pw = w - 24; out = []; lx, ly = 12, 94
    for i, (lab, v) in enumerate(zip(labels, values)):
        ww = pw * v / tot; c = (colors or PAL)[i % len(colors or PAL)]
        if v: out.append(f'<rect x="{x:.1f}" y="42" width="{ww:.1f}" height="30" fill="{c}"><title>{E(str(lab))}: {_fmt(v)} ({v/tot:.0%})</title></rect>')
        if ww > 60: out.append(f'<text class="v" x="{x+ww/2:.1f}" y="62" text-anchor="middle" style="fill:#fff">{_fmt(v)} · {v/tot:.0%}</text>')
        x += ww
        t = f'{lab} — {_fmt(v)}'; tw = _tw(t) + 34
        if lx + tw > w - 12 and lx > 12: lx, ly = 12, ly + 20
        out.append(f'<rect x="{lx}" y="{ly-10}" width="12" height="12" rx="2" fill="{c}"/><text class="s" x="{lx+16}" y="{ly}">{E(t)}</text>')
        lx += tw
    h = ly + 32
    desc = f'{title}: ' + ', '.join(f'{l} {_fmt(v)}' for l, v in zip(labels, values))
    return _wrap(w, h, title, ''.join(out), source, desc)

def out(name, svg):
    S.save(os.path.join(HERE, name), svg)
def J(name):
    return json.load(open(os.path.join(RES, name), encoding='utf-8'))
def C(name):
    return list(csv.DictReader(open(os.path.join(RES, name), encoding='utf-8')))
m = lambda pair: pair[0]          # summaries store [mean, std]

det = J('detection_summary.json'); loc = J('localization_summary.json'); ov = J('overhead.json')
abl = J('ablation.json'); err = J('error_analysis.json')
D = det['summary']; DN = [('static_threshold', 'Static threshold (SB)'), ('ewma_zscore', 'EWMA z-score'), ('lstm', 'LSTM')]
L = loc['summary']; sizes = [str(s) for s in loc['protocol']['sizes']]

# ---- hub dashboard ----
lstm = D['lstm']
out('dashboard.svg', S.kpis('ReLiX results at a glance (synthetic, seeded)', [
    (f"{m(lstm['f1']):.3f}", 'LSTM F1 (5 series)'), (f"{m(lstm['auroc']):.3f}", 'LSTM AUROC'),
    (f"{m(lstm['mean_lead_s']):.1f} s", 'mean early warning'), (f"{m(lstm['false_episodes_per_hour']):.2f}", 'false episodes / h'),
    (f"{m(L[sizes[0]]['rootmost']['hit@1']):.3f}", f'hit@1 · {sizes[0]} services'), (f"{m(L[sizes[-1]]['rootmost']['hit@1']):.3f}", f'hit@1 · {sizes[-1]} services'),
    (f"{ov['model_params']:,}", 'model parameters'), (f"{ov['inference_ms_single_window']:.3f} ms", 'inference per window')],
    source='results/detection_summary.json · localization_summary.json (rootmost) · overhead.json'))

# ---- detection (Tables 3–4, Fig. 3) ----
out('det_quality.svg', grouped_hbars('Detection quality by detector (mean of 5 test series)', [n for _, n in DN],
    {k: [m(D[d][k.lower()]) for d, _ in DN] for k in ['Precision', 'Recall', 'F1', 'AUROC']},
    source='results/detection_summary.json → summary.*', labw=170))
out('det_false_alarms.svg', limit_bars('False alert episodes per hour (test series)', [n for _, n in DN],
    [round(m(D[d]['false_episodes_per_hour']), 2) for d, _ in DN], det['protocol']['far_budget_per_hour'],
    'operating point chosen under 1 episode/h on validation', source='results/detection_summary.json → summary.*.false_episodes_per_hour; protocol.far_budget_per_hour',
    colors=['#94a3b8', '#f59e0b', '#2563eb']))
out('det_lead.svg', S.hbars('Mean early-warning lead (seconds before the incident window)', [n for _, n in DN],
    [round(m(D[d]['mean_lead_s']), 1) for d, _ in DN], unit=' s', source='results/detection_summary.json → summary.*.mean_lead_s',
    colors=['#94a3b8', '#f59e0b', '#2563eb'], labw=170))
faults = sorted(k[4:] for k in D['lstm'] if k.startswith('det_'))
out('det_by_fault.svg', heatmap('Share of incidents detected, by fault type', [n for _, n in DN], [f.replace('_', ' ') for f in faults],
    [[m(D[d]['det_' + f]) for f in faults] for d, _ in DN], rtitle='detector', ctitle='fault type', source='results/detection_summary.json → summary.*.det_<fault> (mean)', labw=150))

# ---- localisation (Table 5, Fig. 4) ----
out('loc_hit1.svg', S.line('Localiser hit@1 vs topology size (number of services)', sizes,
    {'rootmost (proposed)': [round(m(L[s]['rootmost']['hit@1']), 3) for s in sizes], 'one-hop predecessors': [round(m(L[s]['predecessors']['hit@1']), 3) for s in sizes]},
    source='results/localization_summary.json → summary.<size>.{rootmost,predecessors}.hit@1'))
out('loc_candidates.svg', grouped_hbars('Candidate-set size an operator must inspect', [f'{s} services' for s in sizes],
    {'all unhealthy': [m(L[s]['all_unhealthy']['candidate_size']) for s in sizes], 'predecessors': [m(L[s]['predecessors']['candidate_size']) for s in sizes],
     'rootmost': [m(L[s]['rootmost']['candidate_size']) for s in sizes]}, source='results/localization_summary.json → summary.<size>.*.candidate_size', labw=110))

# ---- robustness (Table 9, Fig. 5) ----
sens = C('localization_sensitivity.csv'); pm = sorted({r['p_miss'] for r in sens}, key=float); pf = sorted({r['p_false'] for r in sens}, key=float)
grid = [[float(next(r['hit@1'] for r in sens if r['p_miss'] == a and r['p_false'] == b)) for b in pf] for a in pm]
out('sens_hit1_heatmap.svg', heatmap('Localiser hit@1 under noisy health signals', [f'p_miss {a}' for a in pm], [f'p_false {b}' for b in pf], grid,
    rtitle='missed signals', ctitle='false unhealthy signals', source='results/localization_sensitivity.csv (hit@1)'))
sw = C('ablation_threshold_sweep.csv'); nser = len({r['series'] for r in sw}); ths = sorted({r['threshold'] for r in sw}, key=float)
mean = lambda k, t: st.mean(float(r[k]) for r in sw if r['threshold'] == t)
pick = [t for i, t in enumerate(ths) if i % 2 == 0 or i == len(ths) - 1]
out('thr_sweep.svg', S.line(f'Alert-threshold sweep: mean over {nser} test series', [f'{float(t):.2f}' for t in pick],
    {'precision': [round(mean('precision', t), 3) for t in pick], 'recall': [round(mean('recall', t), 3) for t in pick], 'F1': [round(mean('f1', t), 3) for t in pick]},
    source=f'results/ablation_threshold_sweep.csv, mean of {nser} series (산출); every 2nd threshold'))
out('thr_false_eps.svg', S.bars(f'False episodes per hour across the threshold sweep ({nser} series)', [f'{float(t):.2f}' for t in pick],
    [round(mean('false_episodes_per_hour', t), 1) for t in pick], source=f'results/ablation_threshold_sweep.csv — mean of {nser} series (산출 / computed)', colors=['#f59e0b']))

# ---- ablations (Tables 6–8) ----
def lab(r):
    return {'horizon': f"horizon {r['horizon']}", 'window': f"window {r['window']}", 'norm': f"normalisation {r['norm']}", 'logreg': 'logistic regression'}[r['part']]
seen, rows = set(), []
for r in abl:
    k = lab(r)
    if k in seen: continue
    seen.add(k); rows.append((k, round(m(r['f1']), 3), r['part']))
col = {'horizon': '#2563eb', 'window': '#16a34a', 'norm': '#7c3aed', 'logreg': '#f59e0b'}
out('ablation_f1.svg', S.hbars('Ablations: F1 of each variant', [r[0] for r in rows], [r[1] for r in rows],
    source='results/ablation.json (first record per variant; Tables 6–8)', colors=[col[r[2]] for r in rows], labw=180))

# ---- error analysis ----
le = err['lead_steps']; fe = err['false_episodes']
out('error_kpis.svg', S.kpis('Error analysis of the LSTM detector', [
    (f"{le['median']:g}", 'median lead (steps)'), (f"{le['p10']:g}", '10th pct. lead'), (f"{le['late_fraction']*100:.2f}%", 'raised late'),
    (f"{le['n']}", 'detected incidents'), (f"{fe['n']}", 'false episodes'), (f"{fe['mean_duration']:.1f}", 'mean false-ep. length')],
    source='results/error_analysis.json → lead_steps, false_episodes (1 step = 1 s)'))
prof = err['score_profile_by_fault']; fk = sorted(prof)
out('error_score_profile.svg', grouped_hbars('Mean risk score by phase and fault type', [f.replace('_', ' ') for f in fk],
    {ph: [prof[f][ph] for f in fk] for ph in ['ramp', 'incident', 'quiet']}, source='results/error_analysis.json → score_profile_by_fault', labw=120))

# ---- REPRODUCE.md runtimes (approximate "~" values of its §3 table, converted to seconds) ----
out('runtime_drivers.svg', S.hbars('Approximate runtime per experiment driver (2 threads)', ['run_ablation.py', 'run_detection.py', 'run_localization.py', 'run_sensitivity.py', 'measure_overhead.py', 'make_figures.py'],
    [360, 180, 60, 60, 10, 10], unit=' s', source='docs/REPRODUCE.md §3 table (~6 min, ~3 min, ~1 min, ~1 min, ~10 s, ~10 s)', labw=170))
# ---- reference audit ----
out('refaudit_corrections.svg', S.donut('5 corrected references by kind', ['author given name', 'name particle', 'missing venue'], [2, 1, 2],
    source='docs/reference_audit_2026-12-31.md §1 · five-corrections table', center='5 / 21'))
print('figures written to', HERE)
