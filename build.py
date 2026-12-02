#!/usr/bin/env python3
"""Alper Haber - RSS kaynaklarindan ve ozel haberlerden statik site uretir."""
import html, json, os, re, shutil, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

TR = timezone(timedelta(hours=3))
UA = {"User-Agent": "Mozilla/5.0 (AlperHaber)"}
OUT = "site"
SITE_ADI = "ALPER HABER"

T="TRT Haber"; N="NTV"; A="AA"; B="BBC Türkçe"
KATEGORILER = [
    ("manset", "Manşet", [(T,"https://www.trthaber.com/manset_articles.rss")]),
    ("gundem", "Gündem", [(T,"https://www.trthaber.com/gundem_articles.rss"),(N,"https://www.ntv.com.tr/gundem.rss"),(A,"https://www.aa.com.tr/tr/rss/default?cat=guncel")]),
    ("ekonomi", "Ekonomi", [(T,"https://www.trthaber.com/ekonomi_articles.rss"),(N,"https://www.ntv.com.tr/ekonomi.rss")]),
    ("dunya", "Dünya", [(T,"https://www.trthaber.com/dunya_articles.rss"),(N,"https://www.ntv.com.tr/dunya.rss"),(A,"https://www.aa.com.tr/tr/rss/default?cat=dunya"),(B,"https://feeds.bbci.co.uk/turkce/rss.xml")]),
    ("spor", "Spor", [(T,"https://www.trthaber.com/spor_articles.rss"),(N,"https://www.ntv.com.tr/sporskor.rss"),(A,"https://www.aa.com.tr/tr/rss/default?cat=spor")]),
    ("teknoloji", "Teknoloji", [(T,"https://www.trthaber.com/bilim_teknoloji_articles.rss"),(N,"https://www.ntv.com.tr/teknoloji.rss")]),
    ("saglik", "Sağlık", [(T,"https://www.trthaber.com/saglik_articles.rss"),(N,"https://www.ntv.com.tr/saglik.rss")]),
    ("kultur", "Kültür-Sanat", [(T,"https://www.trthaber.com/kultur_sanat_articles.rss")]),
]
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

def rss_oku(url, kaynak="TRT Haber", limit=30):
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
        if baslik and link: out.append(dict(baslik=baslik,ozet=temizle(en.findtext(ATOM+"summary") or cont)[:260],link=link,resim=mm.group(1) if mm else "",tarih=dt,kaynak=kaynak,ozel=False))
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
            out.append(dict(baslik=baslik, ozet=temizle(desc)[:260], link=link, resim=img,
                            tarih=dt, kaynak=kaynak, ozel=False))
        if len(out) >= limit: break
    return out

def birlestir(kaynaklar, limit=40):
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
                        link=f"haber/{slug}.html", resim=meta.get("resim", ""), tarih=dt,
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
    return (f'href="{kok}{e(h["link"])}"' if h["ozel"] else f'href="{e(h["link"])}" target="_blank" rel="noopener"')

def etiket(h):
    return '<span class="rozet">ALPER ÖZEL</span>' if h["ozel"] else f'<span class="kay">{e(h["kaynak"])}</span>'

def kart(h, kok=""):
    return (f'<a class="kart" {hedef(h,kok)} data-q="{e((h["baslik"]+" "+h["ozet"]).lower())}">'
            f'<div class="kimg">{resim(h)}{etiket(h)}</div><h3>{e(h["baslik"])}</h3>'
            f'<span class="meta">{zt(h)}</span></a>')

def liste(h, kok="", n=None):
    num = f'<b class="no">{n}</b>' if n else ""
    return f'<a class="li" {hedef(h,kok)} data-q="{e(h["baslik"].lower())}">{num}<div><h4>{e(h["baslik"])}</h4><span class="meta">{e(h["kaynak"])} · {zt(h)}</span></div></a>'

CSS = open("static/style.css", encoding="utf-8").read()
JS = open("static/app.js", encoding="utf-8").read()
FAV = "data:image/svg+xml," + urllib.request.quote('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#e30613"/><text x="32" y="44" font-family="Arial Black,Arial" font-weight="900" font-size="30" fill="#fff" text-anchor="middle">AH</text></svg>')

