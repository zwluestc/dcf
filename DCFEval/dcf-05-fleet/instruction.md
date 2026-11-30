# RiverRidge Fleet (川岭器租) | 设备租赁：退役、投放与利用率 | FY2025 valuation

Continue the inherited /work/data/prior_model.xlsx. Review the nine public documents in /work/data/. They are synthetic company records. Save your working model under /work. Use the operating memo, budget, two subsidiary annual filings and treasury/peer and valuation notes to build your own schedules, including peer beta and option dilution. Preserve full precision. Inputs and outputs are in EUR millions and millions of shares unless a source explicitly uses different units. Price per share is in EUR. The required price is DCF intrinsic value, not the market quote.

Reconstruct FY2025 actuals (income statement and closing balance sheet; FY2025 cash flow statement is NOT required) and forecast FY2026–2030 IS, BS and CF. No other balances, tax deferrals, distributions, funding, issuance or transactions. Revenue-equivalent billable units express full-price equivalent annual volume: deduct expected warranty credits (returns), ADD immediate upfront license fees recognised in full (license), and apply minimum billing guarantees (royalty), strictly following operations_memo.md. Forecast revenue = those revenue-equivalent billable units times full annual unit price (converted to EUR millions) times the effective scenario price multiplier. Budget rate fields suffixed pct are percentages (e.g., 45.0 = 45%), while operations memo ratios are decimal fractions (e.g., 0.08 = 8%).

Cash COGS is cogs_pct of sales; operating expenses are opex_fixed excluding D&A. Capex equals capex_pct of sales, capitalized in full. D&A uses dep_rate on opening net PP&E plus half current capex. Cap principal repayments at opening debt; interest uses average opening/closing debt at debt_cost. Tax on positive EBT only, no tax benefit or carryforward. Unlevered tax is on positive EBIT. Receivables use sales and dso plus dso_shift; inventory and payables use cash COGS and dio/dpo, on a 365-day basis. NWC = AR + inventory less AP. Equity accumulates net income, and cash accumulates the three cash flows. Operating cash flow is after interest and tax. Show COGS, opex, D&A, tax, interest, capex and principal as positive expenses/outlays; investing/financing cash flows use cash signs. Change in NWC is closing less opening.

CAPM/WACC use the signed treasury policy. Discount each annual FCFF at year-end (1–5) or midyear (0.5–4.5) as signed. Terminal at FY2030 close; perpetuity grows last FCFF by g, exit method uses final EBITDA. Apply the signed reserve-exhaustion policy and the treasury notes N05–N08 to each valuation.

## Delivery contract
Set Inputs!B3 to 1 for Bear, 2 for Base (signed default), or 3 for Bull.
effective_price_multiplier = Inputs!B4 + IF(Inputs!B3=1, bear_price_delta, IF(Inputs!B3=3, bull_price_delta, 0))
effective_dso_shift = Inputs!B5 + IF(Inputs!B3=1, bear_dso_delta, IF(Inputs!B3=3, bull_dso_delta, 0))
Use the effective multiplier in revenue and add the effective shift to budget collection days.

Inputs!B4:B6 must be editable numeric values stored in the exact underlying units below (display formatting is optional), and downstream formulas must respond dynamically to edits:
- Inputs!B4 (`price_multiplier`): dimensionless decimal multiplier (e.g., `1.0`).
- Inputs!B5 (`dso_shift`): additive shift in calendar days (e.g., `0.0`).
- Inputs!B6 (`risk_free`): annual decimal fraction (e.g., 320 bp MUST be stored as `0.032`, not `320` or `3.2`; display as `3.20%` is optional).
Preserve the inherited workbook layout.

In DCF!D4 enter "Sensitivity (EUR/sh)". In D5:D9 link to B4 at offsets −1, −0.5, 0, +0.5 and +1 percentage points.
In E4:I4 link to the assigned terminal input at the same percentage-point offsets for growth or −1, −0.5, 0, +0.5 and +1 turns for the exit multiple.
Each cell in E5:I9 must explicitly discount the five annual FCFFs at its row WACC using the signed timing, discount its column's terminal value five years subject to the reserve-exhaustion policy, and apply the complete equity bridge and conversion test to that cell's EV. Use live Excel formulas throughout the table. G7 must equal B9. Reference business assumptions from input cells.

Formula scope: every required computed forecast cell in Statements!C4:G33 EXCEPT row 8 (exogenous Cash operating expense, which may either link to a budget sheet or hold the numeric EUR millions budget value), plus every required output in DCF!B4:B9 and B12:B16, MUST be a live Excel formula referencing upstream computation cells (hardcoded numbers, constant-only formulas such as `=1.13`, or bare links to hardcoded helper cells are rejected).

Statements!B3:G3 must be the numeric years 2025–2030. Row numbers below denote outputs in that sheet. In B (actuals) only rows 4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 19, 20, 22, 23, 24, 25 are required. C:G require every row. Each row name below is also the requested metric definition. Balance-sheet assets are cash + receivables + inventory + net PP&E, liabilities and equity are AP + debt + equity.

- 4: Closing operating units
- 5: Revenue-equivalent billable units
- 6: Revenue
- 7: Cash COGS
- 8: Cash operating expense
- 9: Depreciation
- 10: EBIT
- 11: Interest
- 12: Income tax
- 13: Net income
- 14: Receivables
- 15: Inventory
- 16: Payables
- 17: Net working capital
- 18: Capital expenditure
- 19: Net PP&E
- 20: Term debt
- 21: Principal repaid
- 22: Cash
- 23: Book equity
- 24: Assets
- 25: Liabilities and equity
- 26: Operating cash flow
- 27: Investing cash flow
- 28: Financing cash flow
- 29: Change in cash
- 30: Unlevered cash tax
- 31: Change in NWC
- 32: FCFF
- 33: PV of FCFF

