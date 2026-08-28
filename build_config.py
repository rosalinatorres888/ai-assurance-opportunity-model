"""
build_config.py — generates config.yaml for the Enterprise AI Assurance
Opportunity Model (Monte Carlo, Layers 1 & 3).

Every (niche, factor) distribution gets: low / mode / high (0-100 scale),
evidence confidence (high/medium/low), and a written justification.

Modes are the point scores from the Aug 2026 market study, rescaled from
each factor's original max (15/10/5 pts) to a common 0-100 scale so that
composite = sum(weight_i * factor_i) is itself 0-100.

NOTE: recomputing the study table exposed one arithmetic error — the
English-Spanish multilingual niche sums to 67 points, not the 77 printed
in the report table. The config uses the correct underlying factor scores.

Spread rules (asymmetric, conservative — downside wider than upside):
  high   confidence: mode -8  / +6
  medium confidence: mode -15 / +12
  low    confidence: mode -24 / +18
Hand-set overrides where the evidence says otherwise. All clipped to [3, 100].
"""

import yaml

WEIGHTS = {
    "demand_growth": 0.15,
    "regulatory_urgency": 0.15,
    "customer_pain": 0.15,
    "willingness_to_pay": 0.15,
    "competitive_whitespace": 0.10,
    "technical_feasibility": 0.10,
    "recurring_revenue": 0.05,
    "speed_to_revenue": 0.05,
    "data_availability": 0.05,
    "founder_market_fit": 0.05,
}

# Original factor maxima in the study's point table, used to rescale modes.
FACTOR_MAX = {
    "demand_growth": 15, "regulatory_urgency": 15, "customer_pain": 15,
    "willingness_to_pay": 15, "competitive_whitespace": 10,
    "technical_feasibility": 10, "recurring_revenue": 5,
    "speed_to_revenue": 5, "data_availability": 5, "founder_market_fit": 5,
}

SPREAD = {"high": (-8, 6), "medium": (-15, 12), "low": (-24, 18)}

# Default evidence confidence by factor (overridable per niche below).
# Rationale:
#   willingness_to_pay  -> low   : no primary WTP data yet; interviews must supply it
#   regulatory_urgency  -> low   : EU Omnibus deferral + US SR 26-2 guidance gap = policy volatility
#   demand_growth       -> medium: analyst forecasts, not observed outcomes
#   customer_pain       -> medium: mostly vendor-sourced failure stats (flagged in study)
#   competitive_whitespace -> medium: funding/product data good but fast-moving
#   technical_feasibility  -> high : self-assessment against known skills
#   founder_market_fit     -> high : directly known
#   recurring/speed/data   -> medium
DEFAULT_CONF = {
    "demand_growth": "medium", "regulatory_urgency": "low",
    "customer_pain": "medium", "willingness_to_pay": "low",
    "competitive_whitespace": "medium", "technical_feasibility": "high",
    "recurring_revenue": "medium", "speed_to_revenue": "medium",
    "data_availability": "medium", "founder_market_fit": "high",
}

# ---------------------------------------------------------------------------
# Study point scores (original scale) + per-cell justifications.
# Format: niche -> factor -> (points, justification, [confidence_override],
#                             [(low_override, high_override) in 0-100 scale])
# ---------------------------------------------------------------------------

