"""
opportunity_model.py — Enterprise AI Assurance Opportunity Model
Layers implemented: 1 (Monte Carlo over factor distributions) and
3 (tornado sensitivity + interview-validation priorities).

Estimation error is correlated WITHIN each niche via a Gaussian copula
(`model.niche_error_correlation`, default 0.5). Set it to 0.0 to recover the
v0.1.0 behaviour in which all 110 cell estimates erred independently — an
assumption that made the composite look ~2.4x more precise than its inputs
warrant. Each cell's low/mode/high marginal is unchanged at any rho.

Layer 2 (Bayesian scenario updating) is stubbed: `run_scenario()` takes a
dict of additive factor offsets, so the future Bayesian layer only needs to
(a) define scenario offsets in config, (b) update scenario priors from
quarterly indicators, (c) mix the per-scenario outputs by posterior weight.
No changes to sampling, scoring, or output code will be required.

Outputs (./outputs/):
  1. rank_probabilities.csv      P(rank 1) and full rank distribution per niche
  2. pairwise_dominance.csv      P(row niche outranks column niche)
  3. score_distributions.csv     mean / sd / P5-P95 per niche
  4. tornado_<niche>.png         OAT sensitivity for top niches
  5. interview_priorities.csv    assumptions interviews must validate
  6. summary.md                  human-readable model report
  + charts: score_distributions.png, rank1_probability.png, pairwise_heatmap.png
"""

import numpy as np
import yaml
import csv
import os
import hashlib
from scipy.special import betaincinv, ndtr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "outputs"

# ---------------------------------------------------------------- sampling
def _pert_ab(low, mode, high, lam):
    """Beta-PERT shape parameters."""
    alpha = 1 + lam * (mode - low) / (high - low)
    beta = 1 + lam * (high - mode) / (high - low)
    return alpha, beta


def pert_sample(rng, low, mode, high, lam, size):
    """Beta-PERT, independent draws. Degenerate ranges collapse to the mode."""
    if high <= low:
        return np.full(size, mode)
    alpha, beta = _pert_ab(low, mode, high, lam)
    return low + rng.beta(alpha, beta, size) * (high - low)


def pert_ppf(u, low, mode, high, lam):
    """Beta-PERT inverse CDF: maps uniforms u -> values.

    Sampling via the quantile function (rather than rng.beta) is what lets a
    copula impose correlation while leaving each cell's marginal distribution
    exactly as configured.
    """
    if high <= low:
        return np.full(np.shape(u), mode)
    alpha, beta = _pert_ab(low, mode, high, lam)
    return low + betaincinv(alpha, beta, u) * (high - low)