def sayfa(baslik, govde, kok="", aciklama="Türkiye'den ve dünyadan son dakika haberleri, gündem, ekonomi, spor ve teknoloji", resim_url="", ust=None):
    now = datetime.now(TR)
    nav = "".join(f'<a href="{kok}kategori/{k}.html">{ad}</a>' for k, ad, _ in KATEGORILER[1:])
    havastr = "".join(f'<span>{ik} {sh} <b>{d}°</b></span>' for sh, d, ik in (ust or {}).get("hava", []))
    piyasa = "".join(f'<span><i>{a}</i> {v}</span>' for a, v in (ust or {}).get("piyasa", []))
    og = f'<meta property="og:image" content="{e(resim_url)}">' if resim_url else ""
    return f"""<!doctype html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(baslik)}</title>
<meta name="description" content="{e(aciklama)}"><meta name="theme-color" content="#e30613">
<meta property="og:title" content="{e(baslik)}"><meta property="og:description" content="{e(aciklama)}"><meta property="og:site_name" content="Alper Haber">{og}
<meta name="twitter:card" content="summary_large_image"><link rel="icon" href="{FAV}">
<link rel="alternate" type="application/rss+xml" title="Alper Haber" href="{kok}rss.xml">
<script>try{{if(localStorage.k==='d')document.documentElement.classList.add('dark')}}catch(e){{}}</script>
<style>{CSS}</style></head><body>
<div class="ust"><div class="w ustic"><span>{uzun_tarih(now)}</span><div class="hava">{havastr}</div><button id="tema" aria-label="Karanlık mod">◐</button></div></div>
<header class="bas"><div class="w basic"><a class="logo" href="{kok}index.html"><span class="lk">AH</span><span><b>ALPER</b>HABER<small>Türkiye'nin yeni haber adresi</small></span></a>
<input id="ara" type="search" placeholder="Haberlerde ara..."></div>
<nav class="nav"><div class="w navic"><a href="{kok}index.html">Ana Sayfa</a>{nav}<a class="oz" href="{kok}index.html#ozel">Alper Özel</a></div></nav></header>
{('<div class="piyasa"><div class="w piyic">'+piyasa+'</div></div>') if piyasa else ''}
{govde}
<footer><div class="w fic"><div><div class="logo"><span class="lk">AH</span><span><b>ALPER</b>HABER</span></div>
<p>Türkiye'den ve dünyadan son dakika haberleri. Site gün boyu otomatik güncellenir.</p></div>
<div class="fnav">{nav}</div>
<div><p>Haberler TRT Haber, NTV, Anadolu Ajansı ve BBC Türkçe RSS servislerinden derlenir; başlıklar kaynak sitelere bağlanır. Alper Özel içerikler Alper Haber'e aittir.</p>
<p>Son güncelleme: {now.strftime('%d.%m.%Y %H:%M')} · <a href="{kok}rss.xml">RSS</a></p><p>© {now.year} Alper Haber</p></div></div></footer>
<script>{JS}</script></body></html>"""

def blok_kategori(k, ad, lst, kok=""):
    if not lst: return ""
    b = lst[0]
    return (f'<section id="{k}" class="blok w"><div class="bh"><h2 class="bt">{ad}</h2><a class="tum" href="{kok}kategori/{k}.html">Tümü ›</a></div><div class="kat">'
            f'<a class="buyuk" {hedef(b)} data-q="{e(b["baslik"].lower())}">{resim(b)}<div class="btxt">{etiket(b)}<h3>{e(b["baslik"])}</h3><p>{e(b["ozet"][:170])}</p><span class="meta">{zt(b)}</span></div></a>'
            f'<div class="grid">{"".join(kart(h) for h in lst[1:7])}</div>'
            f'<div class="yanl">{"".join(liste(h) for h in lst[7:13])}</div></div></section>')