N = {
 "data_quality_rag": {
  "label": "Data-quality assurance for AI/RAG",
  "demand_growth": (14, "~80% of enterprise RAG projects hit critical failures; retrieval (not the LLM) is the majority root cause; every agent deployment inherits the problem. Vendor-sourced stats, directionally corroborated across sources."),
  "regulatory_urgency": (8, "Data-governance duties exist in EU AI Act Art.10 and sectoral rules, but no statute names 'RAG quality'; EU high-risk deferral to Dec 2027 weakens near-term pull.", "low"),
  "customer_pain": (14, "Governed-vs-ungoverned retrieval accuracy gap (85-92% vs 45-60%, vendor-reported); Databricks 2026 telemetry: eval-tool users ship ~6x more systems to production.", "high"),
  "willingness_to_pay": (12, "Budgets exist under data-platform/CDO lines; but no primary WTP interviews yet — widest open question.", "low"),
  "competitive_whitespace": (8, "Catalog vendors govern metadata, observability vendors trace calls; few audit RAG behavior against a customer's real queries as a service. Whitespace is the service layer, not tooling."),
  "technical_feasibility": (9, "Directly buildable solo with Python/SQL/RAG + execution-based eval experience (Text-to-SQL project, VerifAI).", "high"),
  "recurring_revenue": (4, "Audits convert naturally to post-deployment monitoring retainers — the use case CHAI's failure showed customers actually budget for."),
  "speed_to_revenue": (4, "Fixed-scope 4-8 week engagements; needs 1-2 reference customers first."),
  "data_availability": (5, "Every engagement generates reusable eval templates and quality-rule libraries — proprietary data flywheel.", "high"),
  "founder_market_fit": (5, "15 yrs data governance/lineage/quality (Collibra, Oracle, EMC) + hands-on RAG/eval. Strongest cell in the model.", "high"),
 },
 "vendor_neutral_services": {
  "label": "Vendor-neutral AI assurance services",
  "demand_growth": (12, "Big Four all posting more AI-specialist than auditor roles; boutique assurance firms (BABL, A-LIGN, Schellman) growing; mid-market underserved by both."),
  "regulatory_urgency": (10, "ISO 42001 certification demand + audit-evidence asks in RFPs/security questionnaires; softer than a statutory deadline.", "low"),
  "customer_pain": (13, "Only 14.4% of orgs ship agents with full security/IT approval (Gravitee 2026, n=919, vendor survey; 14.4% corroborated by HiddenLayer); no internal capacity to close the gap."),
  "willingness_to_pay": (12, "Consulting rates benchmarkable; mid-market can pay $40-120K fixed-scope; unproven for THIS specific offer.", "low"),
  "competitive_whitespace": (8, "Big Four price out mid-market; boutiques are compliance-paper-heavy, not operationally technical. Gap = technical assurance at mid-market price."),
  "technical_feasibility": (9, "Services business; her enterprise sales + consulting background IS the hard part solved.", "high"),
  "recurring_revenue": (3, "Services margins; recurring only via monitoring retainers — weaker than software.", "high"),
  "speed_to_revenue": (5, "Fastest path to first dollar of all 11 — sell from existing network.", "high"),
  "data_availability": (4, "Engagement artifacts accumulate but are heterogeneous across clients."),
  "founder_market_fit": (5, "Enterprise sales + exec/technical bilingual communication is exactly the trust-sale skillset assurance requires.", "high"),
 },
 "agent_evaluation": {
  "label": "AI agent evaluation & testing (service-led)",
  "demand_growth": (14, "Gartner: 40% of enterprise apps embed agents by end-2026 (<5% in 2025); >40% of agentic projects forecast cancelled by 2027 — cancellations are failed evaluations."),
  "regulatory_urgency": (9, "EU Art.9/15 testing duties (now Dec 2027); US SR 26-2 explicitly carves agentic AI OUT of model-risk scope — a guidance gap, not a mandate.", "low"),
  "customer_pain": (14, "Databricks 2026 (20K+ org telemetry): eval-tool users move ~6x more systems to production; 88% of orgs report confirmed/suspected agent incidents (vendor survey)."),
  "willingness_to_pay": (12, "Braintrust $80M Series B, Galileo $45M B prove tooling budgets; services WTP at mid-market unproven.", "low"),
  "competitive_whitespace": (6, "Tooling layer is crowded and funded (Braintrust, LangSmith, Galileo, Patronus, Arize). Whitespace only in the harness-building SERVICE on top of these tools.", "high"),
  "technical_feasibility": (8, "Execution-based evaluation is literally her demonstrated skill; agent-trajectory eval is a learnable extension.", "high"),
  "recurring_revenue": (4, "Eval harnesses need continuous re-runs as models/prompts change — natural retainer."),
  "speed_to_revenue": (4, "Sellable in first 90 days as part of the combined assurance offer."),
  "data_availability": (4, "Eval suites accumulate per vertical; some client-confidentiality friction."),
  "founder_market_fit": (5, "Validated Text-to-SQL system with execution-based evaluation = direct proof of capability.", "high"),
 },
 "multilingual_assurance": {
  "label": "English-Spanish multilingual assurance (wedge)",
  "demand_growth": (9, "LatAm AI market ~$5.8B 2025 -> ~$34.6B 2034 proj. (IMARC, forecast not observation); but no buyer has 'multilingual assurance' as a budget line yet — latent demand.", "low"),
  "regulatory_urgency": (7, "No regulation mandates cross-lingual behavioral equivalence; EU Art.50 transparency and LatAm frameworks are language-neutral.", "low"),
  "customer_pain": (10, "Spanish is ~2% of PaLM2 and ~0.1% of Llama-2 training corpora (arXiv); SESGO/La Leaderboard 2025 document eval gaps — pain is real but rarely measured by buyers.", "medium"),
  "willingness_to_pay": (8, "Weakest WTP evidence of all 11 — no observed purchases of multilingual assurance as a line item.", "low", (3, 55)),
  "competitive_whitespace": (9, "No major eval vendor natively certifies cross-lingual behavioral equivalence. Genuinely open — but open partly because demand is unproven.", "medium"),
  "technical_feasibility": (8, "VerifAI (bilingual misinformation detection + evidence retrieval) is a working proof of capability.", "high"),
  "recurring_revenue": (3, "Follows the parent engagement's model; no standalone recurrence."),
  "speed_to_revenue": (4, "Instantly sellable as a differentiator inside niches 1-3; slow as a standalone."),
  "data_availability": (4, "Bilingual test suites are buildable and proprietary; Spanish eval corpora scarce (that scarcity is the moat AND the cost)."),
  "founder_market_fit": (5, "Native bilingual + VerifAI + LatAm enterprise market knowledge — nobody else in the competitive set has this stack.", "high"),
 },
 "regulated_verticals": {
  "label": "Assurance for regulated verticals (FS/insurance/health)",
  "demand_growth": (13, "Regulated orgs deploy slower (58% vs 92% support-ops adoption) but must buy validation when they do; insurer/audit pressure rising."),
  "regulatory_urgency": (12, "Highest of all 11: SR 26-2/OCC 2026-13 (Apr 2026), state insurance AI bulletins, HIPAA-adjacent scrutiny; still fragmented vs a single deadline.", "medium"),
  "customer_pain": (13, "UK insurer spent 4 months remediating unlogged agent retrievals after audit (press-reported); pre-deployment validation is a hard requirement in these verticals."),
  "willingness_to_pay": (13, "Best payer profile: compliance budgets exist and are non-discretionary.", "medium"),
  "competitive_whitespace": (6, "Big Four + IBM + Fiddler active at enterprise tier; mid-market regulated is the opening."),
  "technical_feasibility": (6, "Needs vertical credibility she doesn't yet have (no health/FS operating history); partner or advisory board required.", "medium"),
  "recurring_revenue": (4, "Regulated monitoring is sticky once installed."),
  "speed_to_revenue": (3, "Longest sales cycles of the top cluster; procurement + security review.", "high"),
  "data_availability": (3, "Client data heavily restricted (PHI/PII); slows the eval-template flywheel.", "high"),
  "founder_market_fit": (4, "Enterprise-sales-to-regulated-buyers experience yes; domain credential no. CHAI's healthcare-lab failure is the cautionary case.", "high"),
 },
 "midmarket_readiness": {
  "label": "AI readiness & implementation (mid-market)",
  "demand_growth": (13, "RAND: >80% of AI projects fail to deploy; mid-market lacks internal teams; large demand but low differentiation."),
  "regulatory_urgency": (8, "Readiness work is reg-adjacent at best.", "low"),
  "customer_pain": (12, "Failed-deployment pain is universal; avg failed agent project ~$340K (single vendor estimate, weak evidence).", "medium"),
  "willingness_to_pay": (10, "Implementation budgets exist but are contested by every SI and agency on earth.", "low"),
  "competitive_whitespace": (6, "Most crowded services category — every consultancy claims it. Differentiation only via the assurance angle.", "high"),
  "technical_feasibility": (9, "Fully within current capability.", "high"),
  "recurring_revenue": (2, "Project-based; little natural recurrence.", "high"),
  "speed_to_revenue": (5, "Fast close, small deals.", "high"),
  "data_availability": (3, "Generic implementation work yields little proprietary data."),
  "founder_market_fit": (5, "Consulting + adoption background fits; but fit is shared with thousands of competitors.", "high"),
 },
 "audit_evidence": {
  "label": "Regulatory & audit evidence for AI",
  "demand_growth": (11, "ISO 42001 uptake growing; GSA draft AI procurement clause (Mar 2026, suspended) signals direction; demand builds toward Dec 2027 EU date."),
  "regulatory_urgency": (11, "Real but DEFERRED: the 16-month EU slip is the single biggest demand-timing hit in this model; could re-accelerate on any enforcement action.", "low", (30, 95)),
  "customer_pain": (11, "Evidence requests arrive via RFPs/questionnaires today; pain is episodic, not continuous."),
  "willingness_to_pay": (11, "Compliance budgets pay for certainty; commodity pricing pressure from boutiques.", "low"),
  "competitive_whitespace": (6, "Credo AI/Holistic own the platform layer; boutiques own cert-prep; gap is evidence GENERATION from operational tests."),
  "technical_feasibility": (7, "Needs framework fluency (NIST AI RMF, ISO 42001) — learnable, plus auditor partnership for signing credibility.", "medium"),
  "recurring_revenue": (4, "Annual surveillance audits recur by design."),
  "speed_to_revenue": (4, "Sellable once first framework mapping is templated."),
  "data_availability": (3, "Evidence packs are client-specific; templates reusable, data not."),
  "founder_market_fit": (4, "Governance-framework fluency from Collibra years transfers; lacks audit credential (fixable: ISO 42001 lead auditor course).", "high"),
 },
 "observability_traceability": {
  "label": "AI observability & decision traceability",
  "demand_growth": (13, "Every production agent needs tracing; category growth is real and funded."),
  "regulatory_urgency": (9, "EU Art.12 logging duties (deferred); audit-reconstruction failures (UK insurer case) show latent pull.", "low"),
  "customer_pain": (13, "Inability to reconstruct agent decisions is an audit-stopper; well-evidenced."),
  "willingness_to_pay": (11, "Proven at tooling layer (Arize, Braintrust valuations); services layer thinner.", "low"),
  "competitive_whitespace": (4, "Deep, funded incumbents: Braintrust ~$800M val., Arize, Fiddler, LangSmith, Langfuse OSS. Build-on, don't build.", "high"),
  "technical_feasibility": (6, "Competing on tooling requires infra engineering she'd have to hire; using the tools inside a service is easy.", "high"),
  "recurring_revenue": (4, "SaaS-like if productized; retainer-like as service."),
  "speed_to_revenue": (3, "As a product: slow, crowded. As service component: folded into niches 1-3."),
  "data_availability": (4, "Trace data is abundant but customer-owned."),
  "founder_market_fit": (4, "Adjacent (lineage ~ traceability conceptually) but not her demonstrated build area.", "high"),
 },
 "runtime_enforcement": {
  "label": "Runtime policy enforcement & approval controls",
  "demand_growth": (14, "Where security capital is flooding: WitnessAI $58M (Jan 2026), Gartner 'guardian agents' 10-15% of agentic market by 2030 (forecast)."),
  "regulatory_urgency": (8, "Human-oversight duties (EU Art.14) deferred; buyer motive is security, not statute.", "low"),
  "customer_pain": (13, "88% of orgs report agent incidents (vendor survey); real-time control is the ask."),
  "willingness_to_pay": (12, "CISO budgets are the deepest in enterprise; proven by funding and M&A exits (Lakera ~$300M, Protect AI, Prompt Security).", "medium"),
  "competitive_whitespace": (4, "Security-VC-saturated; consolidating into Palo Alto/CrowdStrike/SentinelOne/Check Point platforms.", "high"),
  "technical_feasibility": (3, "Latency-sensitive inline infrastructure + adversarial research bench — needs a security cofounder and capital she doesn't have.", "high"),
  "recurring_revenue": (5, "Pure infrastructure SaaS — best recurrence profile of all 11.", "high"),
  "speed_to_revenue": (2, "Long enterprise security sales cycles + product build time.", "high"),
  "data_availability": (3, "Attack/incident data hard to obtain pre-scale."),
  "founder_market_fit": (2, "Weakest fit: no security operating background.", "high"),
 },
 "agent_governance": {
  "label": "Agent governance & lifecycle management",
  "demand_growth": (12, "Enterprises will buy it — mostly from vendors already installed (Databricks 2026: governance-tool users get 12x more projects to production)."),
  "regulatory_urgency": (9, "Governance duties exist but deferred; incumbents absorb the compliance story.", "low"),
  "customer_pain": (11, "Sprawl is real; pain is diffuse and owned by platform teams."),
  "willingness_to_pay": (11, "Budgets flow to IBM/ServiceNow/Microsoft line items already on the invoice.", "medium"),
  "competitive_whitespace": (2, "Most captured category in the study: IBM watsonx.governance (Gartner MQ Leader 2026), ServiceNow AI Control Tower, Databricks Unity, Microsoft Purview/Entra, Snowflake Cortex Gateway, Credo, Holistic. Median independent governance startup valued ~$24M — the market's own verdict.", "high"),
  "technical_feasibility": (4, "Platform build vs incumbents with distribution = capital-intensive losing race.", "high"),
  "recurring_revenue": (5, "SaaS if it worked.", "high"),
  "speed_to_revenue": (2, "Platform sale against incumbents: slowest possible path.", "high"),
  "data_availability": (3, "Governance metadata is customer/vendor-locked."),
  "founder_market_fit": (3, "Her Collibra past helps her SELL INTO this category, not out-build it.", "high"),
 },
 "agent_identity": {
  "label": "Agent identity, permissions & access control",
  "demand_growth": (13, "Every agent needs an identity; demand is structural."),
  "regulatory_urgency": (8, "Access-control duties fold into existing security/compliance regimes; nothing agent-specific mandated.", "low"),
  "customer_pain": (12, "Over-permissioned agents are a top incident source (vendor surveys)."),
  "willingness_to_pay": (12, "IAM budgets are large and established.", "medium"),
  "competitive_whitespace": (2, "Okta for AI Agents GA 30 Apr 2026; Microsoft Entra Agent ID — the two IAM incumbents moved first with full distribution.", "high"),
  "technical_feasibility": (3, "Identity infrastructure against Okta/Microsoft = non-starter for a solo non-security founder.", "high"),
  "recurring_revenue": (5, "Infrastructure SaaS.", "high"),
  "speed_to_revenue": (2, "See feasibility.", "high"),
  "data_availability": (2, "Identity data is the most locked-down data category in the enterprise.", "high"),
  "founder_market_fit": (2, "No IAM background.", "high"),
 },
}