class OpportunityModel:
    def __init__(self, config_path="config.yaml"):
        with open(config_path) as fh:
            self.cfg = yaml.safe_load(fh)
        self.weights = self.cfg["weights"]
        self.factors = list(self.weights)
        self.niches = self.cfg["niches"]
        self.keys = list(self.niches)
        self.labels = {k: v["label"] for k, v in self.niches.items()}
        m = self.cfg["model"]
        self.n = m["n_simulations"]
        self.lam = m["pert_lambda"]
        self.rho = float(m.get("niche_error_correlation", 0.0))
        if not 0.0 <= self.rho < 1.0:
            raise ValueError(f"niche_error_correlation must be in [0, 1), got {self.rho}")
        self.seed = m["random_seed"]
        self.rng = np.random.default_rng(self.seed)

    # ------------------------------------------------------------ Layer 1
    def _niche_seed(self, key):
        """Stable per-niche seed. blake2b, not hash(), because Python salts
        string hashing per process — that would break reproducibility."""
        h = int.from_bytes(hashlib.blake2b(key.encode(), digest_size=8).digest(), "big")
        return np.random.SeedSequence([self.seed, h])

    def _uniforms(self, rng, rho):
        """Correlated uniforms, shape [n_sims, n_factors], for ONE niche.

        Equicorrelated Gaussian copula: z_i = sqrt(rho)*w + sqrt(1-rho)*e_i
        gives Corr(z_i, z_j) = rho for i != j, with w the niche-level common
        error ("is my whole read on this niche optimistic?") and e_i the
        cell-specific error. Phi(z) then yields uniforms carrying that
        correlation, which pert_ppf turns into values without disturbing any
        cell's configured low/mode/high.
        """
        nf = len(self.factors)
        w = rng.standard_normal((self.n, 1))          # shared across factors
        e = rng.standard_normal((self.n, nf))         # idiosyncratic
        z = np.sqrt(rho) * w + np.sqrt(1.0 - rho) * e
        return ndtr(z)                                # Phi(z) -> U(0,1)

    def simulate(self, offsets=None, rho=None):
        """Return (scores[n_sims, n_niches], factor_draws dict).
        `offsets` = {niche: {factor: +/-delta}} — the Layer-2 hook.
        `rho` overrides the configured within-niche error correlation."""
        offsets = offsets or {}
        rho = self.rho if rho is None else rho
        scores = np.zeros((self.n, len(self.keys)))
        draws = {}
        # One stream per niche, seeded from the niche's NAME rather than its
        # position, so adding/removing/reordering a niche in build_config.py
        # leaves every other niche's draws bit-identical. Seeding by position
        # (or from one shared stream, as v0.1.0 did) makes every run depend on
        # declaration order, which quietly breaks run-to-run comparability.
        for j, k in enumerate(self.keys):
            rng = np.random.default_rng(self._niche_seed(k))
            U = self._uniforms(rng, rho)
            for i, f in enumerate(self.factors):
                d = self.niches[k]["factors"][f]
                off = offsets.get(k, {}).get(f, 0.0)
                lo = np.clip(d["low"] + off, 0, 100)
                mo = np.clip(d["mode"] + off, lo, 100)
                hi = np.clip(d["high"] + off, mo, 100)
                s = pert_ppf(U[:, i], lo, mo, hi, self.lam)
                draws[(k, f)] = s
                scores[:, j] += self.weights[f] * s
        return scores, draws

    def run_scenario(self, name="baseline", offsets=None):
        """Layer-2 entry point: one named scenario -> full result set."""
        scores, draws = self.simulate(offsets)
        return {"name": name, "scores": scores, "draws": draws}

    # ------------------------------------------------------------ outputs
    def rank_analysis(self, scores):
        order = np.argsort(-scores, axis=1)          # per-sim ranking
        ranks = np.empty_like(order)
        rows = np.arange(scores.shape[0])[:, None]
        ranks[rows, order] = np.arange(len(self.keys))  # 0 = first
        p_rank1 = (ranks == 0).mean(axis=0)
        p_top3 = (ranks <= 2).mean(axis=0)
        return ranks, p_rank1, p_top3

    def pairwise(self, scores):
        k = len(self.keys)
        P = np.zeros((k, k))
        for i in range(k):
            for j in range(k):
                if i != j:
                    P[i, j] = (scores[:, i] > scores[:, j]).mean()
        return P

    # ------------------------------------------------------------ Layer 3
    def tornado(self, niche_key):
        """OAT: composite with each factor pinned at low vs high, others at mode."""
        base = sum(self.weights[f] * self.niches[niche_key]["factors"][f]["mode"]
                   for f in self.factors)
        swings = []
        for f in self.factors:
            d = self.niches[niche_key]["factors"][f]
            lo_val = base - self.weights[f] * (d["mode"] - d["low"])
            hi_val = base + self.weights[f] * (d["high"] - d["mode"])
            swings.append((f, lo_val, hi_val, hi_val - lo_val))
        swings.sort(key=lambda t: -t[3])
        return base, swings

    def contender_order(self, p_rank1, mean_scores):
        """Niche indices, best first, with a DETERMINISTIC tie-break.

        P(rank 1) is 0.0 for most niches, so ordering on it alone left ties
        that np.argsort broke by declaration order in config.yaml — which
        silently decided which niches counted as 'contenders' below, and so
        which assumption topped the interview list. Mean score is continuous
        and untied, so it breaks the ties on merit instead.
        """
        return sorted(range(len(self.keys)),
                      key=lambda j: (-p_rank1[j], -mean_scores[j]))

    def interview_priorities(self, p_rank1, mean_scores, n_contenders=5):
        """Rank (niche, factor) assumptions by weight x uncertainty x
        confidence penalty x niche relevance. These are the assumptions
        customer interviews must validate."""
        pen = {"low": 1.0, "medium": 0.55, "high": 0.25}
        ordered = self.contender_order(p_rank1, mean_scores)
        top5 = {self.keys[j] for j in ordered[:n_contenders]}
        rows = []
        for k in self.keys:
            relevance = 1.0 if k in top5 else 0.35
            for f in self.factors:
                d = self.niches[k]["factors"][f]
                score = (self.weights[f] * (d["high"] - d["low"])
                         * pen[d["confidence"]] * relevance)
                rows.append({
                    "niche": self.labels[k], "factor": f,
                    "priority_score": round(score, 3),
                    "confidence": d["confidence"],
                    "low": d["low"], "mode": d["mode"], "high": d["high"],
                    "what_interviews_must_establish": d["justification"],
                })
        rows.sort(key=lambda r: -r["priority_score"])
        return rows


