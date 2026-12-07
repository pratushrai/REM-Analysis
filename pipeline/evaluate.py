"""Expanding-window price-only diagnostics on the published ZHVI vintage.

Historical fundamentals/vintages are unavailable, so this does NOT validate
forecast_growth. Training labels must mature before each evaluation origin.
"""
from collections import defaultdict
from math import sqrt


def month_index(date):
    year, month = map(int, date[:7].split('-'))
    return year * 12 + month - 1


def evaluate(metros):
    rows = defaultdict(list)
    for metro in metros:
        series = {month_index(d): v for d, v in metro.get('series', []) if v and v > 0}
        for t, value in sorted(series.items()):
            if not all(t + offset in series for offset in (-60, -36, -12, -6, 12)):
                continue
            momentum = value / series[t-12] - 1
            blend = (.34 * momentum + .20 * ((value / series[t-6]) ** 2 - 1)
                     + .13 * ((value / series[t-36]) ** (1/3) - 1)
                     + .08 * ((value / series[t-60]) ** .2 - 1))
            rows[t].append((momentum, blend, series[t+12] / value - 1))
    errors = defaultdict(list)
    folds = []
    for origin in sorted(rows):
        train = [r for t, rs in rows.items() if t + 12 <= origin for r in rs]
        if len(train) < 200:
            continue
        # One fitted parameter; expanding training window, never future labels.
        denom = sum(x*x for x, _, y in train)
        shrink = max(0., min(1., sum(x*y for x, _, y in train) / denom)) if denom else 0.
        fold_errors = defaultdict(list)
        for x, blend, y in rows[origin]:
            for name, pred in [('No change', 0.), ('Prior-year momentum', x),
                               ('Current price component', blend), ('Fitted momentum shrinkage', shrink*x)]:
                pair = (pred, y)
                errors[name].append(pair)
                fold_errors[name].append(abs(pred-y))
        folds.append({'origin': f'{origin//12:04d}-{origin%12+1:02d}',
                      'n': len(rows[origin]), 'trainingRows': len(train),
                      'shrinkage': round(shrink, 4),
                      'maePp': {k: round(sum(v)/len(v)*100, 3) for k,v in fold_errors.items()}})
    metrics = []
    for name, pairs in errors.items():
        n = len(pairs)
        metrics.append({'name': name, 'n': n,
                        'maePp': round(sum(abs(p-y) for p,y in pairs)/n*100, 3),
                        'rmsePp': round(sqrt(sum((p-y)**2 for p,y in pairs)/n)*100, 3),
                        'biasPp': round(sum(p-y for p,y in pairs)/n*100, 3)})
    return {'status': 'available' if folds else 'insufficient history',
            'target': '12-month ZHVI appreciation', 'productionModelValidated': False,
            'limitations': 'Price-only, latest revised ZHVI vintage; overlapping 12-month outcomes. Not a point-in-time test of the full production model or independent samples. No calibrated prediction interval.',
            'metrics': metrics, 'folds': folds}
