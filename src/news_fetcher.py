"""
Habermat.com - Google Keşfet (Discover) Taze Haber Puanlama & Sıkı Çöp/PR Haber Filtresi Motoru

Özellikler:
1) Sıkı Belediye PR & Çöp Haber Filtresi:
   Veteriner, ceviz/zeytin fidanı, nar/fıstık/tarım fuarı, konser, sergi, asfalt, park açılışı,
   meclis toplantısı, ziyaret, kutlama, fikir kumbarası, vefat/başsağlığı ("rektör yardımcısı" vb.
   kelime kökü tuzakları dahil), kan bağışı, sahte burs uyarısı ve spor/kültür haberlerini kesin eler.
   Yalnızca gerçek para, kart, gıda, yakacak, kira, fatura, burs, emekli, kredi, promosyon, konut
   ve personel/işçi alımı haberleri geçer.
2) Şehir & İlçe Çapraz Eşleşme Koruması:
   "Yenişehir", "Edremit", "Saray", "Ereğli", "Gölbaşı" gibi birden fazla ilde bulunan ilçelerin
   yanlış Büyükşehir kategorisine karışmasını ve kısa ilçe adlarının ("Sur", "Mut", "Kaş", "Çal")
   başka kelimelerin içinde eşleşmesini engeller.
3) Google Keşfet Tazelik (1-24 Saat) & İlgi Skoru Motoru:
   Google News TR (`when:2d` / `when:7d`) ve Bing News TR adaylarını toplayıp; yayın tazeliği,
   somut TL/oran içermesi, ödeme/başvuru tarihi, yüksek TBM banka/kurum sinyali ve resmi duyuru
   puanına göre sıralayarak en yüksek tıklama potansiyelli sıcak haberi seçer.
"""

import calendar
import difflib
import email.utils
import hashlib
import json
import re
import urllib.parse
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import feedparser
import requests
from bs4 import BeautifulSoup

TR_TZ = timezone(timedelta(hours=3))
HISTORY_FILE = Path(__file__).resolve().parent.parent / "data" / "published_history.json"

# Türkiye'deki başka illerle karışmayı önlemek için il isimleri listesi
ALL_TR_PROVINCES = (
    "adana", "adıyaman", "afyon", "afyonkarahisar", "ağrı", "aksaray", "amasya", "ankara",
    "antalya", "ardahan", "artvin", "aydın", "balıkesir", "bartın", "batman", "bayburt",
    "bilecik", "bingöl", "bitlis", "bolu", "burdur", "bursa", "çanakkale", "çankırı",
    "çorum", "denizli", "diyarbakır", "düzce", "edirne", "elazığ", "erzincan", "erzurum",
    "eskişehir", "gaziantep", "giresun", "gümüşhane", "hakkari", "hatay", "ığdır", "ısparta",
    "istanbul", "izmir", "kahramanmaraş", "karabük", "karaman", "kars", "kastamonu", "kayseri",
    "kırıkkale", "kırklareli", "kırşehir", "kilis", "kocaeli", "konya", "kütahya", "malatya",
    "manisa", "mardin", "mersin", "muğla", "muş", "nevşehir", "niğde", "ordu", "osmaniye",
    "rize", "sakarya", "samsun", "siirt", "sinop", "sivas", "şanlıurfa", "şırnak", "tekirdağ",
    "tokat", "trabzon", "tunceli", "uşak", "van", "yalova", "yozgat", "zonguldak",
)

# Sadece gerçek vatandaş cüzdanı, sosyal yardım, emekli, banka/kredi, konut ve kamu alımı sinyalleri
CONCRETE_WALLET_PHRASES = (
    # Nakit, Kart ve Sosyal Yardımlar
    "sosyal yardım", "sosyal destek kart", "destek ödemesi", "yardım ödemesi", "nakdi yardım",
    "nakdi destek", "nakit destek", "nakit yardım", "para yardımı", "halk kart", "başkent kart",
    "sosyal kart", "destek kartı", "yakın kart", "kart16", "41 kart", "kart54", "dermankart",
    "derman kart", "istanbulkart", "şehir kartı", "bereket kart", "pazar desteği", "pazar yardımı",
    "alışveriş kartı", "market kartı", "sosyal market", "gıda yardımı", "gıda desteği",
    "gıda kolisi", "gıda paketi", "erzak yardımı", "erzak kolisi", "erzak paketi", "erzak desteği",
    "sıcak yemek desteği", "ücretsiz ekmek", "halk ekmek desteği", "et desteği", "süt desteği",
    "hoş geldin bebek", "yenidoğan destek", "yenidoğan paketi", "bebek paketi", "çölyak",
    "yakacak yardımı", "yakacak desteği", "kömür yardımı", "doğalgaz desteği", "doğalgaz yardımı",
    "doğalgaz tüketim", "elektrik desteği", "elektrik yardımı", "fatura desteği", "fatura yardımı",
    "askıda fatura", "su faturası indirim", "kira desteği", "kira yardımı", "kış desteği",
    "burs başvuru", "burs desteği", "burs ödemesi", "eğitim desteği", "eğitim yardımı",
    "öğrenim yardımı", "kırtasiye yardımı", "kırtasiye desteği", "ulaşım desteği", "beslenme desteği",
    "çeyiz desteği", "evlilik desteği", "sed ödemesi", "sed yardımı", "doğum yardımı",
    "evde bakım maaşı", "evde bakım parası", "evde bakım yardımı", "engelli aylığı",
    "65 yaş aylığı", "yaşlılık aylığı", "aile destek", "ptt ödeme",
    # Emekli, Maaş, Promosyon, SGK
    "emekli maaş", "emekli zammı", "emekliye zam", "en düşük emekli", "emekli promosyon",
    "banka promosyon", "maaş promosyon", "promosyon ödemesi", "bayram ikramiyesi", "emekli ikramiye",
    "emekliye ek ödeme", "maaş farkı", "seyyanen zam", "refah payı", "erken emeklilik",
    "kısmi emeklilik", "prim iadesi", "toplu para", "toptan ödeme", "doğum borçlanması",
    "askerlik borçlanması", "3600 gün", "4500 gün", "5400 gün", "malulen emeklilik",
    # Kredi, Finans, Banka
    "faizsiz kredi", "sıfır faizli", "0 faizli", "evlilik kredisi", "esnaf kredisi",
    "destek kredisi", "konut kredisi", "ihtiyaç kredisi", "nakit avans", "hibe desteği",
    "hibe ödemesi", "aile ve gençlik fonu", "kosgeb destek", "kosgeb kredi",
    # TOKİ ve Konut
    "toki", "sosyal konut", "yarısı bizden", "kentsel dönüşüm hibe", "kentsel dönüşüm kira",
    "konut başvurusu", "ucuz konut",
    # İŞKUR ve Kamu Personel Alımı
    "personel alımı", "işçi alımı", "memur alımı", "sözleşmeli personel", "kamu alımı",
    "zabıta alımı", "itfaiye eri alımı", "güvenlik görevlisi alımı", "temizlik görevlisi alımı",
    "şoför alımı", "işkur ilan", "işkur başvuru", "işgücü uyum programı", "kariyer kapısı",
    "kpss şartsız", "kpss'siz",
)

