# CFO sign-off
Use the latest signed FY2025 subsidiary filings, including signed amendments. Normalize expense signs and currency units. Eliminate interoffice clearing when consolidating.

Forecast price multiplier 1.0; additive shift to budget collection days 0.0. Annual net PP&E depreciation rate 12.2200%. Timing: year-end for the five annual FCFFs, five years for the terminal value. Terminal method is exit EBITDA; the going-concern growth mandate is 1.8300% and the exit EBITDA assumption is 10.33x. For any resource asset whose forecast closing reserves reach zero with no economic replacement, terminal value is zero under all terminal methods.

Use the market target weight for WACC and Hamada, the 10-year sovereign yield for CAPM, current marginal YTM for WACC and forecast interest, and the statutory marginal rate for forecast cash taxes, the group tax shield and relevering.
For mines without economic replacement, link the terminal test to FY2030 closing reserves in Statements!G4. Apply the assigned method when reserves remain positive and zero terminal value when reserves are exhausted.
For each EV, add unrestricted FY2025 cash and associates at fair value, subtract FY2025 term debt and minority interests at fair value. Treat the note as debt first: subtract its face and divide by basic plus TSM incremental shares. If and only if this per-share value strictly exceeds the conversion price, restore the face to equity and add face / conversion price to shares. Apply this test independently to every scenario, sensitivity cell and complementary EV.

Set Inputs!B3 to 1 for Bear, 2 for Base (signed default), or 3 for Bull.
effective_price_multiplier = Inputs!B4 + IF(Inputs!B3=1, bear_price_delta, IF(Inputs!B3=3, bull_price_delta, 0))
effective_dso_shift = Inputs!B5 + IF(Inputs!B3=1, bear_dso_delta, IF(Inputs!B3=3, bull_dso_delta, 0))
Use the effective multiplier in revenue and add the effective shift to budget collection days.
Signed scenario adjustments (price multiplier points, collection days):
Bear: -0.08, +7
Bull: +0.06, -4
