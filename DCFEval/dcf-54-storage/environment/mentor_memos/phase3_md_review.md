# Phase 3 | Managing director review
Continue in place from the submitted Phase 2 workbook (/work/model.xlsx). Keep EVERY Phase 2 worksheet (prefix order & visibility), defined name, anchor label, Ledger source, statement, primary DCF output (B4:B16), and 5x5 sensitivity matrix (D4:I9) completely unchanged in place.
Complementary terminal method: exit EBITDA. Use its signed parameter in valuation_policy.md. An exit uses FY2030 EBITDA times the multiple. A perpetuity uses FY2030 FCFF times (1+g) divided by (WACC-g).
Append live formulas at DCF!B18:B24. B18 is the complementary terminal value subject to the same reserve-exhaustion policy. B19 discounts B18 for five full years. B20 adds B19 to the five PVs of FCFF. B21 applies the signed N05–N08 equity bridge, testing conversion independently using B20. B22 divides B21 by the share count under that test. B23 averages B9 and B22. B24 is (B22-B9)/B9, or zero if B9 is zero.
Link to editable assumptions (no magic numbers). Check both valuations in Bear, Base and Bull. Submit phase 3 to freeze the final model and publish /work/output.xlsx.
Update /work/ic_memo.md using Base for the three additional metrics.
## Key Valuation Summary
- Phase: 3
- WACC (%): <xx.xx%>
- Base Enterprise Value (EUR m): <xxx.xx>
- Base Equity Value (EUR m): <xxx.xx>
- Base Intrinsic Value per Share (EUR): <xx.xx>
- Bear Intrinsic Value per Share (EUR): <xx.xx>
- Bull Intrinsic Value per Share (EUR): <xx.xx>
- Convertible Status (Bear / Base / Bull): <Debt|Converted> / <Debt|Converted> / <Debt|Converted>
- Cross-Check Value per Share (EUR): <xx.xx>
- Blended Midpoint Value per Share (EUR): <xx.xx>
- Method Spread (%): <+/-x.xx%>