# Belediyelerin vatandaş cüzdanıyla İLGİSİZ yerel PR, etkinlik, tarım/veteriner, altyapı, vefat ve çöp haberleri
MUNICIPAL_PR_AND_GARBAGE_BLOCKLIST = (
    # Yurt dışı & alakasız gündem
    "bosna", "gazze", "filistin", "suriye", "lübnan", "sudan", "somali", "afrika",
    "yemen", "afganistan", "ukrayna", "pakistan", "vietnam", "can tho", "hanoi",
    "hindistan", "pekin", "avrupa birliği", "trump", "biden", "putin", "netanyahu",
    # Eski arşiv yılları (Aralık 2026 itibarıyla 2026 ve 2027 günceldir)
    "2018", "2019", "2020", "2021", "2022", "2023", "2024",
    # Asayiş, magazin, spor, kaza
    "villa", "yüzen ev", "magazin", "ünlü", "futbol", "transfer", "süper lig",
    "milli takım", "amatör spor", "spor kulüb", "kulübüne destek", "turnuva",
    "hem spor yapıyor", "spor kursu", "yaz spor", "kış spor okulu",
    "cinayet", "kaza", "tutuklandı", "gözaltı", "cezaevi", "operasyon", "baskın",
    "ele geçirildi", "el konuldu", "kaçak", "bozulmuş", "tarihi geçmiş", "uygunsuz",
    "bozuk gıda", "zabıta", "mühür", "denetim", "imha", "ceza kesildi",
    # Belediye PR: Veteriner, hayvan, tarım, fidan, meyve, fuar
    "veteriner", "kısırlaştırma", "sokak hayvan", "hayvansever", "barınak", "mama desteği",
    "ceviz fidan", "zeytin fidan", "meyve fidan", "fidan dağıt", "fidan deste", "fidan dik",
    "ağaç dik", "tohum deste", "tohum dağıt", "yem bitkisi", "zirai", "gübre deste",
    "tavuk deste", "arıcılık", "kovan deste", "buzağı", "düve", "fıstık", "nar üretici",
    "nar hasadı", "tarım fuarı", "hayvancılık ve gıda fuarı", "fuarı'na", "fuarına",
    # Belediye PR: Konser, sergi, kültür, asfalt, park, meclis, ziyaret, kutlama, fikir kumbarası
    "konser", "sergi", "tiyatro", "sinema", "festival", "şenlik", "ödül", "sardis",
    "yarışma", "asfalt", "kaldırım", "yol yapım", "kavşak", "altyapı çalışması",
    "park açılış", "parkı açıldı", "temel atma", "açılış töreni", "meclis toplantı",
    "belediye meclisi", "encümen", "ziyaret", "makamında ağırladı", "ağırladı",
    "kutlama", "kutlandı", "anma töreni", "anıldı", "fikir kumbarası", "arkeoloji",
    "ilaçlama", "haşere", "budama", "kar küreme", "çöp konteyner", "konteyner hizmeti",
    "kardeş şehir", "sempozyum", "panel", "konferans", "çalıştay", "resim atölyesi",
    # Otomobil bayisi / ticari araç satış reklamları (kredi_banka kategorisini kirletmemesi için)
    "hyundai", "renault", "peugeot", "citroen", "toyota", "nissan", "chery", "dacia",
    "volkswagen", "skoda", "opel", "kia ", "byd ", "honda ", "bmw ", "mercedes",
    "bayon", "megane", "clio", "egea", "corolla", "suv modeli", "sıfır araç kampanyası",
    # Vefat, taziye, kan bağışı, turşu/çay/kafe PR, STK hibesi, dolandırıcılık uyarısı, faaliyet raporu
    "vefat", "hayatını kaybetti", "başsağlığı", "taziye", "cenaze", "toprağa verildi",
    "kan bağışı", "farkındalık", "stk'ya destek", "stk'lara destek", "derneklere destek",
    "turşu hazırlığı", "bidon turşu", "sınırsız çay", "çay ikramı", "deneyimli kafe",
    "balık ikram", "hamsi ikram", "çorba ikram", "pilav ikram", "aşure dağıt",
    "japonya", "kuaförlük", "hobi kursu", "meslek kursu", "kursiyer", "samek", "ismek",
    "kdz. ereğli", "kdz ereğli", "karadeniz ereğli",
    "beslenme danışmanlığı", "psikolojik danışmanlık", "ücretsiz danışmanlık merkezi",
    "sahte burs", "dolandırıcı", "dolandırıcılık", "itibar etmeyin", "uyarısı yapıldı",
    "faaliyet raporu", "2,5 yılda", "3 yılda", "4 yılda", "5 yılda",
)

