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


def instruction(d):
    return f"""# {d['title']} | CFO valuation assignment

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

Statements!B3:G3 must be the numeric years 2025–2030. Row numbers below denote outputs in that sheet. In B (actuals) only rows {', '.join(map(str, HIST))} are required. C:G require every row. Each row name below is also the requested metric definition. Balance-sheet assets include total cash, receivables, inventory and net PP&E. Funding includes AP, term debt, the drawn revolver and book equity.

{chr(10).join(f'- {n}: {v}' for n, v in ROWS.items())}

DCF sheet outputs (rates such as WACC in B4 must evaluate to annual decimal fractions, e.g., `0.0827` for 8.27%):
{chr(10).join(f'- B{n}: {v}' for n, v in VAL.items())}

Numeric tolerance: greater of EUR million (or native-unit) absolute 0.000001 and 0.0001% relative. The four pillars cover financial statements and FCFF (40%), valuation including the sensitivity matrix (25%), reconciliation and controls (15%), and independent shocks plus scenario performance (20%). Formula liveness, filing provenance and workbook preservation also affect the score.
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


def calibrate_financing(d):
    s = d["scalar"]
    initial = calculate(d)["Statements"]
    # Some vintages retain a residual at expiry; others are exhausted during year three.
    years = 3 if s["nol_expiry_fy"] == 2028 else 2
    cap = s["nol_cap_pct"]
    s["nol_open"] = round(cap * sum(max(0, initial[c+"10"]) for c in "CDE"[:years])
                          + cap * (1.65 if years == 3 else .35) * max(0, initial["E10"]), 2)
    initial = calculate(d)["Statements"]
    floor = s["min_cash"] + s["restricted_cash"]
    d["phase2"]["capex_add_fy26"] = round(max(8., initial["C22"] - floor + .18 * s["rev_limit"]), 1)


def financing_passes(d):
    s = d["scalar"]
    draw_and_sweep = False
    for phase in (1, 2):
        for scenario in (1, 2, 3):
            st = calculate(d, {"scenario": scenario}, phase)["Statements"]
            for c in "CDEFG":
                if st[c+"22"] + 1e-9 < s["restricted_cash"] + s["min_cash"] or st[c+"34"] > s["rev_limit"] + 1e-9:
                    return False
            if (phase, scenario) in ((1, 1), (2, 2)):
                draw_and_sweep |= any(st[c+"34"] > .5 and any(st[later+"35"] < -.1 for later in "CDEFG"[i+1:])
                                      for i, c in enumerate("CDEFG"))
            if (phase, scenario) == (1, 2):
                for bal, tax in ((36, 12), (37, 30)):
                    incomes = [st[c+"10"] - (st[c+"11"] if bal == 36 else 0) for c in "CDEFG"]
                    uses = [max(0, inc) - st[c+str(tax)] / s["tax_rate"] for c, inc in zip("CDEFG", incomes)]
                    if not 2 <= sum(u > 1e-8 for u in uses) <= 3 or not any(
                        u > 1e-8 and st[p+str(bal)] > s["nol_cap_pct"] * inc + 1e-8
                        for p, u, inc in zip("BCDEF", uses, incomes)):
                        return False
                if not any(abs(st[c+"36"] - st[c+"37"]) > 1e-8 for c in "CDEFG"):
                    return False
    return draw_and_sweep


def build(out, seed, waves=3):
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
                calibrate_financing(d)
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
                    and financing_passes(d)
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
            save(task / "tests/answers.json", dict(schema="v4-long-horizon", phases=phases, **phases["phase3"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=HERE.parent / "DCFEvalStructured")
    p.add_argument("--seed", type=int, default=2026)
    p.add_argument("--waves", type=int, default=3, help="Number of ten-case waves")
    a = p.parse_args()
    build(a.out, a.seed, waves=a.waves)
