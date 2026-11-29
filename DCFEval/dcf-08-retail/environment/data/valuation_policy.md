# CFO sign-off
Use the latest signed FY2025 subsidiary filings, including signed amendments. Normalize expense signs and currency units. Eliminate interoffice clearing when consolidating.

Forecast price multiplier 1.0; additive shift to budget collection days 0.0. Annual net PP&E depreciation rate 12.5100%. Timing: year-end for the five annual FCFFs, five years for the terminal value. Terminal method is exit EBITDA; the going-concern growth mandate is 2.100% and the exit EBITDA assumption is 10.51x. Use only the parameter for the assigned terminal method. No terminal premium or minority interest.

Set Inputs!B3 to 1 for Bear, 2 for Base (signed default), or 3 for Bull.
effective_price_multiplier = Inputs!B4 + IF(Inputs!B3=1, bear_price_delta, IF(Inputs!B3=3, bull_price_delta, 0))
effective_dso_shift = Inputs!B5 + IF(Inputs!B3=1, bear_dso_delta, IF(Inputs!B3=3, bull_dso_delta, 0))
Use the effective multiplier in revenue and add the effective shift to budget collection days.
Signed scenario adjustments (price multiplier points, collection days):
Bear: -0.07, +6
Bull: +0.06, -5