def main():
    veri = {k: birlestir(u) for k, _, u in KATEGORILER}
    sd = rss_oku(SON_DAKIKA, limit=20) or veri["gundem"][:15]
    ozel = ozel_haberler()
    kur = kurlar()
    piyasa = []
    for k, ad in (("USD","DOLAR"),("EUR","EURO"),("GBP","STERLİN")):
        if k in kur: piyasa.append((ad, f"{kur[k]:.4f}".replace(".", ",")))
    if "USD" in kur:
        g = altin(kur["USD"])
        if g: piyasa.append(("GRAM ALTIN", f"{g:,.0f} ₺".replace(",", ".")))
    ust = {"hava": hava(), "piyasa": piyasa}
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT + "/haber"); os.makedirs(OUT + "/kategori")

    manset = ([h for h in ozel if h["manset"]] + veri["manset"])[:15]
    yan = veri["manset"][15:19] if len(veri["manset"]) > 18 else veri["gundem"][:4]
    ticker = "".join(f'<a {hedef(h)}><b>{saat(h["tarih"])}</b> {e(h["baslik"])}</a>' for h in sd)
    slides = "".join(f'<a class="slide{" on" if i==0 else ""}" {hedef(h)}>{resim(h,"simg")}<div class="stxt">{etiket(h)}<h2>{e(h["baslik"])}</h2></div></a>' for i, h in enumerate(manset))
    noktalar = "".join(f'<button class="{"on" if i==0 else ""}" data-i="{i}">{i+1}</button>' for i in range(len(manset)))
    yanlar = "".join(f'<a class="yan" {hedef(h)}>{resim(h)}<h3>{e(h["baslik"])}</h3></a>' for h in yan)
    tum = sorted([h for k,_,_ in KATEGORILER[1:] for h in veri[k]], key=lambda x: x["tarih"], reverse=True)
    sonlar = "".join(liste(h) for h in tum[:10])

    ozelblok = ""
    if ozel:
        ozelblok = f'<section id="ozel" class="blok w ozelb"><div class="bh"><h2 class="bt">Alper Özel</h2></div><div class="grid g4">{"".join(kart(h) for h in ozel[:8])}</div></section>'
    bloklar = "".join(blok_kategori(k, ad, veri[k]) for k, ad, _ in KATEGORILER[1:])
    govde = f"""<div class="sd"><div class="w sdic"><span class="sdl">SON DAKİKA</span><div class="tick"><div class="tickic">{ticker}{ticker}</div></div></div></div>
<section class="w ust-alan"><div class="slider">{slides}<div class="noktalar">{noktalar}</div></div><div class="yanlar">{yanlar}</div></section>
<section class="w ikili"><div class="bh"><h2 class="bt">En Son Haberler</h2></div><div class="sonlar">{sonlar}</div></section>
{ozelblok}{bloklar}<div id="bos" class="w" hidden>Aramanızla eşleşen haber yok.</div>"""
    ilk_resim = next((h["resim"] for h in manset if h.get("resim")), "")
    open(f"{OUT}/index.html", "w", encoding="utf-8").write(sayfa("Alper Haber - Son Dakika Haberler, Güncel Haberler", govde, resim_url=ilk_resim, ust=ust))

    for k, ad, _ in KATEGORILER[1:]:
        lst = veri[k]
        if not lst: continue
        g = (f'<section class="blok w"><div class="bh"><h1 class="bt">{ad} Haberleri</h1></div><div class="kat">'
             f'<a class="buyuk" {hedef(lst[0])} data-q="{e(lst[0]["baslik"].lower())}">{resim(lst[0])}<div class="btxt">{etiket(lst[0])}<h3>{e(lst[0]["baslik"])}</h3><p>{e(lst[0]["ozet"][:200])}</p><span class="meta">{zt(lst[0])}</span></div></a>'
             f'<div class="yanl">{"".join(liste(h,"../") for h in lst[1:7])}</div></div>'
             f'<div class="grid g4" style="margin-top:14px">{"".join(kart(h) for h in lst[7:40])}</div></section><div id="bos" class="w" hidden>Aramanızla eşleşen haber yok.</div>')
        open(f"{OUT}/kategori/{k}.html", "w", encoding="utf-8").write(sayfa(f"{ad} Haberleri - Alper Haber", g, kok="../", aciklama=f"Son dakika {ad.lower()} haberleri", ust=ust))

    for h in ozel:
        paragraflar = "".join(f"<p>{e(p.strip())}</p>" for p in h["govde"].split("\n\n") if p.strip())
        paylas = urllib.request.quote(SITE_URL + h["link"])
        g = (f'<article class="w makale"><span class="rozet2">ALPER ÖZEL · {e(h["kategori"])}</span><h1>{e(h["baslik"])}</h1>'
             f'<p class="spot">{e(h["ozet"])}</p><div class="meta">{e(h["kaynak"])} · {h["tarih"].strftime("%d.%m.%Y %H:%M")}</div>'
             f'<div class="paylas"><a target="_blank" rel="noopener" href="https://wa.me/?text={paylas}">WhatsApp</a><a target="_blank" rel="noopener" href="https://twitter.com/intent/tweet?url={paylas}">X</a><a target="_blank" rel="noopener" href="https://www.facebook.com/sharer/sharer.php?u={paylas}">Facebook</a></div>'
             f'{resim(h,"mimg") if h["resim"] else ""}{paragraflar}</article>'
             f'<section class="w blok"><div class="bh"><h2 class="bt">Diğer Haberler</h2></div><div class="grid g4">{"".join(kart(x,"../") for x in tum[:8])}</div></section>')
        open(f"{OUT}/haber/{h['slug']}.html", "w", encoding="utf-8").write(sayfa(h["baslik"] + " - Alper Haber", g, kok="../", aciklama=h["ozet"], resim_url=h["resim"], ust=ust))

    items = "".join(f'<item><title>{e(h["baslik"])}</title><link>{SITE_URL}{h["link"]}</link><description>{e(h["ozet"])}</description><pubDate>{h["tarih"].strftime("%a, %d %b %Y %H:%M:%S +0300")}</pubDate></item>' for h in ozel)
    open(f"{OUT}/rss.xml", "w", encoding="utf-8").write(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Alper Haber</title><link>{SITE_URL}</link><description>Alper Haber özel haberleri</description>{items}</channel></rss>')
    urls = [SITE_URL] + [f"{SITE_URL}kategori/{k}.html" for k,_,_ in KATEGORILER[1:]] + [SITE_URL + h["link"] for h in ozel]
    open(f"{OUT}/sitemap.xml", "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>")
    open(f"{OUT}/robots.txt", "w").write(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}sitemap.xml\n")
    open(f"{OUT}/.nojekyll", "w").write("")
    if os.path.exists("CNAME"): shutil.copy("CNAME", f"{OUT}/CNAME")
    print("tamam:", {k: len(v) for k, v in veri.items()}, "ozel:", len(ozel), "ust:", ust)

if __name__ == "__main__":
    main()
