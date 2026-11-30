"""Generate structured Harbor baseline tasks with going-concern and branch-coverage screening."""
import argparse
import json
import random
import shutil
from pathlib import Path

from model import CASES, ROWS, VAL, HIST, generate, calculate, branches_covered

HERE = Path(__file__).resolve().parent

INLINE_DOCKERFILE = """ARG DCF_BASE=debian:12-slim
FROM ${DCF_BASE}
RUN set -eu; \\
    if command -v soffice >/dev/null && /usr/bin/python3 -c 'import openpyxl'; then exit 0; fi; \\
    if [ -f /etc/apt/sources.list.d/debian.sources ]; then \\
      cp /etc/apt/sources.list.d/debian.sources /tmp/debian.sources.bak; \\
      sed -i 's|deb.debian.org|mirrors.aliyun.com|g' /etc/apt/sources.list.d/debian.sources; \\
      if ! apt-get -o Acquire::Retries=2 -o Acquire::http::Timeout=15 update; then \\
        mv /tmp/debian.sources.bak /etc/apt/sources.list.d/debian.sources; \\
        apt-get -o Acquire::Retries=2 update; \\
      fi; \\
      rm -f /tmp/debian.sources.bak; \\
    else \\
      apt-get -o Acquire::Retries=2 update; \\
    fi; \\
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \\
      bash python3 python3-openpyxl libreoffice-calc ca-certificates && \\
    rm -rf /var/lib/apt/lists/*
WORKDIR /work
COPY data /work/data
COPY mentor_memos /opt/mentor_memos
COPY dcf_gate.py /usr/local/bin/dcf_gate
RUN useradd -m -s /bin/bash analyst && mkdir -p /work/deliverables /logs/agent /logs/verifier && \\
    chmod 1777 /work && chmod 700 /opt/mentor_memos && chmod 755 /usr/local/bin/dcf_gate && \\
    chown -R analyst:analyst /logs
ENTRYPOINT ["/usr/local/bin/dcf_gate", "--start"]
CMD ["sleep", "infinity"]
"""