HIGH_CPC_SCORE_KEYWORDS = (
    "promosyon", "faizsiz", "sıfır faiz", "kredi", "ziraat", "vakıfbank", "halkbank",
    "yapı kredi", "iş bankası", "garanti", "akbank", "ptt", "e-devlet", "iban",
    "toki", "emekli maaş", "bayram ikramiyesi", "erken emeklilik", "toplu para",
    "prim iadesi", "işkur", "personel alımı", "işçi alımı", "doğalgaz desteği",
    "sed ödemesi", "doğum yardımı", "evde bakım maaşı",
)

DISCOVER_URGENCY_KEYWORDS = (
    "başvurular başladı", "başvurusu başladı", "başvuru ekranı", "açıldı", "hesaplara yattı",
    "yatmaya başladı", "ödeme takvimi", "ödeme tarihi", "belli oldu", "kesinleşti",
    "açıklandı", "son başvuru", "zam oranı", "maaş tablosu", "yeni rakam", "artırıldı",
    "çıkarıldı", "müjde", "resmi açıklama",
)

TRUSTED_NEWS_DOMAINS = (
    "trthaber.com", "aa.com.tr", "ntv.com.tr", "cnnturk.com", "haberturk.com",
    "ekonomim.com", "bloomberght.com", "milliyet.com.tr", "hurriyet.com.tr",
    "sozcu.com.tr", "cumhuriyet.com.tr", "sabah.com.tr", "gazetevatan.com",
    "dha.com.tr", "iha.com.tr", "memurlar.net", "kamubulteni.com", ".gov.tr", ".bel.tr",
)

# Kısa veya sesteş ilçe kökleri (yanlış kelime içi eşleşmeyi önlemek için tam kelime + Belediye/İl şartı aranır)
AMBIGUOUS_SHORT_DISTRICTS = {
    "sur", "mut", "kaş", "çal", "of", "urla", "kulu", "tire", "kula", "soma",
    "buca", "çine", "kulp", "özalp", "aksu", "kale", "saray", "yenişehir",
    "edremit", "ereğli", "gölbaşı", "kemalpaşa", "altınordu", "ordu", "van",
}


def _tr_lower(text: str) -> str:
    return (text or "").replace("İ", "i").replace("I", "ı").lower()


def _normalize_title(title: str) -> str:
    """Başlığın yalnızca en sonundaki kaynak adını (- Milliyet, | Sabah vb.) temizler, çift parçalı başlığı korur."""
    raw = re.sub(r"\s+", " ", (title or "").strip())
    cleaned = re.sub(r"\s+[-–—|]\s+[^-–—|]{2,42}$", "", raw).strip()
    return cleaned or raw


def _title_fingerprint(title: str) -> str:
    """Başlığın benzersiz özet (hash) değerini üretir."""
    norm = re.sub(r"[^a-zA-Z0-9ğüşıöçĞÜŞİÖÇ]", "", _tr_lower(_normalize_title(title)))
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]


def _strip_assistant_titles(low_text: str) -> str:
    """
    'Rektör yardımcısı', 'başkan yardımcısı', 'müdür yardımcısı' gibi unvanların
    yanlışlıkla 'yardım' kelimesiyle eşleşmesini %100 önler.
    """
    return re.sub(r"\byardımc\w*", " ", low_text)


def _has_tr_word(low_text: str, term: str) -> bool:
    """Türkçe karakter duyarlı kelime başı kontrolü ('van' -> 'hayvan' eşleşmesini engeller)."""
    escaped = re.escape(term)
    return bool(re.search(rf"(?<![a-zA-ZğüşıöçĞÜŞİÖÇ]){escaped}(?:['’]|(?![a-zA-ZğüşıöçĞÜŞİÖÇ])|(?:da|de|ta|te|dan|den|tan|ten|nın|nin|nun|nün|a|e|ı|i|u|ü|lı|li|lu|lü)\b)", low_text))


def load_history() -> dict:
    if HISTORY_FILE.exists():
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"items": []}


