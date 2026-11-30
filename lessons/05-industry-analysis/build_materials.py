"""Собрать материалы занятия 5 (4 декабря 2026): графики, слайды с расчётами, ноутбук.

Запуск из корня книги:
    python lessons/05-industry-analysis/build_materials.py
Читает снимок книги (data/rfsd_sample.parquet через qf.data). Ноутбук создаётся заново
и без результатов. Ответов здесь нет.
"""
from pathlib import Path
import hashlib
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import nbformat as nbf
import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
BOOK = HERE.parents[1]
sys.path.insert(0, str(BOOK))
from qf import data  # noqa: E402

BOOK_URL = "https://quantviews.github.io/quant-finance-book"
RAW = "https://raw.githubusercontent.com/quantviews/quant-finance-book"
# Выборка книги – по закреплённому коммиту, как на занятии 4
SAMPLE_COMMIT = "6a42857136078f2a01d5e0d85c9d9cf211b14fce"
SAMPLE_URL = f"{RAW}/{SAMPLE_COMMIT}/data/rfsd_sample.parquet"
SHEET_URL = "https://docs.google.com/spreadsheets/d/1jDm3lILAcKnvIehthge5Q3NfrHSzqmem/edit?usp=sharing"
FORM_URL = None   # Google-форма сдачи практики 5; None – «способ сдачи объявит преподаватель»
YEAR = 2025
HF_REV = json.loads((BOOK / "data" / "rfsd_snapshot.json").read_text(encoding="utf-8"))["hf_sha"]

# Тикеры и классы ОКВЭД – те же, что на занятии 4
STUDENT_TICKERS = ["AFLT", "ALRS", "BSPB", "CHMF", "FEES", "GAZP", "GMKN", "HYDR", "IRAO", "LKOH",
                   "MAGN", "MOEX", "MTSS", "NLMK", "NVTK", "PHOR", "PIKK", "PLZL", "ROSN", "RUAL",
                   "SBERP", "SIBN", "SNGS", "TATN", "TRNFP"]
CLASSES = {"10": "производство пищевых продуктов", "41": "строительство зданий",
           "47": "розничная торговля", "49": "сухопутный и трубопроводный транспорт",
           "62": "разработка программного обеспечения"}
CLASS_OF = {t: list(CLASSES)[i % 5] for i, t in enumerate(STUDENT_TICKERS)}
SHORT = {"10": "пищевые продукты", "41": "строительство", "47": "розница", "49": "транспорт", "62": "разработка ПО"}

BLUE, ORANGE, GREEN, RED, NAVY, GREY = "#34699A", "#C8702A", "#3F8F5B", "#B8412E", "#102D69", "#64748B"
font_dir = BOOK / "fonts" / "ibm-plex-sans"
for filename in ["IBMPlexSans-Regular.ttf", "IBMPlexSans-SemiBold.ttf"]:
    font_manager.fontManager.addfont(str(font_dir / filename))
plt.rcParams.update({"font.family": "IBM Plex Sans", "font.size": 15,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "axes.spines.bottom": False,
                     "axes.grid": True, "grid.color": "#D6DDE6", "grid.alpha": .65,
                     "axes.axisbelow": True, "svg.fonttype": "path", "svg.hashsalt": "lesson05"})

fmt = lambda x, d=1: f"{x:,.{d}f}".replace(",", " ").replace(".", ",").replace("-", "−")
pct = lambda x, d=1: fmt(100 * x, d) + "%"
pval = lambda p: "< 0,001" if p < 0.001 else fmt(p, 3)

# ---------------------------------------------------------------- данные
sample_bytes = (BOOK / "data" / "rfsd_sample.parquet").read_bytes()
sample_sha = hashlib.sha256(sample_bytes).hexdigest()
assert sample_sha == "9b0171a181556c0df0db07397f49a2017b2f25b2108403318f95394203c7557a", \
    "data/rfsd_sample.parquet изменился: обновите SAMPLE_COMMIT и контрольную сумму"
raw = data.load_rfsd()
r = raw[raw["filed"] == 1].copy()
r["div"] = r["okved"].str[:2]
pos = lambda x: x.where(x > 0)
r["ros"] = r["line_2400"] / pos(r["line_2110"])
r["turnover"] = r["line_2110"] / pos(r["line_1600"])
r["multiplier"] = r["line_1600"] / pos(r["line_1300"])
r["roa"] = r["line_2400"] / pos(r["line_1600"])
r["roe"] = r["line_2400"] / pos(r["line_1300"])
d25 = r[r["year"] == YEAR].copy()

# Две сети: «Тандер» и «Агроторг»
NETS = {"2310031475": "«Тандер» (Магнит)", "7825706086": "«Агроторг» (Пятёрочка)"}
nets = r[r["inn"].isin(NETS) & (r["year"] >= YEAR - 2)].set_index(["inn", "year"]).sort_index()
net = lambda inn, y, c: float(nets.loc[(inn, y), c])
T, A = "2310031475", "7825706086"

# Медианы DuPont по классам
med = d25.groupby("div")[["ros", "turnover", "multiplier", "roa", "roe"]].median()
n_div = d25.groupby("div").size()

# Рычаг: группы по доле обязательств
lv = d25.copy()
lv["share"] = (lv["line_1400"] + lv["line_1500"]) / pos(lv["line_1600"])
neg_eq = float((lv["line_1300"] <= 0).mean())
neg_loss = float((lv.loc[lv["line_1300"] <= 0, "line_2400"] < 0).mean())
lv = lv[lv["share"].between(0, 1.0)]
lv["group"] = pd.cut(lv["share"], [0, 0.2, 0.4, 0.6, 0.8, 0.9, 1.0])
lev = lv.groupby("group", observed=True).agg(n=("inn", "size"), roa=("roa", "median"), roe=("roe", "median"))

# Концентрация
trapz = getattr(np, "trapezoid", None) or np.trapz
def concentration(x):
    x = np.sort(x.dropna().to_numpy())
    share = x / x.sum()
    lorenz = np.concatenate([[0], np.cumsum(x) / x.sum()])
    return pd.Series({"n": len(x), "CR5": share[::-1][:5].sum(), "HHI": (share ** 2).sum() * 1e4,
                      "Gini": 1 - 2 * trapz(lorenz, np.linspace(0, 1, len(lorenz)))})
