# SilverDock Service (银栈售服) | 售后服务：保修期、返修结算与新单 | CFO valuation assignment

Start from a blank workbook. Use the eight public exhibits in /work/data to reconstruct FY2025 actuals and build FY2026–2030 integrated statements and an FCFF valuation at 31 December 2025. Use EUR millions, millions of shares and EUR per share. Preserve full precision and fractional operating units. Include no external links or macros.

Apply the operating recognition terms and statutory tax and funding covenants in the exhibits. Translate foreign flows and closing balances under IAS 21 and use each year's contracted FX forward for foreign billings. Fixed expenses and scheduled repayments are denominated in EUR. Cash COGS and CapEx are budget percentages of sales. Depreciation = dep_rate * (opening net PP&E + 0.5 * current capex). To avoid circularity, forecast term-loan interest, drawn revolver interest, and undrawn revolver commitment fees all accrue on opening-of-period facility balances. Cap principal repayments at opening term debt. Calculate receivables from sales and inventory and payables from cash COGS on a 365-day basis. Treat expenses and outlays as positive magnitudes and cash flows as signed. Equity accumulates retained income. There are no dividends or other transactions.

Use CAPM with zero debt beta, the median unlevered peer beta, Hamada relevering and treasury stock option dilution. Apply the engagement's primary terminal method, subject to the asset's underlying operating life and economic sustainability. Apply an institutional fair-value EV→Equity bridge and independent If-Converted dilution to every enterprise value, including Bear, Base, Bull, each of the 5×5 sensitivity cells and the Phase 3 complementary EV. Discount terminal values five full years.

## Delivery contract
Inputs!B3 selects Bear (1), Base (2) or Bull (3). Signed scenario deltas are additive to the price and days controls.

Inputs!B4:B6 must be editable numeric values stored in the exact underlying units below (display formatting is optional), and downstream formulas must respond dynamically to edits:
- Inputs!B4 (`price_multiplier`): dimensionless decimal multiplier (e.g., `1.0`).
- Inputs!B5 (`dso_shift`): additive shift in calendar days (e.g., `0.0`).
- Inputs!B6 (`risk_free`): annual decimal fraction (e.g., 320 bp MUST be stored as `0.032`, not `320` or `3.2`; display as `3.20%` is optional).
Other inputs and helper tabs may be laid out freely.

In DCF!D4 enter "Sensitivity (EUR/sh)". In D5:D9 link to B4 at offsets −1, −0.5, 0, +0.5 and +1 percentage points.
In E4:I4 link to the assigned terminal input at the same percentage-point offsets for growth or −1, −0.5, 0, +0.5 and +1 turns for the exit multiple.
Each cell in E5:I9 must explicitly discount the five annual FCFFs at its row WACC using the signed timing, discount its column's terminal value five years subject to the asset's operating life, and apply the complete equity bridge and conversion test to that cell's EV. Use live Excel formulas throughout the table. G7 must equal B9. Reference business assumptions from input cells.

Formula scope: every required computed forecast cell in Statements!C4:G37 EXCEPT row 8 (exogenous Cash operating expense, which may either link to a budget sheet or hold the numeric EUR millions budget value), plus every required output in DCF!B4:B9 and B12:B16, MUST be a live Excel formula referencing upstream computation cells (hardcoded numbers, constant-only formulas such as `=1.13`, or bare links to hardcoded helper cells are rejected). An explicit zero formula is acceptable for terminal outputs and method spread when operations permanently cease.

Statements!B3:G3 must be the numeric years 2025–2030. Row numbers below denote outputs in that sheet. In B (actuals) only rows 4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 19, 20, 22, 23, 24, 25, 34, 36, 37 are required. C:G require every row. Each row name below is also the requested metric definition. Balance-sheet assets include total cash, receivables, inventory and net PP&E. Funding includes AP, term debt, the drawn revolver and book equity.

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
- 34: Revolving credit facility
- 35: Revolver draw / (repayment)
- 36: Levered NOL closing balance
- 37: Unlevered NOL closing balance

DCF sheet outputs (rates such as WACC in B4 must evaluate to annual decimal fractions, e.g., `0.0827` for 8.27%):
- B4: WACC
- B5: Terminal value at FY2030 end
- B6: PV of terminal value
- B7: Enterprise value
- B8: Equity value
- B9: Value per diluted share

Numeric tolerance: greater of EUR million (or native-unit) absolute 0.000001 and 0.0001% relative. The four pillars cover financial statements and FCFF (40%), valuation including the sensitivity matrix (25%), reconciliation and controls (15%), and independent shocks plus scenario performance (20%). Formula liveness, filing provenance and workbook preservation also affect the score.

Use the latest signed FY2025 filings, including signed amendments. Eliminate interoffice clearing.
Clean both filings into Ledger, one row per site and economic line. Label the native amount (thousands),
scale, applicable FX rate with quote direction or EUR conversion factor, live EUR millions conversion
and filename#note ID. Include six income lines, six operating/equity balances and both debt maturities
per site. Cite N03-N04 for the non-current portion. Link the historical statements to these records.
DCF!B12:B16 respectively contain relevered equity beta, diluted shares, median unlevered peer beta,
TSM incremental shares and convertible incremental shares. Compute all five from live schedules.

## Three submissions & Multi-Turn Non-Destructive Workbook Governance
Save a working copy as /work/model.xlsx. Submit the initial valuation with `dcf_gate submit 1 /work/model.xlsx` (or the runner's `submit_phase` tool). This freezes `deliverables/phase1_initial.xlsx` and releases the next mentor brief under `/work/data`. Continue editing `/work/model.xlsx` in place, then submit phases 2 and 3 in order. Each submission freezes a separate workbook; phase 3 publishes `deliverables/phase3_final.xlsx` and `/work/output.xlsx`.

In real investment banking and equity research workflows, downstream pitch decks, IC memos, and audit comparisons link directly to your prior workbook coordinates. Across Phase 2 and Phase 3 revisions, you MUST obey these five structural governance rules:
1. **Tab Topology & Visibility Lock**: Do NOT delete, rename, reorder, or alter the hidden/visible state of any worksheet present in the prior phase deliverable. New supporting/audit tabs may only be appended at the **end** of the workbook.
2. **Zero Coordinate Drift in Occupied Blocks**: Do NOT insert or delete rows/columns inside any existing occupied block (`Inputs`, `Statements`, `DCF`, `Ledger`, or supporting schedules). Existing year headers (`Statements!B3:G3`), core line-item labels (Column A), editable controls (`Inputs!B3:B6`), primary outputs (`DCF!B4:B16`), and the 5×5 sensitivity matrix (`DCF!D4:I9`) must remain at their exact prior coordinates.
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
