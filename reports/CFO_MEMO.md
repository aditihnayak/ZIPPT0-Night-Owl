# Executive Decision Memo — Zippto Night Owl (`00:00–04:00 IST`)

**To:** CFO & Leadership Team, Zippto  
**From:** Analytics Team (Night Owl Intelligence)  
**Date:** 22 December 2026 *(Post-Launch Window: 28 Sep – 22 Nov 2026 IST, 8 Weeks)*  
**Subject:** *The city never sleeps — should Zippto?* Recommendation: **Restructure & Focus, Do Not Blanket-Scale or Shut Down**

---

## 1. Executive Verdict

**End free night delivery immediately, hibernate night operations in Gurugram and Hyderabad, and keep Bengaluru + Mumbai live at a `₹25` delivery fee (piloting `₹35` + pausing `NIGHT15`).**

Neither camp is wholly right:
- **CFO is right on today's P&L:** Under the current 50/50 experiment (`free_delivery` vs `₹25` fee), midnight-to-4 AM delivery lost **`−₹6.32 lakh` over 8 weeks** (**`−₹21.52/order`** strict; **`−₹24.36/order`** after refund gross-margin drag) — an annualized burn of **`−₹41.05 lakh/year`**. Only **1 of 16 night-enabled stores** (`SBEN01`, `+₹0.25/order`) is profitable today.
- **Growth is right on stickiness — wrong on free delivery:** Night delivery is genuinely sticky (**`85.7%` repeat rate**, median inter-order gap `8.1` days, zero daytime cannibalization: day orders `+0.79%` post vs pre). However, **free delivery failed economically**: its headline **`+14.86%`** order lift **decayed to `−0.03%` (`p = 0.994`) by Week 16**, while wiping out **`−₹2.63 lakh`** in night variable margin inside the treatment arm alone.

Switching from Status Quo (`−₹41.05L/yr`) to **Bengaluru + Mumbai only (8 stores) at `₹25` fee** flips Night Owl to **`+₹69,350 / 8 weeks` (`+₹4.51 lakh/year`)** — a **`+₹45.56 lakh/year` swing** while preserving our highest-density night markets.

---

## 2. The Numbers That Matter (Reconciled: `SQLite == Pandas`)

| Metric | Night (`00:00–03:59 IST`) | Day (`04:00–23:59 IST`) | Key Takeaway |
|---|---:|---:|---|
| Delivered Orders (post-launch, 8 wks) | `29,343` (`16.89%`) | `144,383` (`83.11%`) | Total 16-week cleaned delivered: **`316,981`** |
| Average Order Value (GMV) | **`₹475.08`** | **`₹575.30`** | **`₹100.22` smaller baskets at night** |
| Avg Delivery Fee / Order | `₹11.58` *(50/50 split)* | `₹15.00` | `₹0` free arm · `₹25` control arm |
| Net Revenue / Order (`0.22 × (GMV−disc) + fee`) | `₹113.71` | `₹138.99` | `−₹25.28` lower net revenue/order |
| Rider Cost / Order (IST-hourly) | `₹58.00` | `₹34.81` | **`+₹23.19` overnight rider premium** |
| Variable CM / Order *(before fixed store cost)* | **`+₹48.71`** | **`+₹97.17`** | Positive contribution, half of daytime |
| Fixed Night Store Cost / Order *(896 store-nights)* | **`−₹70.23`** | `₹0.00` | `16 × 56 × ₹2,300 = ₹20.61L` fixed cost |
| **Total CM / Order (strict `cost_sheet.json`)** | **`−₹21.52`** | **`+₹97.17`** | Refund-margin-adj: Night **`−₹24.36`** · Day `+₹94.88` |
| Total 8-Week Contribution Margin | **`−₹6,31,513`** | **`+₹1,40,30,314`** | Refund-margin-adj Night: `−₹7,14,893` |
| On-Time % *(delivered ≤ promised)* | `80.31%` | `66.58%` | **SLA trap:** Night SLA is **`15m`**, Day is **`10m`** (`12.51m` vs `9.12m` actual!) |
| Cancellation Rate | `4.10%` | `2.49%` | Higher overnight order abandonment |
| Refund Rate (GMV %, parent-attributed) | **`2.72%`** | **`1.81%`** | `4.62%` vs `2.99%` of orders refunded |
| Repeat Rate (≥ 2 night orders / ≥ 1) | **`85.72%`** | — | `7,687 / 8,968` buyers; top `22%` (`5+`) drive `38.8%` of volume |

---

## 3. Why Losses Concentrate in Two Cities

Every city carries `224` store-nights × `₹2,300` = **`₹5,15,200`** in fixed overnight store cost. Because variable margin per order is nearly identical across cities (`₹47.7–₹49.7`), profitability is purely a **density game**:

| City | Night Orders (Blended) | Orders / SN (Blended) | Orders / SN (`₹25` Ctrl-Scaled) | Net GMV (All, Ranked) | CM / Night Order | 8-Wk Night CM (Blended) | 8-Wk CM (`₹25` Ctrl-Scaled) | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Bengaluru** | `10,070` | `45.0` | **`42.6`** | #1 `₹3.21 Cr` | `−₹1.77` | `−₹17,816` | **`+₹75,430`** | **Clearly profitable at `₹25`** |
| **Mumbai** | `8,973` | `40.1` | `36.7` | #2 `₹2.92 Cr` | `−₹9.41` | `−₹84,422` | `−₹6,086` | **Borderline / near break-even at `₹25`** |
| **Gurugram** | `5,239` | `23.4` | `21.1` | #3 `₹1.70 Cr` | `−₹50.65` | **`−₹2,65,380`** | `−₹2,26,502` | **~57% of break-even (`37.1`)** |
| **Hyderabad** | `5,061` | `22.6` | `21.5` | #4 `₹1.68 Cr` | **`−₹52.14`** | `−₹2,63,896` | `−₹2,10,871` | **~58% of break-even (`37.1`)** |

- **Hyderabad** has the most negative CM **per night order** (`−₹52.14/order`).
- **Gurugram** has the largest **total rupee loss** (`−₹2,65,380`).
- Together, Gurugram and Hyderabad generate **`83.8%` of total night losses (`−₹5.29L` of `−₹6.32L`)**.

---

## 4. Experiment Verdict: Free Delivery Failed the Economic & Persistence Tests

Randomization passed cleanly: **`21,098` `free_delivery` vs `20,902` `control`** (`χ² = 0.915`, `p = 0.339` — no SRM; pre-launch orders/user `p = 0.826`, GMV/user `p = 0.534`). Treatment fidelity is `100%` (`₹0` fee on all `15,754` treated night orders; `₹25` on all `13,589` control night orders).

1. **Headline lift is real, but shrinking to zero:**
   - Overall ITT (8 wks): **`0.7467` vs `0.6501`** night orders/user = **`+14.86%`** (bootstrap 95% CI: **`[+10.10%, +19.93%]`**, `p = 1.64 × 10⁻¹⁰`).
   - **Week-by-week novelty decay:**
     `W9: +36.6%` → `W10: +27.2%` → `W11: +12.1%` → `W12: +14.4%` → `W13: +10.2%` → `W14: +12.5%` → `W15: +7.5%` (`95% CI [−0.7%, +15.6%]`, `p=0.062`) → **`W16: −0.03%`** (`95% CI [−7.5%, +7.4%]`, `p=0.994`). *Note: W16's CI is `±7.5 pp`, so it establishes statistical indistinguishability from zero and sharp decay vs W9 (`[+26.6%, +46.5%]`), rather than proving exact zero.*
2. **Free delivery destroys variable contribution margin:**
   - Waiving `₹25` drops night variable CM from **`₹61.99` → `₹37.26/order`**.
   - **Night variable CM delta (arm total, scaled to `n=21,098`):** **`−₹2,63,248`** (`−₹12.48/user`, `p = 4.11 × 10⁻⁴⁸`; unscaled raw arm diff `−₹2,55,349`; refund-margin-adj `−₹2,68,664`; full 42,000-user equivalent `−₹5,24,050` / 8 wks).
   - Decomposition: `13,716` baseline orders × `−₹25` (`−₹3,42,911`) + `2,038` incremental orders × `₹37.26` (`+₹75,917`) + `₹3,746` AOV/discount mix = **`−₹2,63,248`**.
   - **Daytime spillover (causal test):** `+0.95%` day orders/user (`p = 0.275`, *not statistically significant*; `+₹1,05,751`).
   - **Net total variable CM (night + day):** **`−₹1,57,497`** (`−₹7.47/user`, `p = 0.020`) — statistically significant value destruction.
3. **Why it didn't create net new buyers:** Night buyer conversion barely moved (`21.53%` vs `21.18%`, `+0.35 pp`, `p = 0.377`). Nearly all lift came from existing night buyers ordering more often during the initial promo novelty window (`88.1%` vs `83.3%` repeat rate).

---

## 5. Strategic Policy Comparison (8-Week & Annualized)

| Policy Option | 8-Wk Night CM | Annualized (`× 6.5`) | Delta vs Status Quo |
|---|---:|---:|---:|
| Roll Out Free Delivery to 100% (16 stores) | `−₹8,92,316` | `−₹58,00,052` | `−₹16.95L/yr` |
| Status Quo (50/50 split, 16 stores) | `−₹6,31,513` | `−₹41,04,837` | Baseline |
| End Free Delivery (`₹25` all, 16 stores) | `−₹3,68,266` | `−₹23,93,726` | `+₹17.11L/yr` |
| Pause Night Delivery Completely | `₹0` | `₹0` | `+₹41.05L/yr` |
| **Recommended: BLR + MUM (8 stores) @ `₹25` fee** | **`+₹69,350`** | **`+₹4,50,777`** | **`+₹45.56L/yr`** |

