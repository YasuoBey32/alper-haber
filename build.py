#!/usr/bin/env python3
"""Alper Haber - RSS kaynaklarindan ve ozel haberlerden statik site uretir."""
import hashlib, html, json, os, re, shutil, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

TR = timezone(timedelta(hours=3))
UA = {"User-Agent": "Mozilla/5.0 (AlperHaber)"}
OUT = "site"
SITE_ADI = "ALPER HABER"

T="TRT Haber"; N="NTV"; A="AA"; B="BBC Türkçe"; H="Hürriyet"; HT="Habertürk"; S="Sözcü"; C="Cumhuriyet"; M="Milliyet"; SB="Sabah"
KATEGORILER = [
    ("manset", "Manşet", [(T,"https://www.trthaber.com/manset_articles.rss"),(H,"https://www.hurriyet.com.tr/rss/anasayfa")]),
    ("gundem", "Gündem", [(T,"https://www.trthaber.com/gundem_articles.rss"),(N,"https://www.ntv.com.tr/gundem.rss"),(A,"https://www.aa.com.tr/tr/rss/default?cat=guncel"),(S,"https://www.sozcu.com.tr/feeds-rss-category-gundem"),(C,"https://www.cumhuriyet.com.tr/rss/son_dakika.xml"),(M,"https://www.milliyet.com.tr/rss/rssnew/gundemrss.xml"),(SB,"https://www.sabah.com.tr/rss/gundem.xml"),(H,"https://www.hurriyet.com.tr/rss/gundem")]),
    ("ekonomi", "Ekonomi", [(T,"https://www.trthaber.com/ekonomi_articles.rss"),(N,"https://www.ntv.com.tr/ekonomi.rss"),(H,"https://www.hurriyet.com.tr/rss/ekonomi"),(HT,"https://www.haberturk.com/rss/kategori/ekonomi.xml"),(S,"https://www.sozcu.com.tr/feeds-rss-category-ekonomi"),(C,"https://www.cumhuriyet.com.tr/rss/ekonomi.xml"),(M,"https://www.milliyet.com.tr/rss/rssnew/ekonomirss.xml")]),
    ("dunya", "Dünya", [(T,"https://www.trthaber.com/dunya_articles.rss"),(N,"https://www.ntv.com.tr/dunya.rss"),(A,"https://www.aa.com.tr/tr/rss/default?cat=dunya"),(B,"https://feeds.bbci.co.uk/turkce/rss.xml"),(H,"https://www.hurriyet.com.tr/rss/dunya"),(HT,"https://www.haberturk.com/rss/kategori/dunya.xml"),(S,"https://www.sozcu.com.tr/feeds-rss-category-dunya"),(C,"https://www.cumhuriyet.com.tr/rss/dunya.xml")]),
    ("spor", "Spor", [(T,"https://www.trthaber.com/spor_articles.rss"),(N,"https://www.ntv.com.tr/sporskor.rss"),(A,"https://www.aa.com.tr/tr/rss/default?cat=spor"),(H,"https://www.hurriyet.com.tr/rss/spor"),(HT,"https://www.haberturk.com/rss/kategori/spor.xml"),(S,"https://www.sozcu.com.tr/feeds-rss-category-spor"),(C,"https://www.cumhuriyet.com.tr/rss/spor.xml"),(SB,"https://www.sabah.com.tr/rss/spor.xml")]),
    ("teknoloji", "Teknoloji", [(T,"https://www.trthaber.com/bilim_teknoloji_articles.rss"),(N,"https://www.ntv.com.tr/teknoloji.rss"),(HT,"https://www.haberturk.com/rss/kategori/teknoloji.xml"),(S,"https://www.sozcu.com.tr/feeds-rss-category-bilim-teknoloji"),(M,"https://www.milliyet.com.tr/rss/rssnew/teknolojirss.xml"),(H,"https://www.hurriyet.com.tr/rss/teknoloji")]),
    ("saglik", "Sağlık", [(T,"https://www.trthaber.com/saglik_articles.rss"),(N,"https://www.ntv.com.tr/saglik.rss"),(HT,"https://www.haberturk.com/rss/kategori/saglik.xml"),(S,"https://www.sozcu.com.tr/feeds-rss-category-saglik"),(C,"https://www.cumhuriyet.com.tr/rss/saglik.xml")]),
    ("kultur", "Kültür-Sanat", [(T,"https://www.trthaber.com/kultur_sanat_articles.rss"),(HT,"https://www.haberturk.com/rss/kategori/kultur-sanat.xml"),(S,"https://www.sozcu.com.tr/feeds-rss-category-kultur-sanat"),(C,"https://www.cumhuriyet.com.tr/rss/kultur-sanat.xml")]),
    ("magazin", "Magazin", [(HT,"https://www.haberturk.com/rss/kategori/magazin.xml"),(S,"https://www.sozcu.com.tr/feeds-rss-category-magazin"),(M,"https://www.milliyet.com.tr/rss/rssnew/magazinrss.xml"),(C,"https://www.cumhuriyet.com.tr/rss/magazin.xml")]),
]
KAYNAKLAR = "TRT Haber, NTV, Anadolu Ajansı, BBC Türkçe, Hürriyet, Habertürk, Sözcü, Cumhuriyet, Milliyet ve Sabah"
ARSIV_GUN = 30
SEHIRLER=[("İstanbul",41.01,28.97),("Ankara",39.93,32.86),("İzmir",38.42,27.14),("Bursa",40.19,29.06),("Antalya",36.90,30.70),("Afyon",38.76,30.54)]
SON_DAKIKA = "https://www.trthaber.com/sondakika_articles.rss"
NS = {"media": "http://search.yahoo.com/mrss/"}
ATOM="{http://www.w3.org/2005/Atom}"

