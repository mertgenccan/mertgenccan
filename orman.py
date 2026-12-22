"""GitHub verisini hareketli bir gökyüzü adasına çevirir: orman.svg
Ağaçlar = commit, balıklar = PR, mantarlar = issue, çadırlar = katkı verilen repo, hayvanlar = diller.
Çizimler Codex ile üretildi."""
import datetime, json, math, os, pathlib, random, urllib.request
import xml.etree.ElementTree as ET

SORGU = """{user(login:"%s"){contributionsCollection{
 totalCommitContributions totalIssueContributions totalPullRequestContributions
 issueContributionsByRepository(maxRepositories:100){repository{nameWithOwner}}
 pullRequestContributionsByRepository(maxRepositories:100){repository{nameWithOwner}}
 commitContributionsByRepository(maxRepositories:100){contributions{totalCount} repository{nameWithOwner primaryLanguage{name}}}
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
           # commit, issue veya PR ile katkı verilen farklı repolar (adlar yalnızca saymak için)
           "repo": len({k["repository"]["nameWithOwner"] for tur in ("commit", "issue", "pullRequest")
                        for k in c[tur + "ContributionsByRepository"]}),
           "diller": ilk + [("other", max(0, toplam_commit - sum(n for _, n in ilk)))]}

# İstanbul saati (UTC+3); SAAT ile elle denenebilir
saat = int(os.environ.get("SAAT") or (datetime.datetime.now(datetime.timezone.utc).hour + 3) % 24)
vakit = "safak" if 6 <= saat < 9 else "gunduz" if 9 <= saat < 17 else "aksam" if 17 <= saat < 20 else "gece"

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
SERIF = "Georgia,Times New Roman,serif"
MONO = "Menlo,Consolas,monospace"
SANS = "Helvetica Neue,Arial,sans-serif"
INK = "#142432"
WHITE = "#fff8dd"
CSS = """
.wind{animation:wind 5s ease-in-out infinite}
@keyframes wind{50%{transform:skewX(-9deg)}}
.bob{animation:bob 3.6s ease-in-out infinite}
@keyframes bob{50%{transform:translateY(-4px)}}
.drift{animation:drift 16s ease-in-out infinite}\n.fire{animation:fire .45s ease-in-out infinite}\n@keyframes fire{50%{transform:scale(.82,1.25)}}
@keyframes drift{50%{transform:translate(48px,-5px)}}
.flap{animation:flap 1.5s ease-in-out infinite}
@keyframes flap{28%,65%{transform:scaleX(.47)}46%{transform:scaleX(.95)}}
.beat{animation:beat 1.15s ease-in-out infinite}
@keyframes beat{50%{transform:scaleY(-.56)}}
.dive{animation:dive 7s ease-in-out infinite}
@keyframes dive{50%{transform:translate(20px,2px)}}
.glimmer{animation:glimmer 3.5s ease-in-out infinite}
@keyframes glimmer{50%{opacity:.22}}
.rain{animation:rain .94s linear infinite}
@keyframes rain{0%,100%{opacity:0}20%,68%{opacity:.85}100%{transform:translate(-9px,35px)}}
.flash{animation:flash 7.5s linear infinite}
@keyframes flash{0%,78%,86%,100%{opacity:.28}80%,83%{opacity:1}82%{opacity:.54}}
.fall{animation:fall 1.4s linear infinite}
@keyframes fall{0%,100%{opacity:0}40%,65%{opacity:1}100%{transform:translateY(27px)}}
.swim{animation:swim 5s ease-in-out infinite}
@keyframes swim{50%{transform:translate(3px,-1px)}}
"""


def calendar(data):
    N = len(data["weeks"])
    weeks = data["weeks"]
    raw, sums, months = {}, [], []
    prev = None
    for w, entry in enumerate(weeks):
        days = entry["contributionDays"]
        month = MONTHS[int(days[0]["date"][5:7])-1]
        if prev and prev != month and w < N-1:
            months.append((w, month))
        prev = month
        sums.append(sum(d["contributionCount"] for d in days))
        for d in days:
            raw[w, d["weekday"]] = d["contributionCount"]
    counts = sorted(c for c in raw.values() if c)
    cuts = [counts[len(counts)*i//4] for i in range(1, 4)] if counts else []
    levels = {k: (1+sum(n > t for t in cuts) if n else 0) for k,n in raw.items()}
    peaks = []
    for w in sorted(range(N), key=lambda i: -sums[i]):
        if sums[w] and all(abs(w-p) >= 6 for p in peaks):
            peaks.append(w)
            if len(peaks) == 3:
                break
    return levels, peaks, months, data["totalContributions"]


def configure():
    global VALUES, COUNTS, GROVE
    VALUES = {k:n for k,n,_ in EVENTS}
    COUNTS = {k: math.floor(n/UNITS[k][1]+.5) for k,n in VALUES.items()}
    # Eşit düzeyde günleri takvime yay. Günlük commit miktarı bilinmiyor.
    sites = sorted((k for k in DAYS if DAYS[k]), key=lambda k: (-DAYS[k],(7*k[0]+k[1])*137 % 373))
    GROVE = {}
    if not sites and COUNTS["tree"]:
        raise ValueError("Takvimde etkin gün yok. EVENTS içindeki commit toplamını kontrol edin.")
    for i in range(COUNTS["tree"]):
        k = sites[i % len(sites)]
        GROVE[k] = GROVE.get(k,0)+1


def num(x):
    return f"{round(x, 2):g}"


def rect(x,y,w,h,c,r=0):
    return f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="{r}" fill="{c}"/>'


def oval(x,y,a,b,c):
    return f'<ellipse cx="{num(x)}" cy="{num(y)}" rx="{num(a)}" ry="{num(b)}" fill="{c}"/>'


def dot(x,y,r,c):
    return oval(x,y,r,r,c)


def path(d,c):
    return f'<path d="{d}" fill="{c}"/>'


def line(d,c,t=1):
    return f'<path d="{d}" stroke="{c}" stroke-width="{t}" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'


def label(x,y,value,size,c,weight=500,anchor="start",font=SANS,spacing=0):
    return (f'<text x="{num(x)}" y="{num(y)}" font-family="{font}" font-size="{size}" '
            f'font-weight="{weight}" letter-spacing="{spacing}" text-anchor="{anchor}" fill="{c}">{value}</text>')


def group(content, attrs=""):
    return f'<g {attrs}>{content}</g>'


def fade(opacity,content):
    return group(content, f'opacity="{opacity}"')


def at(x,y,content,s=1,sy=None,rot=0):
    return group(content,f'transform="translate({num(x)} {num(y)}) rotate({rot}) scale({num(s)} {num(s if sy is None else sy)})"')


def anim(name,content,delay=0):
    return group(content,f'class="{name}" style="animation-delay:-{num(delay)}s"')


def define(name,content):
    return group(content, f'id="{name}"')


def use(name,x=0,y=0,s=1,sy=None,rot=0):
    return (f'<use xlink:href="#{name}" transform="translate({num(x)} {num(y)}) '
            f'rotate({rot}) scale({num(s)} {num(s if sy is None else sy)})"/>')


def grad(name,*colors,radial=False):
    kind = "radialGradient" if radial else "linearGradient"
    axis = '' if radial else ' x1="0" x2="0" y1="0" y2="1"'
    stops = ""
    for i,c in enumerate(colors):
        color, opacity = c if isinstance(c,tuple) else (c,1)
        stops += f'<stop offset="{i/(len(colors)-1):.3f}" stop-color="{color}" stop-opacity="{opacity}"/>'
    return f'<{kind} id="{name}"{axis}>{stops}</{kind}>'


def day(w,d,body):
    return group(body, f'data-week="{w}" data-day="{d}" data-level="{DAYS[w,d]}"')


def save(index,title,h,defs,art,radius=15):
    desc = (f"{TOTAL:,} contributions over 53 weeks, from left to right. Daily growth ranges from dry grass "
            "to dense forest. "
            + (f"Lightning marks the busiest week, week {STORMS[0]+1} of 53. " if STORMS else "")
            + "One leaf beside the total represents about 1,000 contributions. "
            + "Object counts are rounded to the nearest whole unit. "
            + ", ".join(f"{n:,} {name}" for _,n,name in EVENTS) + ". "
            + ", ".join(f"{name} {p}% {animal}" for (_,name,p),animal in zip(LANG,
              ["butterflies","toucans","snakes","gophers","frogs", "fireflies" if NIGHT else "dragonflies"])) + ".")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'viewBox="0 0 850 {h}" width="850" height="{h}" role="img" aria-labelledby="title desc">'
           f'<title id="title">{title}</title><desc id="desc">{desc}</desc>\n<style>{CSS}</style>\n'
           f'<defs><clipPath id="frame">{rect(0,0,850,h,"white",radius)}</clipPath>{defs}</defs>\n'
           '<g clip-path="url(#frame)">'+"\n".join(art)+'</g></svg>\n')
    root = ET.fromstring(svg)
    ET.fromstring(svg)  # bozuk SVG yayınlanmasın
    pathlib.Path("orman.svg").write_text(svg,encoding="utf-8")
    print("orman.svg", len(svg.encode()), "bytes")


def move(art,yol,dur,begin=0,extra=""):
    return group(f'<animateMotion path="{yol}" dur="{num(dur)}s" begin="-{num(begin)}s" repeatCount="indefinite" {extra}/>'+art)


def jump(art,values,times,dur,begin):
    return group(f'<animateTransform attributeName="transform" type="translate" values="{values}" keyTimes="{times}" '
                 f'dur="{num(dur)}s" begin="-{num(begin)}s" repeatCount="indefinite"/>'+art)


def wildlife():
    # Ortak atlas çizimleri. Çizimler (0,0) çevresinde, ikonlar dahil tümü vektör.
    dark,cream,amber = "#122234","#fff6ce","#ffb22e"
    half = (path("M0 1C-8-16-32-26-29-12Q-28 1-18 3C-31 15-12 26-5 13L0 4Z",dark)
        + path("M-3 0C-6-9-28-23-26-13Q-25 0-16 1L-5 3Z","#a384f8")
        + path("M-5 4Q-18-1-19 9C-20 17-7 18-5 4","#e099ec")
        + path("M-4-1L-22-12L-11-2L-24-5L-9 1ZM-5 5L-16 11L-9 5Z","#6b49ad")
        + dot(-23,-13,2,cream)+dot(-19,-7,1.1,cream)+dot(-14,11,2.3,dark)+dot(-14,11,1,cream)
        + line("M0-3Q-1-10-6-12",dark,1.3))
    wing = half + at(0,0,half,-1,1)+oval(0,1,2,9,dark)
    bird = (path("M-16 3L-34 22L-21 20L-11 10Z",dark)
        + line("M-12 10L-13 17H-9M-4 11L-5 17H-1","#e59442",2.3)
        + path("M-22 12Q-18 4-18-5C-18-25 9-27 9-9C9 7 5 20-10 14Z",dark)
        + path("M-11-11C-10-19 4-20 7-11Q11 4 1 9Q-11 7-11-11",cream)
        + path("M-10-9Q-7-17 0-12L1-6L-9-5Z","#4dc6bd")
        + dot(-4,-9.7,3,dark)+dot(-3.3,-10.6,1,"white")
        + path("M5-16Q36-20 33-2L30 2Q26-4 6-4Z",amber)
        + path("M6-9L32-8L30 2Q26-3 6-3Z","#ff663e")
        + path("M26-13Q37-9 30 2L25-2Q28-8 26-13",dark)
        + line("M7-7Q24-8 30-4",dark,1)
        + path("M-11-3Q-18-6-25 12Q-13 12-7 4Z","#345073")
        + line("M-13 1L-19 7M-10 4L-14 8","#658998",1.3))
    snake = (oval(-2,12,25,4,dark)+line("M-28-1C-24 12 3-6 6 6C8 13-23 12-18 6S19 17 13-3",dark,11)
        + line("M-28-1C-24 12 3-6 6 6C8 13-23 12-18 6S19 17 13-3","#3db8ba",8)
        + line("M-14 4L-13 10M-6 6L-5 12M5 6L5 11M10 2H16",cream,2)
        + oval(15,-8,11,9,dark)+oval(15,-8,9.5,7.5,"#5fd9c4")
        + path("M11-6H24Q19 1 11-3Z",cream)+dot(17,-10,2.6,dark)+dot(18,-11,.85,"white")
        + line("M23-6L29-5L32-7M29-5L32-3","#ff576c",1.7))
    pup = (oval(0,15,23,5,dark)+oval(0,5,14,13,"#bc693d")
        + "".join(dot(i,-12,6,dark)+dot(i,-12,4.5,"#eaa469") for i in (-11,11))
        + oval(0,-4,16,13,dark)+oval(0,-4,14.6,11.8,"#d88549")
        + oval(0,5,10,10,cream)+rect(-3,2,6,6,"white",1)+line("M0 3V8","#ac7444")
        + "".join(dot(i,-6,2.6,dark)+dot(i+.8,-6.7,.85,"white")+oval(i*1.66,12,4.5,3.7,"#edab70") for i in (-7,7))
        + oval(-4,0,5,3.8,cream)+oval(4,0,5,3.8,cream)+oval(0,-2,3.5,2.5,dark))
    frog = (oval(0,14,25,5,"#217765")+oval(0,6,18,11,"#365846")
        + oval(0,7,13,9,"#92cc49")+oval(0,9,9,6,cream)
        + oval(0,-1,17,10,"#254839")+oval(0,-1,15.6,9,"#8dd650")
        + "".join(dot(i,-8,8,"#254839")+dot(i,-8,6.8,"#95d854")+dot(i,-8,4.9,amber)
                  + dot(i,-8,3.4,dark)+dot(i+1,-9,1.2,"white")+oval(i,13,4,2,"#b5e858") for i in (-9,9))
        + line("M-6 1Q0 6 6 1",dark,1.5))
    bug = (at(-7,-4,oval(0,0,10,4,"#a6e5e8"),rot=35)+at(7,-4,oval(0,0,10,4,"#a6e5e8"),rot=-35)
        + oval(0,3,6,10,dark)+dot(0,-5,4,dark)+dot(0,9,5,"#ffcf32")+dot(-1,8,3,"#fffb87")
        + line("M0-6L-4-11M0-6L4-11",dark,1.6)) if NIGHT else (
        "".join(at(i*11,y,oval(0,0,12,4,dark)+oval(0,0,10.5,3,"#84dcd3"),rot=i*y*4)
                for i in (-1,1) for y in (-6,3))
        + line("M0-8V17",dark,6)+line("M0-6V16","#ff8458",3)+dot(0,-9,5,dark)
        + dot(-3,-10,2,"#ffc444")+dot(3,-10,2,"#ffc444"))
    tent = (path("M-34 13L-14-19L14-23L36 9L8 15Z","#d95836")
        + path("M-34 13L-14-19L8 15Z","#ffbc3c")+path("M-23 13L-14-11L-3 14Z",dark)
        + path("M-14-18L14-23L18-16L-10-12Z","#ff8742")
        + line("M-37 14L-13-21L10 16M16-24L38 9",cream,1.6)
        + path("M4-6L14-8L19 0L9 2Z","#ffdb69"))
    nest = (line("M-30 12Q0 18 31 10M15 13L30 2","#975a34",4)
        + path("M-24-5Q-21 16 0 14Q21 15 24-5Z","#c78040")+oval(0,-5,24,7,"#e7ae60")
        + oval(0,-5,19,4.3,"#593827")+line("M-22 0L12 10M-12 10L23 0M-15 6L20 3",cream,1.4))
    fish = (path("M-13 0L-24-10L-23 9ZM-8-6L-4-13L5-7L6 7L0 12L-5 5","#ef6543")
        + path("M-16 0Q0-20 19 0Q2 17-16 0","#ffb53d")+path("M-12 3Q3 6 18 0Q2 16-12 3",cream)
        + dot(10,-2,2,dark)+line("M4-6Q1 0 5 6",cream,2))
    cap = (path("M-5-2L-9 16Q0 19 8 16L5-2Z",cream)+oval(0,1,18,5,"#efab76")
        + path("M-19 1Q-18-16-2-17Q15-17 19 1Q0-2-19 1","#fa5544")
        + dot(-8,-8,3,cream)+dot(2,-12,2.6,cream)+dot(9,-6,2,cream))
    tree = rect(-2,1,4,16,"#b86536")+path("M0-21L-12-4H-8L-16 5H-10L-18 12H18L10 5H16L8-4H12Z","#279578")+path("M0-21L-12-4H-8L-16 5H-10L-18 12H0Z","#91d96b")
    flying = (path("M-7 0L-22-29Q-1-26 3-3Z",dark)
              +path("M-10-5L-41-2L-29 5L-13 6Z",dark)
              +oval(-8,0,18,11,dark)+dot(4,-6,12,dark)+oval(6,-5,8,9,cream)
              +dot(6,-7,3,dark)+dot(7,-8,1,"white")
              +path("M12-13Q41-13 38 0L12-3Z",amber)+path("M12-6L38-4V0L12-2Z","#ed6347")
              +anim("beat",path("M-4 2Q-10-28-43-23L-34-17L-38-16L-29-11L-32-10Q-17 4-4 2",dark)
                    +path("M-6 0Q-15-20-34-21Q-15-15-6 0","#486082")))
    owl = (oval(0,1,15,18,dark)+path("M-14-5L-16-20L0-12L16-20L14-5Z",dark)
           +oval(0,7,10,9,"#b5754a")
           +"".join(dot(i,-5,7,cream)+dot(i,-5,4,dark)+dot(i+1,-6,1.5,"white") for i in [-7,7])
           +path("M-4 0H4L0 6Z",amber))
    return define("flight",flying)+"".join(define(k,v) for (k,*_),v in zip(LANG+EVENTS,[wing,bird,snake,pup,frog,bug,tree,fish,cap,tent]))


def fauna(locations):
    # 25 bireye ölçeklenmiş dil payları, her sahne için seçilmiş konumlar.
    out = []
    for (key,_,pct),sites in zip(LANG,locations):
        count = min(round(25*pct/100),len(sites))
        for i in range(count):
            x,y,s = sites[i]
            flying = key == "bird" and i > 0
            body = use("flight" if flying else key,0,0,s,abs(s))
            if key == "wing":
                body = anim("flap",body,.37*i)
            if key == "bug" and NIGHT:
                body = anim("glimmer",dot(0,4,27*s,"url(#glow)")+body,.8*i)
            if key == "bird" and i == 0:
                out.append(at(x,y,anim("bob",body,0)))
            elif flying:   # tukanlar gökyüzünü boydan boya geçer
                out.append(move(use("flight",0,0,abs(s)),f"M120 {y}C300 {y-70} 520 {y+60} 900 {y-25}",17+3*i,5.5*i))
            elif key == "wing":   # kelebekler çiçek arar gibi dolanır
                out.append(at(x,y,move(body,"M0 0C25-35 70-20 45 5S10 40-15 20S-60-5-45-25S-15 20 0 0Z",9+i%4*2,2.3*i)))
            elif key == "bug":
                out.append(at(x,y,move(body,"M0 0Q14-18 26-4T8 16T-18 4T0 0Z",4+i%3,1.1*i)))
            elif key == "frog":   # arada bir zıplar
                out.append(at(x,y,jump(body,"0 0;0 0;9 -24;18 0;18 0;9 -24;0 0;0 0","0;.3;.36;.42;.72;.78;.84;1",6,2.7*i)))
            elif key == "pup":    # yuvasından çıkıp bakar
                out.append(at(x,y,jump(body,"0 9;0 9;0 -7;0 -7;0 9","0;.35;.45;.8;1",5+i,1.9*i)))
            else:                 # yılan süzülür
                out.append(at(x,y,move(body,"M0 0Q10-7 20 0T40 0Q30 7 20 0T0 0Z",7,3*i)))
    return "".join(out)


def weather(x,y,scale,color,light,drop,style="round"):
    r = random.Random(31)
    out = []
    for j,w in enumerate(STORMS):
        if style == "round":
            cloud = (path("M-36 0C-53 0-52-20-38-21Q-34-34-19-31C-8-55 21-44 23-28Q41-29 41-16C55-11 48 0 38 0Z",light)
                    + path("M-38 1C-50 0-55-16-35-18Q-29-32-15-25C-5-43 18-37 18-20Q38-26 39-12C53-9 47 2 35 2Z",color))
        elif style == "pixel":
            cloud = (path("M-44 0V-12H-36V-20H-24V-28H-16V-36H8V-32H16V-24H28V-20H36V-12H44V0Z",light)
                     + path("M-44 0V-8H-32V-16H-20V-24H-12V-28H8V-20H12V-12H24V-16H32V-8H44V0Z",color))
        else:
            cloud = (path("M-45 0L-39-21L-21-23L-10-38L11-40L24-22L35-23L48-7L40 0Z",light)
                     + path("M-45 0L-34-14L-18-16L1-32L14-15L33-17L48-7L40 0Z",color))
        stuff = ""
        for a in range(5):
            streaks = ""
            for b in range(5):
                xx,yy = r.randint(-36,38),r.randint(3,30)
                streaks += f"M{xx} {yy}l-3 10"
            stuff += anim("rain",line(streaks,drop,2.6),a*.19)
        if j == 0:
            stuff += anim("flash",path("M1-3L-13 25H-2L-9 48L15 17H4L14-3Z","#ffdc5a"))
        out.append(at(x(w),y[j],stuff+anim("bob",cloud,2*j),scale))
    return "".join(out)


def counted(key,art):
    return group(art, f'data-object="{key}" data-unit="{UNITS[key][1]}"')


def leaves(x,y,color,pixel=False):
    # Toplam, etkinlik alt türlerinin toplamından bağımsızdır.
    count = (TOTAL+500)//1000
    step = min(12,96/max(1,count))
    leaf = (path("M-5 4V-1H-3V-3H0V-5H5V1H3V3H0V5H-4Z",color) if pixel else
            path("M-4 4Q-7-4 5-6Q6 5-3 5L2-3Z",color))
    body = "".join(at(i*step,0,leaf,step/12) for i in range(count))
    return at(x,y,group(body,f'data-leaves="{count}" data-unit="1000"')
              +label(count*step+2,5,"≈1k / leaf",14,color,600))


def gauge(x,top,water,rate,color):
    # Genişlik iki kıyı arasındaki düşey uzaklıktır (850 px görünümde).
    return group(at(x,top,line(f"M-3 0H3M0 0V{num(water)}M-3 {num(water)}H3",color,1.6)),
                 f'data-pr-per-px="{rate}" data-river-width="{num(water)}"')


def scale_text(key):
    thing,unit = UNITS[key]
    noun = dict(tree="commits",fish="PRs",cap="issues",tent="repo")[key]
    return f"1 {thing} {'≈' if unit>1 else '='} {unit} {noun}"


def caption(key,x,y,wide,style=1,rate=None):
    # x, y sol üst. İki satırdaki metinler, ikonlardan bağımsız olarak tam boyutta.
    name = next(name for k,_,name in EVENTS if k==key)
    title = f"{VALUES[key]:,} {name}"
    detail = scale_text(key)
    if rate:
        detail += f" · {rate} PRs/px"
    font = MONO if style==2 else SANS
    bg,fg,accent,r = {1:("#07192e","#ddf6f4","#ffdc86",9),
                      2:("#29213d","#f4ebff","#ffdf79",0),
                      4:("#322243","#ffe9e1","#ffce80",8)}[style]
    return group(rect(x,y,wide,49,bg,r)+label(x+wide/2,y+20,title,16 if style==2 else 17,accent,700,"middle",font)
        +label(x+wide/2,y+40,detail,14,fg,500,"middle",SANS),f'data-metric="{key}"')


def peak(x,y,pixel=False):
    if not STORMS:
        return ""
    w = STORMS[0]
    xx = x(w)
    center = min(768,max(82,xx))
    flag = (rect(center-72,y,144,26,"#ffdb70",0 if pixel else 13)
            +path(f"M{xx-6} {y+25}h12l-6 7Z","#ffdb70")
            +label(center,y+18,f"Peak · Week {w+1}",15,INK,800,"middle",MONO if pixel else SANS))
    return group(flag,f'data-peak="{w+1}"')


def grid(key,columns,rows):
    # Yerleşime sığmayacak kadar veri gelirse yeni satır aç ve işaretleri küçült.
    count = COUNTS[key]
    rows = max(rows,math.ceil(count/columns))
    for i in range(count):
        row,col = divmod(i,columns)
        n = min(columns,count-row*columns)
        yield (col+(columns-n+1)/2)/columns,(row+.5)/rows,rows


def camp(cx,y,span,s):
    n = COUNTS["tent"]
    return "".join(counted("tent",use("tent",cx+(u-.5)*span,y+(v-.5)*40+5*(u-.5),
                        s*min(1,3/n)*(1+.25*(u-.5)))) for u,v,_ in grid("tent",max(1,n),1))


def fish_at(i,x,y,s,angle=0):
    return counted("fish",at(x,y,anim("swim",use("fish",0,0,(-s if i%5==1 else s),s,angle),i*1.41)))


def river_size(rate,limit=None):
    # Sabit alanda kıyıyı aşan büyüklükler için gösterilen ölçeği de güncelle.
    if limit:
        rate = max(rate,math.ceil(VALUES["fish"]/limit))
    return rate,VALUES["fish"]/rate


def grove(w,d,tree,shrub):
    n = GROVE.get((w,d),0)
    if not n:
        return shrub
    return "".join(counted("tree",tree if i==0 else at((-1)**i*(6+i),2*i,tree,.76)) for i in range(n))


def island():
    r = random.Random(52)
    ink, plum = "#312443","#4c3860"
    sky = [("#d6b4f8","#ffd4c6","#fff2de"),("#85cce8","#ccf6f5","#fbfbe0"),
           ("#f39092","#ffc394","#fff0cd"),("#474170","#95698d","#fab29e")][TIME]
    defs = (wildlife()+grad("sky",*sky)+grad("pool","#148cb3","#21d1c9","#99f4d8")
            +grad("foam","#74ffec",("#97f6f0",.1))
            +grad("glow",("#ffff66",.87),("#fee7a7",0),radial=True))
    for i,(shadow,mid,high) in enumerate([("#176278","#0c997d","#57d78c"),("#155575","#167481","#0eb394"),
                                           ("#563677","#bb4666","#ff8651"),("#276562","#53a64a","#bdda53")]):
        tree = (path("M-2 0V-25H3V-1Z","#644151")+
                path("M0-66L-16-18L0-10L17-22Z",mid)+path("M0-66L0-10L17-22Z",shadow)
                +path("M0-66L-16-18L-5-24Z",high))
        broad = (path("M-2 0V-25H3V-1Z","#644151")+
                 path("M-17-21L-13-42L0-51L15-42L19-22L0-13Z",mid)
                 +path("M0-13V-35L15-42L19-22Z",shadow)
                 +path("M0-35L-13-42L0-51L15-42Z",high))
        defs += define("con"+str(i),tree)+define("broad"+str(i),broad)
    a = [rect(0,0,850,597,"url(#sky)")]
    def poly(points,c):
        return path("M"+"L".join(f"{num(x)} {num(y)}" for x,y in points)+"Z",c)
    def plane(w,d):
        return (228+w*9.57+d*.56,288-w*1.54+d)
    def hx(w): return plane(w+.5,45)[0]
    def cloud(x,y,s):   # soldan sağa boydan boya geçer; x başlangıç konumu
        govde = (path("M-73 2L-39-7L-28-5L0-29L17-26L30-10L49-14L80 3L36 8L-25 8Z","#fff4d7")
                 +path("M-73 2L2-3L25 3L80 3L11 16Z","#f9d6c6"))
        sure = 50/s
        return at(0,y,move(at(0,0,govde,s),"M90 0H960",sure,sure*(x-90)/870))
    a += [fade(.2,dot(361,137,86,WHITE)),dot(361,137,64,"#fff2b0"),cloud(292,149,.91),cloud(461,93,.57),
          cloud(827,119,.87),cloud(266,451,.83),cloud(785,487,.68),cloud(500,513,.44)]
    for i in range(31):
        x,y = r.randint(215,839),r.randrange(20,417)
        a.append(anim("glimmer",at(x,y,path("M0-6L2-1L5 0L1 1L0 6L-1 1L-5 0L-1-1Z",WHITE),r.uniform(.35,1.1)),i*.34))
    a += [fade(.15,oval(534,556,201,14,plum)),fade(.1,oval(534,557,154,8,plum))]
    # Bazalt taban. Ön ve sol yüzler aynı kıyı noktalarını paylaşır.
    for left,count in [(True,10),(False,N)]:
        prev = None
        for k in range(count+1):
            x,y = plane(0,k*18.5) if left else plane(k,185)
            depth = (61+13*math.sin(k)+r.randint(-10,10)) if k not in [0,count] else 61
            bottom = (x+11 if left else x-5,y+depth)
            if prev:
                u,v,foot = prev
                shades = ["#624269","#6d476a","#57375d"] if left else ["#905272","#a05b70","#b66469","#ad646c"]
                a += [poly([(u-1,v-1),(x,y-1),bottom,foot],r.choice(shades)),
                      poly([(u,v+17),bottom,foot],r.choice(["#523656","#723e60","#814763"])),
                      poly([(u-1,v-1),(x,y-1),(x,y+12),(u-1,v+14)],"#84505c" if left else "#d08062")]
            prev = x,y,bottom
    # Kıyının kıvrımı geometrik, iki kıyı arasındaki genişlik PR sayısından gelir.
    def shore(w):
        return 94+7*math.sin(w*.29)+5*math.cos(w*.44)
    def pointrow(d):
        return [plane(w,d(w)) for w in range(N+1)]
    def band(top,base,c):
        return poly(pointrow(top)+pointrow(base)[::-1],c)
    a += [band(lambda w:0,lambda w:185,"#92bc4e")]
    for w in range(N):
        for j in range(3):
            d = j*62
            c = r.choice(["#ecc265","#edb255","#f5ce74"]) if sum(DAYS.get((w,k),0) for k in range(7))<7 else r.choice(["#9fc54f","#88b247","#b8cd54"])
            a.append(poly([plane(w,d),plane(w+1,d),plane(w+1,d+62),plane(w,d+62)],c))
    # İki kıyıyı ekranın y ekseninde aynı miktarda ötele.
    rate,water = river_size(15,43)
    edge = pointrow(shore)
    def ribbon(pad,c):
        x0,y0 = edge[0]
        agiz = (x0+.56*(water+pad), y0+water+pad)
        alt = [(x,y+water+pad) for x,y in edge if x > agiz[0]+2]
        xn,yn = edge[-1]   # sağ uç da aynı eğimle adanın kenarında biter
        son = [(xn-.56*pad,yn-pad),(xn+.56*(water+pad),yn+water+pad)]
        return poly([(x0-.56*pad,y0-pad)]+[(x,y-pad) for x,y in edge[1:-1]]+son+alt[::-1]+[agiz],c)
    a += [ribbon(4,"#ffdb8b"),ribbon(0,"url(#pool)")]
    for w in range(1,N if water else 0,2):
        x,y = edge[w]
        y += r.uniform(.1,.9)*water
        a.append(anim("glimmer",line(f"M{x:.1f} {y:.1f}l11-2","#bdfff5",2),w*.7))
    x,y = edge[0]
    def agiz(t,asagi=0):   # t: 0 arka köşe, 1 ön köşe
        return (x+.56*water*t-3, y+water*t+asagi)
    if water:
        boy = 112
        a += [poly([agiz(0),agiz(1),agiz(1,boy),agiz(0,boy)],"url(#foam)"),
              poly([agiz(0),agiz(.3),agiz(.3,boy-14),agiz(0,boy-14)],"#3fbdd0")]
        for j in range(6):
            ux,uy = agiz((j+.5)/6,2)
            a.append(f'<path d="M{num(ux)} {num(uy)}v{num(boy-8-j%3*9)}" stroke="#fff" stroke-width="2.2" stroke-dasharray="15 13" opacity=".85">'
                     f'<animate attributeName="stroke-dashoffset" from="28" to="0" dur="{num(.5+j%3*.08)}s" repeatCount="indefinite"/></path>')
        a.append(line("M{} {}L{} {}".format(*map(num,agiz(0)+agiz(1))),"#e6fffd",4))   # köpüklü kenar
        for i in range(5):   # döküldüğü yerde pus
            ux,uy = agiz((i+.5)/5,boy)
            a.append(f'<circle cx="{num(ux)}" cy="{num(uy)}" r="6" fill="#fff" opacity=".5">'
                     f'<animate attributeName="r" values="4;13" dur="1.4s" begin="-{num(i*.28)}s" repeatCount="indefinite"/>'
                     f'<animate attributeName="opacity" values=".9;0" dur="1.4s" begin="-{num(i*.28)}s" repeatCount="indefinite"/></circle>')
    a += [cloud(295,518,.5),cloud(342,531,.37)]
    for w in range(0,N,3):
        x,y = plane(w,185)
        for j in range(3):
            h = r.randrange(5,21)
            a.append(at(x+j*3,y-1,path(f"M-2 0H3L1 {h}L-1 {h-2}Z",r.choice(["#427243","#498c52","#599c3f"]))))
    for d in range(7):
        for w in range(N):
            if (w,d) not in DAYS:
                continue
            n = DAYS[w,d]
            u = w+r.uniform(.05,.95)
            dist = (d+.35)*shore(u)/7
            x,y = plane(u,dist)
            if n==0:
                item = at(x,y,path("M0 0L-7-6L-2-4L-2-10L1-3L5-7L3-1Z","#b9753d"),r.uniform(.55,1.08))
            else:
                shrub = path("M-7-2L-5-9L3-12L8-6L7-1L0 2Z","#208862")+path("M-7-2L-5-9L3-12L0-4Z","#7fd550")
                model = r.choice(["con","con","broad"])+str(r.choice([0,0,1,1,2,3]))
                height = [0,.34,.41,.7,1.06][n]*r.uniform(.8,1.17)
                tree = at(0,0,fade(.26,poly([(-9,0),(0,-4),(28,4),(15,7)],"#304b58"))+use(model),height)
                item = at(x,y,anim("wind",grove(w,d,tree,at(0,0,shrub,.65+.4*n)),0) if n<2 else f'<g class="wind" style="animation-delay:-{num((N-w)*.09)}s">{grove(w,d,tree,shrub)}</g>')
            a.append(day(w,d,item))
    a += [camp(344,302,150,.84),dot(346,334,34,"url(#glow)"),
          at(346,338,anim("fire",path("M-7 0Q-11-10 0-22Q-1-12 6-11Q11-2 0 1Z","#ff692d")+path("M-3 0Q-5-6 1-12Q6-3 0 1Z","#ffdf6b"),0))]
    for i in range(5):   # duman
        a.append(f'<circle cx="346" cy="318" r="3" fill="#fff8ee" opacity="0">'
                 + "".join(f'<animate attributeName="{k}" values="{v}" dur="4s" begin="-{num(i*.8)}s" repeatCount="indefinite"/>'
                           for k,v in [("cy","318;250"),("cx","346;372"),("r","3;11"),("opacity","0;.7;0")]) + '</circle>')
    nehir = "M"+"L".join(f"{num(x)} {num(y+water/2)}" for x,y in edge)
    a.append(f'<path d="{nehir}" fill="none" stroke="#d9fffb" stroke-width="2" stroke-dasharray="14 34" opacity=".6">'
             '<animate attributeName="stroke-dashoffset" from="0" to="48" dur="1.6s" repeatCount="indefinite"/></path>')
    for i in range(COUNTS["fish"]):
        fade_uc = f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.06;.94;1" dur="26s" begin="-{num(26*i/COUNTS["fish"])}s" repeatCount="indefinite"/>'
        balik = at(0,(i%3-1)*water*.27,anim("swim",use("fish",0,0,.42),i*1.41))
        a.append(counted("fish",move(fade_uc+balik,nehir,26,26*i/COUNTS["fish"],'rotate="auto"')))
    for u,v,rows in grid("cap",14,2):
        x,y=plane(1.4+50*u,145+38*v)
        mx,my = x+4*math.sin(u*40)+(5 if v>.5 else -5), y+1.9*math.sin(u*90)
        boy = (.48+.07*math.cos(u*31))*2/rows
        # ara sıra, her biri kendi zamanında "boink": dibinden basılıp esner
        boink = ('<animateTransform attributeName="transform" type="scale" values="1 1;1 1;1.25 .7;.82 1.3;1.1 .9;1 1" '
                 f'keyTimes="0;.86;.89;.93;.96;1" dur="{num(r.uniform(4,9))}s" begin="-{num(r.uniform(0,9))}s" repeatCount="indefinite"/>')
        a.append(counted("cap",at(mx,my+16*boy,group(boink+use("cap",0,-16*boy,boy)))))
    a += [weather(hx,[75,87,93],.78,"#765386","#b478a3","#3d6fc4" if not NIGHT else "#9fd8ff","poly"),peak(hx,8)]
    a.append(fauna([[(236,225,.49),(391,177,.52),(445,144,.48),(549,220,.44),(693,260,.44),(777,207,.46)],
        [(261,313,-.92),(464,184,.57),(708,139,.55),(765,284,-.53)],
        [(444,326,-.66),(659,299,.63)],[(400,334,.76),(575,311,.71)],
        [(345,434,.65),(612,388,.63)],
        [(274,354,.56),(315,177,.42),(368,341,.46),(412,160,.56),(397,275,.55),
         (536,274,.49),(576,252,.49),(623,189,.5),(725,289,.61),(734,156,.47)]]))
    # Takvim ön yüz boyunca kesintisiz bir bantta.
    a += [poly([(335,487),(840,406),(840,435),(335,516)],plum)]
    if STORMS:
        a.append(at(*plane(STORMS[0]+.5,198),path("M-7-7H7L0 2Z","#ffe376"),rot=-9))
    for w,m in MONTH:
        x,y = plane(w,217)
        a.append(at(x-9,y,label(0,0,m,14,WHITE,600,"middle"),rot=-9))
    a += [rect(0,0,195,597,ink),label(21,66,f"{TOTAL:,}",53,"#ffca89",800),
          label(22,94,"contributions",20,WHITE,500),leaves(22,116,"#c4eca9"),
          line("M20 134H175","#695377")]
    for i,(key,name,pct) in enumerate(LANG):
        y = 164+74*i
        a += [dot(40,y,21,"#ffddb5"),use(key,40,y,.6),label(70,y+1,name,14,WHITE,700),
              label(180,y+1,f"{pct}%",14,"#ffcd91",700,"end"),rect(70,y+10,109,4,"#614b6e",2),
              rect(70,y+10,pct*109/100,4,"#ffab83",2)]
    a += [line("M328 258L342 284M557 160L581 200M295 530V494M760 499L845 450V388L804 367",ink,2),
          dot(342,284,4,ink),dot(581,200,4,ink),
          dot(295,494,5,WHITE),dot(295,494,3,ink),dot(804,367,5,WHITE),dot(804,367,3,ink),
          caption("tent",245,209,180,4),
          caption("tree",473,112,166,4),caption("fish",211,530,214,4),
          caption("cap",635,497,184,4)]
    save(4,"Sky island",597,defs,a)


DAYS, STORMS, MONTH, TOTAL = calendar(takvim)
N = len(haftalar)

# her dil kendi hayvanını alır; listede olmayan diller boşta kalanları paylaşır
HAYVAN = {"C#": "wing", "JavaScript": "bird", "Python": "snake", "Go": "pup", "GDScript": "frog"}
ilkler = [(ad, n) for ad, n in ist["diller"] if ad != "other"]
bos = [h for h in HAYVAN.values() if h not in {HAYVAN.get(ad) for ad, _ in ilkler}]
toplam_dil = sum(n for _, n in ist["diller"]) or 1
LANG = [(HAYVAN.get(ad) or bos.pop(0), ad, round(100*n/toplam_dil)) for ad, n in ilkler]
LANG.append(("bug", "Other", round(100*dict(ist["diller"]).get("other", 0)/toplam_dil)))

EVENTS = [("tree", ist["commit"], "commits"), ("fish", ist["pr"], "pull requests"),
          ("cap", ist["issue"], "issues"), ("tent", ist["repo"], "repos contributed")]
UNITS = {"tree": ("tree",100), "fish": ("fish",25), "cap": ("mushroom",10),
         "tent": ("tent", max(1, math.ceil(ist["repo"]/3)))}

TIME = ["safak", "gunduz", "aksam", "gece"].index(vakit)
NIGHT = TIME >= 2
configure()
island()