def save_to_history(
    title: str,
    category_id: str,
    wp_url: str = "",
    ig_id: str = "",
    source_url: str = "",
) -> None:
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    history = load_history()
    items = history.get("items", [])
    items.append(
        {
            "fingerprint": _title_fingerprint(title),
            "title": _normalize_title(title),
            "category_id": category_id,
            "source_url": source_url,
            "wp_url": wp_url,
            "ig_id": ig_id,
            "published_at": datetime.now(TR_TZ).isoformat(),
        }
    )
    history["items"] = items[-500:]
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def _matches_city_or_district(text: str, category: dict) -> bool:
    """
    Haberin gerçekten seçilen Büyükşehir iline veya o ilin ilçe belediyelerinden birine ait olduğunu doğrular.
    Başka bir il adı geçiyorsa (örn: 'Bursa Yenişehir' haberi Diyarbakır veya Mersin'de taranırken) kesin reddeder.
    """
    if category.get("is_national"):
        return True

    low = _tr_lower(text or "")
    city = _tr_lower(category.get("city", ""))
    if not city:
        return True

    city_present = _has_tr_word(low, city)
    if city == "istanbul" and _has_tr_word(low, "ibb"):
        city_present = True
    if city == "ankara" and (_has_tr_word(low, "abb") or "başkent kart" in low):
        city_present = True

    # Başlıkta açıkça BAŞKA bir il adı geçiyorsa ve hedef il geçmiyorsa çapraz il karışmasını engelle
    if not city_present:
        for other_prov in ALL_TR_PROVINCES:
            if other_prov == city:
                continue
            # 'ordu' / 'van' gibi kelimeler için yalnızca tam kelime eşleşmesine bak
            if _has_tr_word(low, other_prov):
                return False

    if city_present:
        return True

    for dist in category.get("districts", []):
        dist_root = _tr_lower(
            dist.replace("Büyükşehir Belediyesi", "").replace("Belediyesi", "").strip()
        )
        if not dist_root or len(dist_root) < 2:
            continue
        if dist_root in AMBIGUOUS_SHORT_DISTRICTS:
            # Sesteş veya kısa ilçelerde (Ereğli, Yenişehir, Edremit, Gölbaşı, Saray, Sur, Mut vb.)
            # başka illerle karışmaması için başlık veya özette ilgili Büyükşehir il adının da geçmesi zorunludur
            if city_present and re.search(
                rf"(?<![a-zA-ZğüşıöçĞÜŞİÖÇ]){re.escape(dist_root)}\b",
                low,
            ):
                return True
        else:
            if _has_tr_word(low, dist_root):
                return True

    return False


def _passes_wallet_and_pr_filter(
    title: str,
    summary: str = "",
    source_url: str = "",
    category: Optional[dict] = None,
) -> bool:
    """
    1) Çöp/PR/etkinlik/tarım/veteriner/vefat haberlerini kesin eler.
    2) 'Rektör yardımcısı' gibi sahte eşleşmeleri temizler.
    3) Haberin gerçek para, kart, gıda, yakacak, kira, fatura, burs, emekli, kredi, promosyon,
       konut veya kamu personel alımı haberi olduğunu doğrular.
    """
    norm_title = _tr_lower(_normalize_title(title))
    norm_sum = _tr_lower(summary or "")[:600]
    low_src = _tr_lower(source_url or "")

    # URL'de eski yıl arşivi (/2019/ .. /2025/) varsa ele
    if re.search(r"/(201[5-9]|202[0-5])/", low_src):
        return False

    # Başlık veya URL'de kesin yasaklı belediye PR / alakasız kelime varsa ele
    if any(bad in norm_title or bad in low_src for bad in MUNICIPAL_PR_AND_GARBAGE_BLOCKLIST):
        return False

    # Özetin ilk cümlesinde bariz veteriner/fidan/konser/fuar/vefat PR'ı varsa ele
    strict_summary_blocks = (
        "ceviz fidan", "zeytin fidan", "veteriner", "sokak hayvan", "konser",
        "fikir kumbarası", "tarım fuarı", "meclis toplantısı", "asfalt serim",
        "vefat etti", "toprağa verildi", "kan bağışı", "sahte burs",
    )
    if any(sb in norm_sum for sb in strict_summary_blocks):
        return False

    clean_title = _strip_assistant_titles(norm_title)
    clean_combined = f"{clean_title} {_strip_assistant_titles(norm_sum[:300])}"

    # Somut cüzdan / yardım / finans / istihdam ifadesi kontrolü
    has_concrete_phrase = any(pw in clean_title for pw in CONCRETE_WALLET_PHRASES)
    has_tl_amount = bool(
        re.search(r"\b\d[\d.,]*\s*(bin|milyon)?\s*(tl|lira)\b", clean_title)
    )

    if not has_concrete_phrase:
        # Eğer başlıkta TL tutarı varsa ve aynı zamanda gerçek ödeme/destek/maaş/kredi/burs kelimesi geçiyorsa kabul et
        wallet_nouns = (
            "ödeme", "destek", "yardım", "burs", "maaş", "promosyon", "kredi",
            "ikramiye", "hibe", "fatura", "kira", "yakacak", "gıda", "erzak",
            "emekli", "konut", "personel", "işçi",
        )
        if not (has_tl_amount and any(wn in clean_title for wn in wallet_nouns)):
            # Özette çok net somut ifade var mı VE başlık en azından yardım/ödeme/kredi/emekli/toki/işkur içeriyor mu?
            if not (
                any(wn in clean_title for wn in wallet_nouns)
                and any(pw in clean_combined for pw in CONCRETE_WALLET_PHRASES)
            ):
                return False

    # Ulusal yüksek TBM kategorilerinde konunun kategoriyle de örtüşmesini sağla
    if category and category.get("is_national"):
        req_kws = category.get("required_topic_keywords") or []
        if req_kws and not any(_tr_lower(k) in clean_combined for k in req_kws):
            return False

    return True


