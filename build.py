#!/usr/bin/env python3
"""Alper Haber - RSS kaynaklarindan ve ozel haberlerden statik site uretir."""
import html, json, os, re, shutil, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

TR = timezone(timedelta(hours=3))
UA = {"User-Agent": "Mozilla/5.0 (AlperHaber)"}
OUT = "site"
SITE_ADI = "ALPER HABER"

KATEGORILER = [
    ("manset", "Manşet", "https://www.trthaber.com/manset_articles.rss"),
    ("gundem", "Gündem", "https://www.trthaber.com/gundem_articles.rss"),
    ("ekonomi", "Ekonomi", "https://www.trthaber.com/ekonomi_articles.rss"),
    ("dunya", "Dünya", "https://www.trthaber.com/dunya_articles.rss"),
    ("spor", "Spor", "https://www.trthaber.com/spor_articles.rss"),
    ("teknoloji", "Teknoloji", "https://www.trthaber.com/bilim_teknoloji_articles.rss"),
    ("saglik", "Sağlık", "https://www.trthaber.com/saglik_articles.rss"),
    ("kultur", "Kültür-Sanat", "https://www.trthaber.com/kultur_sanat_articles.rss"),
]
SON_DAKIKA = "https://www.trthaber.com/sondakika_articles.rss"
NS = {"media": "http://search.yahoo.com/mrss/"}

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
            mm = re.search(r'<img[^>]+src="([^"]+)"', desc)
            if mm: img = mm.group(1)
        try: dt = parsedate_to_datetime(it.findtext("pubDate")).astimezone(TR)
        except Exception: dt = datetime.now(TR)
        if baslik and link:
            out.append(dict(baslik=baslik, ozet=temizle(desc)[:260], link=link, resim=img,
                            tarih=dt, kaynak=kaynak, ozel=False))
        if len(out) >= limit: break
    return out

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

def saat(dt):
    now = datetime.now(TR)
    if dt.date() == now.date(): return dt.strftime("%H:%M")
    return dt.strftime("%d.%m.%Y %H:%M")

AYLAR = ["Ocak","Şubat","Mart","Nisan","Mayıs","Haziran","Temmuz","Ağustos","Eylül","Ekim","Kasım","Aralık"]
GUNLER = ["Pazartesi","Salı","Çarşamba","Perşembe","Cuma","Cumartesi","Pazar"]
def uzun_tarih(dt): return f"{dt.day} {AYLAR[dt.month-1]} {dt.year}, {GUNLER[dt.weekday()]}"

def resim(h, cls=""):
    if h.get("resim"):
        return f'<img class="{cls}" src="{e(h["resim"])}" alt="{e(h["baslik"])}" loading="lazy" referrerpolicy="no-referrer" onerror="this.replaceWith(Object.assign(document.createElement(\'div\'),{{className:\'noimg {cls}\'}}))">'
    return f'<div class="noimg {cls}"></div>'

def hedef(h, kok=""):
    return (f'href="{kok}{e(h["link"])}"' if h["ozel"] else f'href="{e(h["link"])}" target="_blank" rel="noopener"')

def kart(h, kok=""):
    rozet = '<span class="rozet">ÖZEL</span>' if h["ozel"] else ""
    return (f'<a class="kart" {hedef(h,kok)} data-q="{e((h["baslik"]+" "+h["ozet"]).lower())}">'
            f'<div class="kimg">{resim(h)}{rozet}</div><h3>{e(h["baslik"])}</h3>'
            f'<span class="meta">{e(h["kaynak"])} · {saat(h["tarih"])}</span></a>')

CSS = open("static/style.css", encoding="utf-8").read()
JS = open("static/app.js", encoding="utf-8").read()

def sayfa(baslik, govde, kok="", aciklama="Türkiye'den ve dünyadan son dakika haberleri"):
    now = datetime.now(TR)
    nav = "".join(f'<a href="{kok}index.html#{k}">{ad}</a>' for k, ad, _ in KATEGORILER[1:])
    return f"""<!doctype html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(baslik)}</title>
<meta name="description" content="{e(aciklama)}"><meta http-equiv="refresh" content="900">
<style>{CSS}</style></head><body>
<div class="ust"><div class="w ustic"><span>{uzun_tarih(now)}</span><span>Son güncelleme: {now.strftime('%H:%M')}</span></div></div>
<header class="bas"><div class="w basic"><a class="logo" href="{kok}index.html"><b>ALPER</b>HABER</a>
<input id="ara" type="search" placeholder="Haberlerde ara..."></div>
<nav class="nav"><div class="w navic"><a href="{kok}index.html">Ana Sayfa</a>{nav}<a href="{kok}index.html#ozel">Alper Özel</a></div></nav></header>
{govde}
<footer><div class="w"><div class="logo"><b>ALPER</b>HABER</div>
<p>Haberler TRT Haber RSS servisinden otomatik derlenir; başlıklar kaynak sitelere bağlanır. Alper Özel haberler Alper Haber'e aittir.</p>
<p>© {now.year} Alper Haber</p></div></footer><script>{JS}</script></body></html>"""

