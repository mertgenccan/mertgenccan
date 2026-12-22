"""GitHub verisini hareketli bir doğa sahnesine çevirir: orman.svg
Ağaçlar = günlük katkı, hayvanlar = diller, nehir/mantar/baykuş/çadır = etkinlik türleri."""
import datetime, json, math, os, random, urllib.request

SORGU = """{user(login:"%s"){contributionsCollection{
 totalCommitContributions totalIssueContributions totalPullRequestContributions
 totalPullRequestReviewContributions totalRepositoryContributions
 commitContributionsByRepository(maxRepositories:100){contributions{totalCount} repository{primaryLanguage{name}}}
 contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}"""
kullanici = os.environ.get("USERNAME_GH", "mertgenccan")
istek = urllib.request.Request("https://api.github.com/graphql",
    json.dumps({"query": SORGU % kullanici}).encode(), {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
c = json.load(urllib.request.urlopen(istek))["data"]["user"]["contributionsCollection"]
takvim, haftalar = c["contributionCalendar"], c["contributionCalendar"]["weeks"]

if "ISTATISTIK" in os.environ:  # yerel önizleme: yerel token private repoları göremiyor
    ist = json.load(open(os.environ["ISTATISTIK"]))
else:
    diller = {}
    for k in c["commitContributionsByRepository"]:
        ad = (k["repository"]["primaryLanguage"] or {}).get("name")
        if ad:
            diller[ad] = diller.get(ad, 0) + k["contributions"]["totalCount"]
    ilk = sorted(diller.items(), key=lambda d: -d[1])[:5]
    toplam_commit = c["totalCommitContributions"]
    ist = {"commit": toplam_commit, "issue": c["totalIssueContributions"], "pr": c["totalPullRequestContributions"],
           "review": c["totalPullRequestReviewContributions"], "repo": c["totalRepositoryContributions"],
           "diller": ilk + [("other", max(0, toplam_commit - sum(n for _, n in ilk)))]}

G, Y = 1200, 820
# İstanbul saati (UTC+3); SAAT ile elle denenebilir
saat = int(os.environ.get("SAAT") or (datetime.datetime.now(datetime.timezone.utc).hour + 3) % 24)
vakit = "safak" if 6 <= saat < 9 else "gunduz" if 9 <= saat < 17 else "aksam" if 17 <= saat < 20 else "gece"
GOK_UST, GOK_ALT, DAG, CIM = {
    "safak":  ("#3b4a7a", "#f4a98a", ["#8a6f8e", "#5d6b7a", "#3f6257"], "#3f7a45"),
    "gunduz": ("#3f8fd8", "#c4e8ff", ["#8fb4d4", "#5f93a0", "#4a8a6a"], "#57a04c"),
    "aksam":  ("#2c2a5e", "#ff8a4c", ["#6e4670", "#46445f", "#2b4a47"], "#35683a"),
    "gece":   ("#071126", "#1b3a5c", ["#132a45", "#12343f", "#103a33"], "#1d4a2c"),
}[vakit]
r = random.Random(7)
def sec(*a): return r.choice(a)
def yer(x): return 14 * math.sin(x / 140) + 7 * math.sin(x / 57)  # tepelerin eğimi
def koy(x, y, ic, olcek=1): return f'<g transform="translate({x:.0f} {y:.0f}) scale({olcek:.2f})">{ic}</g>'
def anim(sinif, ic, sure=4): return f'<g class="{sinif}" style="animation-delay:-{r.random()*sure:.2f}s">{ic}</g>'

# --- Ağaç türleri (kök noktası 0,0) ---
def govde(h, g=4): return f'<path d="M{-g/2} 0L{-g/4} {-h}H{g/4}L{g/2} 0Z" fill="#5a3a24"/>'
def cam(h):
    s = govde(h * .3)
    for i, t in enumerate(["#14532d", "#1a6b39", "#238a48"]):
        alt, gen = -h * (.18 + .22 * i), h * (.34 - .07 * i)
        s += f'<path d="M{-gen:.0f} {alt:.0f}L0 {alt-h*.4:.0f}L{gen:.0f} {alt:.0f}Z" fill="{t}"/>'
    return s
def yapraklı(h):
    s = govde(h * .6, 5)
    for dx, dy, b, t in [(-.2, -.62, .22, "#1f7a45"), (.2, -.66, .24, "#2b8f4e"), (0, -.82, .26, "#3fae58"), (-.06, -.88, .11, "#6fcf6a")]:
        s += f'<circle cx="{dx*h:.0f}" cy="{dy*h:.0f}" r="{b*h:.0f}" fill="{t}"/>'
    return s
def palmiye(h):
    s = f'<path d="M-2 0Q4 {-h*.5:.0f} 1 {-h:.0f}L5 {-h:.0f}Q9 {-h*.5:.0f} 3 0Z" fill="#7a5230"/>'
    for aci in (-165, -125, -55, -15, -90):
        dx, dy = math.cos(math.radians(aci)) * h * .5, math.sin(math.radians(aci)) * h * .3
        s += f'<path d="M3 {-h:.0f}q{dx*.5:.0f} {dy-12:.0f} {dx:.0f} {dy+10:.0f}q{-dx*.6:.0f} {-8:.0f} {-dx:.0f} {-dy-10:.0f}" fill="{sec("#2f9e5b", "#46b866")}"/>'
    return s

# --- Gökyüzü ve dağlar ---
s = [f'<rect width="{G}" height="{Y}" rx="14" fill="url(#gok)"/>']
if vakit == "gece":
    s += [f'<circle class="y" cx="{r.randint(0,G)}" cy="{r.randint(0,300)}" r="{sec(.6,1,1.5)}" fill="#fff" style="animation-delay:-{r.random()*4:.1f}s"/>' for _ in range(130)]
    s.append(f'<circle cx="1090" cy="90" r="60" fill="#f4efd0" opacity=".08"/><circle cx="1090" cy="90" r="36" fill="#f4efd0"/><circle cx="1105" cy="81" r="31" fill="{GOK_UST}"/>')
else:
    gx, gy, gr = {"safak": (170, 250, "#ffd9a0"), "gunduz": (1080, 100, "#ffe45c"), "aksam": (1030, 250, "#ffb15c")}[vakit]
    s.append(f'<circle class="y" cx="{gx}" cy="{gy}" r="70" fill="{gr}" opacity=".3"/><circle cx="{gx}" cy="{gy}" r="40" fill="{gr}"/>')
for taban, yuk, renk, adim in [(400, 190, DAG[0], 150), (425, 120, DAG[1], 100), (450, 60, DAG[2], 60)]:
    p = f"M0 {taban}"
    for x in range(0, G + adim, adim):
        p += f"L{x+adim/2:.0f} {taban-r.uniform(.45,1)*yuk:.0f}L{x+adim} {taban-r.uniform(0,.25)*yuk:.0f}"
    s.append(f'<path d="{p}V{Y}H0Z" fill="{renk}"/>')
s.append("".join(("M" if x == 0 else "L") + f"{x} {425+yer(x):.0f}" for x in range(0, G + 1, 20)).join(('<path d="', f'L{G} {Y}L0 {Y}Z" fill="url(#toprak)"/>')))

# --- Orman: sütun = hafta, derinlik = haftanın günü ---
aktif = sorted(g["contributionCount"] for h in haftalar for g in h["contributionDays"] if g["contributionCount"])
esik = [aktif[len(aktif) * i // 4] for i in (1, 2, 3)] if aktif else [1, 2, 3]
genislik = (G - 60) / len(haftalar)
def hx(h): return 30 + h * genislik
bitkiler = []
for h, hafta in enumerate(haftalar):
    for gun in hafta["contributionDays"]:
        g, n = gun["weekday"], gun["contributionCount"]
        rr = random.Random(gun["date"])  # aynı gün hep aynı görünsün
        x = hx(h) + rr.uniform(-7, 7)
        y = 446 + g * 25 + yer(x) + rr.uniform(-6, 6)
        sev = 0 if not n else 1 + sum(n > e for e in esik)
        buyut = .78 + g * .06  # öndekiler biraz daha büyük
        if sev == 0:
            ic = (f'<path d="M-4 0l1-6M0 0v-8M4 0l-1-5" stroke="#8a7a45" stroke-width="1.2"/>' if rr.random() < .65
                  else '<ellipse cy="-2" rx="6" ry="3.5" fill="#4b5563"/>')
        elif sev == 1:
            ic = f'<circle cx="-4" cy="-4" r="5" fill="#2f7d3c"/><circle cx="3" cy="-6" r="6" fill="#3f9a48"/>'
            if rr.random() < .4:
                ic += f'<circle cx="3" cy="-11" r="2" fill="{rr.choice(["#ff5d8f","#ffd23f","#c084fc"])}"/>'
        else:
            tur = rr.choice([cam, yapraklı, palmiye] if sev == 4 else [cam, yapraklı])
            boy = {2: rr.uniform(20, 30), 3: rr.uniform(34, 48), 4: rr.uniform(56, 80)}[sev]
            ic = anim("a", tur(boy))
            if sev == 4:  # yağmur ormanı alt örtüsü
                ic += f'<path d="M-12 0q-2-14 10-12q-4 6-4 12zM6 0q0-16 14-12q-10 3-8 12z" fill="#2f9e5b"/>'
        bitkiler.append((y, koy(x, y, ic, buyut)))
s += [b for _, b in sorted(bitkiler, key=lambda b: b[0])]

# --- Nehir: genişliği PR sayısı; balıklar da PR ---
pr_w = 34 + min(30, ist["pr"] / 25)
ust = [(x, 645 + 12 * math.sin(x / 110)) for x in range(0, G + 1, 30)]
nehir = "M" + "L".join(f"{x} {y:.0f}" for x, y in ust) + "L" + "L".join(f"{x} {y+pr_w:.0f}" for x, y in reversed(ust)) + "Z"
s.append(f'<path d="{nehir}" fill="#1d5f8a"/>')
s += [f'<path class="su" d="M{x} {645+12*math.sin(x/110)+r.uniform(8,pr_w-8):.0f}h{r.randint(14,34)}" stroke="#7cc8f0" stroke-width="1.5" opacity=".6"/>' for x in range(10, G, 38)]
balik = '<path d="M-10 0q10-9 20 0q-10 9-20 0l-8-6v12z" fill="#ffb454"/><circle cx="5" cy="-2" r="1.3" fill="#111"/>'
for i in range(min(14, max(1, ist["pr"] // 45)) if ist["pr"] else 0):
    x = 40 + i * 83 + r.randint(-20, 20)
    s.append(koy(x, 645 + 12 * math.sin(x / 110) + pr_w / 2, anim("z", balik)))

# --- Kıyı: mantar = issue, çadır = repo, baykuş = review ---
for i in range(min(30, ist["issue"] // 12)):
    x = r.uniform(30, 800)
    s.append(koy(x, 643 + 12 * math.sin(x / 110) - r.uniform(0, 6), '<rect x="-2" y="-8" width="4" height="8" fill="#eadfc8"/><path d="M-8-7q8-13 16 0z" fill="#e5484d"/><circle cx="-2" cy="-11" r="1.4" fill="#fff"/><circle cx="3" cy="-9" r="1.2" fill="#fff"/>'))
for i in range(min(6, ist["repo"])):
    s.append(koy(70 + i * 62, 634, '<path d="M-24 0L0-32L24 0Z" fill="#d97742"/><path d="M-8 0L0-20L8 0Z" fill="#3b2314"/>'))
    s.append(koy(100 + i * 62, 636, anim("y", '<path d="M-5 0q0-10 5-15q6 8 5 15z" fill="#ffb02e"/><path d="M-2 0q0-5 2-8q3 4 2 8z" fill="#fff27a"/>')))
baykus = '<ellipse cy="-12" rx="10" ry="13" fill="#8b6a4a"/><circle cx="-4" cy="-17" r="4" fill="#fff"/><circle cx="4" cy="-17" r="4" fill="#fff"/><circle cx="-4" cy="-17" r="1.8"/><circle cx="4" cy="-17" r="1.8"/><path d="M-2-13h4l-2 4z" fill="#ffb02e"/>'
dal = '<path d="M-50 0h80" stroke="#5a3a24" stroke-width="6"/>'
yuva = '<path d="M-14-6q14 14 28 0z" fill="#a1825a"/>' if not ist["review"] else "".join(koy(-30 + i * 22, -2, baykus) for i in range(min(3, 1 + ist["review"] // 20)))
s.append(koy(1150, 650, '<path d="M20 0V-70" stroke="#5a3a24" stroke-width="10"/><g transform="translate(0 -62)">' + dal + yuva + '</g>', 1.2))

# --- Hayvanlar = diller (sayı, paya göre) ---
def kelebek(t): return anim("k", f'<path d="M0 0C-14-14-16 6 0 2C16 6 14-14 0 0" fill="{t}"/><path d="M0-4v9" stroke="#222" stroke-width="1.5"/>', 1)
def tukan(t): return f'<ellipse rx="11" ry="8" fill="#16181d"/><circle cx="9" cy="-6" r="6" fill="#16181d"/><circle cx="10" cy="-7" r="2" fill="#fff"/><path d="M13-9q16 0 15 8q-7-4-15-2z" fill="{t}"/>' + anim("k", '<path d="M-3-3q-14-16-20-2q10-2 18 8z" fill="#2d313a"/>', 1)
def yilan(t): return anim("z", f'<path d="M-22 0q6-10 12 0t12 0t12-2" fill="none" stroke="{t}" stroke-width="5" stroke-linecap="round"/><circle cx="17" cy="-4" r="5" fill="{t}"/><circle cx="19" cy="-5" r="1.2" fill="#fff"/><path d="M22-4h6" stroke="#e5484d"/>')
def sincap(t): return f'<ellipse cy="3" rx="13" ry="5" fill="#2b1d12"/>' + anim("z", f'<ellipse cy="-6" rx="9" ry="10" fill="{t}"/><circle cx="-6" cy="-15" r="3" fill="{t}"/><circle cx="6" cy="-15" r="3" fill="{t}"/><circle cx="-3" cy="-9" r="1.5"/><circle cx="3" cy="-9" r="1.5"/><rect x="-2" y="-5" width="4" height="4" fill="#fff"/>')
def kurbaga(t): return anim("z", f'<ellipse cy="-5" rx="11" ry="7" fill="{t}"/><circle cx="-5" cy="-12" r="4" fill="{t}"/><circle cx="5" cy="-12" r="4" fill="{t}"/><circle cx="-5" cy="-12" r="1.8"/><circle cx="5" cy="-12" r="1.8"/>')
def atesbocegi(t): return f'<circle class="y" r="6" fill="{t}" opacity=".25"/><circle class="y" r="2.2" fill="{t}"/>'
def yusufcuk(t): return anim("k", f'<path d="M0 0L-9-6M0 0L9-6M0 0L-9 3M0 0L9 3" stroke="{t}" stroke-width="3" stroke-linecap="round"/><path d="M0-6v14" stroke="#e8590c" stroke-width="2.5"/>', 1)
turler = [(kelebek, "#b57bff", "butterflies", (380, 600)), (tukan, "#f7e24a", "toucans", (250, 400)),
          (yilan, "#4b8bbe", "snakes", None), (sincap, "#3fc6e8", "gophers", None),
          (kurbaga, "#6c9bd1", "frogs", None), ((atesbocegi, "#fff27a", "fireflies", (420, 620)) if vakit in ("gece", "aksam") else (yusufcuk, "#e8f7ff", "dragonflies", (420, 620)))]
toplam_dil = sum(n for _, n in ist["diller"]) or 1
rehber = []
for (ciz, renk, hayvan, yukseklik), (dil, n) in zip(turler, ist["diller"]):
    for i in range(max(1, round(n / toplam_dil * 40))):
        x = r.uniform(360, G - 40)
        y = r.uniform(*yukseklik) if yukseklik else 645 + 12 * math.sin(x / 110) + (pr_w * r.uniform(.5, .85) if hayvan == "frogs" else -r.uniform(2, 14))
        ic = ciz(renk)
        if hayvan == "frogs":
            ic = '<ellipse rx="17" ry="5" fill="#2f9e5b"/>' + ic
        if hayvan in ("butterflies", "toucans"):
            ic = anim("u", ic, 9)
        s.append(koy(x, y, ic, 1 if yukseklik else .9))
    rehber.append((ciz(renk), dil, hayvan, f"{n / toplam_dil:.0%}"))

# --- Hava: en yoğun üç döneme yağmur, en yoğununa şimşek ---
haftalik = [sum(g["contributionCount"] for g in h["contributionDays"]) for h in haftalar]
yagmurlu = []
for h in sorted(range(len(haftalik)), key=lambda i: -haftalik[i]):
    if haftalik[h] and len(yagmurlu) < 3 and all(abs(h - o) >= 6 for o in yagmurlu):
        yagmurlu.append(h)
for i, h in enumerate(yagmurlu):
    x, y = hx(h), 215 + i * 22
    s += [f'<path class="d" d="M{x+r.uniform(-55,55):.0f} {y+r.uniform(5,60):.0f}l-4 12" style="animation-delay:-{r.random():.2f}s"/>' for _ in range(70)]
    if i == 0:
        s.append(f'<path class="s" d="M{x:.0f} {y+10}l-16 48h13l-12 46l38-60h-14l12-34z" fill="#fff6a8"/>')
    s.append(koy(x, y, anim("b", '<g fill="#b9c6dc"><ellipse rx="66" ry="18"/><circle cx="-26" cy="-10" r="24"/><circle cx="12" cy="-18" r="31"/><circle cx="40" cy="-6" r="18"/></g>', 8)))

if vakit == "safak":  # sabah sisi
    s += [koy(x, y, anim("b", '<ellipse rx="170" ry="16" fill="#fff" opacity=".16"/>', 8)) for x, y in ((180, 450), (520, 520), (900, 470), (1100, 580), (300, 610))]

# --- Ay adları ve saha rehberi ---
s.append(f'<rect y="718" width="{G}" height="{Y-718}" fill="#06140d" opacity=".9"/>')
onceki = None
for h, hafta in enumerate(haftalar):
    ay = int(hafta["contributionDays"][0]["date"][5:7])
    if ay != onceki and 0 < h < len(haftalar) - 1:
        s.append(f'<text x="{hx(h):.0f}" y="736" font-size="12" fill="#a7c4b5">{"Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[ay-1]}</text>')
    onceki = ay
s.append(f'<text x="30" y="46" font-size="30" font-weight="bold" fill="#fff" stroke="#0008" stroke-width="4" paint-order="stroke">{takvim["totalContributions"]:,} contributions grew this habitat</text>')
s.append('<text x="30" y="72" font-size="14" fill="#fff" stroke="#0008" stroke-width="3" paint-order="stroke">the more I ship, the wilder it gets</text>')
for i, (ikon, dil, hayvan, pay) in enumerate(rehber):
    x = 45 + i * 195
    s.append(koy(x, 764, ikon) + f'<text x="{x+32}" y="763" font-size="14" font-weight="bold" fill="#eef7ee">{dil} {pay}</text><text x="{x+32}" y="778" font-size="11" fill="#8fb0a0">{hayvan}</text>')
ozet = [f'🌳 {ist["commit"]:,} commits → trees', f'🐟 {ist["pr"]:,} pull requests → river', f'🍄 {ist["issue"]:,} issues → mushrooms',
        f'🦉 {ist["review"]:,} reviews → ' + ("empty nest" if not ist["review"] else "owls"), f'⛺ {ist["repo"]:,} new repos → camps']
s += [f'<text x="{30+i*236}" y="806" font-size="13" fill="#cfe3d8">{m}</text>' for i, m in enumerate(ozet)]

STIL = """.a{animation:sallan 5s ease-in-out infinite}.d{stroke:YAGMUR;stroke-width:1.6;animation:yag .8s linear infinite}
.b{animation:suzul 8s ease-in-out infinite}.y{animation:parla 3s ease-in-out infinite}.k{animation:kanat .5s ease-in-out infinite}
.u{animation:uc 9s ease-in-out infinite}.z{animation:zipla 3s ease-in-out infinite}.su{animation:suzul 4s ease-in-out infinite}.s{animation:cak 6s infinite;opacity:0}
@keyframes sallan{50%{transform:rotate(2.5deg)}}@keyframes yag{to{transform:translate(-30px,90px);opacity:0}}
@keyframes suzul{50%{transform:translateX(16px)}}@keyframes parla{50%{opacity:.1}}@keyframes kanat{50%{transform:scale(.6,1)}}
@keyframes uc{33%{transform:translate(45px,-22px)}66%{transform:translate(-30px,12px)}}@keyframes zipla{50%{transform:translateY(-9px)}}
@keyframes cak{0%,90%,94%{opacity:0}92%,96%{opacity:1}}""".replace("YAGMUR", "#2b6cb0" if vakit == "gunduz" else "#8ecbff")
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {G} {Y}" width="{G}" height="{Y}" font-family="sans-serif"><style>{STIL}</style>'
       '<defs><linearGradient id="gok" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="' + GOK_UST + '"/><stop offset=".55" stop-color="' + GOK_ALT + '"/></linearGradient>'
       '<linearGradient id="toprak" x1="0" y1="0" x2="0" y2="1"><stop offset=".3" stop-color="' + CIM + '"/><stop offset="1" stop-color="#08180f"/></linearGradient></defs>'
       + "".join(s) + "</svg>")
open("orman.svg", "w").write(svg)
print(takvim["totalContributions"], "katkı,", len(svg) // 1024, "KB")