def is_already_published(
    title: str,
    history: dict,
    source_url: str = "",
    category: Optional[dict] = None,
    summary: str = "",
) -> bool:
    """Haberin çöp/PR olup olmadığını, kategori uyumunu ve daha önce yayınlanıp yayınlanmadığını kontrol eder."""
    norm_new = _tr_lower(_normalize_title(title))
    if len(norm_new) < 18:
        return True

    if not _passes_wallet_and_pr_filter(title, summary=summary, source_url=source_url, category=category):
        return True

    if category and not _matches_city_or_district(f"{title} {summary[:550]}", category):
        return True

    fp = _title_fingerprint(title)
    new_words = set(re.findall(r"\w{4,}", norm_new))
    stop_stems = {"beled", "büyük", "sosya", "yardı", "deste", "başvu", "şartl", "formu"}
    new_stems = {w[:5] for w in new_words if w[:5] not in stop_stems}
    cat_id = (category or {}).get("id", "")

    items_list = history.get("items", [])
    for idx, item in enumerate(items_list):
        if item.get("fingerprint") == fp:
            return True
        if source_url and item.get("source_url") and source_url == item.get("source_url"):
            return True
        old_title = _tr_lower(item.get("title", ""))
        if old_title and difflib.SequenceMatcher(None, norm_new, old_title).ratio() >= 0.74:
            return True
        old_words = set(re.findall(r"\w{4,}", old_title))
        if new_words and old_words:
            overlap = len(new_words & old_words) / max(min(len(new_words), len(old_words)), 1)
            if overlap >= 0.68:
                return True
        # Son 40 haber içinde aynı kategoride aynı konunun farklı başlıkla çift yayınlanmasını engelle (örn: Adapazarı gıda desteği)
        if cat_id and item.get("category_id") == cat_id and idx >= max(0, len(items_list) - 40):
            old_stems = {w[:5] for w in old_words if w[:5] not in stop_stems}
            if len(new_stems) >= 3 and len(old_stems) >= 3:
                stem_overlap = len(new_stems & old_stems) / max(min(len(new_stems), len(old_stems)), 1)
                if stem_overlap >= 0.58:
                    return True
    return False


def _parse_entry_datetime(entry: Any) -> Optional[datetime]:
    """RSS girdisinin yayın zamanını UTC datetime olarak çözümler."""
    for attr in ("published_parsed", "updated_parsed"):
        st = getattr(entry, attr, None) or (entry.get(attr) if isinstance(entry, dict) else None)
        if st:
            try:
                ts = calendar.timegm(st)
                return datetime.fromtimestamp(ts, tz=timezone.utc)
            except Exception:
                pass
    for str_attr in ("published", "updated", "pubDate"):
        raw = entry.get(str_attr) if isinstance(entry, dict) else getattr(entry, str_attr, None)
        if raw:
            try:
                dt = email.utils.parsedate_to_datetime(str(raw))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt.astimezone(timezone.utc)
            except Exception:
                pass
    return None


def _compute_discover_interest_score(
    title: str,
    summary: str,
    pub_dt: Optional[datetime],
    source_url: str,
    category: dict,
) -> Tuple[float, Optional[float]]:
    """
    Google Keşfet (Discover) Tazelik + Tıklama İlgisi + AdSense Yüksek TBM Puanlaması:
    Döndürür: (toplam_puan, saat_cinsinden_yas)
    """
    now_utc = datetime.now(timezone.utc)
    age_hours: Optional[float] = None
    score = 0.0

    # 1. Tazelik Puanı (Son 1-24 saat Keşfet için altın penceredir)
    if pub_dt is not None:
        age_hours = max(0.0, (now_utc - pub_dt).total_seconds() / 3600.0)
        if age_hours <= 6.0:
            score += 52.0
        elif age_hours <= 24.0:
            score += 40.0
        elif age_hours <= 48.0:
            score += 26.0
        elif age_hours <= 96.0:
            score += 14.0
        elif age_hours <= 168.0:
            score += 4.0
        elif age_hours <= 336.0:
            score -= 25.0
        else:
            # 14 günden eski bayat haberleri tamamen devre dışı bırak
            return -999.0, age_hours
    else:
        score += 6.0

    low_title = _tr_lower(title)
    low_all = f"{low_title} {_tr_lower(summary[:400])}"
    low_src = _tr_lower(source_url)

    # 2. Somut TL Tutarı / Yüzde Oranı / Rakam Sinyali (Keşfet CTR'ını 2-3x artırır)
    if re.search(r"\b\d[\d.,]*\s*(bin|milyon)?\s*(tl|lira)\b", low_title):
        score += 26.0
    elif re.search(r"\b\d[\d.,]*\s*(bin|milyon)?\s*(tl|lira)\b", low_all):
        score += 12.0

    if re.search(r"(%\s*\d+|\byüzde\s+\d+)", low_title):
        score += 14.0
    elif re.search(r"\b\d{3,6}\b", low_title):
        score += 8.0

    # 3. Sıcak Gelişme / Başvuru Başlaması / Ödeme Tarihi Sinyali
    urgency_hits = sum(1 for kw in DISCOVER_URGENCY_KEYWORDS if kw in low_all)
    score += min(urgency_hits * 8.0, 22.0)

    # 4. Yüksek AdSense TBM (Bankacılık, Promosyon, Kredi, e-Devlet, PTT, TOKİ, İŞKUR) Sinyali
    cpc_hits = sum(1 for kw in HIGH_CPC_SCORE_KEYWORDS if kw in low_all)
    score += min(cpc_hits * 7.0, 24.0)

    # 5. Büyükşehir Ana Sosyal Kart / Nakdi Ödeme Önceliği (Düşük TBM'li ayni yardım yerine nakdi/kart/burs/fatura önceliği)
    if not category.get("is_national"):
        if "büyükşehir" in low_title or any(
            ck in low_title
            for ck in ("başkent kart", "istanbulkart", "halk kart", "sosyal kart", "41 kart", "kart16", "yakın kart", "kart54", "dermankart")
        ):
            score += 14.0
        if any(
            cash_kw in low_all
            for cash_kw in ("nakdi", "nakit", "tl", "burs", "emekli", "doğalgaz", "yakacak", "fatura", "kira", "personel alımı", "işçi alımı")
        ):
            score += 16.0
        elif any(inkind in low_title for inkind in ("tekerlekli sandalye", "sıcak yemek", "ekmek", "kıyafet")):
            score -= 8.0

    # 6. Güvenilir Resmi Kurum / Ulusal Basın Kaynağı
    if any(dom in low_src for dom in TRUSTED_NEWS_DOMAINS):
        score += 10.0

    # Çok kısa veya TAMAMI BÜYÜK HARF bağırışlı spam başlıkları hafif törpüle
    if len(title) < 28:
        score -= 10.0

    return score, age_hours