def e(s): return html.escape(s or "", quote=True)

def getir(url, t=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=t) as r:
        return r.read()

def temizle(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()

def rss_oku(url, kaynak="TRT Haber", limit=100):
    try:
        root = ET.fromstring(getir(url))
    except Exception as ex:
        print("HATA", url, ex); return []
    out = []
    for en in root.iter(ATOM+"entry"):
        baslik=temizle(en.findtext(ATOM+"title")); l=en.find(ATOM+"link"); link=l.get("href","") if l is not None else ""
        cont=en.findtext(ATOM+"content") or ""; mm=re.search(r'<img[^>]+src="([^"]+)"',cont)
        try: dt=datetime.fromisoformat(en.findtext(ATOM+"published")).astimezone(TR)
        except Exception: dt=datetime.now(TR)
        if baslik and link: out.append(dict(baslik=baslik,ozet=temizle(en.findtext(ATOM+"summary") or cont)[:600],link=link,resim=mm.group(1) if mm else "",tarih=dt,kaynak=kaynak,ozel=False))
        if len(out)>=limit: break
    for it in root.iter("item"):
        baslik = temizle(it.findtext("title"))
        link = (it.findtext("link") or it.findtext("guid") or "").strip()
        desc = it.findtext("description") or ""
        img = ""
        enc = it.find("enclosure")
        if enc is not None: img = enc.get("url", "")
        if not img:
            m = it.find("media:content", NS)
            if m is not None: img = m.get("url", "")
        if not img:
            m = it.find("media:thumbnail", NS)
            if m is not None: img = m.get("url", "").replace("/240/","/800/")
        if not img and it.findtext("image"): img = it.findtext("image").strip()
        if not img:
            mm = re.search(r'<img[^>]+src="([^"]+)"', desc)
            if mm: img = mm.group(1)
        try: dt = parsedate_to_datetime(it.findtext("pubDate")).astimezone(TR)
        except Exception: dt = datetime.now(TR)
        if baslik and link:
            out.append(dict(baslik=baslik, ozet=temizle(desc)[:600], link=link, resim=img,
                            tarih=dt, kaynak=kaynak, ozel=False))
        if len(out) >= limit: break
    simdi = datetime.now(TR); sinir = simdi - timedelta(days=ARSIV_GUN)
    for h in out:
        if h["tarih"] > simdi + timedelta(minutes=5): h["tarih"] = simdi
        h["id"] = hashlib.md5(h["link"].encode()).hexdigest()[:12]
        h["yol"] = f"h/{h['id']}.html"
        if h["ozet"].lower().startswith(h["baslik"].lower()[:30]) and len(h["ozet"]) <= len(h["baslik"]) + 3: h["ozet"] = ""
    return [h for h in out if h["tarih"] > sinir]

def birlestir(kaynaklar, limit=400):
    hepsi, gor = [], set()
    for ad, u in kaynaklar:
        for h in rss_oku(u, ad):
            anahtar = re.sub(r"\W+", "", h["baslik"].lower())[:40]
            if anahtar in gor: continue
            gor.add(anahtar); hepsi.append(h)
    hepsi.sort(key=lambda x: x["tarih"], reverse=True)
    return hepsi[:limit]

def hava():
    try:
        q="&".join(["latitude="+",".join(str(c[1]) for c in SEHIRLER),"longitude="+",".join(str(c[2]) for c in SEHIRLER)])
        d=json.loads(getir("https://api.open-meteo.com/v1/forecast?"+q+"&current=temperature_2m,weather_code"))
        ik=lambda c: "☀️" if c==0 else "⛅" if c<=3 else "🌫️" if c<=48 else "🌧️" if c<=67 else "❄️" if c<=77 else "🌦️" if c<=82 else "🌨️" if c<=86 else "⛈️"
        return [(SEHIRLER[i][0], round(x["current"]["temperature_2m"]), ik(x["current"]["weather_code"])) for i,x in enumerate(d)]
    except Exception as ex: print("hava hatasi",ex); return []

def altin(usd):
    try: return json.loads(getir("https://api.gold-api.com/price/XAU"))["price"]/31.1035*usd
    except Exception as ex: print("altin hatasi",ex); return None

def yahoo(sem):
    try:
        m = json.loads(getir(f"https://query1.finance.yahoo.com/v8/finance/chart/{sem}", 20))["chart"]["result"][0]["meta"]
        return m["regularMarketPrice"], m["chartPreviousClose"]
    except Exception as ex: print("yahoo hatasi", sem, ex); return None

def namaz():
    out = []
    bugun = datetime.now(TR).strftime("%d-%m-%Y")
    for ad, la, lo in SEHIRLER:
        try:
            t = json.loads(getir(f"https://api.aladhan.com/v1/timings/{bugun}?latitude={la}&longitude={lo}&method=13", 20))["data"]["timings"]
            out.append((ad, [t["Fajr"], t["Sunrise"], t["Dhuhr"], t["Asr"], t["Maghrib"], t["Isha"]]))
        except Exception as ex: print("namaz hatasi", ad, ex)
    return out

STOP = set("ve ile için bir bu da de ki mi mu ne ama gibi daha çok en olan oldu son dakika yeni ilk sonra kadar yüzde milyon bin açıkladı dedi geldi verdi var yok tl 2026 2025 karar haber haberi göre olarak üzerine nasıl neden kim hangi ise iki üç dev büyük kupası süper başkanı başkan parti aralık kasım pazartesi salı çarşamba perşembe cuma cumartesi pazar bakan bakanı türkiye türk".split())
def gundem_kelimeleri(lst, n=18):
    say = {}
    for h in lst:
        gor = set()
        for w in re.findall(r"[A-ZÇĞİÖŞÜ][\wçğıöşüÇĞİÖŞÜ']{2,}", h["baslik"]):
            k = w.split("'")[0]
            kl = k.lower()
            if len(k) < 3 or kl in STOP or k in gor: continue
            gor.add(k); say[k] = say.get(k, 0) + 1
    return [k for k, v in sorted(say.items(), key=lambda x: -x[1]) if v >= 3][:n]

def kurlar():
    k = {}
    try:
        root = ET.fromstring(getir("https://www.tcmb.gov.tr/kurlar/today.xml"))
        for c in root.findall("Currency"):
            kod = c.get("Kod")
            if kod in ("USD", "EUR", "GBP"):
                k[kod] = float(c.findtext("ForexSelling"))
    except Exception as ex:
        print("kur hatasi", ex)
    return k

def slugla(s):
    tr = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s.translate(tr).lower()).strip("-")
    return s[:70] or "haber"

