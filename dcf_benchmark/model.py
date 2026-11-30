"""Deterministic numeric oracle for DCFEval. All amounts are EUR millions unless noted."""
from collections import defaultdict
from decimal import Decimal
import random

CASES = [
    (
        "saas",
        "订阅软件：流失、新签与平均计费",
        "subscribers",
        "new logos",
        "churn",
        "upsell",
        (0.21, 0.12, 0.07),
        "Opening subscribers lose B; add A at midyear. Activity is mean opening/closing subscribers times (1+C) expansion.",
    ),
    (
        "foundry",
        "晶圆代工：良率与产能上限",
        "capacity",
        "new capacity",
        "demand",
        "yield",
        (0.13, 1.38, 0.92),
        "Capacity adds A at year start. Process the lesser of closing capacity and B demand; C is good-output yield.",
    ),
    (
        "orders",
        "装备制造：在手订单与分期履约",
        "backlog",
        "bookings",
        "conversion",
        "same-year delivery",
        (0.87, 0.61, 0.22),
        "Fulfil B of opening backlog and C of new bookings A. Recognise fulfilled orders; carry both unfulfilled portions forward.",
    ),
    (
        "storage",
        "仓储：退租、可用库位与入住时点",
        "leased slots",
        "new demand",
        "attrition",
        "max slots",
        (0.20, 0.16, 1.03),
        "Opening slots suffer B attrition at year start. Admit at most A new leases up to C total capacity. Surviving slots earn a full year; new leases earn half.",
    ),
    (
        "fleet",
        "设备租赁：退役、投放与利用率",
        "fleet",
        "new units",
        "retirement",
        "utilization",
        (0.14, 0.08, 0.82),
        "Retire B of opening fleet at year start. Deliver A at midyear. Closing fleet includes deliveries; charge for surviving fleet plus half deliveries, at C utilization.",
    ),
    (
        "license",
        "许可合同：续签、签约费与持续费",
        "licenses",
        "new licenses",
        "renewal rate",
        "upfront multiple",
        (0.255, 0.82, 0.45),
        "Renew B of opening licenses and sign A at midyear. Recognise full-year service revenue on renewed licenses and half-year service revenue on new additions; in addition, each new addition pays an immediate upfront license fee equal to C times the full annual unit rate, recognised in full as revenue in the year signed.",
    ),
    (
        "mine",
        "矿业：储量、开采上限与回收率",
        "reserves",
        "discoveries",
        "extraction cap",
        "recovery",
        (0.24, 0.48, 0.87),
        "Discover A before extraction. Extract the lesser of B and opening reserves plus discoveries. Close reserves net of extraction. Sell C of extracted units.",
    ),
    (
        "retail",
        "连锁零售：关店与新店爬坡",
        "stores",
        "openings",
        "closure rate",
        "new-store productivity",
        (0.16, 0.09, 0.40),
        "Close fraction B of opening stores at year start. Open A new stores; each new store earns fraction C of a mature store's annual sales in its first year. All surviving opening stores are mature.",
    ),
    (
        "royalty",
        "特许权：分档计费与最低保底",
        "installed units",
        "new placements",
        "threshold",
        "excess-rate multiple",
        (0.13, 0.88, 0.46),
        "Add A placements at year start. First B closing units earn full unit rate, excess earns C of rate. Minimum annual bill equals 0.90 times opening units at full rate; take higher bill.",
    ),
    (
        "returns",
        "售后服务：保修期、返修结算与新单",
        "covered units",
        "new covers",
        "expiry rate",
        "claim incidence",
        (0.165, 0.14, 0.17),
        "Expire B of opening covers; sell A new annual covers. Service revenue uses surviving opening covers plus half additions. Deduct expected credits equal to C times opening covers times 40% of unit rate.",
    ),
]