def _extract_article_paragraphs(url: str, headers: dict) -> str:
    """Kaynak haber veya resmi kurum sayfasındaki gerçek paragrafları çeker."""
    if not url or not url.startswith("http") or "news.google.com" in url.lower():
        return ""
    try:
        resp = requests.get(url, headers=headers, timeout=9)
        if resp.status_code != 200:
            return ""
        soup = BeautifulSoup(resp.content, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form"]):
            tag.decompose()
        paras = []
        for p in soup.find_all("p"):
            txt = p.get_text(" ", strip=True)
            if len(txt) >= 50 and not any(
                skip in _tr_lower(txt)
                for skip in [
                    "çerez", "cookie", "abone ol", "tüm hakları saklıdır",
                    "gizlilik politikası", "kvkk", "yasal uyarı", "yorum yaz",
                ]
            ):
                paras.append(txt)
            if len(" ".join(paras)) > 3400:
                break
        return "\n".join(paras)
    except Exception:
        return ""


def _fetch_bing_candidates(query: str, headers: dict) -> List[Dict[str, Any]]:
    """Bing News RSS Türkiye (`setmkt=tr-TR&setlang=tr`) üzerinden aday haberleri ve yayın tarihlerini çeker."""
    results: List[Dict[str, Any]] = []
    encoded_q = urllib.parse.quote(query)
    bing_rss = f"https://www.bing.com/news/search?q={encoded_q}&format=rss&setmkt=tr-TR&setlang=tr"
    try:
        resp = requests.get(bing_rss, headers=headers, timeout=10)
        if resp.status_code != 200:
            return results
        feed = feedparser.parse(resp.content)
        for entry in feed.entries[:12]:
            raw_title = _normalize_title(entry.get("title", ""))
            if not raw_title or len(raw_title) < 20:
                continue
            link = entry.get("link", "")
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(link).query)
            real_url = qs.get("url", [link])[0]
            desc_html = entry.get("summary", "") or entry.get("description", "")
            desc_text = BeautifulSoup(desc_html, "html.parser").get_text(" ", strip=True)
            pub_dt = _parse_entry_datetime(entry)
            results.append(
                {
                    "title": raw_title,
                    "summary": desc_text,
                    "url": real_url,
                    "source_check": real_url,
                    "pub_dt": pub_dt,
                }
            )
    except Exception:
        pass
    return results


def _fetch_google_news_candidates(query: str, headers: dict, when_window: str = "2d") -> List[Dict[str, Any]]:
    """Google News TR RSS üzerinden taze (`when:2d` veya `when:7d`) aday haberleri çeker."""
    results: List[Dict[str, Any]] = []
    q_with_time = f"{query} when:{when_window}" if "when:" not in query else query
    encoded_q = urllib.parse.quote(q_with_time)
    rss_url = f"https://news.google.com/rss/search?q={encoded_q}&hl=tr&gl=TR&ceid=TR:tr"
    try:
        resp = requests.get(rss_url, headers=headers, timeout=11)
        if resp.status_code != 200:
            return results
        feed = feedparser.parse(resp.content)
        for entry in feed.entries[:15]:
            clean_title = _normalize_title(entry.get("title", ""))
            if not clean_title or len(clean_title) < 20:
                continue
            src_href = ""
            if hasattr(entry, "source") and isinstance(entry.source, dict):
                src_href = entry.source.get("href", "") or entry.source.get("title", "")
            summary_html = entry.get("summary", "") or entry.get("description", "")
            clean_summary = BeautifulSoup(summary_html, "html.parser").get_text(" ", strip=True)
            # Google News özetinde çoğu zaman sadece başlık + kaynak adı yer alır; temizle
            pub_dt = _parse_entry_datetime(entry)
            results.append(
                {
                    "title": clean_title,
                    "summary": clean_summary,
                    "url": entry.get("link", ""),
                    "source_check": src_href or entry.get("link", ""),
                    "pub_dt": pub_dt,
                }
            )
    except Exception as exc:
        print(f"[UYARI] Google News RSS sorgusu başarısız ({query[:42]}): {exc}")
    return results