def ozel_haberler():
    """ozel/*.md dosyalari: ust kisimda anahtar: deger satirlari, '---' sonra metin."""
    out = []
    if not os.path.isdir("ozel"): return out
    for f in sorted(os.listdir("ozel")):
        if not f.endswith(".md") or f.startswith("_"): continue
        txt = open(os.path.join("ozel", f), encoding="utf-8").read()
        bas, _, govde = txt.partition("\n---\n")
        meta = {}
        for line in bas.splitlines():
            if ":" in line:
                a, b = line.split(":", 1); meta[a.strip().lower()] = b.strip()
        if meta.get("yayinda", "evet").lower() in ("hayir", "hayır", "no"): continue
        try: dt = datetime.strptime(meta.get("tarih", ""), "%Y-%m-%d %H:%M").replace(tzinfo=TR)
        except Exception: dt = datetime.now(TR)
        slug = slugla(meta.get("baslik", f[:-3]))
        out.append(dict(baslik=meta.get("baslik", f[:-3]), ozet=meta.get("ozet", temizle(govde)[:200]),
                        link=f"haber/{slug}.html", yol=f"haber/{slug}.html", id="ozel-"+slug, resim=meta.get("resim", ""), tarih=dt,
                        kaynak=meta.get("yazar", "Alper Haber"), kategori=meta.get("kategori", "Gündem"),
                        govde=govde.strip(), slug=slug, ozel=True, manset=meta.get("manset","").lower()=="evet"))
    out.sort(key=lambda x: x["tarih"], reverse=True)
    return out

SITE_URL = "https://yasuobey32.github.io/alper-haber/"
AYLAR = ["Ocak","Şubat","Mart","Nisan","Mayıs","Haziran","Temmuz","Ağustos","Eylül","Ekim","Kasım","Aralık"]
GUNLER = ["Pazartesi","Salı","Çarşamba","Perşembe","Cuma","Cumartesi","Pazar"]
def uzun_tarih(dt): return f"{dt.day} {AYLAR[dt.month-1]} {dt.year}, {GUNLER[dt.weekday()]}"
def saat(dt):
    if dt.date() == datetime.now(TR).date(): return dt.strftime("%H:%M")
    return f"{dt.day} {AYLAR[dt.month-1][:3]} {dt.strftime('%H:%M')}"
def zt(h): return f'<time data-t="{int(h["tarih"].timestamp())}">{saat(h["tarih"])}</time>'

def resim(h, cls=""):
    if h.get("resim"):
        return f'<img class="{cls}" src="{e(h["resim"])}" alt="{e(h["baslik"])}" loading="lazy" referrerpolicy="no-referrer" onerror="this.outerHTML=\'<div class=&quot;noimg {cls}&quot;><span>AH</span></div>\'">'
    return f'<div class="noimg {cls}"><span>AH</span></div>'

def hedef(h, kok=""):
    return f'href="{e(h["yol"])}"'

def etiket(h):
    return '<span class="rozet">ALPER ÖZEL</span>' if h["ozel"] else f'<span class="kay">{e(h["kaynak"])}</span>'

def kart(h, kok=""):
    return (f'<a class="kart" {hedef(h,kok)} data-q="{e((h["baslik"]+" "+h["ozet"]).lower())}">'
            f'<div class="kimg">{resim(h)}{etiket(h)}</div><h3>{e(h["baslik"])}</h3>'
            f'<span class="meta">{zt(h)}</span></a>')

def liste(h, kok="", n=None):
    num = f'<b class="no">{n}</b>' if n else ""
    return f'<a class="li" {hedef(h,kok)} data-q="{e(h["baslik"].lower())}">{num}<div><h4>{e(h["baslik"])}</h4><span class="meta">{e(h["kaynak"])} · {zt(h)}</span></div></a>'

