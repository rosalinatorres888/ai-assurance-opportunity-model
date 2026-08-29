# Enterprise AI Assurance Opportunity Model

![sims](https://img.shields.io/badge/simulations-10,000-0B7285)
![dist](https://img.shields.io/badge/Beta--PERT-λ%3D4-4581C3)
![copula](https://img.shields.io/badge/within--niche_ρ-0.5_Gaussian_copula-9B8FD0)
![repro](https://img.shields.io/badge/seed_42-byte--identical_rerun-22c55e)
![version](https://img.shields.io/badge/version-0.2.0-6b7280)

**A Monte Carlo decision model over 110 documented assumptions — and a record of
the version where my own headline number got worse.**

v0.1.0 drew all 110 (niche × factor) cells independently. Ten weighted
independent factors average out, so the composite came back with a standard
deviation of ~2.0 across inputs spanning 40 points. That precision was an
artifact of the independence assumption, not of evidence.

These are one analyst's judgements about one niche from one shared evidence
base. A niche read optimistically is read optimistically across its factors.
Adding a Gaussian copula (ρ=0.5) that correlates the *percentiles* — leaving
every cell's low/mode/high marginal untouched — moved composite SD from
**2.0 → 3.8** and the leader's P(#1) from **68% → 50%**.

The leader does not change for any ρ in [0, 0.75]. Its margin does. `summary.md`
prints the full sweep, and `ρ=0` reproduces v0.1.0 exactly.

> Read P(#1) as *clear favourite*, not *settled*.

**Reproducibility:** `python3 opportunity_model.py` re-runs all 10,000
simulations and regenerates `outputs/` byte-identically from seed 42.

```bash
pip install -r requirements.txt
python3 build_config.py      # assumptions → config.yaml
python3 opportunity_model.py # config.yaml → outputs/
```

---


Standalone Monte Carlo decision model over the Aug 2026 market study's
opportunity scoring. **Layers 1 & 3 implemented; Layer 2 (Bayesian scenario
updating) stubbed by design.**

## Files
- `build_config.py` — single source of truth. Encodes all 110 (niche × factor)
  distributions with low/mode/high, evidence confidence, and written
  justification, then emits `config.yaml`. Edit assumptions HERE, re-run.
- `config.yaml` — generated. Human-readable; every number carries its reason.
- `opportunity_model.py` — sampling (Beta-PERT, λ=4, within-niche error
  correlation ρ=0.5), 10,000 sims, seed 42, rank/pairwise analysis, tornado
  sensitivity, interview priorities.
- `outputs/` — CSVs, charts, `summary.md`.

## Design decisions
1. **0–100 common scale per factor.** Study points (x/15, x/10, x/5) rescaled
   so composite = Σ(weight × factor) is itself 0–100 and factor spreads are
   comparable.
2. **Asymmetric-conservative spreads.** Downside wider than upside
   (high: −8/+6, medium: −15/+12, low: −24/+18), hand-overridden where
   evidence warranted (e.g., multilingual WTP floor of 3; audit-evidence
   regulatory urgency 30–95 to encode Omnibus re-acceleration risk).
3. **Confidence is metadata AND math.** It sets default spread width and
   drives the interview-priority score
   (weight × range × confidence-penalty × top-5 relevance).
4. **Correction to the study:** the multilingual niche sums to **67** study
   points, not the 77 printed in the report table. The model uses the correct
   factor-level scores — which is why multilingual ranks lower here than in
   the report. The wedge-not-standalone conclusion is unchanged; the model
   now quantifies it.
5. **Estimation error is correlated within a niche** (`model.
   niche_error_correlation`, default **ρ=0.5**, Gaussian copula). v0.1.0 drew
   all 110 cells independently; ten weighted independent factors average out,
   giving a composite SD of ~2 on inputs spanning 40 points. That precision was
   an artifact of the independence assumption, not of evidence. These are one
   analyst's judgements about one niche from one shared evidence base, so a
   niche read optimistically is read optimistically across its factors. The
   copula correlates the *percentiles*, so every cell keeps its exact
   low/mode/high marginal — only co-movement changes. Effect: composite SD
   2.0 → 3.8, and P(#1) for the leader 68% → 50%. **The leader does not change
   at any ρ in [0, 0.75]; its margin does.** `summary.md` prints the full ρ
   sweep. Set ρ=0 to reproduce v0.1.0.
6. **Deterministic ordering.** Two order-dependencies were removed:
   (a) the interview-priority "top-5 relevance" set was chosen by
   `argsort(p_rank1)`, but P(rank 1) is 0.0 for most niches, so ties were
   broken by declaration order in `build_config.py` — which silently decided
   the #1 assumption to validate. Now ties break on mean score
   (`contender_order()`). (b) Each niche is seeded from a hash of its *name*,
   not its position, so adding or reordering a niche leaves every other
   niche's draws bit-identical.

## Adding Layer 2 later (no redesign needed)
The seams are already in place:
1. `config.yaml → scenarios.offsets` — per-scenario additive shifts to factor
   modes (e.g., `accelerated: {runtime_enforcement: {demand_growth: +8}}`).
   Offsets shift low/mode/high together and clip to [0, 100].
2. `config.yaml → scenarios.priors` — starting weights
   (conservative .25 / base .55 / accelerated .20).
3. `config.yaml → scenarios.indicators` — declare each quarterly indicator's
   likelihood ratios per scenario in advance (pre-registration prevents
   post-hoc rationalization).
4. `OpportunityModel.run_scenario(name, offsets)` — already accepts offsets;
   Layer 2 = run once per scenario, update priors from logged indicator
   observations (posterior ∝ prior × Π likelihoods), mix outputs by posterior.
   Sampling, scoring, and reporting code stay untouched.

## Reproducing / modifying
Requires `numpy`, `scipy`, `pyyaml`, `matplotlib` (scipy is used for the
Beta-PERT quantile function the copula samples through).
```
python build_config.py     # regenerate config from assumptions
python opportunity_model.py
```
Change an assumption → edit the tuple in `build_config.py` (points,
justification, confidence, optional (low, high) override) → re-run both.
Change how correlated the errors are → `niche_error_correlation` in
`build_config.py`, re-run both.

## Status
Standalone, not integrated into any workspace, per operating rules.
Pending: review + validation against the first round of discovery interviews.
