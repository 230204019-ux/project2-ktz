# KTZ: export trains to China get stuck at the border handover

**Data Analytics (SDU) · Project 2, Task 2 · Lesbek Beibit · Group 07 N**

## Short answer

KTZ's own network is not what slows exports to China. The slow step is the **handover at the Dostyk and Altynkol junctions**, where the Chinese side decides how many trains it takes per day. In October 2025 Altynkol went from up to 14 accepted trains a day to 10 (some days 6), Chinese laboratory checks of grain took 5–10 days, and about 3,000 wagons piled up on the Kazakh side (KTZ press release).

Results on a simulated train log anchored on those facts (6,012 trains, Jul 2025 – Jun 2026):

| Hypothesis (H0) | Numbers | Verdict |
|---|---|---|
| 1. Grain and other trains wait equally long at the border | 123 h vs 14 h on average | H0 rejected (p < 0.001) |
| 2. At Altynkol, the share of trains waiting over 48 h is the same on low- and normal-acceptance days | 51% vs 13% | H0 rejected (p < 0.001) |
| 3. Other cargo waits the same before and after KTZ's 3-a-day grain cap | 18 h → 33 h | H0 rejected, but **opposite** to my guess |

**What KTZ should do:** move grain sampling and lab tests to the origin (before trains reach the border), dispatch only as many trains per day as China confirms for *all* cargo, and push the third crossing (Bakhty–Ayagoz, first stage end-2027). Full reasoning: [`memo.pdf`](memo.pdf).

## The memo in 6 lines

| | |
|---|---|
| **Problem** | Exports to China stall: ~3,000 wagons stuck on the Kazakh side in Oct 2025, grain shipments restricted |
| **Bottleneck** | Handover at Dostyk / Altynkol: China's daily acceptance fell from 14 to 10 trains (6 on some days) |
| **H1** | Grain trains wait much longer because each needs a Chinese lab check |
| **H0** | Average border waiting time is the same for grain and non-grain trains |
| **Result** | H0 rejected: grain 123 h vs other cargo 14 h on average (p < 0.001) |
| **Advice** | Pre-clear grain at origin; send only confirmed trains; build the third crossing |

## Files

| File | What it is |
|---|---|
| `memo.pdf` | 1-page memo for KTZ management |
| `data_note.pdf` | 1-page data note: sources, real vs simulated, bias check, limits |
| `data_raw.csv` | raw train log, messy on purpose (6,132 rows) |
| `data_clean.csv` | clean train log (6,012 rows × 16 columns) |
| `data_dictionary.csv` | meaning, type, unit, range and missing code of every column |
| `analysis.ipynb` | cleaning steps, checks against public facts, 3 hypothesis tests (outputs saved) |
| `generate_data.py` | the simulation that produced `data_raw.csv` (seed 7) |
| `fig_wagons_waiting.png` | chart used in the memo |

Reproduce:
```bash
pip install pandas numpy scipy matplotlib jupyter
python generate_data.py
jupyter nbconvert --to notebook --execute analysis.ipynb
```

## Hypotheses, fixed before testing

1. **H1:** grain trains wait longer at the border than other trains. **H0:** the average waiting time is the same. *Welch t-test, Mann–Whitney as a backup because waits are skewed.*
2. **H1:** trains get stuck on days China accepts fewer trains. **H0:** at Altynkol, the share of trains waiting more than 48 h is the same on days with fewer than 12 and with 12+ accepted trains. *Chi-square.*
3. **H1:** KTZ's cap of 3 grain container trains a day freed the junction for other cargo. **H0:** the average wait of non-grain trains at Altynkol is the same 4 weeks before and 4 weeks after the cap. *Welch t-test.*

Test 3 came out against my guess: waits for other cargo **rose** after the cap, because China kept accepting only ~10 trains a day. I report it as it is: limiting what we send cannot fix a constraint on the other side of the border.

## Data

Simulated, anchored on public figures: acceptance of up to 14 trains a day at Altynkol before October 2025, 10 (6 on some days) after; 5–10 days for grain lab checks; ~3,000 wagons waiting by 28 Oct 2025; the 3-a-day cap on grain container trains. Train arrivals, cargo mix, wagons and exact times are generated. No personal data. Details and the bias check: [`data_note.pdf`](data_note.pdf).

## Sources (accessed 29 Nov 2026)

1. Azattyq Rýhy, citing KTZ press service, 28 Oct 2025: https://rus.azattyq-ruhy.kz/economics/96602-skoplenie-3-tysiach-vagonov-na-granitse-s-kitaem-obiasnili-v-ktzh
2. Lada.kz, citing Forbes.kz, 28 Oct 2025: https://www.lada.kz/kazakhstan-news/145132-na-granitse-kazakhstana-i-kitaia-zastriali-3-tysiachi-poezdov.html
3. Bizmedia.kz, KTZ extends the ban on moving wagons between Altynkol and Dostyk, 12 Feb 2025: https://bizmedia.kz/2025-02-12-ktzh-prodlil-zapret-na-ispolzovanie-peregona-mezhdu-stancziyami-altynkol-i-dostyk/
4. Ministry of Transport RK, Kazakhstan–China freight in H1 2026 (18.7 mln t, +9%): https://www.gov.kz/memleket/entities/transport/press/news/details/1258666?lang=ru
5. Bizmedia.kz, KTZ results Jan–May 2026 and new lines incl. Bakhty–Ayagoz, 22 Jun 2026: https://bizmedia.kz/2026-06-22-rekonstrukcziya-zheleznyh-dorog-kazahstana/md/

## Limits

The train log is simulated, so the tests show the method and the effect size the public facts imply, not what happened in KTZ's systems. The real test needs KTZ's handover log by train. See the bias check in `data_note.pdf`.