*(Refund-margin-adjusted sensitivity on BLR + MUM `@₹25`: `+₹16,115` / 8 wks = `+₹1.05L/yr`.)*

---

## 6. 90-Day Action Plan

1. **Days 1–14 — Stop the Bleed:**
   - End `free_delivery` globally (move all users to `₹25` night delivery fee; saves `~₹17L/yr` immediately).
   - Pause `NIGHT15` promo (`18.1%` of night orders, `₹59.82` avg discount, drags variable CM down by `₹13.80/order`).
2. **Days 15–30 — Right-Size Footprint:**
   - Hibernate overnight hours (`00:00–03:59`) in **Gurugram and Hyderabad** (8 stores) — eliminates `₹5.29L / 8 wks` of losses. Retain dark-store reopening trigger at **`≥ 35` organic night orders/store-night**.
   - Keep all **8 Bengaluru & Mumbai stores** running overnight (with `SBEN01` as flagship benchmark).
3. **Days 31–90 — Expand Margin & Fix Quality:**
   - Run a clean 4-week A/B test in BLR + MUM: **`₹35` delivery fee** vs `₹25`, plus a **`₹650` minimum-order / free-delivery threshold** *(note: `₹35` + no promo drops break-even to **`30.9` orders/sn**; `₹35` + `₹700` AOV drops it to **`18.6` orders/sn**)*.
   - Investigate **why night refund (`2.72%`) and cancel (`4.10%`) rates are ~50–65% higher than daytime** (stockouts, cold-chain, or unstaffed picking).
   - Align customer-facing SLA reporting so `15-min` night promise is never compared blindly to `10-min` day promise.

---

## 7. Key Risks, Assumptions & Data-Quality Caveats

- **Annualization assumes flat run-rate** (`8-wk × 6.5` = `52/8`; using `365/56 = 6.518` yields `−₹41.16L` to `+₹4.52L`, a `0.27%` rounding difference) with zero seasonality.
- **BLR+MUM profitability forecast depends on Mumbai & refund recovery:** Scaling the `control` arm (`₹25` fee) across all `27,015` BLR+MUM users gives **`+₹69,350` / 8 wks (`+₹4.51L/yr`)**, driven by **Bengaluru (`+₹75,430`)**, while **Mumbai alone is slightly negative (`−₹6,086`, `36.7` ctrl-scaled ord/sn vs `37.1` strict BE / `39.0` refund-adj BE)**. Actual BLR+MUM blended (50/50) 8-week CM was `−₹1,02,237`. Also note that **under `₹25` with *no* `NIGHT15` promo**, strict break-even falls to **`35.65` ord/sn**.
- **Refund-adjusted sensitivity (two accounting bounds):**
  - *`22%` lost gross margin (assumes goods are vendor-recovered / restocked):* BLR+MUM `@₹25` drops by **`₹53,235`** → **`+₹16,115` / 8 wks (`+₹1.05L/yr`)**. Night CM/order overall = `−₹24.36`.
  - *`100%` unrecoverable cash loss (full spoilage/write-off of refunded GMV):* Night CM/order overall = **`−₹34.44`**, and BLR+MUM `@₹25` flips to **`−₹1,72,626` / 8 wks (`−₹11.22L/yr`)**. Confirming actual vendor/spoilage recovery is a mandatory finance gate before expanding Mumbai or other cities.
- **Same-SLA comparison:** Night `80.31%` (`15m` SLA) vs Day `66.58%` (`10m` SLA) reverses when benchmarked on equal footing: at **`10m` SLA**, Night = **`28.35%`** vs Day **`66.58%`**; at **`15m` SLA**, Night = **`80.31%`** vs Day **`96.79%`** (`p90`: `17m` night vs `14m` day).
- **No causality claimed for store-closure savings or `₹35`/MOV uplift:** Gurugram/Hyderabad hibernation savings (`₹5.29L` blended / `₹4.37L` ctrl-scaled) assume zero unmodelled fixed-cost wind-down penalty or daytime churn. `₹35` fee and `₹650–₹700` MOV require a fresh A/B test because demand elasticity above `₹25` was not tested.
- **Audit transparency:** Every figure derives from SHA-256-verified immutable raw files cleaned via [clean_pipeline.py](file:///Users/apple/.gemini/antigravity/scratch/ZIPPT0/src/data/clean_pipeline.py) (`3,702` duplicate rows removed, `102,224` UTC rows converted to IST, `102,359` city variants standardized, `900` test orders excluded, `10,005` `-R` refunds retained with **parent-order attribution** avoiding the exact `+6.00h` lag trap).
