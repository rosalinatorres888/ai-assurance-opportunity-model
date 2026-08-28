# Opportunity Model — Baseline Run (Layers 1 & 3)

10,000 simulations · Beta-PERT(λ=4) · within-niche error correlation ρ=0.5 · seed 42 · model v0.2.0

## P(rank 1) and score summary

| Niche | P(#1) | P(top 3) | Mean | 5th–95th pct |
|---|---|---|---|---|
| Data-quality assurance for AI/RAG | 49.6% | 91.6% | 82.2 | 76.1–88.0 |
| Vendor-neutral AI assurance services | 28.5% | 78.9% | 80.3 | 73.7–86.7 |
| AI agent evaluation & testing (service-led) | 16.7% | 70.0% | 79.1 | 72.7–85.0 |
| Assurance for regulated verticals (FS/insurance/health) | 4.3% | 39.4% | 76.5 | 70.6–82.2 |
| Regulatory & audit evidence for AI | 0.5% | 8.0% | 70.9 | 62.5–78.6 |
| AI readiness & implementation (mid-market) | 0.3% | 8.3% | 72.4 | 66.0–78.4 |
| AI observability & decision traceability | 0.1% | 3.7% | 70.4 | 63.7–76.9 |
| Runtime policy enforcement & approval controls | 0.0% | 0.0% | 65.3 | 59.7–70.7 |
| English-Spanish multilingual assurance (wedge) | 0.0% | 0.0% | 65.2 | 57.6–72.1 |
| Agent governance & lifecycle management | 0.0% | 0.0% | 61.5 | 55.6–67.0 |
| Agent identity, permissions & access control | 0.0% | 0.0% | 60.4 | 54.7–65.8 |

## Sensitivity to the error-correlation assumption

ρ=0 assumes all 110 cell estimates are wrong independently, so their errors average out and the composite looks far more precise than its inputs. ρ>0 assumes a niche read optimistically is read optimistically across its factors. Marginals are identical in every column — only co-movement changes.

| ρ | P(#1) Data-quality assurance for AI/RAG | P(#1) Vendor-neutral AI assurance services | P(#1) AI agent evaluation & testing (service | composite SD |
|---|---|---|---|---|
| 0.0 | 68.1% | 23.1% | 8.4% | 2.01 |
| 0.25 | 55.6% | 27.5% | 14.5% | 3.06 |
| 0.5  **(configured)** | 49.6% | 28.5% | 16.7% | 3.82 |
| 0.75 | 45.6% | 28.8% | 18.1% | 4.47 |

The leader holds across the range; its margin does not. Read P(#1) as 'clear favourite', not 'settled'.


## Robust vs fragile ranking calls (pairwise)

**Most uncertain (interviews must break these ties):**
- English-Spanish multilingual assurance vs Runtime policy enforcement & approval : 50% / 50%
- Regulatory & audit evidence for AI vs AI observability & decision traceabili: 53% / 47%
- Agent governance & lifecycle managemen vs Agent identity, permissions & access c: 58% / 42%
- AI readiness & implementation (mid-mar vs Regulatory & audit evidence for AI: 59% / 41%

**Most robust:**
- Data-quality assurance for AI/RAG outranks Agent governance & lifecycle managemen in 100% of simulations
- Data-quality assurance for AI/RAG outranks Agent identity, permissions & access c in 100% of simulations
- Vendor-neutral AI assurance services outranks Agent governance & lifecycle managemen in 100% of simulations
- Vendor-neutral AI assurance services outranks Agent identity, permissions & access c in 100% of simulations

## Top assumptions customer interviews must validate

| # | Niche | Factor | Confidence | Range | Priority |
|---|---|---|---|---|---|
| 1 | Regulatory & audit evidence for AI | regulatory_urgency | low | 30.0–95.0 | 9.75 |
| 2 | Data-quality assurance for AI/RAG | regulatory_urgency | low | 29.3–71.3 | 6.3 |
| 3 | Data-quality assurance for AI/RAG | willingness_to_pay | low | 56.0–98.0 | 6.3 |
| 4 | Vendor-neutral AI assurance servic | regulatory_urgency | low | 42.7–84.7 | 6.3 |
| 5 | Vendor-neutral AI assurance servic | willingness_to_pay | low | 56.0–98.0 | 6.3 |
| 6 | AI agent evaluation & testing (ser | regulatory_urgency | low | 36.0–78.0 | 6.3 |
| 7 | AI agent evaluation & testing (ser | willingness_to_pay | low | 56.0–98.0 | 6.3 |
| 8 | Regulatory & audit evidence for AI | willingness_to_pay | low | 49.3–91.3 | 6.3 |
| 9 | English-Spanish multilingual assur | willingness_to_pay | low | 3.0–55.0 | 2.73 |
| 10 | Vendor-neutral AI assurance servic | demand_growth | medium | 65.0–92.0 | 2.228 |

Full table: `interview_priorities.csv`. Layer 2 (Bayesian scenario updating) is stubbed in `config.yaml -> scenarios` and `run_scenario()`; not yet active.