def _research_official_context(search_query: str, headers: dict) -> Dict[str, str]:
    """
    Seçilen haber başlığı (özellikle Google News yönlendirme linkli haberler veya resmi kurum programları)
    için Bing TR web/haber sonuçlarından gerçek makale paragraflarını ve doğrudan kaynak URL'sini toplar.
    """
    encoded_q = urllib.parse.quote(search_query)
    bing_url = f"https://www.bing.com/search?q={encoded_q}&setmkt=tr-TR&setlang=tr"
    snippets: List[str] = []
    found_url = ""
    try:
        resp = requests.get(bing_url, headers=headers, timeout=9)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            for li in soup.select("li.b_algo")[:5]:
                a_tag = li.find("a")
                p_tag = li.find("p")
                href = a_tag.get("href", "") if a_tag else ""
                snip = p_tag.get_text(" ", strip=True) if p_tag else ""
                if (
                    href
                    and href.startswith("http")
                    and not found_url
                    and "habermat.com" not in href.lower()
                ):
                    found_url = href
                if snip and len(snip) > 35:
                    snippets.append(snip)
    except Exception:
        pass

    article_body = _extract_article_paragraphs(found_url, headers) if found_url else ""
    joined_snippets = " ".join(snippets)
    return {
        "url": found_url,
        "details": f"{joined_snippets}\n\n{article_body}".strip(),
    }


