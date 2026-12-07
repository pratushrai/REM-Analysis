# US Real Estate Capital Allocation Dashboard

A self-refreshing dashboard that scores every US metro on growth, affordability
and eleven separate **asset classes**, to surface where capital is most
effectively deployed. Live page:
`https://pratushrai.github.io/REM-Analysis/`

## What it answers

- Which metros are growing — in population, jobs, income and approved construction?
- Which are still affordable relative to local income?
- For a given metro, **which asset class** is the strongest use of capital —
  apartments, industrial, data centers, retail, hotels, land, or something else?
- What is the political, regulatory and physical-hazard risk of owning there?

## Data sources

All keyless unless noted. Every source degrades independently: a failure is
recorded with a diagnostic excerpt and the run continues.

| Source | What it contributes |
|---|---|
| Zillow ZHVI / ZORI / inventory / days-to-pending | Home values, rents, liquidity |
| **FHFA HPI** | Repeat-sales price index from actual mortgage transactions — a non-Zillow, non-modeled check |
| **Census Building Permits Survey** | Permits by structure type (1-unit / 2 / 3-4 / 5+) — what local government actually approved |
| **BLS QCEW** | Employment, establishments and wages by NAICS sector per metro — the demand driver for every commercial class |
| Census Population Estimates | Population level and growth |
| Census ACS 5-year *(free key)* | Income, tenure, units-in-structure, unemployment |
| BEA Regional *(free key)* | Metro GDP and growth |
| HUD Fair Market Rents *(optional key)* | Administratively-set rents by bedroom count |
| **FEMA National Risk Index** | Natural-hazard expected annual loss by county, rolled to metro |
| **Regional / municipal portals** | Sub-metro permit velocity from MPO and city open-data feeds (Maricopa Association of Governments, Phoenix, Austin, NYC, Chicago, LA, Seattle, SF, Denver, Nashville) |
| State policy table *(curated)* | Property tax burden, rent-control regime, landlord-tenant posture, land-use reform, insurance stress |
| MLS via RESO Web API *(licensed)* | Listing-level price, days on market, sale-to-list — **inactive without credentials** |

### About MLS

There is no public MLS feed. Every MLS licenses data through a broker/agent
agreement, exposed as a RESO Web API endpoint. `pipeline/sources/market.py`
implements that standard interface; set `MLS_RESO_BASE_URL` and
`MLS_RESO_TOKEN` (optionally `MLS_RESO_FILTER`) as repository secrets to
activate it. Listing data is aggregated to metro medians and never republished
row-by-row. Until then the dashboard uses transaction-based FHFA data, Census
permits and Zillow inventory/days-on-market as the closest public equivalents,
and says so on the page.

## Asset classes

Residential — single-family, townhomes & attached, duplex & 2-4 unit,
apartments (5+). Commercial — industrial & warehouse, data centers, retail,
hotels, restaurants, office. Plus land & development.

Two ideas drive the scoring:

**Net absorption, not raw demand.** Income-producing classes are scored on
demand growth *minus* supply pressure, where supply pressure is permits in that
structure type against the existing stock of the same type. Booming jobs plus a
flood of deliveries is not the same investment as booming jobs with an empty
pipeline.

**Land flips the sign.** For a developer, heavy permitting and a permissive
entitlement climate are the product, not the risk — so the land class rewards
the exact signal that penalises apartment owners.

Every input is percentile-ranked across all metros before combining, so
measures in different units (percent job growth, permits per capita, cents per
kilowatt-hour) contribute on one comparable scale. A score of 80 means the
metro sits in the 80th percentile for that class.

## Repository layout

```
index.html                     the dashboard (static, no build step)
data/market-data.json          model output, committed by CI
pipeline/build_data.py         orchestrator: joins sources, scores, writes JSON
pipeline/model.py              forecast + per-asset-class scoring
pipeline/make_fixtures.py      synthetic fixtures for offline testing
pipeline/sources/
  common.py                    fetching, CSV/XLSX/ZIP parsing, CBSA matching
  market.py                    Zillow, FHFA, HUD, MLS
  econ.py                      QCEW, population, ACS, BEA
  development.py               building permits, FEMA, regional portals
  policy.py                    curated state policy & political risk table
.github/workflows/             daily refresh
```

## Running it

```bash
# offline, against synthetic fixtures (no network needed)
python pipeline/make_fixtures.py /tmp/fx
LOCAL_FIXTURE_DIR=/tmp/fx python pipeline/build_data.py

# live
python pipeline/build_data.py
```

Standard library only — no dependencies to install.