conc = {y: r[r["year"] == y].groupby("div")["line_2110"].apply(concentration).unstack() for y in (2018, YEAR - 1, YEAR)}
filed25 = set(raw.loc[(raw["year"] == YEAR) & (raw["filed"] == 1), "inn"])
top24_it = r[(r["year"] == YEAR - 1) & (r["div"] == "62")].nlargest(10, "line_2110")
gone_it = top24_it[~top24_it["inn"].isin(filed25)]
gone_it_rev = float(gone_it["line_2110"].sum()) / 1e6

# Лидеры и остальные
def leaders(code, year):
    g = r[(r["year"] == year) & (r["div"] == code)].copy()
    g["lead"] = g["line_2110"] >= g["line_2110"].quantile(0.9)
    lead, rest = g[g["lead"]], g[~g["lead"]]
    p = stats.mannwhitneyu(lead["roa"].dropna(), rest["roa"].dropna(), alternative="two-sided").pvalue
    out = {f"{k}_{n}": float(x[k].median()) for n, x in (("lead", lead), ("rest", rest))
           for k in ("ros", "turnover", "multiplier", "roa")}
    return out | {"p": float(p), "n_lead": len(lead), "n_rest": len(rest)}
LT = {(c, y): leaders(c, y) for c in CLASSES for y in (YEAR - 2, YEAR - 1, YEAR)}
ret = LT[("47", YEAR)]

# Динамика и сбалансированная панель (класс 62)
dyn = r.groupby(["year", "div"])["ros"].median().unstack()
it = r[r["div"] == "62"]
yp = it.groupby("inn")["year"].nunique()
bal = it[it["inn"].isin(yp[yp == it["year"].nunique()].index)]
panel = pd.DataFrame({"all": it.groupby("year")["ros"].median(), "n": it.groupby("year")["inn"].nunique(),
                      "bal": bal.groupby("year")["ros"].median()})
n_bal = bal["inn"].nunique()

# Структура балансов
recv = d25["line_1230"].fillna(d25["line_1240"].where(d25["simplified"] == 1))
profile = pd.DataFrame({"fa": d25["line_1150"] / d25["line_1600"], "inv": d25["line_1210"] / d25["line_1600"],
                        "recv": recv / d25["line_1600"], "cash": d25["line_1250"] / d25["line_1600"]}
                       ).groupby(d25["div"]).median()

# ---------------------------------------------------------------- графики
def finish(fig, name):
    fig.savefig(HERE / "figures" / name, metadata={"Date": None})
    plt.close(fig)

COLORS = dict(zip(CLASSES, [BLUE, ORANGE, GREEN, RED, NAVY]))
fig, ax = plt.subplots(figsize=(11.8, 5.2), layout="constrained")
h = d25[d25["ros"].between(-0.2, 0.4) & d25["turnover"].between(0.05, 20)]
for code in CLASSES:
    g = h[h["div"] == code]
    ax.scatter(g["turnover"], g["ros"], s=6, alpha=0.18, color=COLORS[code], lw=0)
    ax.scatter(g["turnover"].median(), g["ros"].median(), s=160, color=COLORS[code],
               edgecolor="white", lw=1.5, zorder=3, label=f"{code} {SHORT[code]}")
x = np.logspace(np.log10(0.05), np.log10(20), 200)
for roa in (0.02, 0.05, 0.10, 0.20):
    ax.plot(x, roa / x, color=GREY, lw=1, ls="--")
    ax.annotate(f"ROA {100 * roa:.0f}%", (roa / 0.38, 0.38), fontsize=12, color=GREY,
                xytext=(4, -4), textcoords="offset points")
ax.set_xscale("log")
ax.set_xticks([0.1, 0.3, 1, 3, 10])
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",")))
ax.axhline(0, color="#9CA3AF", lw=0.8)
ax.set_ylim(-0.2, 0.4)
ax.set_xlabel("Оборачиваемость активов (выручка / активы), логарифмическая шкала")
ax.set_ylabel("Рентабельность продаж")
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{100 * y:.0f}%".replace("-", "−")))
ax.legend(title="Медиана класса", loc="lower left", fontsize=12, title_fontsize=12, frameon=False)
finish(fig, "hyperbola.svg")

fig, ax = plt.subplots(figsize=(6.2, 5.2), layout="constrained")
for code in ("47", "62", "41"):
    xs = np.sort(d25.loc[d25["div"] == code, "line_2110"].dropna().to_numpy())
    lorenz = np.concatenate([[0], np.cumsum(xs) / xs.sum()])
    ax.plot(np.linspace(0, 1, len(lorenz)), lorenz, color=COLORS[code], lw=2.4, label=f"{code} {SHORT[code]}")
ax.plot([0, 1], [0, 1], color=GREY, ls=":", lw=1.2, label="все компании равны")
ax.set_xlabel("Доля компаний (от меньших к большим)")
ax.set_ylabel("Доля выручки")
for axis in (ax.xaxis, ax.yaxis):
    axis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{100 * v:.0f}%"))
ax.legend(fontsize=12, frameon=False)
finish(fig, "lorenz.svg")

fig, ax = plt.subplots(figsize=(11.8, 4.8), layout="constrained")
for code in CLASSES:
    ax.plot(dyn.index, dyn[code], marker="o", lw=2.2, color=COLORS[code], label=f"{code} {SHORT[code]}")
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{100 * y:.0f}%"))
ax.set_ylabel("Медианная рентабельность продаж")
ax.legend(ncol=3, fontsize=12, frameon=False, loc="upper left")
ax.set_ylim(0, dyn.max().max() * 1.3)
finish(fig, "dynamics.svg")

# ---------------------------------------------------------------- слайды с расчётами
dup_rows = "\n".join(
    f"| {NETS[inn]} | {y} | {pct(net(inn, y, 'ros'))} | {fmt(net(inn, y, 'turnover'), 2)} | "
    f"{fmt(net(inn, y, 'multiplier'), 1)} | {pct(net(inn, y, 'roa'))} | **{pct(net(inn, y, 'roe'), 0)}** |"
    for inn in (T, A) for y in (YEAR - 2, YEAR - 1, YEAR))