def fetch_fresh_news_for_category(category: dict) -> Dict[str, Any]:
    """
    Hem 6 Ulusal Yüksek TBM (Emekli/Promosyon, Faizsiz Kredi, Devlet Yardımları, İŞKUR, TOKİ, SGK)
    hem de 30 Büyükşehir Belediyesi kategorisi için:
    1) Google News TR (`when:2d` sıcak gündem + gerekirse `when:7d`) ve Bing News TR adaylarını toplar,
    2) Sıkı PR/çöp filtresi ve şehir/ilçe doğrulamasından geçirir,
    3) Keşfet Tazelik + İlgi + Yüksek TBM puanı en yüksek haberi seçip zengin kaynak metniyle döndürür.
    """
    history = load_history()
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        )
    }

    is_national = bool(category.get("is_national"))
    districts: List[str] = category.get("districts", [])
    city_name = category.get("city", "")
    now_tr = datetime.now(TR_TZ)

    hist_count = len(history.get("items", []))
    if districts:
        offset = (now_tr.day + now_tr.hour + hist_count) % len(districts)
        rotated_districts = districts[offset:] + districts[:offset]
    else:
        rotated_districts = []

    # 1. Aday Havuzu Oluşturma (Önce son 24-48 saatlik sıcak Keşfet haberleri!)
    google_queries: List[str] = list(category.get("google_news_queries", []))
    bing_queries: List[str] = list(category.get("rss_queries", []))

    if not is_national and rotated_districts:
        for dist in rotated_districts[:4]:
            q_muni = (
                f'"{dist}" ("sosyal yardım" OR "nakdi destek" OR "eğitim desteği" OR "burs" '
                f'OR "emekli" OR "gıda desteği" OR "gıda kolisi" OR "kırtasiye" OR "yakacak" '
                f'OR "kira desteği" OR "halk kart" OR "sosyal kart" OR "personel alımı")'
            )
            if q_muni not in google_queries:
                google_queries.append(q_muni)
            bq = f"{dist} sosyal yardım nakdi destek ödemesi başvuru"
            if bq not in bing_queries:
                bing_queries.append(bq)

    scored_candidates: List[Dict[str, Any]] = []
    seen_fps: set[str] = set()

    def _collect_from_entries(entries: List[Dict[str, Any]]) -> None:
        for item in entries:
            title = item["title"]
            fp = _title_fingerprint(title)
            if fp in seen_fps:
                continue
            seen_fps.add(fp)
            if is_already_published(
                title,
                history,
                source_url=item.get("source_check", ""),
                category=category,
                summary=item.get("summary", ""),
            ):
                continue
            score, age_h = _compute_discover_interest_score(
                title=title,
                summary=item.get("summary", ""),
                pub_dt=item.get("pub_dt"),
                source_url=item.get("source_check", ""),
                category=category,
            )
            if score < -100:
                continue
            scored_candidates.append(
                {
                    **item,
                    "score": score,
                    "age_hours": age_h,
                }
            )

    # Aşama 1A: Son 48 saat (`when:2d`) Google News TR sıcak gündem taraması
    for gq in google_queries[:5]:
        _collect_from_entries(_fetch_google_news_candidates(gq, headers, when_window="2d"))

    # Aşama 1B: Bing News TR zengin özetli tarama
    for bq in bing_queries[:5]:
        _collect_from_entries(_fetch_bing_candidates(bq, headers))

    # Aşama 1C: Eğer sıcak (son 48 saat) havuzda yeterli aday çıkmadıysa (özellikle küçük ilçe belediyeleri), 7 günlük pencereye bak
    if len(scored_candidates) < 2:
        for gq in google_queries[:6]:
            _collect_from_entries(_fetch_google_news_candidates(gq, headers, when_window="7d"))

    if scored_candidates:
        # En yüksek Keşfet + Tazelik + Yüksek TBM puanlı haberi seç
        scored_candidates.sort(key=lambda x: x["score"], reverse=True)
        winner = scored_candidates[0]
        win_url = winner.get("url", "")
        article_body = _extract_article_paragraphs(win_url, headers)

        # Google News yönlendirme linkiyse veya gövde kısaysa Bing üzerinden gerçek haber metnini tamamla
        if len(article_body) < 250:
            extra_ctx = _research_official_context(winner["title"], headers)
            if extra_ctx.get("details"):
                article_body = f"{article_body}\n{extra_ctx['details']}".strip()
            if (not win_url or "news.google.com" in win_url) and extra_ctx.get("url"):
                win_url = extra_ctx["url"]

        related_notes = " | ".join(
            f"{c['title']} ({c['summary'][:140]})"
            for c in scored_candidates[1:5]
            if c.get("title")
        )
        age_str = (
            f"{winner['age_hours']:.1f} saat önce"
            if winner.get("age_hours") is not None
            else "Güncel"
        )
        print(
            f"      -> [KEŞFET PUANI: {winner['score']:.0f} | TAZELİK: {age_str}] "
            f"({len(scored_candidates)} aday arasından seçildi)"
        )

        combined_summary = (
            f"{winner.get('summary', '')}\n\n"
            f"KAYNAK DETAYLARI:\n{article_body}\n\n"
            f"İLGİLİ GÜNDEM NOTLARI:\n{related_notes}"
        ).strip()

        return {
            "raw_title": winner["title"],
            "raw_summary": combined_summary[:3200],
            "source_link": win_url,
            "category_id": category["id"],
            "category_name": category["name"],
            "is_fallback": False,
            "discover_score": round(winner["score"], 1),
            "freshness_hours": round(winner["age_hours"], 1) if winner.get("age_hours") is not None else None,
        }

    # 2. Aday çıkmazsa Büyükşehir/İlçe veya Ulusal Kurum resmi programını canlı web araştırmasıyla derle
    if not is_national:
        aid_types = [
            ("Sosyal Destek Kartı ve Market Yardımı", "sosyal destek kartı, gıda kolisi ve market alışveriş bakiyesi"),
            ("Emekli Nakdi Destek, Pazar ve Fatura Yardımı", "emeklilere yönelik nakdi pazar desteği ve doğalgaz/su fatura yardımı"),
            ("Öğrenci Eğitim Desteği, Burs ve Kırtasiye Yardımı", "ilkokul, lise ve üniversite öğrencilerine eğitim ve kırtasiye ödemesi"),
            ("Kışlık Yakacak, Doğalgaz ve Erzak Paketi Desteği", "dar gelirli hanelere kış dönemi yakacak, doğalgaz ve erzak desteği"),
            ("Hoş Geldin Bebek Paketi, Süt ve Aile Destek Ödemesi", "yenidoğan bebek paketi, süt desteği ve hane nakdi yardımı"),
        ]
        for idx_d, target_muni in enumerate(rotated_districts or [f"{city_name} Büyükşehir Belediyesi"]):
            aid_title, aid_desc = aid_types[(now_tr.day + now_tr.hour + idx_d) % len(aid_types)]
            candidate_title = f"{target_muni} {aid_title} Başvuruları ve Ödeme Detayları"
            if not is_already_published(candidate_title, history, "", category=category):
                research = _research_official_context(f"{target_muni} {aid_title} başvuru", headers)
                details = research.get("details", "")
                summary_text = (
                    f"{city_name} ilinde {target_muni} tarafından dar gelirli ailelere, emeklilere ve öğrencilere "
                    f"yönelik {aid_desc} başvuruları devam ediyor. Hak sahipleri {target_muni} Sosyal Hizmetler birimi, "
                    f"e-Devlet kapısı ve belediye online başvuru ekranı üzerinden kayıt oluşturabiliyor.\n\n"
                    f"KAYNAK DETAYLARI:\n{details}"
                ).strip()
                return {
                    "raw_title": candidate_title,
                    "raw_summary": summary_text[:3000],
                    "source_link": research.get("url", ""),
                    "category_id": category["id"],
                    "category_name": category["name"],
                    "is_fallback": False,
                    "discover_score": 25.0,
                    "freshness_hours": None,
                }

    fallbacks: List[str] = category.get("fallback_topics", [])
    for offset_fb in range(len(fallbacks)):
        cand_fb = fallbacks[(now_tr.hour + hist_count + offset_fb) % len(fallbacks)]
        if not is_already_published(cand_fb, history, "", category=category):
            research = _research_official_context(cand_fb, headers)
            return {
                "raw_title": cand_fb,
                "raw_summary": (
                    f"{category['name']} kapsamında {cand_fb} güncel şartları, ödeme tutarları ve resmi başvuru ekranı.\n\n"
                    f"KAYNAK DETAYLARI:\n{research.get('details', '')}"
                ).strip()[:3000],
                "source_link": research.get("url", ""),
                "category_id": category["id"],
                "category_name": category["name"],
                "is_fallback": True,
                "discover_score": 20.0,
                "freshness_hours": None,
            }

    base_topic = fallbacks[now_tr.hour % max(len(fallbacks), 1)] if fallbacks else f"{category['name']} Güncel Ödeme ve Başvuru Rehberi"
    return {
        "raw_title": base_topic,
        "raw_summary": f"{category['name']} kapsamında {base_topic} güncel detayları ve e-Devlet başvuru adımları.",
        "source_link": "",
        "category_id": category["id"],
        "category_name": category["name"],
        "is_fallback": True,
        "discover_score": 15.0,
        "freshness_hours": None,
    }