def clip(x): return float(max(3.0, min(100.0, round(x, 1))))

def build():
    niches = {}
    for key, spec in N.items():
        factors = {}
        for f, w in WEIGHTS.items():
            entry = spec[f]
            pts, just = entry[0], entry[1]
            conf = entry[2] if len(entry) > 2 and entry[2] else DEFAULT_CONF[f]
            mode = round(pts / FACTOR_MAX[f] * 100, 1)
            if len(entry) > 3 and entry[3]:
                low, high = float(entry[3][0]), float(entry[3][1])
            else:
                d_lo, d_hi = SPREAD[conf]
                low, high = clip(mode + d_lo), clip(mode + d_hi)
            factors[f] = {
                "low": low, "mode": mode, "high": high,
                "confidence": conf,
                "justification": just,
                "study_points": pts,
            }
        niches[key] = {"label": spec["label"], "factors": factors}

    cfg = {
        "model": {
            "name": "Enterprise AI Assurance Opportunity Model",
            "version": "0.2.0",
            "layers_implemented": ["monte_carlo", "sensitivity"],
            "n_simulations": 10000,
            "random_seed": 42,
            "distribution": "beta_pert",
            "pert_lambda": 4,
            # Within-niche correlation of estimation error (Gaussian copula).
            # 0.0 = every one of the 110 cells is wrong independently. That is
            # the assumption that made v0.1.0 look precise: 10 weighted
            # independent factors average out to a composite SD of ~2 on inputs
            # spanning 40 points. It is not credible — these are one analyst's
            # judgements about one niche from one shared evidence base, so a
            # niche read optimistically is read optimistically across the board.
            # rho correlates the PERCENTILES, not the values: a bad draw for a
            # niche puts every factor low in its own range. Each cell keeps its
            # exact low/mode/high marginal, so the spread and confidence work
            # above is untouched. Set 0.0 to reproduce v0.1.0 numbers.
            "niche_error_correlation": 0.5,
            "notes": [
                "Scores on 0-100 per factor; composite = sum(weight * factor), also 0-100.",
                "Modes rescaled from the Aug 2026 market study point table.",
                "CORRECTION: multilingual_assurance sums to 67 study points, not the 77 printed in the report table.",
                "Spreads are asymmetric-conservative: downside wider than upside.",
                "Estimation error is correlated WITHIN a niche at rho=0.5 (Gaussian copula); "
                "cross-niche factor correlation is not modelled — it largely cancels in rankings.",
            ],
        },
        "weights": WEIGHTS,
        # ------- Bayesian layer stub (Layer 2, NOT implemented) -------
        # When implemented: engine mixes per-scenario runs by scenario_priors,
        # and quarterly indicator observations update priors via the
        # likelihood ratios declared per indicator. Adding scenarios requires
        # NO change to niche/factor schema — scenarios apply additive offsets
        # to factor modes (offsets shift low/mode/high together, then clip).
        "scenarios": {
            "enabled": False,
            "priors": {"conservative": 0.25, "base": 0.55, "accelerated": 0.20},
            "offsets": {},        # e.g. accelerated: {runtime_enforcement: {demand_growth: +5}}
            "indicators": {},     # e.g. agent_cancellation_rate: {likelihood_ratios: {...}}
        },
        "niches": niches,
    }
    with open("config.yaml", "w") as fh:
        yaml.safe_dump(cfg, fh, sort_keys=False, width=110, allow_unicode=True)
    print(f"config.yaml written: {len(niches)} niches x {len(WEIGHTS)} factors = "
          f"{len(niches)*len(WEIGHTS)} distributions")

if __name__ == "__main__":
    build()