med_rows = "\n".join(
    f"| {k} {SHORT[k]} | {pct(med.loc[k, 'ros'])} | {fmt(med.loc[k, 'turnover'], 2)} | "
    f"{fmt(med.loc[k, 'multiplier'], 1)} | {pct(med.loc[k, 'roa'])} | {pct(med.loc[k, 'roe'], 0)} |"
    for k in CLASSES)
lev_rows = "\n".join(
    f"| {int(round(100 * g.left))}–{int(round(100 * g.right))}% | {int(row.n)} | {pct(row.roa)} | {pct(row.roe, 0)} |"
    for g, row in lev.iterrows())
conc_rows = "\n".join(
    f"| {k} {SHORT[k]} | {int(conc[YEAR].loc[k, 'n'])} | {pct(conc[YEAR].loc[k, 'CR5'], 0)} | "
    f"{fmt(conc[YEAR].loc[k, 'HHI'], 0)} | {fmt(conc[YEAR].loc[k, 'Gini'], 2)} |"
    for k in CLASSES)
k47 = {k: LT[("47", YEAR)][k] for k in LT[("47", YEAR)]}
p_rows = "\n".join(
    f"| {k} {SHORT[k]} | " + " | ".join(
        f"{pct(LT[(k, y)]['roa_lead'])} / {pct(LT[(k, y)]['roa_rest'])} · " +
        (f"**{pval(LT[(k, y)]['p'])}**" if LT[(k, y)]["p"] < 0.05 else pval(LT[(k, y)]["p"]))
        for y in (YEAR - 2, YEAR - 1, YEAR)) + " |"
    for k in CLASSES)
panel_rows = "\n".join(f"| {y} | {int(panel.loc[y, 'n'])} | {pct(panel.loc[y, 'all'])} | {pct(panel.loc[y, 'bal'])} |"
                       for y in (2018, 2021, 2023, YEAR))
prof_rows = "\n".join(
    f"| {k} {SHORT[k]} | {pct(profile.loc[k, 'fa'], 0)} | {pct(profile.loc[k, 'inv'], 0)} | "
    f"{pct(profile.loc[k, 'recv'], 0)} | {pct(profile.loc[k, 'cash'], 0)} |" for k in CLASSES)
def nice(name):                      # ООО "ЯНДЕКС" -> ООО «Яндекс»
    legal, _, rest = name.partition('"')
    return f"{' '.join(legal.split())} «{rest.strip(chr(34)).strip().title()}»"
gone_names = ", ".join(f"{nice(n)} ({fmt(v / 1e6, 0)} млрд)" for n, v in zip(gone_it["name"], gone_it["line_2110"]))