ROWS = dict(
    enumerate(
        (
            "Closing operating units",
            "Revenue-equivalent billable units",
            "Revenue",
            "Cash COGS",
            "Cash operating expense",
            "Depreciation",
            "EBIT",
            "Interest",
            "Income tax",
            "Net income",
            "Receivables",
            "Inventory",
            "Payables",
            "Net working capital",
            "Capital expenditure",
            "Net PP&E",
            "Term debt",
            "Principal repaid",
            "Cash",
            "Book equity",
            "Assets",
            "Liabilities and equity",
            "Operating cash flow",
            "Investing cash flow",
            "Financing cash flow",
            "Change in cash",
            "Unlevered cash tax",
            "Change in NWC",
            "FCFF",
            "PV of FCFF",
            "Revolving credit facility",
            "Revolver draw / (repayment)",
            "Levered NOL closing balance",
            "Unlevered NOL closing balance",
        ),
        4,
    )
)

VAL = dict(
    enumerate(
        (
            "WACC",
            "Terminal value at FY2030 end",
            "PV of terminal value",
            "Enterprise value",
            "Equity value",
            "Value per diluted share",
        ),
        4,
    )
)

HIST = [4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 19, 20, 22, 23, 24, 25, 34, 36, 37]
VALUED = [4, 5, 6, 7, 8, 9]

# Indices of drivers (A, B, C) expressed in operating-unit scale (proportional to opening_units)
UNIT_SCALED_DRIVERS = {
    "saas": ("A",),
    "foundry": ("A", "B"),
    "orders": ("A",),
    "storage": ("A", "C"),
    "fleet": ("A",),
    "license": ("A",),
    "mine": ("A", "B"),
    "retail": ("A",),
    "royalty": ("A", "B"),
    "returns": ("A",),
}


COMPANY_NAMES = [
    [
        "SpruceCollab (云杉协作)",
        "Elmbridge Semi (榆桥微芯)",
        "Starport Machinery (星浦机床)",
        "Ninggang ColdChain (宁港冷仓)",
        "RiverRidge Fleet (川岭器租)",
        "ClearRiver CAD (晴川图软)",
        "StoneCourt Copper (石庭铜业)",
        "Platform Books (月台书铺)",
        "SeaChord Audio (海弦音频)",
        "SwiftBoat Care (凌舟维保)",
    ],
    [
        "BambooCloud Ops (竹序算务)",
        "HarborCreek Fab (泊川晶圆)",
        "Langstone Pumps (朗石泵业)",
        "ReedBay Thermal (芦湾恒温)",
        "Greenfield Equip (青浦工装)",
        "Shoreline Design (岸禾设计)",
        "RidgeSpring Zinc (岭泉锌业)",
        "EastIsle Home (东屿家居)",
        "SpringStone Media (泉石影像)",
        "SilverDock Service (银栈售服)",
    ],
    ["WillowDesk", "Amber Wafer", "Beacon Pressworks", "Juniper Storespace", "Cedar Hoist",
     "Larch Drafting", "Alder Basin Metals", "Oriole Market", "Cove Music", "Mica Service"],
    ["Fern Ledger", "Cairn Silicon", "Fieldgate Turbines", "Winter Quay Storage", "Tern Lift",
     "Elm Arc Design", "High Tarn Nickel", "Saffron Lane", "Bluejay Rights", "Avon Aftercare"],
    ["Birchline Systems", "Granite Bay Fab", "Foxmere Engines", "Pine Lock Logistics", "Hearth Crane",
     "Rowan Studio", "Flint Vale Tin", "Kestrel Books", "Riverbend Licensing", "Lynx Warranty"],
    ["Copperleaf Cloud", "Delta Grove Semi", "Firth Machine", "Polar Creek Depot", "Osprey Rental",
     "Tamarind CAD", "Silver Fell Ore", "Aster Row", "Heron Sound", "Hazel Field Service"],
]


def company_name(k, wave):
    if wave < len(COMPANY_NAMES):
        return COMPANY_NAMES[wave][k]
    return f"NovaCorp-W{wave + 1:02d}-{k + 1:02d}"