## Optional repository secrets

Each is optional; a missing key disables exactly one source and is reported on
the dashboard rather than failing the run.

| Secret | Enables | Get one |
|---|---|---|
| `CENSUS_API_KEY` | ACS income, tenure, structure type, unemployment | https://api.census.gov/data/key_signup.html |
| `BEA_API_KEY` | Metro GDP | https://apps.bea.gov/API/signup/ |
| `HUD_API_TOKEN` | Fair Market Rents via API | https://www.huduser.gov/portal/dataset/fmr-api.html |
| `SOCRATA_APP_TOKEN` | Higher rate limits on municipal portals | https://evergreen.data.socrata.com/signup |
| `MLS_RESO_BASE_URL`, `MLS_RESO_TOKEN` | Licensed MLS listing data | your MLS / broker IDX agreement |

## Refresh

`.github/workflows/refresh-real-estate-data.yml` runs daily at 10:23 UTC (and
on demand via *Run workflow*), rebuilds `data/market-data.json` and commits it.
The page itself re-checks for a newer model run every 15 minutes.

## Caveats

Commercial classes have no public price or cap-rate index, so they are scored
on demand fundamentals rather than returns — a ranking of market conditions,
not a yield estimate. Metro-level indexes hide neighborhood variation, ACS
figures are 5-year survey estimates, and QCEW publishes with roughly a
nine-month lag. Research tool, not investment advice.


## Model audit and validation (December 2026)

The December 3 snapshot covers 894 metros. Income and hazard coverage are both
zero, FHFA covers 365 metros, and the QCEW vintage is 2024. Daily retrieval does
not mean daily observations. Home-price rank is not income affordability;
ZORI / ZHVI is a gross cross-index proxy, not a cap rate or property net yield.
Sector 72 combines accommodation and food services; it is not hotel occupancy.
Commercial scores are relative screening scores, not return forecasts.

Version 2.1 fixes observed zero permits being treated as missing and omits
unobserved supply/yield terms instead of assigning a median. Asset details
now include demand-weight coverage. The refresh retains last-good data and
sector establishment/wage fields so fallback runs preserve available inputs.

`python -m unittest discover -s tests` checks the scorer and temporal evaluation.
`pipeline/evaluate.py` evaluates four price-only baselines using exact calendar
lags and expanding training windows. Fitted coefficients only use outcomes
that have matured by the prediction date. The current snapshot provides 19
evaluation origins and 11,508 metro-origin outcomes. MAE (percentage points):
no change 3.672; prior-year momentum 3.597; existing price component 2.767;
fitted momentum shrinkage 3.074. The fitted challenger does not improve on the
existing price component, so it is not promoted to production.

These use revised historical ZHVI and overlapping 12-month targets. They are
not independent samples, a full-model backtest, or proof of live accuracy.
Historical fundamentals and publication-time vintages are not stored. No
prediction interval is claimed. The headline heuristic weights are unchanged.

Priority improvements:

1. Enable Census income, tenure and structure counts; restore hazard coverage
   from an authorized downloadable source. Track observation and release dates
   for each input, with missingness and freshness per metro.
2. Archive monthly input vintages and realized 12-month outcomes. Use expanding
   date splits, ensure training labels end before test origins, and reserve
   recent dates plus held-out metro groups. Report MAE, RMSE, bias, rank
   correlation and interval coverage by region and market regime.
3. Compare regularized regression and tree models with simple baselines using
   mortgage rates, inventory change, days to pending, rent growth and lagged
   permit-to-stock ratios. Fit preprocessing only on training data. Promote
   a model only after consistent out-of-time gains, not in-sample fit.
4. Add actual vacancy, completions and absorption for commercial classes;
   power availability and interconnection queues for data centers. Permits
   are authorizations, not completions. Replace subjective policy assumptions
   with auditable measurements or report sensitivity to their weights.

Method references: [time-ordered validation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit),
[ZHVI methodology](https://www.zillow.com/research/zhvi-methodology/), and
[Census construction definitions](https://www.census.gov/construction/soc/definitions.html).

## Hosting

The primary dashboard is https://pratushrai.github.io/REM-Analysis/.
GitHub Pages deploys only `index.html` and `data/market-data.json`, using
`.github/workflows/deploy-pages.yml`. Source changes deploy on push to main.
Successful runs of the daily data refresh trigger a deployment too, including
refreshes committed by the GitHub Actions bot. Manual deployment is available
through Run workflow. The dashboard checks for new data every 15 minutes.

The earlier ChatGPT Site remains available as an alternate address.