FAV = "data:image/svg+xml," + urllib.request.quote('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#e30613"/><text x="32" y="44" font-family="Arial Black,Arial" font-weight="900" font-size="30" fill="#fff" text-anchor="middle">AH</text></svg>')
SURUM = datetime.now(TR).strftime("%Y%m%d%H%M")
if os.path.exists("CNAME"): SITE_URL = "https://" + open("CNAME").read().strip() + "/"
KATAD = {k: ad for k, ad, _ in KATEGORILER}

def sayfa(baslik, govde, kok="", aciklama="Türkiye'den ve dünyadan son dakika haberleri, gündem, ekonomi, spor, magazin ve teknoloji haberleri", resim_url="", ust=None, yol="", ekbas=""):
    now = datetime.now(TR)
    nav = "".join(f'<a href="kategori/{k}.html">{ad}</a>' for k, ad, _ in KATEGORILER[1:])
    havastr = "".join(f'<span>{ik} {sh} <b>{d}°</b></span>' for sh, d, ik in (ust or {}).get("hava", []))
    piyasa = "".join(f'<span><i>{a}</i> {v}</span>' for a, v in (ust or {}).get("piyasa", []))
    og = f'<meta property="og:image" content="{e(resim_url)}">' if resim_url else ""
    return f"""<!doctype html><html lang="tr"><head><meta charset="utf-8"><base href="{kok or './'}">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(baslik)}</title>
<meta name="description" content="{e(aciklama[:300])}"><meta name="theme-color" content="#e30613"><link rel="canonical" href="{SITE_URL}{yol}">
<meta property="og:type" content="website"><meta property="og:url" content="{SITE_URL}{yol}"><meta property="og:title" content="{e(baslik)}"><meta property="og:description" content="{e(aciklama[:300])}"><meta property="og:site_name" content="Alper Haber"><meta property="og:locale" content="tr_TR">{og}
<meta name="twitter:card" content="summary_large_image"><link rel="icon" href="{FAV}"><link rel="manifest" href="manifest.json"><link rel="apple-touch-icon" href="icon.svg">
<link rel="alternate" type="application/rss+xml" title="Alper Haber" href="rss.xml">
<script>try{{if(localStorage.k==='d')document.documentElement.classList.add('dark')}}catch(e){{}}</script>
<link rel="stylesheet" href="style.css?v={SURUM}">{ekbas}</head><body>
<div class="ust"><div class="w ustic"><span>{uzun_tarih(now)}</span><div class="hava">{havastr}</div><button id="tema" aria-label="Karanlık mod">◐</button></div></div>
<header class="bas"><div class="w basic"><a class="logo" href="index.html"><span class="lk">AH</span><span><b>ALPER</b>HABER<small>Türkiye'nin yeni haber adresi</small></span></a>
<input id="ara" type="search" placeholder="Haberlerde ara..."></div>
<nav class="nav"><div class="w navic"><a href="index.html">Ana Sayfa</a>{nav}<a href="arsiv/index.html">Arşiv</a><a class="oz" href="index.html#ozel">Alper Özel</a></div></nav></header>
{('<div class="piyasa"><div class="w piyic">'+piyasa+'</div></div>') if piyasa else ''}
{govde}
<footer><div class="w fic"><div><div class="logo"><span class="lk">AH</span><span><b>ALPER</b>HABER</span></div>
<p>Türkiye'den ve dünyadan son dakika haberleri. Site gün boyu otomatik güncellenir.</p></div>
<div class="fnav">{nav}<a href="arsiv/index.html">Haber Arşivi</a><a href="rss.xml">RSS</a></div>
<div><p>Haber başlıkları ve özetleri {KAYNAKLAR} RSS servislerinden derlenir; her haberde orijinal kaynağa bağlantı verilir. Alper Özel içerikler Alper Haber'e aittir.</p>
<p>Son güncelleme: {now.strftime('%d.%m.%Y %H:%M')}</p><p>© {now.year} Alper Haber</p></div></div></footer>
<script src="app.js?v={SURUM}"></script></body></html>"""

def blok_kategori(k, ad, lst, kok=""):
    if not lst: return ""
    b = lst[0]
    return (f'<section id="{k}" class="blok w"><div class="bh"><h2 class="bt">{ad}</h2><a class="tum" href="kategori/{k}.html">Tümü ›</a></div><div class="kat">'
            f'<a class="buyuk" {hedef(b)} data-q="{e(b["baslik"].lower())}">{resim(b)}<div class="btxt">{etiket(b)}<h3>{e(b["baslik"])}</h3><p>{e(b["ozet"][:170])}</p><span class="meta">{zt(b)}</span></div></a>'
            f'<div class="grid">{"".join(kart(h) for h in lst[1:7])}</div>'
            f'<div class="yanl">{"".join(liste(h) for h in lst[7:13])}</div></div></section>')

def ser(h):
    return {k: (h[k].isoformat() if k == "tarih" else h[k]) for k in ("id","baslik","ozet","link","resim","tarih","kaynak","kat")}
def deser(d):
    d = dict(d); d["tarih"] = datetime.fromisoformat(d["tarih"]).astimezone(TR); d["ozel"] = False; d["yol"] = f"h/{d['id']}.html"; return d