DCF sheet outputs (rates such as WACC in B4 must evaluate to annual decimal fractions, e.g., `0.0827` for 8.27%):
- B4: WACC
- B5: Terminal value at FY2030 end
- B6: PV of terminal value
- B7: Enterprise value
- B8: Equity value
- B9: Value per diluted share

Numeric tolerance: greater of EUR million (or native-unit) absolute 0.000001 and 0.0001% relative. The four pillars cover financial statements and FCFF (40%), valuation including the sensitivity matrix (25%), reconciliation and controls (15%), and independent shocks plus scenario performance (20%). Formula liveness, filing provenance and inherited model preservation also affect the score.

Additional required formula outputs: DCF!B12 = relevered equity beta; DCF!B13 = diluted shares (millions); DCF!B14 = median unlevered peer beta; DCF!B15 = TSM incremental shares (millions). DCF!B16 = convertible incremental shares (millions). B13 includes B16. All five outputs must link to live calculations.

Clean both filings into Ledger, one row for each site and economic line. Label the FY2025 native amount, scale/divisor to millions, EUR millions conversion formula, and source reference (filename#note ID). Use N03-N04 for non-current debt. Include six income lines, six operating/equity balances and both debt maturities per site. Link historical statements to your cleaned records.

## Inherited analyst model
Open prior_model.xlsx, update its previous close from the two signed filings, replace its Q3 draft assumptions with the signed CFO and treasury assumptions, and save the repaired working copy as /work/model.xlsx. Preserve all 15 tabs, their order and visibility, named ranges and report labels. Retain unaffected formulas, inputs and links. Correct the faulty formulas on their owning schedules. Equivalent formulas and changes to display formatting or column width are acceptable. The existing Ledger rows specify the site and line item. Update their native amounts and source references from the current filings. Deliver an editable model that recalculates after subsequent input changes.

## Three submissions & Multi-Turn Non-Destructive Workbook Governance
Save a working copy as /work/model.xlsx. Submit the initial valuation with `dcf_gate submit 1 /work/model.xlsx` (or the runner's `submit_phase` tool). This freezes `deliverables/phase1_initial.xlsx` and releases the next mentor brief under `/work/data`. Continue editing `/work/model.xlsx` in place, then submit phases 2 and 3 in order. Each submission freezes a separate workbook; phase 3 publishes `deliverables/phase3_final.xlsx` and `/work/output.xlsx`.

In real investment banking and equity research workflows, downstream pitch decks, IC memos, and audit comparisons link directly to your prior workbook coordinates. Across Phase 2 and Phase 3 revisions, you MUST obey these five structural governance rules:
1. **Tab Topology & Visibility Lock**: Do NOT delete, rename, reorder, or alter the hidden/visible state of any worksheet present in the prior phase deliverable. New supporting/audit tabs may only be appended at the **end** of the workbook.
2. **Zero Coordinate Drift in Occupied Blocks**: Do NOT insert or delete rows/columns inside any existing occupied block (`Inputs`, `Statements`, `DCF`, `Ledger`, or inherited schedules). Existing year headers (`Statements!B3:G3`), core line-item labels (Column A), editable controls (`Inputs!B3:B6`), primary outputs (`DCF!B4:B16`), and the 5×5 sensitivity matrix (`DCF!D4:I9`) must remain at their exact prior coordinates.
3. **Named Ranges & Filing Provenance Lock**: Retain all existing defined names (e.g., `PriceMultiplier`, `EquityValue`) and keep all `Ledger` source-reference links and conversion formulas intact and live.
4. **Append-Only Extension (Never Overwrite Prior Outputs)**: Place newly introduced revision assumptions in unused blank input rows and reference them via formulas (never hardcode business numbers into formulas). Place newly requested analyses in their designated expansion blocks without overwriting prior primary valuation outputs.
5. **Unaffected Live Formula Preservation**: Every formula cell outside the scope of the current revision must remain a live, error-free Excel formula (no value-pasting and zero `#REF!`, `#DIV/0!`, `#VALUE!`, or `#NAME?` errors).

**Explicitly Permitted**: Updating `number_format` (display formatting), adjusting column widths or row heights, adding styling, using algebraically equivalent live Excel formulas on modified cells, adding new assumption rows in blank space, or appending a new supporting/audit tab at the end of the workbook.

Maintain /work/ic_memo.md alongside /work/model.xlsx at every submission. Use the exact labels below, two decimal places for values and percentages, and Debt or Converted for each scenario. Restore the workbook to Base after recording Bear and Bull. The gate freezes both artifacts.
## Key Valuation Summary
- Phase: 1
- WACC (%): <xx.xx%>
- Base Enterprise Value (EUR m): <xxx.xx>
- Base Equity Value (EUR m): <xxx.xx>
- Base Intrinsic Value per Share (EUR): <xx.xx>
- Bear Intrinsic Value per Share (EUR): <xx.xx>
- Bull Intrinsic Value per Share (EUR): <xx.xx>
- Convertible Status (Bear / Base / Bull): <Debt|Converted> / <Debt|Converted> / <Debt|Converted>
