"""
Simulated train log: freight trains handed over from Kazakhstan (KTZ) to China
at the Dostyk and Altynkol rail crossings, 1 Jul 2025 - 30 Jun 2026.
Anchored on public figures (see data_note.pdf). Adds realistic dirt -> data_raw.csv.
Run: python generate_data.py   (seed 7, same file every time)
"""
import numpy as np, pandas as pd
SEED = 7
rng = np.random.default_rng(SEED)
days = pd.date_range("2025-07-01", "2026-06-30", freq="D")

def season(d):                       # grain export season pushes demand up
    if d.month in (9, 10, 11, 12): return 1.12
    if d.month in (1, 2, 3): return 0.92
    return 1.0

def grain_share(d):
    return 0.38 if d.month in (9, 10, 11, 12, 1) else 0.16

CAP_START = pd.Timestamp("2025-10-28")   # KTZ: max 3 grain container trains/day to China
CAP_END   = pd.Timestamp("2026-01-31")

def capacity(crossing, d):
    """Trains per day the Chinese side accepts (KTZ press release, Oct 2025: 14 -> 10, some days 6)."""
    if crossing == "Altynkol":
        if pd.Timestamp("2025-10-01") <= d <= pd.Timestamp("2025-12-20"):
            return int(rng.choice([6, 8, 10, 10, 10, 10, 10, 10, 11, 11]))
        if pd.Timestamp("2025-12-21") <= d <= pd.Timestamp("2026-01-31"):
            return int(rng.choice([11, 12, 12, 13]))
        return int(rng.choice([13, 14, 14, 14, 15]))
    else:  # Dostyk
        if pd.Timestamp("2025-10-01") <= d <= pd.Timestamp("2025-12-20"):
            return int(rng.choice([7, 8, 8, 8]))
        return int(rng.choice([8, 8, 9]))

def lab_hold_hours(d):
    """Extra hold for Chinese grain inspection: 5-10 days with lab tests in Urumqi/Beijing (Oct 2025)."""
    if pd.Timestamp("2025-10-01") <= d <= pd.Timestamp("2026-01-31"):
        return rng.uniform(5, 10) * 24
    if d < pd.Timestamp("2025-10-01"):
        return rng.uniform(1, 2) * 24
    return rng.uniform(1.5, 3.5) * 24

base_demand = {"Altynkol": 10.3, "Dostyk": 6.2}
regions_grain = (["Kostanay", "Akmola", "North Kazakhstan", "Pavlodar", "East Kazakhstan"], [0.3, 0.3, 0.25, 0.08, 0.07])
regions_other = (["Karaganda", "Pavlodar", "East Kazakhstan", "Aktobe", "Almaty", "Transit (Russia/Europe)"], [0.22, 0.15, 0.15, 0.08, 0.1, 0.3])
other_cargo = (["metals", "ores and concentrates", "oilseeds", "chemicals", "transit containers", "other"], [0.22, 0.2, 0.1, 0.08, 0.3, 0.1])

trains = []
tid = 0
for d in days:
    for cr in ("Altynkol", "Dostyk"):
        n = rng.poisson(base_demand[cr] * season(d))
        grain_today = 0
        for _ in range(n):
            is_grain = rng.random() < grain_share(d)
            if is_grain and cr == "Altynkol" and CAP_START <= d <= CAP_END:
                if grain_today >= 3:              # held at origin by the KTZ cap, never reaches the border
                    continue
                grain_today += 1
            tid += 1
            if is_grain:
                cargo = "grain"; reg = rng.choice(regions_grain[0], p=regions_grain[1]); flow = "export"
            else:
                cargo = rng.choice(other_cargo[0], p=other_cargo[1])
                reg = rng.choice(regions_other[0], p=regions_other[1]) if cargo != "transit containers" else "Transit (Russia/Europe)"
                flow = "transit" if reg.startswith("Transit") else "export"
            wagons = int(np.clip(rng.normal(57 if cargo != "transit containers" else 55, 4), 40, 71))
            t_per_wagon = {"grain": 64, "metals": 62, "ores and concentrates": 66, "oilseeds": 58,
                           "chemicals": 55, "transit containers": 28, "other": 45}[cargo]
            tonnes = round(wagons * t_per_wagon * rng.normal(1, 0.05), 1)
            arr = d + pd.Timedelta(hours=float(rng.uniform(0, 24)))
            ready = arr + pd.Timedelta(hours=float(lab_hold_hours(d) if is_grain else rng.uniform(1, 6)))
            trains.append(dict(train_id=f"T{tid:05d}", crossing=cr, cargo_type=cargo, flow=flow, origin_region=reg,
                               wagons=wagons, net_tonnes=tonnes, arrival_border=arr, ready=ready,
                               lab_inspection=int(is_grain)))
df = pd.DataFrame(trains)