lecture = f'''## Меньше копейки с рубля – и {pct(net(A, YEAR, "roe"), 0)} на капитал

::: {{.columns}}
::: {{.column width="48%"}}
### «Агроторг» (Пятёрочка)

- Выручка: **{fmt(net(A, YEAR, "line_2110") / 1e9, 2)} трлн руб.**
- Прибыль с рубля выручки (ROS): **{pct(net(A, YEAR, "ros"))}**
- Доход на капитал собственников (ROE): **{pct(net(A, YEAR, "roe"), 0)}**
:::
::: {{.column width="48%"}}
### «Тандер» (Магнит)

- Выручка: **{fmt(net(T, YEAR, "line_2110") / 1e9, 2)} трлн руб.**
- ROS: **{pct(net(T, YEAR, "ros"))}**
- ROE: **{pct(net(T, YEAR, "roe"), 0)}**
:::
:::

- У ИТ-компаний медианная ROS – {pct(med.loc["62", "ros"])}, в {round(med.loc["62", "ros"] / net(A, YEAR, "ros"))} раз выше, чем у «Агроторга». А медианная ROE – {pct(med.loc["62", "roe"], 0)}.

::: {{.prompt}}
Как сеть, у которой с рубля выручки остаётся меньше копейки, приносит собственникам {pct(net(A, YEAR, "roe"), 0)} в год?
:::

::: {{.source}}
RFSD, отчётность юрлиц за {YEAR} г.
:::

## Разложение DuPont

**ROE = ROS × оборачиваемость × мультипликатор**

| Множитель | Формула | Что показывает |
|---|---|---|
| **Маржа (ROS)** | прибыль / выручка | сколько прибыли с рубля продаж |
| **Оборачиваемость** | выручка / активы | сколько продаж на рубль активов |
| **Мультипликатор** | активы / капитал | во сколько раз активы больше собственного капитала |

- Маржа × оборачиваемость = **ROA**, рентабельность активов.
- Мультипликатор «увеличивает» ROA до ROE. Чем больше долга, тем больше мультипликатор.
- Это тождество: множители сокращаются, и остаётся прибыль / капитал.

::: {{.prompt}}
Рычаг работает в обе стороны: при убытке он так же увеличивает потери капитала.
:::

## Две сети за три года

| Сеть | Год | ROS | Оборачиваемость | Мультипликатор | ROA | ROE |
|---|---|---|---|---|---|---|
{dup_rows}

- Оборачиваемость у сетей почти одинакова: товар на полке быстро превращается в выручку.
- ROA «Агроторга» в {YEAR} г. – {pct(net(A, YEAR, "roa"))}. ROE = {pct(net(A, YEAR, "roa"))} × {fmt(net(A, YEAR, "multiplier"), 0)}.

::: {{.prompt}}
Какой множитель объясняет разницу в ROE: маржа, оборачиваемость или мультипликатор?
:::

## Откуда мультипликатор {fmt(net(A, YEAR, "multiplier"), 0)}

- Капитал «Агроторга»: {fmt(net(A, YEAR - 1, "line_1300") / 1e6, 1)} млрд руб. на конец {YEAR - 1} г. → **{fmt(net(A, YEAR, "line_1300") / 1e6, 1)} млрд** на конец {YEAR} г.
- За год компания заработала {fmt(net(A, YEAR, "line_2400") / 1e6, 1)} млрд руб. прибыли, а капитал всё равно сократился.
- Так бывает, когда собственникам выплачивают больше, чем заработано за год, например дивиденды за прошлые годы.
- Высокая ROE здесь – результат **финансовой политики группы**: сколько капитала оставить в операционной компании.

::: {{.prompt}}
ROE отдельного юрлица в группе – не мера эффективности магазинов. Сначала разложите, потом интерпретируйте.
:::

## Гипербола ROA: карта бизнес-моделей

![](figures/hyperbola.svg){{width="100%"}}

::: {{.source}}
RFSD, выборка книги, {YEAR} г. Мелкие точки – компании, крупные – медианы классов. Пунктир – одинаковая ROA: ROS = ROA / оборачиваемость.
:::

## Медианы DuPont по классам

| Класс | ROS | Оборачиваемость | Мультипликатор | ROA | ROE |
|---|---|---|---|---|---|
{med_rows}

- **Разработка ПО** – высокая маржа. **Розница** – высокая оборачиваемость.
- **Строительство** – самый большой мультипликатор: стройку финансируют банки. ROA – {pct(med.loc["41", "roa"])}, ROE – {pct(med.loc["41", "roe"], 0)}.

::: {{.prompt}}
Маржу розничной сети и ИТ-компании сравнивать нельзя: разные бизнес-модели.
:::

::: {{.source}}
RFSD, выборка книги, поданные отчёты за {YEAR} г., медианы. ROE и мультипликатор – только при положительном капитале.
:::

## Рычаг: ROA падает, ROE – нет

| Обязательства / активы | Компаний | Медиана ROA | Медиана ROE |
|---|---|---|---|
{lev_rows}

- Больше долга – ниже ROA: убытки «съедают» капитал, компания живёт за счёт кредиторов.
- ROE не падает: при маленьком капитале и малая прибыль даёт высокое отношение. Это повод проверить баланс, а не признак успеха.
- У {pct(neg_eq, 0)} компаний капитал отрицательный, ROE не считается. Из них {pct(neg_loss, 0)} убыточны.

## Концентрация: три меры

- **CR5** – доля пяти крупнейших компаний в выручке отрасли.
- **HHI, индекс Херфиндаля – Хиршмана** – сумма квадратов долей в процентах:
  - монополия: 100² = **10 000**;
  - сто равных компаний: 100 × 1² = **100**.
  - По методике ФАС: 1 000–2 000 – умеренная концентрация, выше 2 000 – высокая.
- **Коэффициент Джини** – насколько неравно выручка распределена между компаниями: 0 – все равны, близко к 1 – почти всё у одной.

## Посчитайте · 2 минуты

На рынке пять компаний с долями **40%, 30%, 15%, 10% и 5%**.

1. Чему равна доля трёх крупнейших компаний, CR3?
2. Чему равен HHI?
3. Две крупнейшие компании объединились. Каким стал HHI? Какая это концентрация по методике ФАС?

## Ответ

1. CR3 = 40 + 30 + 15 = **85%**.
2. HHI = 40² + 30² + 15² + 10² + 5² = 1 600 + 900 + 225 + 100 + 25 = **2 850**.
3. Доля объединённой компании – 70%: HHI = 4 900 + 225 + 100 + 25 = **5 250**. Концентрация высокая и выросла сильнее, чем сумма долей: квадрат «наказывает» крупных.

::: {{.prompt}}
Доли – в процентах, не в долях единицы: иначе HHI получится 0,285 вместо 2 850.
:::

## Концентрация пяти классов

| Класс | Компаний | CR5 | HHI | Джини |
|---|---|---|---|---|
{conc_rows}

- Самая концентрированная – розница: на пять крупнейших сетей приходится {pct(conc[YEAR].loc["47", "CR5"], 0)} выручки.
- Пищевые продукты и строительство раздроблены: CR5 – {pct(conc[YEAR].loc["10", "CR5"], 0)} и {pct(conc[YEAR].loc["41", "CR5"], 0)}.

::: {{.source}}
RFSD, выборка книги (компании с выручкой от 1 млрд руб.), поданные отчёты за {YEAR} г.
:::

## Рынок ПО стал менее концентрированным?

::: {{.columns}}
::: {{.column width="32%"}}
### CR5, класс 62

::: {{.big}}
{pct(conc[YEAR - 1].loc["62", "CR5"], 0)} → {pct(conc[YEAR].loc["62", "CR5"], 0)}
:::

{YEAR - 1} → {YEAR} г.
:::
::: {{.column width="64%"}}
- Из 10 крупнейших компаний {YEAR - 1} г. за {YEAR} г. **не раскрыли** отчётность: {gone_names}.
- Это {fmt(gone_it_rev, 0)} млрд руб. выручки.
- Концентрация «снизилась» не из-за конкуренции: лидеры пропали из данных.
:::
:::

::: {{.prompt}}
Прежде чем объяснять резкое изменение, проверьте: не пропали ли из данных лидеры прошлого года?
:::

## Кривая Лоренца

::: {{.columns}}
::: {{.column width="52%"}}
![](figures/lorenz.svg){{width="100%"}}
:::
::: {{.column width="44%"}}
- Компании упорядочены от меньших к большим.
- Кривая показывает, какую долю выручки дают первые x% компаний.
- Чем дальше кривая от диагонали, тем неравнее распределение и тем больше Джини.
- Розница: у 10% крупнейших сетей – большая часть выручки.
:::
:::

## Типичная ошибка: не тот круг компаний

- Выборка книги – только компании с выручкой **от 1 млрд руб.** Это концентрация **среди крупных**.
- Добавьте тысячи мелких фирм: CR5 снизится, Джини вырастет.
- Компании со скрытой отчётностью выпадают. Если среди них лидеры, концентрация занижена.

::: {{.prompt}}
Всегда пишите, по какому кругу компаний посчитан показатель: год, коды ОКВЭД, порог выручки, `filed = 1`.
:::

## Лидеры эффективнее остальных?

Лидеры – 10% крупнейших компаний класса по выручке. Розница, {YEAR} г., медианы:

| | Компаний | ROS | Оборачиваемость | Мультипликатор | ROA |
|---|---|---|---|---|---|
| Лидеры | {ret["n_lead"]} | {pct(ret["ros_lead"])} | {fmt(ret["turnover_lead"], 2)} | {fmt(ret["multiplier_lead"], 1)} | **{pct(ret["roa_lead"])}** |
| Остальные | {fmt(ret["n_rest"], 0)} | {pct(ret["ros_rest"])} | {fmt(ret["turnover_rest"], 2)} | {fmt(ret["multiplier_rest"], 1)} | **{pct(ret["roa_rest"])}** |

- Оборачиваемость почти одинакова. Разница – в **марже**: масштаб закупок, логистика, сила в переговорах с поставщиками.
- Мультипликатор у лидеров выше: они больше используют заёмные средства.

::: {{.prompt}}
Разница в медианах может быть случайной. Как это проверить?
:::

## Проверка: критерий Манна – Уитни

- Рентабельность распределена далеко не нормально, есть сильные выбросы. Поэтому не *t*-тест, а **критерий Манна – Уитни**.
- Идея: берём случайного лидера и случайную компанию из остальных. Если у лидера ROA выше заметно чаще, чем в половине таких пар, разница не случайна.
- Он сравнивает ранги, а не значения, поэтому выбросы почти не влияют.

```python
from scipy import stats
stats.mannwhitneyu(lead["roa"].dropna(), rest["roa"].dropna())
```

::: {{.prompt}}
p-значение < 0,05 → разницу считаем статистически значимой.
:::

## Вывод зависит от отрасли и года

Медиана ROA лидеров / остальных · p-значение критерия Манна – Уитни

| Класс | {YEAR - 2} | {YEAR - 1} | {YEAR} |
|---|---|---|---|
{p_rows}

- Строительство и розница: лидеры эффективнее во все три года.
- Пищевые продукты: в {YEAR} г. разница уже незначима. Транспорт и ПО: разницы нет.

::: {{.prompt}}
Проверяйте вывод на нескольких годах, а не на одном удачном.
:::

## Почему лидеры эффективнее?

- **Масштаб → эффективность:** крупная компания дешевле закупает, лучше загружает склады.
- **Эффективность → масштаб:** успешные компании растут и поэтому становятся крупными.
- По данным одного года эти объяснения не различить.

::: {{.prompt}}
Значимость отвечает на вопрос «есть ли разница», но не на вопрос «почему». В проекте 1 разделяйте эти выводы.
:::

## Рентабельность по годам

![](figures/dynamics.svg){{width="100%"}}

::: {{.prompt}}
Рост маржи ПО к 2023 г. и падение в {YEAR} г.: это изменились компании или состав выборки?
:::

## Состав выборки: сбалансированная панель

Медиана медианы ROS только по компаниям, которые отчитывались **во все годы**: класс 62, {n_bal} компаний.

| Год | Компаний | Все компании | Сбалансированная панель |
|---|---|---|---|
{panel_rows}

- Рост и падение видны и в панели: изменились сами компании, а не состав.
- Если бы изменение было только по всем компаниям, объяснять его пришлось бы приходом и уходом фирм.
- Панель тоже смещена: в неё попадают только «выжившие».

## Структура балансов: медианные доли в активах

| Класс | Основные средства | Запасы | Дебиторка | Деньги |
|---|---|---|---|---|
{prof_rows}

- **Транспорт** – основные средства: подвижной состав, терминалы.
- **Розница** – запасы: товары на полках и складах.
- **Строительство и ПО** – дебиторка: неоплаченные работы и выданные авансы.

::: {{.prompt}}
Баланс не похож на профиль отрасли? Выясните почему: бизнес-модель, код ОКВЭД или ошибка.
:::
'''
lecture = lecture.replace("Медиана медианы ROS", "Медиана ROS")
(HERE / "_lecture.qmd").write_text(lecture, encoding="utf-8")