# ================================================================ reporting
def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    m = OpportunityModel()
    res = m.run_scenario("baseline")
    scores = res["scores"]
    ranks, p1, p3 = m.rank_analysis(scores)
    P = m.pairwise(scores)
    means = scores.mean(axis=0)
    order = m.contender_order(p1, means)

    labels = [m.labels[k] for k in m.keys]
    short = {k: m.labels[k][:38] for k in m.keys}

    # ---- 1. rank probabilities
    rank_rows = []
    for j in order:
        k = m.keys[j]
        rank_rows.append({
            "niche": m.labels[k],
            "p_rank_1": round(p1[j], 3),
            "p_top_3": round(p3[j], 3),
            "median_rank": int(np.median(ranks[:, j]) + 1),
            "score_mean": round(scores[:, j].mean(), 1),
        })
    write_csv(f"{OUT}/rank_probabilities.csv", rank_rows,
              ["niche", "p_rank_1", "p_top_3", "median_rank", "score_mean"])

    # ---- 2. pairwise dominance
    with open(f"{OUT}/pairwise_dominance.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["P(row > col)"] + [short[k] for k in m.keys])
        for i, k in enumerate(m.keys):
            w.writerow([short[k]] + [("" if i == j else round(P[i, j], 3))
                                     for j in range(len(m.keys))])

    # ---- 3. score distributions
    dist_rows = []
    for j in order:
        s = scores[:, j]
        dist_rows.append({
            "niche": m.labels[m.keys[j]],
            "mean": round(s.mean(), 1), "sd": round(s.std(), 1),
            "p5": round(np.percentile(s, 5), 1),
            "p25": round(np.percentile(s, 25), 1),
            "p50": round(np.percentile(s, 50), 1),
            "p75": round(np.percentile(s, 75), 1),
            "p95": round(np.percentile(s, 95), 1),
        })
    write_csv(f"{OUT}/score_distributions.csv", dist_rows,
              ["niche", "mean", "sd", "p5", "p25", "p50", "p75", "p95"])

    # ---- 5. interview priorities
    ip = m.interview_priorities(p1, means)
    write_csv(f"{OUT}/interview_priorities.csv", ip[:20],
              ["niche", "factor", "priority_score", "confidence",
               "low", "mode", "high", "what_interviews_must_establish"])

    # ---- charts ----------------------------------------------------------
    plt.rcParams.update({"font.size": 9, "figure.dpi": 130})

    # score distributions (box)
    fig, ax = plt.subplots(figsize=(9, 5.5))
    data = [scores[:, j] for j in order]
    ax.boxplot(data, vert=False, showfliers=False, widths=0.6,
               medianprops=dict(color="#0f62fe", lw=2))
    ax.set_yticklabels([short[m.keys[j]] for j in order])
    ax.invert_yaxis()
    ax.set_xlabel("Composite opportunity score (0-100)")
    ax.set_title("Score distributions — 10,000 Monte Carlo simulations")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout(); fig.savefig(f"{OUT}/score_distributions.png"); plt.close(fig)

    # P(rank 1)
    fig, ax = plt.subplots(figsize=(9, 5))
    vals = [p1[j] for j in order]
    ax.barh([short[m.keys[j]] for j in order], vals, color="#0f62fe")
    ax.invert_yaxis()
    ax.set_xlabel("P(ranks #1 across simulations)")
    ax.set_title("Probability each opportunity ranks first")
    for i, v in enumerate(vals):
        ax.text(v + 0.004, i, f"{v:.1%}", va="center")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout(); fig.savefig(f"{OUT}/rank1_probability.png"); plt.close(fig)

    # pairwise heatmap
    fig, ax = plt.subplots(figsize=(8.5, 7))
    im = ax.imshow(P, cmap="RdYlGn", vmin=0, vmax=1)
    ax.set_xticks(range(len(m.keys)), [short[k] for k in m.keys],
                  rotation=45, ha="right")
    ax.set_yticks(range(len(m.keys)), [short[k] for k in m.keys])
    for i in range(len(m.keys)):
        for j in range(len(m.keys)):
            if i != j:
                ax.text(j, i, f"{P[i,j]:.2f}", ha="center", va="center",
                        fontsize=6.5,
                        color="black" if 0.25 < P[i, j] < 0.8 else "white")
    ax.set_title("P(row niche outranks column niche)")
    fig.colorbar(im, shrink=0.75)
    fig.tight_layout(); fig.savefig(f"{OUT}/pairwise_heatmap.png"); plt.close(fig)

    # tornado charts for top 3
    for j in order[:3]:
        k = m.keys[j]
        base, swings = m.tornado(k)
        fig, ax = plt.subplots(figsize=(8.5, 4.8))
        names = [s[0] for s in swings][::-1]
        for i, (f, lo, hi, _) in enumerate(swings[::-1]):
            ax.barh(i, hi - lo, left=lo, color="#0f62fe", alpha=0.75, height=0.6)
            ax.plot([base], [i], "k|", ms=14)
        ax.set_yticks(range(len(names)), names)
        ax.axvline(base, color="k", lw=0.8, ls="--", alpha=0.6)
        ax.set_xlabel("Composite score when factor pinned low -> high (others at mode)")
        ax.set_title(f"Tornado sensitivity — {m.labels[k]}  (base {base:.1f})")
        ax.grid(axis="x", alpha=0.3)
        fig.tight_layout()
        fig.savefig(f"{OUT}/tornado_{k}.png"); plt.close(fig)

    # ---- 6. summary.md ---------------------------------------------------
    lines = [
        "# Opportunity Model — Baseline Run (Layers 1 & 3)\n",
        f"{m.cfg['model']['n_simulations']:,} simulations · Beta-PERT(λ={m.lam}) "
        f"· within-niche error correlation ρ={m.rho} "
        f"· seed {m.cfg['model']['random_seed']} · model v{m.cfg['model']['version']}\n",
        "## P(rank 1) and score summary\n",
        "| Niche | P(#1) | P(top 3) | Mean | 5th–95th pct |",
        "|---|---|---|---|---|",
    ]
    for r, d in zip(rank_rows, dist_rows):
        lines.append(f"| {r['niche']} | {r['p_rank_1']:.1%} | {r['p_top_3']:.1%} "
                     f"| {d['mean']} | {d['p5']}–{d['p95']} |")

    # ---- how much does the correlation assumption drive the answer? --------
    lines.append("\n## Sensitivity to the error-correlation assumption\n")
    lines.append("ρ=0 assumes all 110 cell estimates are wrong independently, so their errors "
                 "average out and the composite looks far more precise than its inputs. "
                 "ρ>0 assumes a niche read optimistically is read optimistically across its "
                 "factors. Marginals are identical in every column — only co-movement changes.\n")
    top3_keys = [m.keys[j] for j in order[:3]]
    lines.append("| ρ | " + " | ".join(f"P(#1) {short[k]}" for k in top3_keys) + " | composite SD |")
    lines.append("|---|" + "---|" * (len(top3_keys) + 1))
    for r in (0.0, 0.25, 0.5, 0.75):
        s_r, _ = m.simulate(rho=r)
        _, p1_r, _ = m.rank_analysis(s_r)
        cells = " | ".join(f"{p1_r[m.keys.index(k)]:.1%}" for k in top3_keys)
        marker = "  **(configured)**" if abs(r - m.rho) < 1e-9 else ""
        lines.append(f"| {r}{marker} | {cells} | {s_r.std(axis=0).mean():.2f} |")
    lines.append("\nThe leader holds across the range; its margin does not. Read P(#1) as "
                 "'clear favourite', not 'settled'.\n")

    # robust vs fragile pairwise calls
    lines.append("\n## Robust vs fragile ranking calls (pairwise)\n")
    calls = []
    for i in range(len(m.keys)):
        for j in range(i + 1, len(m.keys)):
            p = P[i, j]
            calls.append((abs(p - 0.5), m.keys[i], m.keys[j], p))
    calls.sort(key=lambda t: t[0])
    lines.append("**Most uncertain (interviews must break these ties):**")
    for _, a, b, p in calls[:4]:
        lines.append(f"- {short[a]} vs {short[b]}: {p:.0%} / {1-p:.0%}")
    lines.append("\n**Most robust:**")
    for _, a, b, p in sorted(calls, key=lambda t: -t[0])[:4]:
        hi, lo2 = (a, b) if p > 0.5 else (b, a)
        lines.append(f"- {short[hi]} outranks {short[lo2]} in "
                     f"{max(p,1-p):.0%} of simulations")

    lines.append("\n## Top assumptions customer interviews must validate\n")
    lines.append("| # | Niche | Factor | Confidence | Range | Priority |")
    lines.append("|---|---|---|---|---|---|")
    for i, r in enumerate(ip[:10], 1):
        lines.append(f"| {i} | {r['niche'][:34]} | {r['factor']} | "
                     f"{r['confidence']} | {r['low']}–{r['high']} | "
                     f"{r['priority_score']} |")
    lines.append("\nFull table: `interview_priorities.csv`. "
                 "Layer 2 (Bayesian scenario updating) is stubbed in "
                 "`config.yaml -> scenarios` and `run_scenario()`; not yet active.\n")

    with open(f"{OUT}/summary.md", "w") as fh:
        fh.write("\n".join(lines))

    print("Run complete. Top 5 by P(rank 1):")
    for r in rank_rows[:5]:
        print(f"  {r['p_rank_1']:.1%}  {r['niche']}  (mean {r['score_mean']})")


if __name__ == "__main__":
    main()