# daily FIFO handover limited by Chinese acceptance capacity
df["handover"] = pd.NaT
cap_log = {}
for cr in ("Altynkol", "Dostyk"):
    sub = df[df.crossing == cr].sort_values("ready")
    queue = list(sub.index)
    pos = 0
    pending = []
    for d in pd.date_range("2025-07-01", "2026-06-30", freq="D"):
        cap = capacity(cr, d); cap_log[(cr, d)] = cap
        day_end = d + pd.Timedelta(days=1)
        while pos < len(queue) and df.at[queue[pos], "ready"] < day_end:
            pending.append(queue[pos]); pos += 1
        pending.sort(key=lambda i: df.at[i, "ready"])
        slots = np.sort(rng.uniform(0, 24, cap))
        taken = 0
        for s in slots:
            t = d + pd.Timedelta(hours=float(s))
            cand = [i for i in pending[:5] if df.at[i, "ready"] <= t]
            if cand:
                i = cand[0]; df.at[i, "handover"] = t; pending.remove(i); taken += 1
df["china_acceptance_trains_day"] = [cap_log[(c, d.normalize())] for c, d in zip(df.crossing, df.arrival_border)]
df["grain_cap_active"] = ((df.arrival_border >= CAP_START) & (df.arrival_border <= CAP_END + pd.Timedelta(days=1))).astype(int)
# queue on arrival: trains of the same crossing already waiting
df = df.sort_values("arrival_border").reset_index(drop=True)
q = []
for cr in ("Altynkol", "Dostyk"):
    s = df[df.crossing == cr]
    arr = s.arrival_border.values; ho = s.handover.fillna(pd.Timestamp("2099-01-01")).values
    ho_sorted = np.sort(ho)
    for idx, a in zip(s.index, arr):
        arrived_before = np.searchsorted(np.sort(arr), a)
        left_before = np.searchsorted(ho_sorted, a)
        q.append((idx, arrived_before - left_before))
for idx, v in q: df.at[idx, "queue_trains_on_arrival"] = v
df["queue_trains_on_arrival"] = df["queue_trains_on_arrival"].astype(int)
df = df.drop(columns="ready")
clean_truth = df.copy()

# ---- dirt ----
raw = df.copy().astype(object); N = len(raw)
pick = lambda f: rng.choice(N, int(N * f), replace=False)
raw["arrival_border"] = [t.strftime("%Y-%m-%d %H:%M") for t in df.arrival_border]
i = pick(0.12); raw.loc[i, "arrival_border"] = [df.arrival_border[k].strftime("%d.%m.%Y %H:%M") for k in i]
raw["handover"] = [t.strftime("%Y-%m-%d %H:%M") if pd.notna(t) else "" for t in df.handover]
raw["handover_tz"] = "UTC+5"
i = [k for k in pick(0.25) if pd.notna(df.handover[k])]       # recorded by the Chinese side in Beijing time
raw.loc[i, "handover"] = [(df.handover[k] + pd.Timedelta(hours=3)).strftime("%Y/%m/%d %H:%M") for k in i]
raw.loc[i, "handover_tz"] = "UTC+8"
alias = {"crossing": {"Altynkol": ["Алтынколь", "ALTYNKOL", "Altynkol-Khorgos", "Altynkol "], "Dostyk": ["Достык", "DOSTYK", "Dostyk-Alashankou"]},
         "cargo_type": {"grain": ["зерно", "Grain", "пшеница", "wheat"], "metals": ["металлы", "Metals", "ferrous metals"],
                        "ores and concentrates": ["руда", "ore", "concentrate"], "oilseeds": ["масличные", "Oilseeds"],
                        "chemicals": ["химия", "Chemicals"], "transit containers": ["контейнеры транзит", "Transit containers", "TEU transit"],
                        "other": ["прочие", "Other"]},
         "flow": {"export": ["экспорт", "EXPORT"], "transit": ["транзит", "TRANSIT"]}}
for col, m in alias.items():
    i = pick(0.15); raw.loc[i, col] = [rng.choice(m[v]) if v in m else v for v in raw.loc[i, col]]
i = pick(0.06); raw.loc[i, "wagons"] = [f"{v} ваг." for v in df.wagons[i]]
i = pick(0.04); raw.loc[i, "net_tonnes"] = [round(v * 1000) for v in df.net_tonnes[i]]   # kg instead of tonnes
for col, f in [("origin_region", 0.02), ("wagons", 0.01)]:
    i = pick(f); raw.loc[i, col] = rng.choice(["", "н/д", "N/A", "-"], len(i))
i = [k for k in pick(0.0015) if pd.notna(df.handover[k])]; raw.loc[i, "handover"] = [df.handover[k].strftime("2052-%m-%d %H:%M") for k in i]
i = pick(0.0008); raw.loc[i, "wagons"] = 570
dup = raw.loc[rng.choice(N, 120, replace=False)]
raw = pd.concat([raw, dup]).sample(frac=1, random_state=SEED).reset_index(drop=True)
raw.to_csv("data_raw.csv", index=False)
print("data_raw.csv", raw.shape)
if __name__ == "__main__" and False:
    clean_truth.to_pickle("truth.pkl")