def save(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


SCENARIO_RULE = """Set Inputs!B3 to 1 for Bear, 2 for Base (signed default), or 3 for Bull.
effective_price_multiplier = Inputs!B4 + IF(Inputs!B3=1, bear_price_delta, IF(Inputs!B3=3, bull_price_delta, 0))
effective_dso_shift = Inputs!B5 + IF(Inputs!B3=1, bear_dso_delta, IF(Inputs!B3=3, bull_dso_delta, 0))
Use the effective multiplier in revenue and add the effective shift to budget collection days."""


def instruction(d):
    return f"""# {d['title']} | CFO valuation assignment

Start from a new blank Excel workbook. Public source: /work/data/case.json (synthetic two-site FY2025 ledger, calendar-year drivers and scalar assumptions). Deliver a self-contained, formula-driven /work/output.xlsx, no external links or macros. Use Excel formulas in every required forecast and DCF output. Additional tabs and helper cells are welcome.

## Mandate
Build the FY2025 actuals, FY2026–2030 annual income statements, balance sheets, cash flows and an FCFF valuation at 31 Dec 2025. Currency EUR millions; shares in millions, values per share in EUR. Unit price is already millions EUR per unit. Rates are decimals; keep full precision and fractional operating units. Add the two sites by account; ledger expense, asset, equity and liability balances are positive magnitudes. All source records are final. No dividends, issuance, new borrowing, other accounts or transactions.

## Operating contract
Opening FY2026 operating units are scalar.opening_units. Series arrays run 2026 to 2030 in order. A/B/C stand for {d['driver_labels']}. {d['rule']} Billable units means the *revenue-equivalent* volume at full unit price (net of credits, including fees/minimums where relevant). Multiply it by that year's unit_price and the price_multiplier. Never round units for modelling.

Cash COGS is cogs_pct of sales; operating expenses are opex_fixed excluding D&A. Capex equals capex_pct of sales, capitalized in full. D&A uses dep_rate on opening net PP&E plus half current capex. Cap principal repayments at opening debt; interest uses average opening/closing debt at debt_cost. Tax on positive EBT only, no tax benefit or carryforward. Unlevered tax is on positive EBIT. Receivables use sales and dso plus dso_shift; inventory and payables use cash COGS and dio/dpo, on a 365-day basis. NWC = AR + inventory less AP. Equity accumulates net income, and cash accumulates the three cash flows. Operating cash flow is after interest and tax. Show COGS, opex, D&A, tax, interest, capex and principal as positive expenses/outlays; investing/financing cash flows use cash signs. Change in NWC is closing less opening.

## Valuation
CAPM cost of equity: risk_free + beta times erp. WACC uses target debt_weight and statutory tax shield on debt_cost. Discount each forecast FCFF using {d['timing']} timing (0.5–4.5 for midyear; 1–5 for year-end). Terminal method: {d['terminal']}. Perpetuity uses 2030 FCFF grown one year at g; exit uses 2030 EBITDA times exit_multiple. Discount terminal value five years. If finite_life and FY2030 closing reserves are zero, use zero terminal value. Add FY2025 unrestricted cash and associates at fair value, subtract FY2025 bank debt, minority interests at fair value and the convertible face. If this equity divided by pre-conversion TSM shares exceeds conv_price, restore the face and issue conv_face / conv_price shares. Test each EV independently.

## Delivery contract
{SCENARIO_RULE}

Inputs!B4:B6 must be editable numeric values stored in the exact underlying units below (display formatting is optional), and downstream formulas must respond dynamically to edits:
- Inputs!B4 (`price_multiplier`): dimensionless decimal multiplier (e.g., `1.0`).
- Inputs!B5 (`dso_shift`): additive shift in calendar days (e.g., `0.0`).
- Inputs!B6 (`risk_free`): annual decimal fraction (e.g., 320 bp MUST be stored as `0.032`, not `320` or `3.2`; display as `3.20%` is optional).
Other inputs and helper tabs may be laid out freely.

In DCF!D4 enter "Sensitivity (EUR/sh)". In D5:D9 link to B4 at offsets −1, −0.5, 0, +0.5 and +1 percentage points.
In E4:I4 link to the assigned terminal input at the same percentage-point offsets for growth or −1, −0.5, 0, +0.5 and +1 turns for the exit multiple.
Each cell in E5:I9 must explicitly discount the five annual FCFFs at its row WACC using the signed timing, discount its column's terminal value five years subject to the reserve-exhaustion policy, and apply the complete equity bridge and conversion test to that cell's EV. Use live Excel formulas throughout the table. G7 must equal B9. Reference business assumptions from input cells.

Formula scope: every required computed forecast cell in Statements!C4:G33 EXCEPT row 8 (exogenous Cash operating expense, which may either link to a budget sheet or hold the numeric EUR millions budget value), plus every required output in DCF!B4:B9 and B12:B16, MUST be a live Excel formula referencing upstream computation cells (hardcoded numbers, constant-only formulas such as `=1.13`, or bare links to hardcoded helper cells are rejected).

Statements!B3:G3 must be the numeric years 2025–2030. Row numbers below denote outputs in that sheet. In B (actuals) only rows {', '.join(map(str, HIST))} are required. C:G require every row. Each row name below is also the requested metric definition. Balance-sheet assets are cash + receivables + inventory + net PP&E, liabilities and equity are AP + debt + equity.

{chr(10).join(f'- {n}: {v}' for n, v in ROWS.items())}

DCF sheet outputs (rates such as WACC in B4 must evaluate to annual decimal fractions, e.g., `0.0827` for 8.27%):
{chr(10).join(f'- B{n}: {v}' for n, v in VAL.items())}

Numeric tolerance: greater of EUR million (or native-unit) absolute 0.000001 and 0.0001% relative. The four pillars cover financial statements and FCFF (40%), valuation including the sensitivity matrix (25%), reconciliation and controls (15%), and independent shocks plus scenario performance (20%). Formula liveness, filing provenance and inherited model preservation also affect the score.
"""


def revised_case_passes(d):
    bear, base, bull = [calculate(d, {"scenario": n}, phase=3) for n in (1, 2, 3)]
    for case in (bear, base):
        dc, st = case["DCF"], case["Statements"]
        if min(dc[k] for k in ("B9", "B20", "B22", "B23")) <= 0:
            return False
        if not d["finite_life"] and not 0.40 <= dc["B19"] / dc["B20"] <= 0.88:
            return False
        if min(st[c+"22"] for c in "CDEFG") < 0 or min(st[c+"19"] for c in "CDEFG") <= 0:
            return False
    return all(bear["DCF"][k] < base["DCF"][k] < bull["DCF"][k] for k in ("B7", "B20"))


def calibrate_strike(d):
    """Find one cent-denominated strike separated from all signed case values."""
    s = d["scalar"]
    prices = [[], [], []]
    # Phase 3 retains Phase 2's primary valuation.
    for phase in (1, 2):
        for scenario, bucket in enumerate(prices, 1):
            result = calculate(d, {"scenario": scenario}, phase)
            st = result["Statements"]
            debt_equity = (result["DCF"]["B7"] + st["B22"] - s["restricted_cash"]
                           + s["associates_fv"] - st["B20"] - s["minority_fv"] - s["conv_face"])
            bucket.append(debt_equity / s["shares"])
    bear, base, bull = prices
    low, high = max(bear), min(bull)
    midpoint = (low + high) / 2
    boundaries = sorted([low, *(v for v in base if low < v < high), high])
    candidates = [round(midpoint, 2)] + [round((a + b) / 2, 2) for a, b in zip(boundaries, boundaries[1:])]
    for strike in sorted(candidates, key=lambda k: abs(k-midpoint)):
        if (0 < strike and low < strike < high and
                all(abs(v-strike) >= 1.5 for group in prices for v in group)):
            s["conv_price"] = strike
            return True
    return False


def build(out, seed, waves=6):
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    for wave in range(waves):
        wave_seed = seed + wave * 100003
        offset = 10 * wave
        for k, (slug, *_) in enumerate(CASES):
            sd = wave_seed + 1009 * k
            for attempt in range(600):
                cand_seed = sd + attempt * 104729
                d = generate(k, cand_seed, wave=wave)
                if not calibrate_strike(d):
                    continue
                baseline = calculate(d)
                bear = calculate(d, {"scenario": 1})
                bull = calculate(d, {"scenario": 3})
                w = baseline["DCF"]["B4"]
                ev = baseline["DCF"]["B7"]
                pvt = baseline["DCF"]["B6"]
                ebitda25 = baseline["Statements"]["B10"] + baseline["Statements"]["B9"]
                pv_share = pvt / ev if ev > 0 else 0.0
                ev_mult = ev / ebitda25 if ebitda25 > 0 else 0.0
                if (
                    w - d["scalar"]["g"] >= 0.03
                    and min(baseline["Sensitivity"].values()) > 0
                    and bear["DCF"]["B7"] < ev < bull["DCF"]["B7"]
                    and bear["DCF"]["B9"] > 0
                    and min(bear["Statements"][c + "22"] for c in "CDEFG") >= 0
                    and min(d["series"]["dso"]) + d["scalar"]["bull_dso_delta"] > 5
                    and (d["finite_life"] or baseline["DCF"]["B5"] > 0)
                    and baseline["DCF"]["B9"] > 0
                    and min(baseline["Statements"][c + "22"] for c in "CDEFG") >= 0
                    and min(baseline["Statements"][c + "19"] for c in "CDEFG") > 0
                    and (d["finite_life"] or 0.50 <= pv_share <= 0.85)
                    and ((2.5 <= ev_mult <= 18.0) if d["finite_life"] else (4.5 <= ev_mult <= 22.0))
                    and branches_covered(d)
                    and revised_case_passes(d)
                ):
                    break
            else:
                raise ValueError(f"No valid going-concern/branch-covered case for {slug}, wave={wave}, seed={seed}")

            task = out / f"dcf-{offset + k + 1:02}-{slug}"
            for sub in ("environment/data", "solution", "tests"):
                (task / sub).mkdir(parents=True, exist_ok=True)
            save(task / "environment/data/case.json", d)
            (task / "instruction.md").write_text(instruction(d))
            (task / "task.toml").write_text(
                f'''schema_version = "1.4"
artifacts = ["/work/output.xlsx", "/work/deliverables/phase1_initial.xlsx", "/work/deliverables/phase2_revised.xlsx", "/work/deliverables/phase3_final.xlsx", "/work/deliverables/phase1_ic_memo.md", "/work/deliverables/phase2_ic_memo.md", "/work/deliverables/phase3_ic_memo.md"]
[task]
name = "dcfeval/{task.name}"
description = "From-blank integrated 3-statement forecast and FCFF valuation: {slug} (wave {wave + 1})"
[agent]
timeout_sec = 1800
user = "analyst"
[environment]
build_timeout_sec = 1200
cpus = 1
memory_mb = 1536
storage_mb = 4096
network_mode = "no-network"
workdir = "/work"
[verifier]
timeout_sec = 300
environment_mode = "separate"
[verifier.environment]
build_timeout_sec = 1200
cpus = 1
memory_mb = 1536
network_mode = "no-network"
workdir = "/tests"
'''
            )
            (task / "environment/Dockerfile").write_text(INLINE_DOCKERFILE)
            (task / "solution/solve.sh").write_text(
                "#!/bin/sh\nset -eu\n"
                "for file in /solution/phase[123]_*.xlsx; do\n"
                "  phase=${file#/solution/phase}; phase=${phase%%_*}\n"
                '  cp "/solution/phase${phase}_ic_memo.md" /work/ic_memo.md\n'
                "  cp \"$file\" /work/model.xlsx\n  dcf_gate submit \"$phase\" /work/model.xlsx\ndone\n")
            (task / "tests/test.sh").write_text(
                "#!/bin/sh\nset -eu\npython3 /tests/grade.py /work/deliverables /tests/answers.json /logs/verifier/details.json\n"
            )
            for f in ("solution/solve.sh", "tests/test.sh"):
                (task / f).chmod(0o755)
            shutil.copyfile(HERE / "grade.py", task / "tests/grade.py")

            rng = random.Random(cand_seed + 18019)
            s = d["scalar"]
            keys = ["price_multiplier", "dso_shift", "risk_free"]
            vs = [
                round(rng.uniform(0.80, 0.94), 6),
                s["dso_shift"] + rng.randint(6, 15),
                round(s["risk_free"] + rng.uniform(0.006, 0.015), 6),
            ]
            phases = {}
            for phase in (1, 2, 3):
                spec = dict(base=calculate(d, phase=phase), finite_life=d["finite_life"], controls=dict(zip(("B4", "B5", "B6"), map(s.get, keys))),
                            scalar=s, terminal=d["terminal"], scenarios={}, shocks={})
                spec["controls"]["B3"] = s["scenario"]
                if phase >= 2:
                    spec["phase2_params"] = d["phase2"]
                for scenario, value in (("bear", 1), ("bull", 3)):
                    spec["scenarios"][scenario] = dict(changes={"B3": value},
                        expected=calculate(d, {"scenario": value}, phase))
                for i, (key, new, kind) in enumerate(zip(keys, vs, ("operations", "collection", "discount"))):
                    spec["shocks"][kind] = dict(changes={f"B{i + 4}": new}, expected=calculate(d, {key: new}, phase))
                phases[f"phase{phase}"] = spec
            save(task / "tests/answers.json", dict(schema="v3-long-horizon", phases=phases, **phases["phase3"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=HERE.parent / "DCFEvalStructured")
    p.add_argument("--seed", type=int, default=2026)
    p.add_argument("--waves", type=int, default=6, help="Number of ten-case waves")
    a = p.parse_args()
    build(a.out, a.seed, waves=a.waves)