def arsiv_yukle():
    eski = {}
    kaynaklar = []
    if os.path.exists("data/arsiv.json"): kaynaklar.append(("yerel", lambda: open("data/arsiv.json", encoding="utf-8").read()))
    kaynaklar.append(("site", lambda: getir(SITE_URL + "arsiv.json", 40).decode("utf-8")))
    for ad, f in kaynaklar:
        for _ in range(3):
            try:
                for d in json.loads(f()): eski.setdefault(d["id"], deser(d))
                print("arsiv", ad, len(eski)); break
            except Exception as ex: print("arsiv okunamadi", ad, ex)
    return eski

SAYFA_BOY = 48
def sayfalama(k, n, toplam):
    if toplam <= 1: return ""
    lnk = lambda i: f"kategori/{k}.html" if i == 1 else f"kategori/{k}-{i}.html"
    return '<div class="sayfalar w">' + "".join(f'<a class="{"on" if i==n else ""}" href="{lnk(i)}">{i}</a>' for i in range(1, toplam+1)) + '</div>'

def main():
    veri = {k: birlestir(u) for k, _, u in KATEGORILER}
    for k in veri:
        for h in veri[k]: h["kat"] = k
    sd = rss_oku(SON_DAKIKA, limit=20) or veri["gundem"][:15]
    ozel = ozel_haberler()
    kur = kurlar()
    piyasa = []
    for k, ad in (("USD","DOLAR"),("EUR","EURO"),("GBP","STERLİN")):
        if k in kur: piyasa.append((ad, f"{kur[k]:.4f}".replace(".", ",")))
    if "USD" in kur:
        g = altin(kur["USD"])
        if g: piyasa.append(("GRAM ALTIN", f"{g:,.0f} ₺".replace(",", ".")))
    def deg(a, b): 
        p = (a - b) / b * 100 if b else 0
        return f' <em class="{"up" if p>=0 else "dn"}">{"▲" if p>=0 else "▼"} %{abs(p):.2f}</em>'.replace(".", ",")
    bx = yahoo("XU100.IS")
    if bx: piyasa.append(("BIST 100", f"{bx[0]:,.0f}".replace(",", ".") + deg(*bx)))
    bt = yahoo("BTC-USD")
    if bt and "USD" in kur: piyasa.append(("BITCOIN", f"{bt[0]*kur['USD']:,.0f} ₺".replace(",", ".") + deg(*bt)))
    ust = {"hava": hava(), "piyasa": piyasa}
    vakit = namaz()

    # arsiv: onceki yayinlardaki haberler + yenileri
    arsiv = arsiv_yukle()
    for k, _, _ in KATEGORILER:
        for h in veri[k]:
            if h["id"] in arsiv and arsiv[h["id"]]["kat"] != "manset": continue
            arsiv[h["id"]] = h
    for h in sd:
        h["kat"] = "gundem"; arsiv.setdefault(h["id"], h)
    sinir = datetime.now(TR) - timedelta(days=ARSIV_GUN)
    tumu = sorted([h for h in arsiv.values() if h["tarih"] > sinir], key=lambda x: x["tarih"], reverse=True)
    # baslik tekrarlarini ele
    gor, temiz = set(), []
    for h in tumu:
        a = re.sub(r"\W+", "", h["baslik"].lower())[:40]
        if a in gor: continue
        gor.add(a); temiz.append(h)
    tumu = temiz
    katlist = {k: [h for h in tumu if h["kat"] == k] for k, _, _ in KATEGORILER}

    if os.path.isdir(OUT): shutil.rmtree(OUT)
    for d in ("haber", "kategori", "h", "arsiv"): os.makedirs(f"{OUT}/{d}")
    shutil.copy("static/style.css", f"{OUT}/style.css"); shutil.copy("static/app.js", f"{OUT}/app.js")
    os.makedirs("data", exist_ok=True)
    js = json.dumps([ser(h) for h in tumu], ensure_ascii=False, separators=(",", ":"))
    open("data/arsiv.json", "w", encoding="utf-8").write(js); open(f"{OUT}/arsiv.json", "w", encoding="utf-8").write(js)

    mlist = veri["manset"] or katlist["manset"]
    manset = ([h for h in ozel if h["manset"]] + mlist)[:15]
    yan = mlist[15:19] if len(mlist) > 18 else katlist["gundem"][:4]
    ticker = "".join(f'<a {hedef(h)}><b>{saat(h["tarih"])}</b> {e(h["baslik"])}</a>' for h in sd)
    slides = "".join(f'<a class="slide{" on" if i==0 else ""}" {hedef(h)}>{resim(h,"simg")}<div class="stxt">{etiket(h)}<h2>{e(h["baslik"])}</h2></div></a>' for i, h in enumerate(manset))
    noktalar = "".join(f'<button class="{"on" if i==0 else ""}" data-i="{i}">{i+1}</button>' for i in range(len(manset)))
    yanlar = "".join(f'<a class="yan" {hedef(h)}>{resim(h)}<h3>{e(h["baslik"])}</h3></a>' for h in yan)
    son = [h for h in tumu if h["kat"] != "manset"]
    sonlar = "".join(liste(h) for h in son[:12])

    etiketler = gundem_kelimeleri([h for h in tumu if h["tarih"] > datetime.now(TR) - timedelta(days=1)])
    vk = ""
    if vakit:
        sec = "".join(f'<option value="{i}">{a}</option>' for i, (a, _) in enumerate(vakit))
        tablolar = "".join(f'<div class="vt" data-i="{i}"{"" if i==0 else " hidden"}>' + "".join(f'<div><span>{ad}</span><b>{t}</b></div>' for ad, t in zip(["İmsak","Güneş","Öğle","İkindi","Akşam","Yatsı"], v)) + '</div>' for i, (_, v) in enumerate(vakit))
        vk = f'<div class="wid"><div class="bh"><h2 class="bt">Namaz Vakitleri</h2><select id="vsec">{sec}</select></div>{tablolar}<p class="kucuk" id="vkalan"></p></div>'
    pk = "".join(f'<div><span>{a}</span><b>{v}</b></div>' for a, v in piyasa)
    etk = "".join(f'<a href="#" data-ara="{e(k)}">#{e(k)}</a>' for k in etiketler)
    widgetlar = f'<section class="w widler">{vk}<div class="wid"><div class="bh"><h2 class="bt">Piyasalar</h2></div><div class="pk">{pk}</div><p class="kucuk">TCMB, Yahoo Finance ve gold-api verileri; yatırım tavsiyesi değildir.</p></div><div class="wid"><div class="bh"><h2 class="bt">Gündemdekiler</h2></div><div class="etk">{etk}</div></div></section>'
    ozelblok = ""
    if ozel:
        ozelblok = f'<section id="ozel" class="blok w ozelb"><div class="bh"><h2 class="bt">Alper Özel</h2></div><div class="grid g4">{"".join(kart(h) for h in ozel[:8])}</div></section>'
    bloklar = "".join(blok_kategori(k, ad, katlist[k]) for k, ad, _ in KATEGORILER[1:])
    gunler = sorted({h["tarih"].date() for h in tumu}, reverse=True)
    dun = "".join(f'<a href="arsiv/{g.isoformat()}.html">{g.day} {AYLAR[g.month-1]} {g.year}</a>' for g in gunler[:14])
    govde = f"""<div class="sd"><div class="w sdic"><span class="sdl">SON DAKİKA</span><div class="tick"><div class="tickic">{ticker}{ticker}</div></div></div></div>
<section class="w ust-alan"><div class="slider">{slides}<div class="noktalar">{noktalar}</div></div><div class="yanlar">{yanlar}</div></section>
<section class="w ikili"><div class="bh"><h2 class="bt">En Son Haberler</h2><a class="tum" href="arsiv/index.html">Tüm haberler ›</a></div><div class="sonlar">{sonlar}</div></section>
{widgetlar}{ozelblok}{bloklar}
<section class="w blok"><div class="bh"><h2 class="bt">Haber Arşivi</h2></div><div class="gunler">{dun}</div></section><div id="bos" class="w" hidden>Aramanızla eşleşen haber yok.</div>"""
    ilk_resim = next((h["resim"] for h in manset if h.get("resim")), "")
    ld = '<script type="application/ld+json">' + json.dumps({"@context":"https://schema.org","@type":"NewsMediaOrganization","name":"Alper Haber","url":SITE_URL}, ensure_ascii=False) + '</script>'
    open(f"{OUT}/index.html", "w", encoding="utf-8").write(sayfa("Alper Haber - Son Dakika Haberler, Güncel Haberler", govde, resim_url=ilk_resim, ust=ust, ekbas=ld))

    # kategori sayfalari (sayfalamali)
    for k, ad, _ in KATEGORILER[1:]:
        lst = katlist[k]
        if not lst: continue
        ilk = lst[:13]; kalan = lst[13:]
        toplam = 1 + (len(kalan) + SAYFA_BOY - 1) // SAYFA_BOY if len(kalan) > SAYFA_BOY else 1
        toplam = min(toplam, 20)
        for n in range(1, toplam + 1):
            if n == 1:
                ust_k = (f'<div class="kat">'
                     f'<a class="buyuk" {hedef(lst[0])} data-q="{e(lst[0]["baslik"].lower())}">{resim(lst[0])}<div class="btxt">{etiket(lst[0])}<h3>{e(lst[0]["baslik"])}</h3><p>{e(lst[0]["ozet"][:200])}</p><span class="meta">{zt(lst[0])}</span></div></a>'
                     f'<div class="grid">{"".join(kart(h) for h in lst[1:7])}</div><div class="yanl">{"".join(liste(h) for h in lst[7:13])}</div></div>')
                parca = kalan[:SAYFA_BOY]
            else:
                ust_k = ""; parca = kalan[(n-1)*SAYFA_BOY:n*SAYFA_BOY]
            g = (f'<section class="blok w"><div class="bh"><h1 class="bt">{ad} Haberleri{" - Sayfa "+str(n) if n>1 else ""}</h1></div>{ust_k}'
                 f'<div class="grid g4" style="margin-top:14px">{"".join(kart(h) for h in parca)}</div></section>{sayfalama(k,n,toplam)}<div id="bos" class="w" hidden>Aramanızla eşleşen haber yok.</div>')
            dosya = f"kategori/{k}.html" if n == 1 else f"kategori/{k}-{n}.html"
            open(f"{OUT}/{dosya}", "w", encoding="utf-8").write(sayfa(f"{ad} Haberleri{' - Sayfa '+str(n) if n>1 else ''} - Alper Haber", g, kok="../", aciklama=f"Son dakika {ad.lower()} haberleri ve güncel gelişmeler", ust=ust, yol=dosya))

    # arsiv sayfalari
    gunluk = {}
    for h in tumu: gunluk.setdefault(h["tarih"].date(), []).append(h)
    for gun, lst in gunluk.items():
        baslik = f"{gun.day} {AYLAR[gun.month-1]} {gun.year} {GUNLER[gun.weekday()]} Haberleri"
        bolum = ""
        for k, ad, _ in KATEGORILER:
            kl = [h for h in lst if h["kat"] == k]
            if kl: bolum += f'<section class="blok"><div class="bh"><h2 class="bt">{"Öne Çıkanlar" if k=="manset" else ad}</h2></div><div class="grid g4">{"".join(kart(h) for h in kl)}</div></section>'
        g = f'<div class="w"><div class="bh" style="margin-top:16px"><h1 class="bt">{baslik}</h1></div><p class="aciklama">{len(lst)} haber</p>{bolum}<div class="gunler">{dun}</div></div><div id="bos" class="w" hidden>Aramanızla eşleşen haber yok.</div>'
        open(f"{OUT}/arsiv/{gun.isoformat()}.html", "w", encoding="utf-8").write(sayfa(baslik + " - Alper Haber Arşiv", g, kok="../", aciklama=f"{baslik}: gündem, ekonomi, dünya, spor ve daha fazlası", ust=ust, yol=f"arsiv/{gun.isoformat()}.html"))
    tg = "".join(f'<a href="arsiv/{g.isoformat()}.html">{g.day} {AYLAR[g.month-1]} {g.year} <small>{len(gunluk[g])} haber</small></a>' for g in gunler)
    open(f"{OUT}/arsiv/index.html", "w", encoding="utf-8").write(sayfa("Haber Arşivi - Alper Haber", f'<div class="w"><div class="bh" style="margin-top:16px"><h1 class="bt">Haber Arşivi</h1></div><div class="gunler buyukg">{tg}</div></div>', kok="../", aciklama="Geçmiş günlerin haberleri", ust=ust, yol="arsiv/index.html"))

    # haber detay sayfalari
    for h in tumu:
        ilgili = [x for x in katlist.get(h["kat"], []) if x["id"] != h["id"]][:8]
        ozet = h["ozet"] or h["baslik"]
        g = (f'<div class="w detay"><article class="makale"><div class="kirinti"><a href="index.html">Ana Sayfa</a> › <a href="kategori/{h["kat"] if h["kat"]!="manset" else "gundem"}.html">{KATAD.get(h["kat"] if h["kat"]!="manset" else "gundem")}</a></div>'
             f'<h1>{e(h["baslik"])}</h1><div class="meta">{e(h["kaynak"])} · {h["tarih"].strftime("%d.%m.%Y %H:%M")} · {zt(h)}</div>'
             f'{resim(h,"mimg") if h["resim"] else ""}<p class="spot">{e(ozet)}</p>'
             f'<a class="devam" href="{e(h["link"])}" target="_blank" rel="noopener nofollow">Haberin devamı: {e(h["kaynak"])} ›</a>'
             f'<div class="paylas"><a target="_blank" rel="noopener" href="https://wa.me/?text={urllib.request.quote(h["baslik"]+" "+SITE_URL+h["yol"])}">WhatsApp</a><a target="_blank" rel="noopener" href="https://twitter.com/intent/tweet?text={urllib.request.quote(h["baslik"])}&url={urllib.request.quote(SITE_URL+h["yol"])}">X</a><a target="_blank" rel="noopener" href="https://www.facebook.com/sharer/sharer.php?u={urllib.request.quote(SITE_URL+h["yol"])}">Facebook</a></div></article>'
             f'<aside class="yanl sdyan"><div class="bh"><h2 class="bt">Son Dakika</h2></div>{"".join(liste(x) for x in son[:8])}</aside></div>'
             f'<section class="w blok"><div class="bh"><h2 class="bt">İlgili Haberler</h2></div><div class="grid g4">{"".join(kart(x) for x in ilgili)}</div></section>')
        ldh = '<script type="application/ld+json">' + json.dumps({"@context":"https://schema.org","@type":"NewsArticle","headline":h["baslik"][:110],"datePublished":h["tarih"].isoformat(),"description":ozet[:300],"isBasedOn":h["link"],"author":{"@type":"Organization","name":h["kaynak"]},"publisher":{"@type":"Organization","name":"Alper Haber"},"mainEntityOfPage":SITE_URL+h["yol"],**({"image":[h["resim"]]} if h["resim"] else {})}, ensure_ascii=False) + '</script>'
        open(f"{OUT}/{h['yol']}", "w", encoding="utf-8").write(sayfa(h["baslik"] + " - Alper Haber", g, kok="../", aciklama=ozet, resim_url=h["resim"], ust=ust, yol=h["yol"], ekbas=ldh))

    for h in ozel:
        paragraflar = "".join(f"<p>{e(p.strip())}</p>" for p in h["govde"].split("\n\n") if p.strip())
        paylas = urllib.request.quote(SITE_URL + h["link"])
        ldo = '<script type="application/ld+json">' + json.dumps({"@context":"https://schema.org","@type":"NewsArticle","headline":h["baslik"],"datePublished":h["tarih"].isoformat(),"author":{"@type":"Person","name":h["kaynak"]},"publisher":{"@type":"Organization","name":"Alper Haber"},**({"image":[h["resim"]]} if h["resim"] else {})}, ensure_ascii=False) + '</script>'
        g = (f'<div class="w detay"><article class="makale"><span class="rozet2">ALPER ÖZEL · {e(h["kategori"])}</span><h1>{e(h["baslik"])}</h1>'
             f'<p class="spot">{e(h["ozet"])}</p><div class="meta">{e(h["kaynak"])} · {h["tarih"].strftime("%d.%m.%Y %H:%M")}</div>'
             f'<div class="paylas"><a target="_blank" rel="noopener" href="https://wa.me/?text={paylas}">WhatsApp</a><a target="_blank" rel="noopener" href="https://twitter.com/intent/tweet?url={paylas}">X</a><a target="_blank" rel="noopener" href="https://www.facebook.com/sharer/sharer.php?u={paylas}">Facebook</a></div>'
             f'{resim(h,"mimg") if h["resim"] else ""}{paragraflar}</article>'
             f'<aside class="yanl sdyan"><div class="bh"><h2 class="bt">Son Dakika</h2></div>{"".join(liste(x) for x in son[:8])}</aside></div>'
             f'<section class="w blok"><div class="bh"><h2 class="bt">Diğer Haberler</h2></div><div class="grid g4">{"".join(kart(x) for x in son[:8])}</div></section>')
        open(f"{OUT}/haber/{h['slug']}.html", "w", encoding="utf-8").write(sayfa(h["baslik"] + " - Alper Haber", g, kok="../", aciklama=h["ozet"], resim_url=h["resim"], ust=ust, yol=h["link"], ekbas=ldo))

    rssl = sorted(ozel + son[:60], key=lambda x: x["tarih"], reverse=True)
    items = "".join(f'<item><title>{e(h["baslik"])}</title><link>{SITE_URL}{h["yol"]}</link><guid>{SITE_URL}{h["yol"]}</guid><description>{e(h["ozet"])}</description><pubDate>{h["tarih"].strftime("%a, %d %b %Y %H:%M:%S +0300")}</pubDate></item>' for h in rssl)
    open(f"{OUT}/rss.xml", "w", encoding="utf-8").write(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Alper Haber</title><link>{SITE_URL}</link><description>Alper Haber son dakika haberleri</description><language>tr</language>{items}</channel></rss>')
    bugun = datetime.now(TR).date().isoformat()
    urls = [(SITE_URL, bugun)] + [(f"{SITE_URL}kategori/{k}.html", bugun) for k,_,_ in KATEGORILER[1:]] + [(f"{SITE_URL}arsiv/{g.isoformat()}.html", g.isoformat()) for g in gunler] + [(SITE_URL + h["link"], h["tarih"].date().isoformat()) for h in ozel] + [(SITE_URL + h["yol"], h["tarih"].date().isoformat()) for h in tumu]
    open(f"{OUT}/sitemap.xml", "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{u}</loc><lastmod>{d}</lastmod></url>" for u, d in urls) + "</urlset>")
    open(f"{OUT}/robots.txt", "w").write(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}sitemap.xml\n")
    open(f"{OUT}/.nojekyll", "w").write("")
    open(f"{OUT}/404.html", "w", encoding="utf-8").write(sayfa("Sayfa bulunamadı - Alper Haber", f'<div class="w makale" style="margin:20px auto"><h1>Sayfa bulunamadı</h1><p>Aradığınız haber kaldırılmış olabilir.</p><a class="devam" href="index.html">Ana sayfaya dön ›</a></div>', kok=SITE_URL, ust=ust))
    if os.path.exists("CNAME"): shutil.copy("CNAME", f"{OUT}/CNAME")
    ikon = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect width="512" height="512" rx="96" fill="#e30613"/><text x="256" y="340" font-family="Arial Black,Arial" font-weight="900" font-size="230" fill="#fff" text-anchor="middle">AH</text></svg>'
    open(f"{OUT}/icon.svg", "w").write(ikon)
    open(f"{OUT}/manifest.json", "w", encoding="utf-8").write(json.dumps({"name":"Alper Haber","short_name":"Alper Haber","start_url":"./","display":"standalone","background_color":"#ffffff","theme_color":"#e30613","lang":"tr","icons":[{"src":"icon.svg","sizes":"any","type":"image/svg+xml","purpose":"any maskable"}]}, ensure_ascii=False))
    # IndexNow: Bing/Yandex'e yeni URL'leri bildir
    if os.path.exists("static/indexnow.txt"):
        key = open("static/indexnow.txt").read().strip()
        open(f"{OUT}/{key}.txt", "w").write(key)
        os.makedirs("data", exist_ok=True)
        bildirilen = set(open("data/indexnow.txt").read().split()) if os.path.exists("data/indexnow.txt") else set()
        yeni = [u for u, _ in urls if u not in bildirilen][:9000]
        open("data/indexnow_bekleyen.json", "w").write(json.dumps({"host": SITE_URL.split("/")[2], "key": key, "keyLocation": f"{SITE_URL}{key}.txt", "urlList": yeni}))
        print("indexnow bekleyen:", len(yeni))
    print("tamam:", {k: len(v) for k, v in katlist.items()}, "toplam:", len(tumu), "gun:", len(gunler), "ozel:", len(ozel))

if __name__ == "__main__":
    main()