def main():
    veri = {k: rss_oku(u) for k, _, u in KATEGORILER}
    sd = rss_oku(SON_DAKIKA, limit=15) or veri["gundem"][:15]
    ozel = ozel_haberler()
    kur = kurlar()
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT + "/haber")

    ozel_manset = [h for h in ozel if h["manset"]]
    manset = (ozel_manset + veri["manset"])[:15]
    yan = veri["manset"][15:19] if len(veri["manset"]) > 18 else veri["gundem"][:4]

    ticker = "".join(f'<a {hedef(h)}><b>{saat(h["tarih"])}</b> {e(h["baslik"])}</a>' for h in sd)
    kurbar = ""
    if kur:
        kurbar = '<div class="kur w">' + "".join(
            f'<span><i>{ad}</i> {kur[k]:.4f}</span>'.replace(".", ",") for k, ad in
            (("USD","DOLAR"),("EUR","EURO"),("GBP","STERLİN")) if k in kur) + '<span class="kk">TCMB satış</span></div>'

    slides = "".join(f'<a class="slide{" on" if i==0 else ""}" {hedef(h)}>{resim(h,"simg")}<div class="stxt"><h2>{e(h["baslik"])}</h2></div></a>' for i, h in enumerate(manset))
    noktalar = "".join(f'<button class="{"on" if i==0 else ""}" data-i="{i}">{i+1}</button>' for i in range(len(manset)))
    yanlar = "".join(f'<a class="yan" {hedef(h)}>{resim(h)}<h3>{e(h["baslik"])}</h3></a>' for h in yan)

    bloklar = ""
    if ozel:
        bloklar += f'<section id="ozel" class="blok w"><h2 class="bt ozelbt">Alper Özel</h2><div class="grid">{"".join(kart(h) for h in ozel[:8])}</div></section>'
    for k, ad, _ in KATEGORILER[1:]:
        lst = veri[k]
        if not lst: continue
        buyuk = lst[0]
        bloklar += (f'<section id="{k}" class="blok w"><h2 class="bt">{ad}</h2><div class="kat">'
                    f'<a class="buyuk" {hedef(buyuk)} data-q="{e(buyuk["baslik"].lower())}">{resim(buyuk)}<div class="btxt"><h3>{e(buyuk["baslik"])}</h3><p>{e(buyuk["ozet"][:160])}</p></div></a>'
                    f'<div class="grid">{"".join(kart(h) for h in lst[1:9])}</div></div></section>')

    govde = f"""<div class="sd"><div class="w sdic"><span class="sdl">SON DAKİKA</span><div class="tick"><div class="tickic">{ticker}{ticker}</div></div></div></div>
{kurbar}
<section class="w ust-alan"><div class="slider">{slides}<div class="noktalar">{noktalar}</div></div><div class="yanlar">{yanlar}</div></section>
{bloklar}<div id="bos" class="w" hidden>Aramanızla eşleşen haber yok.</div>"""
    open(f"{OUT}/index.html", "w", encoding="utf-8").write(sayfa("Alper Haber - Son Dakika Haberler", govde))

    for h in ozel:
        paragraflar = "".join(f"<p>{e(p.strip())}</p>" for p in h["govde"].split("\n\n") if p.strip())
        g = (f'<article class="w makale"><span class="rozet2">ALPER ÖZEL · {e(h["kategori"])}</span><h1>{e(h["baslik"])}</h1>'
             f'<p class="spot">{e(h["ozet"])}</p><div class="meta">{e(h["kaynak"])} · {h["tarih"].strftime("%d.%m.%Y %H:%M")}</div>'
             f'{resim(h,"mimg") if h["resim"] else ""}{paragraflar}</article>')
        open(f"{OUT}/haber/{h['slug']}.html", "w", encoding="utf-8").write(sayfa(h["baslik"] + " - Alper Haber", g, kok="../", aciklama=h["ozet"]))
    open(f"{OUT}/.nojekyll", "w").write("")
    print("tamam:", {k: len(v) for k, v in veri.items()}, "ozel:", len(ozel), "kur:", kur)

if __name__ == "__main__":
    main()