def generate(k, seed, wave=0):
    r = random.Random(seed)
    slug, title, unit, aa, bb, cc, driver_ratios, rule = CASES[k]
    cname = company_name(k, wave)

    opening_units = r.randrange(860, 1240)
    unit_scaled = set(UNIT_SCALED_DRIVERS[slug])

    def arr(base, spread=0.14):
        return [round(base * r.uniform(1.0 - spread, 1.0 + spread), 6) for _ in range(5)]

    inp = {}
    for key, ratio in zip("ABC", driver_ratios):
        base_val = opening_units * ratio if key in unit_scaled else ratio
        spread = 0.18 if (slug == "foundry" and key == "B") else 0.14
        if key not in unit_scaled and ratio >= 0.80:
            # Keep rate/yield ratios <= 0.98
            inp[key] = [round(min(0.98, max(0.05, base_val * r.uniform(0.90, 1.07))), 6) for _ in range(5)]
        else:
            inp[key] = arr(base_val, spread=spread)

    finite_life = slug == "mine" and wave % 2 == 0
    if slug == "mine":
        reserves = opening_units
        for t in range(5):
            available = reserves + inp["A"][t]
            if finite_life:
                # Keep saleable ore for the remaining years, then exhaust in FY2030.
                cap = available * (1.10 if t == 4 else 1 / (5 - t) + 0.10)
            elif t == 3:
                cap = available * 1.05
            elif t == 4:
                cap = available * 0.90
            else:
                cap = inp["B"][t]
            inp["B"][t] = round(cap, 6)
            reserves = max(0, available - inp["B"][t])
        rule += (" No economic reserve replacement exists beyond FY2030; mine operations terminate upon reserve exhaustion."
                 if finite_life else " Economic reserve replacement sustains post-FY2030 output; terminal FCFF includes its cost.")

    # Company-specific FY2025 historical scale and capital structure (distinct per task/seed)
    rev = round(r.uniform(95.0, 220.0), 1)
    cogs_ratio = r.uniform(0.39, 0.53)
    cogs = round(rev * cogs_ratio, 1)
    opex = round(rev * r.uniform(0.11, 0.18), 1)
    da = round(rev * r.uniform(0.05, 0.09), 1)
    interest = round(rev * r.uniform(0.010, 0.024), 1)
    tax_rate = round(r.uniform(0.19, 0.28), 4)
    ebt_h = max(4.0, rev - cogs - opex - da - interest)
    tax = round(ebt_h * (tax_rate - 0.048), 6)

    ar = round(rev * r.uniform(0.11, 0.18), 1)
    inv = round(cogs * r.uniform(0.12, 0.22), 1)
    ap = round(cogs * r.uniform(0.11, 0.20), 1)
    ppe = round(rev * r.uniform(0.45, 0.70), 1)
    debt = round(rev * r.uniform(0.14, 0.30), 1)
    cash = round(rev * r.uniform(0.10, 0.20), 1)
    equity = float(
        Decimal(str(ar))
        + Decimal(str(inv))
        + Decimal(str(ppe))
        + Decimal(str(cash))
        - Decimal(str(ap))
        - Decimal(str(debt))
    )

    # Scale forecast unit price coherently to Year-1 billable volume so FY25->FY26 revenue is realistic across all 10 mechanisms
    _, est_y1_billable = operating(slug, opening_units, inp["A"][0], inp["B"][0], inp["C"][0])
    base_unit_price = round((rev / max(1.0, est_y1_billable)) * r.uniform(0.96, 1.12), 6)
    base_dso = round(ar / rev * 365.0, 2)
    base_dio = round(inv / cogs * 365.0, 2)
    base_dpo = round(ap / cogs * 365.0, 2)

    inp.update(
        unit_price=arr(base_unit_price, 0.10),
        cogs_pct=arr(cogs_ratio, 0.09),
        opex_fixed=arr(opex * r.uniform(0.96, 1.08), 0.09),
        capex_pct=arr(r.uniform(0.055, 0.085), 0.10),
        dso=arr(base_dso, 0.10),
        dio=arr(base_dio, 0.10),
        dpo=arr(base_dpo, 0.10),
        repay=arr(debt * r.uniform(0.18, 0.26), 0.12),
    )

    draws = dict(
        price_multiplier=1.0,
        dso_shift=0.0,
        risk_free=round(r.uniform(0.025, 0.043), 4),
        beta=round(r.uniform(0.88, 1.38), 4),
        erp=round(r.uniform(0.048, 0.064), 4),
        debt_weight=round(r.uniform(0.18, 0.40), 4),
        debt_cost=round(r.uniform(0.044, 0.070), 4),
        tax_rate=tax_rate,
        g=round(r.uniform(0.016, 0.028), 4),
        exit_multiple=round(r.uniform(7.0, 10.6), 2),
        shares=round(r.uniform(3.0, 5.0) if finite_life else r.uniform(8.5, 18.0), 3),
        opening_units=opening_units,
        dep_rate=round(r.uniform(0.10, 0.15), 4),
    )

    raw = dict(
        revenue=rev,
        cogs=cogs,
        opex=opex,
        da=da,
        interest=interest,
        tax=tax,
        ar=ar,
        inv=inv,
        ap=ap,
        ppe=ppe,
        debt=debt,
        cash=cash,
    )

    currency = "USD" if (k + 1) % 2 == 0 else "GBP"
    avg = Decimal(str(round(r.uniform(1.04, 1.24), 4)))
    close = (avg * Decimal(str(r.uniform(1.025, 1.048)))).quantize(Decimal("0.0001"))
    inp["fx_fwd"] = [round(float(close) * r.uniform(.94, 1.06), 4) for _ in range(5)]
    # Native millions per unit. The annual forward quote remains a separate pricing input.
    inp["unit_price"] = [round(price * (float(avg) if currency == "USD" else 1 / float(avg)), 6)
                         for price in inp["unit_price"]]
    ledger = []
    for key, v in raw.items():
        vd = Decimal(str(v))
        quote = avg if key in ("revenue", "cogs", "opex", "da", "interest", "tax") else close
        south_eur = Decimal(str(round(v * r.uniform(.32, .68), 3)))
        if currency == "USD":
            native = south_eur * quote
        else:
            native = (south_eur / quote).quantize(Decimal("0.000001"))
            south_eur = native * quote
        north = vd - south_eur
        for site, local, eur in (("North", north, north), ("South", native, south_eur)):
            ledger.append(dict(site=site, account=key, native_thousands=float(local * 1000), amount=float(eur)))
    # A documented cross-subsidiary transfer creates equal and opposite closing
    # claims. Establish it independently of the local balance-sheet residuals.
    transfer = Decimal(str(round(equity * r.uniform(.005, .025), 3))) * 1000
    clearing_eur = transfer if currency == "USD" else transfer * close
    clearing_south = transfer * close if currency == "USD" else transfer
    clearing = {"North": -clearing_eur, "South": clearing_south}
    for site, due_to_group in clearing.items():
        accounts = {e["account"]: e for e in ledger if e["site"] == site}
        local = {k: Decimal(str(e["native_thousands"])) for k, e in accounts.items()}
        net_assets = sum(local[k] for k in ("ar", "inv", "ppe", "cash")) - local["ap"] - local["debt"]
        capital = net_assets - due_to_group
        factor = Decimal(1) if site == "North" else (1 / close if currency == "USD" else close)
        ledger.append(dict(site=site, account="equity", native_thousands=float(capital),
                           amount=float(capital * factor / 1000)))
    r.shuffle(ledger)
    draws.update(
        restricted_cash=round(cash * r.uniform(0.15, 0.30), 2),
        associates_fv=round(r.uniform(4, 14), 2),
        minority_fv=round(r.uniform(5, 18), 2),
        conv_face=round(r.uniform(16, 32), 1),
        conv_price=1.0,  # replaced by the screened strike before publication
        scenario=2,
        bear_price_delta=-r.randint(6, 9) / 100,
        bear_dso_delta=r.randint(4, 8),
        bull_price_delta=r.randint(6, 9) / 100,
        bull_dso_delta=-r.randint(3, 6),
    )

    draws["associates_book"] = round(draws["associates_fv"] * r.uniform(.60, .85), 2)
    draws["minority_book"] = round(draws["minority_fv"] * r.uniform(.65, .90), 2)
    draws.update(fx_fy25_avg=float(avg), fx_fy25_close=float(close),
                 nol_open=round(rev * .50, 2), nol_cap_pct=r.choice([.60, .70, .75]),
                 nol_expiry_fy=r.choice([2028, 2029]), rev_limit=round(r.uniform(40, 80), 1),
                 rev_spread=r.choice([.0125, .015]), rev_fee=r.choice([.0035, .005]),
                 min_cash=round((cash - draws["restricted_cash"]) * r.uniform(.85, .96), 2))
    return dict(
        interoffice_thousands={site: float(amount) for site, amount in clearing.items()},
        currency=currency,
        finite_life=finite_life,
        seed=seed,
        wave=wave,
        company=cname,
        slug=slug,
        title=f"{cname} | {title}",
        rule=rule,
        driver_labels=dict(zip("ABC", (aa, bb, cc))),
        unit=unit,
        series=inp,
        phase2=dict(dso_bump_fy27_28=r.randint(10, 18), capex_add_fy26=round(r.uniform(8, 18), 1)),
        scalar=draws,
        ledger=ledger,
        terminal=["perpetuity", "exit EBITDA"][(k + wave) % 2],
        timing=["midyear", "year-end"][(k // 2 + wave) % 2],
    )


def operating(slug, p, a, b, c):
    if slug == "saas":
        q = p * (1 - b) + a
        return q, (p + q) / 2 * (1 + c)
    if slug == "foundry":
        return p + a, min(p + a, b) * c
    if slug == "orders":
        v = p * b + a * c
        return p + a - v, v
    if slug == "storage":
        old = p * (1 - b)
        add = min(a, max(0, c - old))
        return old + add, old + add / 2
    if slug == "fleet":
        return p * (1 - b) + a, (p * (1 - b) + a / 2) * c
    if slug == "license":
        return p * b + a, p * b + a * (0.5 + c)
    if slug == "mine":
        v = min(p + a, b)
        return p + a - v, v * c
    if slug == "retail":
        return p * (1 - b) + a, p * (1 - b) + a * c
    if slug == "royalty":
        q = p + a
        return q, max(0.9 * p, min(q, b) + max(0, q - b) * c)
    if slug == "returns":
        return p * (1 - b) + a, p * (1 - b) + a / 2 - 0.4 * p * c
    raise ValueError(slug)


def branches_covered(d):
    """Verify nonlinear constraint cases hit both sides of MIN/MAX branches over FY2026-2030."""
    slug = d["slug"]
    series = d["series"]
    p = d["scalar"]["opening_units"]
    hits_a, hits_b = 0, 0
    for t in range(5):
        a, b, c = series["A"][t], series["B"][t], series["C"][t]
        if slug == "foundry":
            q = p + a
            hits_a += int(q < b)
            hits_b += int(q > b)
            p = q
        elif slug == "storage":
            old = p * (1 - b)
            cap_left = max(0, c - old)
            hits_a += int(a > cap_left)
            hits_b += int(a < cap_left)
            p = old + min(a, cap_left)
        elif slug == "mine":
            avail = p + a
            hits_a += int(avail > b)
            hits_b += int(avail < b)
            p = avail - min(avail, b)
        elif slug == "royalty":
            q = p + a
            tiered = min(q, b) + max(0, q - b) * c
            floor_bill = 0.9 * p
            hits_a += int(tiered > floor_bill and q > b)
            hits_b += int(floor_bill > tiered)
            p = q
        else:
            return True
    return hits_a >= 1 and hits_b >= 1


def calculate(d, override=None, phase=1):
    if phase not in (1, 2, 3):
        raise ValueError("phase must be 1, 2 or 3")
    s = d["scalar"] | (override or {})
    scenario = {1: "bear", 2: None, 3: "bull"}[s.get("scenario", 2)]
    price = s["price_multiplier"] + (s[scenario + "_price_delta"] if scenario else 0)
    shift = s["dso_shift"] + (s[scenario + "_dso_delta"] if scenario else 0)
    series = d["series"]
    h = defaultdict(float)
    for e in d["ledger"]:
        if "native_thousands" in e:
            amount = e["native_thousands"] / 1000
            if e["site"] == "South":
                flow = e["account"] in ("revenue", "cogs", "opex", "da", "interest", "tax")
                quote = s["fx_fy25_avg" if flow else "fx_fy25_close"]
                amount = amount / quote if d["currency"] == "USD" else amount * quote
        else:
            amount = e["amount"]
        h[e["account"]] += amount
    hrow = {
        4: s["opening_units"],
        **{
            i: h[n]
            for i, n in {
                6: "revenue",
                7: "cogs",
                8: "opex",
                9: "da",
                11: "interest",
                12: "tax",
                14: "ar",
                15: "inv",
                16: "ap",
                19: "ppe",
                20: "debt",
                22: "cash",
                23: "equity",
            }.items()
        },
    }
    deep = "nol_open" in s
    if deep:
        hrow.update({34: 0., 36: s["nol_open"], 37: s["nol_open"]})
    hrow[10] = hrow[6] - sum(hrow[i] for i in (7, 8, 9))
    hrow[13] = hrow[10] - hrow[11] - hrow[12]
    hrow[17] = hrow[14] + hrow[15] - hrow[16]
    hrow[24] = hrow[22] + hrow[14] + hrow[15] + hrow[19]
    hrow[25] = hrow[16] + hrow[20] + hrow[23]

    cols = [hrow]
    w = (s["risk_free"] + s["beta"] * s["erp"]) * (1 - s["debt_weight"]) + s["debt_cost"] * s["debt_weight"] * (
        1 - s["tax_rate"]
    )

    for t in range(5):
        p = cols[-1]
        i = {k: v[t] for k, v in series.items()}
        if phase >= 2 and t in (1, 2):
            i["dso"] += d["phase2"]["dso_bump_fy27_28"]
        x = {}
        x[4], x[5] = operating(d["slug"], p[4], i["A"], i["B"], i["C"])
        x[6] = x[5] * i["unit_price"] * price
        if deep:
            x[6] *= 1 / i["fx_fwd"] if d["currency"] == "USD" else i["fx_fwd"]
        x[7] = x[6] * i["cogs_pct"]
        x[8] = i["opex_fixed"]
        x[18] = x[6] * i["capex_pct"]
        if phase >= 2 and t == 0:
            x[18] += d["phase2"]["capex_add_fy26"]
        x[9] = (p[19] + x[18] / 2) * s["dep_rate"]
        x[10] = x[6] - x[7] - x[8] - x[9]
        x[21] = min(p[20], i["repay"])
        x[20] = p[20] - x[21]
        x[11] = (p[20] + x[20]) / 2 * s["debt_cost"]
        x[12] = max(0, x[10] - x[11]) * s["tax_rate"]
        x[30] = max(0, x[10]) * s["tax_rate"]
        if deep:
            x[11] = (p[20] * s["debt_cost"] + p[34] * (s["debt_cost"] + s["rev_spread"])
                     + (s["rev_limit"] - p[34]) * s["rev_fee"])
            for balance, tax, income in ((36, 12, x[10] - x[11]), (37, 30, x[10])):
                year = 2026 + t
                used = min(p[balance], s["nol_cap_pct"] * max(0, income)) if year <= s["nol_expiry_fy"] else 0
                x[tax] = (max(0, income) - used) * s["tax_rate"]
                x[balance] = p[balance] - used + max(0, -income) if year < s["nol_expiry_fy"] else 0.
        x[13] = x[10] - x[11] - x[12]
        x[14] = x[6] * (i["dso"] + shift) / 365
        x[15] = x[7] * i["dio"] / 365
        x[16] = x[7] * i["dpo"] / 365
        x[17] = x[14] + x[15] - x[16]
        x[31] = x[17] - p[17]
        x[19] = p[19] + x[18] - x[9]
        x[26] = x[13] + x[9] - x[31]
        x[27] = -x[18]
        x[28] = -x[21]
        if deep:
            surplus = p[22] + x[26] + x[27] - x[21] - s["restricted_cash"] - s["min_cash"]
            x[35] = min(s["rev_limit"] - p[34], -surplus) if surplus < 0 else -min(p[34], surplus)
            x[34] = p[34] + x[35]
            x[28] += x[35]
        x[29] = x[26] + x[27] + x[28]
        x[22] = p[22] + x[29]
        x[23] = p[23] + x[13]
        x[24] = x[22] + x[14] + x[15] + x[19]
        x[25] = x[16] + x[20] + x.get(34, 0) + x[23]
        x[32] = x[10] - x[30] + x[9] - x[18] - x[31]
        x[33] = x[32] / (1 + w) ** (t + 1 - (0.5 if d["timing"] == "midyear" else 0))
        cols.append(x)

    tv = x[32] * (1 + s["g"]) / (w - s["g"]) if d["terminal"] == "perpetuity" else (x[10] + x[9]) * s["exit_multiple"]
    exhausted = d.get("finite_life", False) and x[4] <= 0
    if exhausted:
        tv = 0.0
    pvt = tv / (1 + w) ** 5
    ev = pvt + sum(col[33] for col in cols[1:])

    def equity_bridge(enterprise):
        if "conv_face" not in s and "restricted_cash" not in s:
            # Earlier public canonical cases contain only cash, debt and TSM shares.
            equity = enterprise + h["cash"] - h["debt"]
            return equity, equity / s["shares"], 0.0
        pre = (enterprise + h["cash"] - s["restricted_cash"] + s["associates_fv"]
               - h["debt"] - s["minority_fv"] - s["conv_face"])
        converts = pre / s["shares"] > s["conv_price"]
        extra = s["conv_face"] / s["conv_price"] if converts else 0.0
        equity = pre + (s["conv_face"] if converts else 0)
        return equity, equity / (s["shares"] + extra), extra

    eq, per_share, extra = equity_bridge(ev)
    vals = [w, tv, pvt, ev, eq, per_share]
    dcf = dict(zip(("B" + str(r) for r in VAL), vals))
    if "conv_face" in s:
        dcf.update(B13=s["shares"] + extra, B16=extra)
    if phase == 3:
        alt = ((x[10] + x[9]) * s["exit_multiple"] if d["terminal"] == "perpetuity"
               else x[32] * (1 + s["g"]) / (w - s["g"]))
        if exhausted:
            alt = 0.0
        pv_alt = alt / (1 + w)**5
        ev_alt = sum(col[33] for col in cols[1:]) + pv_alt
        equity_alt, price_alt, _ = equity_bridge(ev_alt)
        dcf.update(B18=alt, B19=pv_alt, B20=ev_alt, B21=equity_alt, B22=price_alt,
                   B23=(price_alt + per_share) / 2, B24=(price_alt - per_share) / per_share if per_share else 0)
    sensitivity = {}
    growth = d["terminal"] == "perpetuity"
    for row, offset in enumerate(range(-2, 3), 5):
        rate = w + offset * 0.005
        pv = sum(col[32] / (1 + rate) ** (t - (0.5 if d["timing"] == "midyear" else 0))
                 for t, col in enumerate(cols[1:], 1))
        for col, step in zip("EFGHI", range(-2, 3)):
            param = s["g"] + step * 0.005 if growth else s["exit_multiple"] + step * 0.5
            terminal = x[32] * (1 + param) / (rate - param) if growth else (x[10] + x[9]) * param
            enterprise = pv + (0 if exhausted else terminal / (1 + rate)**5)
            sensitivity[f"{col}{row}"] = equity_bridge(enterprise)[1]

    assert s["g"] < w and all(abs(c[24] - c[25]) < 1e-8 for c in cols)
    return {
        "Statements": {f"{chr(66 + t)}{row}": v for t, c in enumerate(cols) for row, v in c.items()},
        "DCF": dcf,
        "Sensitivity": sensitivity,
    }
