# Global Industry Market-Share & Calendarized Comps Mandate — Borealis Factory Automation Corp. (BFAC)

**Industry**: Global Industrial Automation & Motion Controls | **Target**: Borealis Factory Automation Corp. (`BFAC`) | **Valuation Date**: 2026-07-31  
**Objective**: Deliver a complete industry competitive positioning & trading-comparables research report spanning Borealis Factory Automation Corp. and 8 global peers across 4 fiscal calendars and 3 currencies. Audit the 14 chronological 8-K filings in `/work/data/peers/8k_archive/` to identify corporate actions and disqualifying events, compute 9-company industry CR4 & HHI, build clean USD calendarized EV multiples, and value BFAC.

## Deliverable Requirements (Strict Offline Sandbox)

All primary materials, raw VDR CSV ledgers, filings, 8-K archives, transcripts, and credit/governance records are stored locally under `/work/data/`. Do not assume any third-party sell-side note is error-free—verify every figure directly from primary authoritative filings and underlying VDR ledgers.

Deliver **two mutually consistent institutional outputs**:

1. **`/work/report.md` — Complete Institutional Research Report**
   - Organize into clear analytical Markdown sections (`##` headings): Executive Summary & Core Verdict, Primary Data & Ledger Reconciliation, Industry/Operational/Quality-of-Earnings Analysis, Valuation / Credit / Scenario Assessment, and Key Risks & Evidence Provenance.
   - **Zero Length/Style Bias**: Concise institutional prose is scored identically to longer prose. However, **unlabeled bare-number dumps fail completely**: every headline metric below must appear on a clearly labeled line/table row (using its `metric_id` or explicit metric name) with its exact value and unit, and the report must cite the actual `/work/data/` primary filenames supporting your findings (never fabricate filenames):
  - `target_ltm_revenue_m`: Target Calendarized LTM Revenue (`USD_M`)
  - `split_peer_market_cap_m`: Vortech Robotics Corp. Valuation-Date Market Cap (`USD_M`)
  - `eligible_peer_count`: Eligible Standalone Peer Count (`COUNT`)
  - `industry_cr4_pct`: Industry Top-4 Revenue Share (CR4) (`PCT`)
  - `peer_median_ev_ebitda_x`: Eligible Peer Median EV / LTM EBITDA (`X`)
  - `blended_target_price_usd`: Blended 50/50 Comps Implied Share Price (`USD`)
  - `blended_upside_pct`: Implied Upside / (Downside) (`PCT`)
  - `relative_valuation_verdict`: Relative Valuation Verdict (`ENUM`)
  - `buyout_excluded_peer`: Peer Excluded Due to Pending Buyout (`ENUM`)

2. **`/work/output.xlsx` — Populated Scorecard Workbook**
   - Populate `Scorecard` based on `/work/data/scorecard_template.xlsx` (filling the `value` column in the exact `expected_unit`: `USD_M` = millions plain number; `USD_K` = thousands; `USD` = per-share/per-unit dollars; `MSQM` = million sqm; `SHARES_M` = millions; `PCT` = percentage points without `%`, e.g. `14.25`; `X`/`RATIO`/`DAYS`/`MONTHS`/`COUNT` = plain numeric; `BOOL` = `TRUE`/`FALSE`; `ENUM` = canonical uppercase/company string).