# ---------------------------------------------------------------- ноутбук
submit = (f"через [Google-форму]({FORM_URL})" if FORM_URL
          else "способом, который объявит преподаватель")
class_table = "\n".join(f"| {k} {CLASSES[k]} | {', '.join(t for t in STUDENT_TICKERS if CLASS_OF[t] == k)} |"
                        for k in CLASSES)
by_class = "\n".join(f'    "{k}": [{", ".join(chr(34) + t + chr(34) for t in STUDENT_TICKERS if CLASS_OF[t] == k)}],'
                     f'  # {CLASSES[k]}' for k in CLASSES)
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
nb = nbf.v4.new_notebook()
nb.metadata.update({"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                    "language_info": {"name": "python"}, "colab": {"name": "practice-05.ipynb"}})
cells = [
md(f'''# Практика 5. Отраслевой анализ: DuPont, концентрация, лидеры
**Количественные финансы · НИУ ВШЭ · 4 декабря 2026**

Вопрос занятия – это вопрос проекта 1: **за счёт чего лидеры отрасли эффективнее остальных – маржи, оборачиваемости или долговой нагрузки?** На паре отвечаем на него для своего класса ОКВЭД по выборке книги. Дома – для темы своего проекта по полному RFSD.

Материал – [глава 6 «Отраслевой анализ»]({BOOK_URL}/06-industry-analysis.html).

| Когда | Задания |
|---|---|
| Вторая пара · 65 минут | 0–5 |
| Дома: проект 1 | 6–8 и всё, что не успели |

Сдаём выполненный ноутбук `practice05_фамилия.ipynb` с ответами в ячейках «**Ответ:**» {submit}.

Если застряли больше чем на 10 минут, запишите в ответ, что пробовали, текст ошибки и вопрос, и переходите к следующему заданию.

**Журнал ИИ.** Пользоваться ИИ можно. Если пользовались, запишите в ответе: **что спросили**, **что получили**, **как проверили** (сравнили с другим источником, посчитали один случай вручную, нашли и исправили ошибку). Запись без проверки засчитывается частично – подробнее в начале ноутбука практики 4 и в [приложении о проектах]({BOOK_URL}/appendix-projects.html).

**Имя и группа:** …

**Моя акция (тикер):** …

### Тикер и класс – как на занятии 4
- **Тикер** – ваша акция из самостоятельной работы 2 ([таблица распределения]({SHEET_URL})).
- **Класс ОКВЭД** назначен по таблице ниже, тот же, что на занятии 4. Ячейка с тикером определит его сама.

| Класс ОКВЭД | Тикеры |
|---|---|
{class_table}'''),
md('''## 0. Подготовка
Ячейки ниже подключают библиотеки, загружают выборку RFSD из книги (8 МБ) и считают коэффициенты. Выполните их один раз, редактировать не нужно. Без сети ноутбук читает файл из папки `data` рядом с собой.'''),
code('''import numpy as np
import pandas as pd
import polars as pl
import matplotlib.pyplot as plt
from scipy import stats

plt.rcParams.update({"figure.figsize": (10, 4), "font.size": 11,
                     "axes.spines.top": False, "axes.spines.right": False})
pd.options.display.float_format = "{:,.3f}".format
print("Библиотеки загружены")'''),
code(f'''# Загрузка выборки: сначала с GitHub, без сети – из папки data рядом с ноутбуком.
import hashlib, urllib.request
from pathlib import Path

SAMPLE = Path("data/rfsd_sample.parquet")
try:
    raw_bytes = urllib.request.urlopen("{SAMPLE_URL}", timeout=30).read()
    SAMPLE.parent.mkdir(exist_ok=True)
    SAMPLE.write_bytes(raw_bytes)
    print("Загружено с GitHub:", SAMPLE.name)
except OSError:
    raw_bytes = SAMPLE.read_bytes()
    print("Нет доступа к GitHub, прочитан файл", SAMPLE)
assert hashlib.sha256(raw_bytes).hexdigest() == "{sample_sha}", "Файл отличается от снимка занятия"

raw = pd.read_parquet(SAMPLE)                  # все отчёты, в том числе неподанные
r = raw[raw["filed"] == 1].copy()              # поданные отчёты
r["div"] = r["okved"].str[:2]
pos = lambda x: x.where(x > 0)                 # знаменатель: только положительные значения
r["ros"] = r["line_2400"] / pos(r["line_2110"])          # маржа
r["turnover"] = r["line_2110"] / pos(r["line_1600"])     # оборачиваемость активов
r["multiplier"] = r["line_1600"] / pos(r["line_1300"])   # мультипликатор капитала
r["roa"] = r["line_2400"] / pos(r["line_1600"])
r["roe"] = r["line_2400"] / pos(r["line_1300"])
print("Поданных отчётов:", len(r), "· годы", r["year"].min(), "–", r["year"].max())''', metadata={"tags": ["setup"]}),
code(f'''TICKER = "..."       # ваша акция из самостоятельной работы 2, например "GAZP"

# Класс ОКВЭД – по таблице в начале ноутбука, вписывать не нужно
TICKERS_BY_CLASS = {{
{by_class}
}}
MY_CLASS = next((k for k, v in TICKERS_BY_CLASS.items() if TICKER in v), None)
assert MY_CLASS, "Такого тикера нет в таблице – проверьте написание: заглавные латинские буквы"
YEAR = {YEAR}
my = r[r["div"] == MY_CLASS]                   # поданные отчёты вашего класса, все годы
print(TICKER, "· класс ОКВЭД", MY_CLASS, "·", my["inn"].nunique(), "компаний")'''),
md(f'''## Задание 1. DuPont для двух лидеров класса · 15 минут
**Сначала предскажите:** у какой из двух крупнейших компаний вашего класса ROE выше? Какой множитель – маржа, оборачиваемость или мультипликатор – это объясняет?

1. Для двух крупнейших по выручке компаний класса в {YEAR} г. выведите ROS, оборачиваемость, мультипликатор, ROA и ROE за {YEAR - 2}–{YEAR} гг. (код ниже).
2. Проверьте тождество: ROS × оборачиваемость × мультипликатор = ROE. Для какой строки оно не выполняется и почему? *(Подсказка: `pos`.)*
3. Какой множитель объясняет разницу в ROE двух компаний в {YEAR} г.? Сравните оба лидера с медианами класса.
4. Найдите компании в [ГИР БО](https://bo.nalog.gov.ru) по ИНН. Это операционные компании или часть группы? Как это может влиять на мультипликатор?

**Предсказание:** …

**Ответ:** …'''),
code(f'''COLS = ["name", "inn", "year", "ros", "turnover", "multiplier", "roa", "roe"]
top2 = my[my["year"] == YEAR].nlargest(2, "line_2110")["inn"]
duo = my[my["inn"].isin(top2) & (my["year"] >= YEAR - 2)].sort_values(["inn", "year"])[COLS]
duo
# Допишите: проверка тождества (новый столбец), медианы класса за {YEAR} г.
'''),
md(f'''## Задание 2. Гипербола ROA вашего класса · 10 минут
1. Постройте гиперболу ROA для своего класса за {YEAR} г. (код ниже). Где лежит медиана класса – ближе к «марже» или к «оборачиваемости»?
2. Найдите 2–3 крупные компании, далёкие от остальных: оборачиваемость больше 10 или ROS больше 30%. Чем они занимаются (название, код ОКВЭД, ГИР БО или сайт)? Почему у них такая бизнес-модель – или это ошибка в данных?

**Ответ:** …'''),
code(f'''g = my[(my["year"] == YEAR) & my["ros"].between(-0.2, 0.5) & my["turnover"].between(0.05, 30)]
fig, ax = plt.subplots(figsize=(9, 5))
ax.scatter(g["turnover"], g["ros"], s=8, alpha=0.3)
ax.scatter(g["turnover"].median(), g["ros"].median(), s=120, color="C3", label="медиана класса")
x = np.logspace(np.log10(0.05), np.log10(30), 200)
for roa in (0.02, 0.05, 0.10, 0.20):
    ax.plot(x, roa / x, color="grey", lw=0.8, ls="--")
    ax.annotate(f"ROA {{roa:.0%}}", (roa / 0.45, 0.45), fontsize=8, color="grey")
ax.set_xscale("log"); ax.set_ylim(-0.2, 0.5); ax.axhline(0, color="grey", lw=0.5)
ax.set_xlabel("Оборачиваемость активов (лог. шкала)"); ax.set_ylabel("ROS"); ax.legend()
plt.show()

# Необычные компании, крупнейшие по выручке:
# (my[(my["year"] == YEAR) & ((my["turnover"] > 10) | (my["ros"] > 0.3))]
#  .sort_values("line_2110", ascending=False)[["name", "inn", "okved", "line_2110", "ros", "turnover"]].head(10))
'''),
md(f'''## Задание 3. Концентрация · 15 минут
**Сначала предскажите:** концентрация вашего класса в 2018 г. была выше или ниже, чем в {YEAR} г.?

1. Допишите в функции `concentration` расчёт HHI (доли – в процентах). Проверьте функцию на примере со слайда: доли 40, 30, 15, 10 и 5% → HHI = 2 850.
2. Посчитайте CR5, HHI и Джини для своего класса за 2018, {YEAR - 1} и {YEAR} гг. Как менялась концентрация?
3. Проверьте, не пропали ли лидеры: какие из 10 крупнейших компаний {YEAR - 1} г. не подали отчётность за {YEAR} г.? Объясняет ли это изменение CR5?
4. По какому кругу компаний посчитаны ваши числа? Как изменились бы CR5 и Джини, если бы в расчёт вошли все компании класса, а не только с выручкой от 1 млрд руб.?

**Предсказание:** …

**Ответ:** …'''),
code(f'''trapz = getattr(np, "trapezoid", None) or np.trapz    # имя функции зависит от версии numpy

def concentration(revenue):
    x = np.sort(np.asarray(revenue, dtype=float))
    x = x[~np.isnan(x)]
    share = x / x.sum()                                  # доли в долях единицы
    lorenz = np.concatenate([[0], np.cumsum(x) / x.sum()])
    return pd.Series({{"компаний": len(x),
                      "CR5": share[::-1][:5].sum(),
                      "HHI": np.nan,                     # допишите: сумма квадратов долей в процентах
                      "Джини": 1 - 2 * trapz(lorenz, np.linspace(0, 1, len(lorenz)))}})

print(concentration([40, 30, 15, 10, 5]))            # проверка: HHI = 2 850
# pd.DataFrame({{y: concentration(my.loc[my["year"] == y, "line_2110"]) for y in [2018, {YEAR - 1}, {YEAR}]}}).T

# Лидеры {YEAR - 1} г., которые не подали отчётность за {YEAR} г.:
filed_now = set(raw.loc[(raw["year"] == {YEAR}) & (raw["filed"] == 1), "inn"])
top_prev = my[my["year"] == {YEAR - 1}].nlargest(10, "line_2110")[["name", "inn", "line_2110"]]
top_prev.assign(подал_в_{YEAR}=top_prev["inn"].isin(filed_now))'''),
md(f'''## Задание 4. Лидеры и остальные · 15 минут
**Сначала предскажите:** в вашем классе лидеры эффективнее остальных по ROA? За счёт какого множителя?

1. Разделите компании класса за {YEAR} г. на лидеров (10% крупнейших по выручке) и остальных. Сравните медианы ROS, оборачиваемости, мультипликатора и ROA.
2. Проверьте разницу в ROA критерием Манна – Уитни. Значима ли она на уровне 5%?
3. Повторите для {YEAR - 2} г. Устойчив ли вывод?
4. Сформулируйте вывод одним предложением: «В классе … лидеры (не) эффективнее остальных по ROA за счёт …; вывод (не) устойчив».

**Предсказание:** …

**Ответ:** …'''),
code(f'''def leaders_vs_rest(df, year):
    g = df[df["year"] == year].copy()
    g["лидер"] = g["line_2110"] >= g["line_2110"].quantile(0.9)
    table = g.groupby("лидер")[["ros", "turnover", "multiplier", "roa"]].median()
    table["компаний"] = g.groupby("лидер").size()
    lead, rest = g.loc[g["лидер"], "roa"].dropna(), g.loc[~g["лидер"], "roa"].dropna()
    p = stats.mannwhitneyu(lead, rest, alternative="two-sided").pvalue
    return table, p

table, p = leaders_vs_rest(my, {YEAR})
print(f"p-значение Манна – Уитни: {{p:.4f}}")
table
# Допишите: то же для {YEAR - 2} г.
'''),
md(f'''## Задание 5. Динамика и состав выборки · 10 минут
1. Как менялась медианная ROS вашего класса в 2018–{YEAR} гг.? Сравните медиану по всем компаниям и по **сбалансированной панели** – компаниям, которые отчитывались во все годы.
2. Если линии расходятся, что изменилось – сами компании или состав выборки? В каком году расхождение больше всего?

**Ответ:** …'''),
code('''years_present = my.groupby("inn")["year"].nunique()
balanced = my[my["inn"].isin(years_present[years_present == my["year"].nunique()].index)]
panel = pd.DataFrame({"все компании": my.groupby("year")["ros"].median(),
                      "компаний": my.groupby("year")["inn"].nunique(),
                      "сбалансированная панель": balanced.groupby("year")["ros"].median(),
                      "компаний в панели": balanced.groupby("year")["inn"].nunique()})
panel
# Постройте две линии медианной ROS на одном графике
'''),
md(f'''## Задание 6. Проект 1: DuPont и лидеры в вашей теме · дома, 45 минут
Повторите задания 1, 3 и 4 для **темы своего проекта 1** по полному RFSD за {YEAR - 2}–{YEAR} гг. Правило отбора – из вашей заявки (задание 8 практики 4): коды ОКВЭД, регион, порог выручки.

1. Сколько компаний проходит правило отбора в каждом году?
2. Медианы DuPont лидеров и остальных и p-значение Манна – Уитни для каждого года.
3. CR5 и HHI по годам. Не пропали ли лидеры?
4. Подтверждают ли числа гипотезу из заявки? Если нет, не меняйте гипотезу задним числом: запишите, что она не подтвердилась, и что будете проверять дальше.

**Ответ:** …'''),
md(f'''### Полный RFSD за три года
Файлы – те же, что в задании 6 практики 4: по {534} МБ на год. Если файл за {YEAR} г. уже скачан в `data/`, повторно он не скачивается.

- **Б. Скачать файлы** (`USE_DOWNLOAD = True`, по умолчанию): 1–3 минуты на год, потом запросы быстрые.
- **А. Читать прямо с Hugging Face** (`USE_DOWNLOAD = False`): Polars скачивает только нужные столбцы, но при каждом запуске заново.

Если Hugging Face не открывается из вашей сети, работайте в **Google Colab**.'''),
code(f'''import shutil
RFSD_REV = "{HF_REV}"                    # версия RFSD v3, как в практике 4
YEARS = [{YEAR - 2}, {YEAR - 1}, {YEAR}]
USE_DOWNLOAD = True                                 # False – читать прямо с Hugging Face
FULL_COLS = ["inn", "okved", "region", "filed", "line_2110", "line_2400", "line_1600", "line_1300"]

def rfsd_year(year):
    """Ленивая таблица полного RFSD за один год."""
    part = f"RFSD/year={{year}}/part-0.parquet"
    if not USE_DOWNLOAD:
        return pl.scan_parquet(f"hf://datasets/irlspbru/RFSD@{{RFSD_REV}}/{{part}}")
    path = Path(f"data/rfsd_{{year}}.parquet")
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        tmp = path.with_suffix(".part")
        print("Скачиваю", part, "– 1–3 минуты…")
        try:
            url = f"https://huggingface.co/datasets/irlspbru/RFSD/resolve/{{RFSD_REV}}/{{part}}"
            with urllib.request.urlopen(url, timeout=60) as resp, open(tmp, "wb") as out:
                shutil.copyfileobj(resp, out, 1 << 20)
        except OSError as e:
            raise RuntimeError("Hugging Face не отвечает из вашей сети. Откройте ноутбук в Google Colab") from e
        tmp.rename(path)
    return pl.scan_parquet(path)

def topic(okved, region=None, min_revenue=0):
    """Поданные отчёты темы за годы YEARS – таблица pandas с коэффициентами."""
    frames = []
    for y in YEARS:
        cond = (pl.col("filed") == 1) & pl.col("okved").str.starts_with(okved)
        if region:
            cond = cond & (pl.col("region") == region)
        frames.append(rfsd_year(y).filter(cond & (pl.col("line_2110") >= min_revenue))
                      .select(FULL_COLS).with_columns(pl.lit(y).alias("year")).collect())
    t = pl.concat(frames).to_pandas()
    t["ros"] = t["line_2400"] / pos(t["line_2110"])
    t["turnover"] = t["line_2110"] / pos(t["line_1600"])
    t["multiplier"] = t["line_1600"] / pos(t["line_1300"])
    t["roa"] = t["line_2400"] / pos(t["line_1600"])
    t["roe"] = t["line_2400"] / pos(t["line_1300"])
    return t

# Ваша тема: код ОКВЭД, регион (латиницей, как в RFSD) или None, порог выручки в тыс. руб.
OKVED, REGION, MIN_REVENUE = "...", None, 100_000
proj = topic(OKVED, REGION, MIN_REVENUE)
proj.groupby("year").size()'''),
code('''# Лидеры и остальные по годам – функция из задания 4
# for y in YEARS:
#     table, p = leaders_vs_rest(proj, y); print(y, f"p = {p:.4f}"); display(table)

# Концентрация по годам – функция из задания 3
# pd.DataFrame({y: concentration(proj.loc[proj["year"] == y, "line_2110"]) for y in YEARS}).T
'''),
md('''## Задание 7. Проверка кода ИИ-ассистента · дома, 10 минут
Попросите ИИ-ассистента написать функцию, которая считает индекс Херфиндаля – Хиршмана по столбцу выручки.

1. Проверьте функцию на примере со слайда (40, 30, 15, 10, 5 → 2 850) и на своём классе: совпадает ли результат с вашей функцией из задания 3?
2. В каких единицах ассистент берёт доли – в процентах или в долях единицы? Что делает с пропусками и с отрицательной выручкой?
3. Если ассистент ошибся, опишите ошибку и исправьте.

Запишите журнал: **что спросили**, **что получили**, **как проверили**.

**Ответ:** …'''),
code('''# Код ассистента и проверка
'''),
md('''## Задание 8. Предварительные выводы для проекта 1 · дома, 100–200 слов
1. Что показало разложение DuPont в вашей теме: за счёт какого множителя лидеры отличаются от остальных?
2. Насколько устойчив вывод по годам и насколько концентрирована отрасль?
3. Какое ограничение данных сильнее всего может исказить вывод (скрытая отчётность, отчётность юрлиц внутри групп, состав выборки, круг компаний)? Как вы его проверите в проекте?

**Выводы:** …

**Журнал ИИ:** …'''),
md(f'''## Перед сдачей
- Перезапустите ядро и выполните все ячейки сверху вниз.
- Проверьте, что в каждом задании заполнена ячейка «**Ответ:**».
- Сохраните файл `practice05_фамилия.ipynb` и сдайте его {submit}.

Срок сдачи проекта 1 – **31 декабря 2026 г.** включительно.

Формулы и примеры – [глава 6]({BOOK_URL}/06-industry-analysis.html); критерии проекта 1 – [приложение «Проекты, экзамен и оценивание»]({BOOK_URL}/appendix-projects.html#sec-project-1).'''),
]
nb.cells = cells
nbf.write(nb, HERE / "practice-05.ipynb")

(HERE / "data" / "metadata.json").write_text(json.dumps({
    "lesson_date": "2026-12-04",
    "sample": {"url": SAMPLE_URL, "sha256": sample_sha,
               "description": "выборка книги: классы ОКВЭД 10, 41, 47, 49, 62, выручка ≥ 1 млрд руб. хотя бы в одном году 2018–2025"},
    "full_rfsd": {"hf_revision": HF_REV, "years": [YEAR - 2, YEAR - 1, YEAR]},
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

print("Ноутбук:", len(cells), "ячеек; слайды: _lecture.qmd; графики: figures/")
print(json.dumps({"ret": ret, "neg_eq": neg_eq, "gone_it": gone_names}, ensure_ascii=False, default=str))
