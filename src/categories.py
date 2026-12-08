"""
Habermat.com - Yüksek AdSense TBM (High-CPC) Ulusal Cüzdan Kategorileri + 30 Büyükşehir Sosyal Yardım Rotasyonu

Mimari:
1) 6 Ulusal Yüksek TBM & Google Keşfet Trend Kategorisi (Bankacılık, Promosyon, Faizsiz Kredi,
   e-Devlet/PTT Sosyal Yardım, İŞKUR Kamu Alımları, TOKİ Konut/Kira, SGK Erken Emeklilik/Toplu Para):
   Türkiye AdSense açık artırmasında 10x-25x daha yüksek TBM (CPC) ve Keşfet'te milyonluk erişim üretir.
2) 30 Büyükşehir Belediyesi & İlçe Belediyeleri Sosyal Yardım Kategorisi:
   Yerel+ulusal vatandaş cüzdanı, sosyal kart, nakdi destek, burs, yakacak ve gıda yardımlarını kapsar.
3) Akıllı Saatlik Rotasyon (`get_category_for_current_hour`):
   07:00 - 24:00 (00:00) arasındaki 18 saatlik yayın akışında her 2-3 saatte 1 Ulusal Yüksek TBM kategorisi
   (Keşfet prime-time saatleri + geçmiş denge kontrolü) ve diğer saatlerde en uzun süredir yayınlanmamış
   Büyükşehir Belediyesi sosyal yardım kategorisini adil Round-Robin ile seçer.
"""

import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

# Türkiye saati (UTC+3)
TR_TZ = timezone(timedelta(hours=3))
HISTORY_FILE = Path(__file__).resolve().parent.parent / "data" / "published_history.json"

# Google Keşfet ve AdSense açık artırmasının Türkiye'de zirve yaptığı ulusal yüksek TBM saatleri (her 2-3 saatte 1)
HIGH_CPC_PRIME_HOURS = {8, 10, 12, 14, 16, 19, 21, 23}


def _make_national_category(
    cat_id: str,
    name: str,
    wp_slug: str,
    badge: str,
    visual_keywords: str,
    rss_queries: list[str],
    google_news_queries: list[str],
    fallback_topics: list[str],
    hashtags: list[str],
    cpc_focus_terms: list[str],
    required_topic_keywords: list[str],
) -> dict:
    return {
        "id": cat_id,
        "city": "",
        "name": name,
        "wp_slug": wp_slug,
        "badge": badge,
        "accent_color": (217, 4, 41),
        "districts": [],
        "is_national": True,
        "tier": "national_high_cpc",
        "rss_queries": rss_queries,
        "google_news_queries": google_news_queries,
        "fallback_topics": fallback_topics,
        "hashtags": list(dict.fromkeys(hashtags + ["#habermat", "#sondakika"])),
        "visual_keywords": visual_keywords,
        "cpc_focus_terms": cpc_focus_terms,
        "required_topic_keywords": required_topic_keywords,
    }


def _make_city_category(
    city_id: str,
    city_name: str,
    slug_prefix: str,
    districts: list[str],
    extra_queries: list[str] | None = None,
    extra_hashtags: list[str] | None = None,
) -> dict:
    upper_city = city_name.replace("i", "İ").replace("ı", "I").upper()
    d1 = districts[1] if len(districts) > 1 else f"{city_name} Büyükşehir Belediyesi"
    d2 = districts[2] if len(districts) > 2 else d1
    d3 = districts[3] if len(districts) > 3 else d2
    d4 = districts[4] if len(districts) > 4 else d3

    rss_queries = [
        f"{city_name} Büyükşehir Belediyesi sosyal yardım nakdi destek ödemesi başvuru",
        f"{city_name} Büyükşehir Belediyesi emekli pazar doğalgaz yakacak desteği",
        f"{d1} {d2} sosyal destek kartı gıda kira fatura yardımı başvurusu",
        f"{d3} {d4} öğrenci burs kırtasiye eğitim desteği ödemesi",
    ]
    if extra_queries:
        rss_queries = list(dict.fromkeys(extra_queries + rss_queries))

    google_news_queries = [
        f'"{city_name} Büyükşehir Belediyesi" ("sosyal yardım" OR "nakdi destek" OR "emekli" OR "burs" OR "eğitim desteği" OR "yakacak" OR "fatura" OR "gıda desteği" OR "sosyal kart" OR "halk kart")',
        f'("{d1}" OR "{d2}" OR "{d3}") ("sosyal yardım" OR "nakdi" OR "gıda kolisi" OR "emekli" OR "burs" OR "kırtasiye" OR "kira desteği" OR "başvuru")',
    ]

    fallback_topics = [
        f"{city_name} Büyükşehir Belediyesi Sosyal Destek Kartı ve Nakdi Yardım Başvuruları",
        f"{city_name} Büyükşehir Belediyesi Emekli Pazar, Yakacak ve Fatura Desteği Ödemeleri",
        f"{city_name} {d1} ve {d2} Dar Gelirli Hanelere Gıda ve Eğitim Yardımı Rehberi",
        f"{city_name} Büyükşehir Belediyesi Öğrenci Eğitim Desteği ve Kırtasiye Yardımı",
    ]

    base_hashtags = [f"#{slug_prefix.replace('-', '')}", "#belediyeyardımı", "#sosyaldestek", "#edevlet", "#habermat"]
    if extra_hashtags:
        hashtags = list(dict.fromkeys(extra_hashtags + base_hashtags))
    else:
        hashtags = base_hashtags

    return {
        "id": city_id,
        "city": city_name,
        "name": f"{city_name} Belediye Yardımları",
        "wp_slug": f"{slug_prefix}-belediye-yardimlari",
        "badge": f"{upper_city} • BELEDİYE DESTEĞİ",
        "accent_color": (217, 4, 41),
        "districts": districts,
        "is_national": False,
        "tier": "city_social_aid",
        "rss_queries": rss_queries,
        "google_news_queries": google_news_queries,
        "fallback_topics": fallback_topics,
        "hashtags": hashtags,
        "visual_keywords": f"{upper_city} BELEDİYE YARDIMI",
        "cpc_focus_terms": [
            "e-Devlet başvuru ekranı",
            "sosyal destek kartı bakiye sorgulama",
            "PTT ve banka IBAN hesap aktarımı",
            "hane gelir testi",
            "Ziraat Bankası ve Halkbank ATM çekimi",
        ],
        "required_topic_keywords": [],
    }


# ============================================================================
# 1. ULUSAL YÜKSEK TBM (HIGH-CPC) & GOOGLE KEŞFET TREND KATEGORİLERİ (6 ADET)
# ============================================================================
NATIONAL_HIGH_CPC_CATEGORIES = [
    _make_national_category(
        cat_id="emeklilik",
        name="Emeklilik Haberleri",
        wp_slug="emeklilik-haberleri",
        badge="SON DAKİKA • EMEKLİ & PROMOSYON",
        visual_keywords="EMEKLİ PROMOSYON VE MAAŞ",
        rss_queries=[
            "emekli banka promosyonu güncel rakamlar Ziraat VakıfBank Halkbank özel bankalar",
            "SSK Bağ-Kur emekli maaş zammı en düşük emekli maaşı ek ödeme farkı",
            "emekli bayram ikramiyesi ödeme takvimi SGK emekliye ek nakit promosyon",
            "Yapı Kredi İş Bankası Garanti Akbank ING emekli maaş promosyonu kampanyası",
        ],
        google_news_queries=[
            '("emekli promosyon" OR "banka promosyonu" OR "maaş promosyonu") ("TL" OR "Ziraat" OR "VakıfBank" OR "Halkbank" OR "Yapı Kredi" OR "Akbank" OR "Garanti" OR "İş Bankası")',
            '("emekli maaşı" OR "SSK Bağ-Kur" OR "en düşük emekli") ("zam" OR "fark ödemesi" OR "ikramiye" OR "ek ödeme" OR "ödeme takvimi")',
        ],
        fallback_topics=[
            "Emekli Maaş Promosyonlarında Banka Banka Güncel Rakamlar: Kamu ve Özel Bankalarda Ödeme Yarışı",
            "SSK ve Bağ-Kur Emeklilerine Maaş Taşıma ve Ek Promosyon Başvurusu: e-Devlet ve Mobil Şube Rehberi",
            "Emekli Maaş Farkı, Ek Ödeme ve Bayram İkramiyesi Hesaplara Ne Zaman Yatacak?",
        ],
        hashtags=["#emekli", "#emeklipromosyon", "#emeklimaaşı", "#sgk", "#ziraatbankası", "#vakıfbank"],
        cpc_focus_terms=[
            "banka maaş promosyonu",
            "Ziraat Bankası, VakıfBank ve Halkbank emekli promosyonu",
            "özel banka maaş taşıma kampanyası",
            "e-Devlet SGK tahsis numarası",
            "mobil bankacılık IBAN ödemesi",
        ],
        required_topic_keywords=[
            "emekli", "promosyon", "ssk", "bağ-kur", "bağkur", "maaş", "ikramiye", "sgk", "tahsis",
        ],
    ),
    _make_national_category(
        cat_id="kredi_banka",
        name="Kredi ve Banka Haberleri",
        wp_slug="kredi-haberleri",
        badge="FİNANS • FAİZSİZ KREDİ DESTEĞİ",
        visual_keywords="FAİZSİZ KREDİ VE BANKA DESTEĞİ",
        rss_queries=[
            "faizsiz evlilik kredisi Aile ve Gençlik Fonu başvuru şartları ödeme tarihi",
            "Halkbank esnaf kredisi KOSGEB faizsiz kredi hibe desteği başvurusu",
            "Ziraat Bankası VakıfBank Halkbank devlet destekli konut ihtiyaç kredisi",
            "bankaların faizsiz kredi sıfır faizli taksitli nakit avans kampanyası",
        ],
        google_news_queries=[
            '("faizsiz kredi" OR "evlilik kredisi" OR "esnaf kredisi" OR "sıfır faizli") ("TL" OR "başvuru" OR "Halkbank" OR "Ziraat" OR "VakıfBank" OR "KOSGEB" OR "Aile ve Gençlik Fonu")',
            '("devlet destekli kredi" OR "konut kredisi" OR "ihtiyaç kredisi") ("faiz oranı" OR "kamu bankaları" OR "ertelemeli" OR "başvuru şartları")',
        ],
        fallback_topics=[
            "Aile ve Gençlik Fonu Faizsiz Evlilik Kredisi Başvurusu: Geri Ödeme Planı ve Gelir Şartları",
            "Halkbank ve KOSGEB Esnaf Destek Kredisi Paketlerinde Faiz İndirimi ve Başvuru Ekranı",
            "Bankalardan Yeni Müşterilere Sıfır Faizli Kredi ve Taksitli Nakit Avans Kampanyaları",
        ],
        hashtags=["#faizsizkredi", "#evlilikkredisi", "#esnafkredisi", "#ziraatbankası", "#halkbank", "#vakıfbank"],
        cpc_focus_terms=[
            "faizsiz ihtiyaç ve evlilik kredisi",
            "Ziraat Bankası, Halkbank ve VakıfBank kredi başvuru ekranı",
            "kredi notu ve aylık taksit hesaplama",
            "KOSGEB ve Halkbank esnaf finansmanı",
            "sıfır faizli taksitli nakit avans",
        ],
        required_topic_keywords=[
            "kredi", "faizsiz", "sıfır faiz", "finansman", "hibe", "nakit avans", "evlilik kredisi", "esnaf kredisi", "kosgeb", "halkbank", "ziraat", "vakıfbank",
        ],
    ),
    _make_national_category(
        cat_id="devlet_yardimlari",
        name="Devlet Yardımları",
        wp_slug="devlet-yardimlari",
        badge="e-DEVLET • BAKANLIK ÖDEMESİ",
        visual_keywords="E-DEVLET SOSYAL YARDIM ÖDEMESİ",
        rss_queries=[
            "Aile ve Sosyal Hizmetler Bakanlığı SED ödemesi yattı mı başvuru ekranı",
            "e-Devlet doğalgaz tüketim desteği elektrik faturası yardımı PTT ödemesi",
            "doğum yardımı 5 bin TL çocuk desteği başvurusu e-Devlet ödeme tarihi",
            "evde bakım maaşı 65 yaş yaşlılık engelli aylığı PTT hesap sorgulama",
        ],
        google_news_queries=[
            '("Aile ve Sosyal Hizmetler Bakanlığı" OR "e-Devlet") ("SED ödemesi" OR "doğalgaz desteği" OR "elektrik desteği" OR "doğum yardımı" OR "evde bakım maaşı" OR "sosyal yardım ödemesi")',
            '("PTT" OR "e-Devlet") ("destek ödemesi" OR "yardım parası" OR "hesaplara yattı" OR "başvuru ekranı" OR "T.C. kimlik")',
        ],
        fallback_topics=[
            "Aile Bakanlığı SED, Doğum Yardımı ve Fatura Desteği Ödemeleri: e-Devlet ve PTT Sorgulama Ekranı",
            "e-Devlet Doğalgaz ve Elektrik Tüketim Desteği Başvurusu: PTT Kart ile Fatura İndirimi Nasıl Alınır?",
            "Evde Bakım Maaşı ile Engelli ve 65 Yaş Aylıklarında Güncel Gelir Testi ve Ödeme Takvimi",
        ],
        hashtags=["#devletyardımı", "#edevlet", "#ailebakanlığı", "#pttödeme", "#sedyardımı", "#doğumyardımı"],
        cpc_focus_terms=[
            "e-Devlet sosyal yardım başvuru ekranı",
            "PTT Kurum Ödemeleri sorgulama",
            "Ziraat Bankası ve PTT IBAN hesap aktarımı",
            "SYDV hane gelir testi",
            "SED, doğum yardımı ve elektrik-doğalgaz fatura desteği",
        ],
        required_topic_keywords=[
            "yardım", "destek", "ödeme", "sed", "doğalgaz", "elektrik", "doğum", "evde bakım", "engelli aylığı", "ptt", "bakanlık", "e-devlet",
        ],
    ),
    _make_national_category(
        cat_id="iskur_kamu",
        name="İŞKUR ve Kamu Personel Alımları",
        wp_slug="iskur-kamu-personel-alimi",
        badge="İŞKUR • KAMU PERSONEL ALIMI",
        visual_keywords="İŞKUR KAMU PERSONEL ALIMI",
        rss_queries=[
            "İŞKUR KPSS şartsız kamu işçi alımı temizlik güvenlik görevlisi başvurusu",
            "bakanlık hastane belediye kadrolu sözleşmeli personel memur alımı ilanı",
            "İŞKUR İşgücü Uyum Programı İÜP TYP başvuru ekranı maaş ve şartlar",
            "e-Devlet Kariyer Kapısı kamu personel işçi alımı kura başvurusu",
        ],
        google_news_queries=[
            '("İŞKUR" OR "Kariyer Kapısı") ("işçi alımı" OR "personel alımı" OR "KPSS şartsız" OR "KPSS\'siz" OR "temizlik görevlisi" OR "güvenlik görevlisi" OR "İÜP" OR "TYP")',
            '("personel alımı" OR "memur alımı" OR "sözleşmeli personel" OR "kamu işçi alımı") ("başvuru" OR "kadro" OR "ilan" OR "şartları")',
        ],
        fallback_topics=[
            "İŞKUR Üzerinden KPSS Şartsız Kamu ve Belediye İşçi Alımı İlanları: e-Şube Başvuru Rehberi",
            "Kariyer Kapısı ve İŞKUR Güncel Sözleşmeli Personel Alımlarında Kadro Dağılımı ve Başvuru Şartları",
            "İŞKUR İşgücü Uyum Programı (İÜP) ve TYP Başvuruları: Günlük Ücret ve Başvuru Ekranı",
        ],
        hashtags=["#işkur", "#personelalımı", "#kamualımı", "#işçialımı", "#kpss", "#kariyerkapısı"],
        cpc_focus_terms=[
            "İŞKUR e-Şube açık iş ilanları",
            "e-Devlet Cumhurbaşkanlığı Kariyer Kapısı başvuru ekranı",
            "kamu işçisi maaş ve sosyal hakları",
            "KPSS puanlı ve KPSS şartsız noter kurası",
            "SGK sigorta girişi ve banka maaş hesabı",
        ],
        required_topic_keywords=[
            "işkur", "personel alımı", "işçi alımı", "memur alımı", "istihdam", "kariyer kapısı", "kadro", "typ", "iüp", "işgücü uyum", "zabıta alımı", "güvenlik görevlisi",
        ],
    ),
    _make_national_category(
        cat_id="toki_konut",
        name="TOKİ ve Konut Haberleri",
        wp_slug="toki-haberleri",
        badge="TOKİ • KONUT & KİRA DESTEĞİ",
        visual_keywords="TOKİ SOSYAL KONUT VE KİRA DESTEĞİ",
        rss_queries=[
            "TOKİ sosyal konut başvurusu kura sonuçları ödeme planı e-Devlet",
            "Çevre Şehircilik Bakanlığı kira yardımı kentsel dönüşüm hibe desteği",
            "Yarısı Bizden kampanyası hibe ve kredi ödemesi başvuru şartları",
            "TOKİ dar gelirli ucuz konut ve arsa satışı Ziraat Halkbank başvuru",
        ],
        google_news_queries=[
            '("TOKİ" OR "Çevre, Şehircilik") ("sosyal konut" OR "konut başvurusu" OR "kira desteği" OR "kira yardımı" OR "kura" OR "taksit")',
            '("kentsel dönüşüm" OR "Yarısı Bizden" OR "TOKİ") ("hibe" OR "kira yardımı" OR "konut kredisi" OR "başvuru ekranı")',
        ],
        fallback_topics=[
            "TOKİ Sosyal Konut Başvuruları, Peşinat ve Aylık Taksit Tablosu: Ziraat ve Halkbank Başvuru Rehberi",
            "Kentsel Dönüşüm Kira Desteği ve Yarısı Bizden Hibe Ödemelerinde Güncel Tutarlar",
            "e-Devlet TOKİ Hak Sahipliği, Kura Sonucu ve Başvuru Bedeli İadesi Sorgulama Ekranı",
        ],
        hashtags=["#toki", "#sosyalkonut", "#kiradesteği", "#kentseldönüşüm", "#konutkredisi", "#edevlet"],
        cpc_focus_terms=[
            "TOKİ e-Devlet başvuru ekranı",
            "Ziraat Bankası ve Halkbank TOKİ başvuru bedeli ve taksit ödemesi",
            "kentsel dönüşüm hibe ve konut finansmanı",
            "aylık kira yardımı IBAN ödemesi",
            "dar gelirli hane gelir sınırı",
        ],
        required_topic_keywords=[
            "toki", "sosyal konut", "kira yardımı", "kira desteği", "kentsel dönüşüm", "yarısı bizden", "hibe", "konut başvurusu", "kura",
        ],
    ),
    _make_national_category(
        cat_id="sgk_emeklilik_rehberi",
        name="SGK Emeklilik ve Toplu Para Rehberi",
        wp_slug="sgk-emeklilik-rehberi",
        badge="SGK • ERKEN EMEKLİLİK & TOPLU PARA",
        visual_keywords="SGK EMEKLİLİK VE TOPLU PARA",
        rss_queries=[
            "SGK erken emeklilik şartları 3600 4500 5400 prim günü kısmi emeklilik",
            "SGK toplu para iadesi prim geri alma başvurusu kimler alabilir",
            "SGK doğum borçlanması askerlik borçlanması ile erken emeklilik hesaplama",
            "malulen emeklilik yıpranma payı engelli vergi indirimi emeklilik tablosu",
        ],
        google_news_queries=[
            '("SGK" OR "erken emeklilik") ("3600 gün" OR "4500 gün" OR "toplu para" OR "prim iadesi" OR "doğum borçlanması" OR "askerlik borçlanması" OR "kısmi emeklilik")',
            '("SGK" OR "Sosyal Güvenlik Kurumu") ("emeklilik tablosu" OR "prim günü" OR "yıpranma payı" OR "malulen emeklilik" OR "toplu ödeme")',
        ],
        fallback_topics=[
            "SGK'dan Toplu Para (Prim İadesi) Kimlere Verilir? e-Devlet ve SGK Müdürlüğü Başvuru Şartları",
            "3600, 4500 ve 5400 Prim Günüyle Kısmi ve Erken Emeklilik Tablosu: Doğum ve Askerlik Borçlanması Rehberi",
            "Engelli Vergi İndirimi, Malulen Emeklilik ve Yıpranma Payı ile Yaşı Beklemeden Emeklilik Şartları",
        ],
        hashtags=["#sgk", "#erkenemeklilik", "#toplupara", "#primborçlanması", "#emekliliktablosu", "#edevlet"],
        cpc_focus_terms=[
            "e-Devlet SGK Tescil ve Hizmet Dökümü sorgulama",
            "SGK prim iadesi (toptan ödeme) banka IBAN aktarımı",
            "doğum ve askerlik borçlanması kredi finansmanı",
            "3600 ve 4500 gün kısmi emeklilik maaş hesaplama",
            "Ziraat Bankası ve kamu bankaları SGK borçlanma kredisi",
        ],
        required_topic_keywords=[
            "sgk", "erken emeklilik", "prim", "toplu para", "toptan ödeme", "borçlanma", "3600", "4500", "5400", "malulen", "yıpranma", "emeklilik",
        ],
    ),
]


# ============================================================================
# 2. 30 BÜYÜKŞEHİR VE İLÇE BELEDİYELERİ SOSYAL YARDIM KATEGORİLERİ
# ============================================================================
CITY_CATEGORIES = [
    _make_city_category(
        "adana_belediye",
        "Adana",
        "adana",
        [
            "Adana Büyükşehir Belediyesi", "Seyhan Belediyesi", "Yüreğir Belediyesi",
            "Çukurova Belediyesi", "Sarıçam Belediyesi", "Ceyhan Belediyesi",
            "Kozan Belediyesi", "İmamoğlu Belediyesi", "Karataş Belediyesi",
            "Karaisalı Belediyesi", "Pozantı Belediyesi", "Yumurtalık Belediyesi",
        ],
        extra_hashtags=["#adana", "#seyhan", "#yüreğir", "#çukurova", "#sarıçam"],
    ),
    _make_city_category(
        "ankara_belediye",
        "Ankara",
        "ankara",
        [
            "Ankara Büyükşehir Belediyesi", "Çankaya Belediyesi", "Keçiören Belediyesi",
            "Yenimahalle Belediyesi", "Mamak Belediyesi", "Etimesgut Belediyesi",
            "Sincan Belediyesi", "Altındağ Belediyesi", "Pursaklar Belediyesi",
            "Gölbaşı Belediyesi", "Polatlı Belediyesi", "Çubuk Belediyesi",
            "Kahramankazan Belediyesi", "Beypazarı Belediyesi", "Elmadağ Belediyesi",
        ],
        extra_queries=[
            "Ankara Büyükşehir Belediyesi Başkent Kart sosyal yardım emekli et doğalgaz desteği",
            "Çankaya Keçiören Yenimahalle Mamak Sincan Belediyesi sosyal yardım başvurusu",
        ],
        extra_hashtags=["#ankara", "#başkentkart", "#çankaya", "#keçiören", "#mamak", "#sincan"],
    ),
    _make_city_category(
        "antalya_belediye",
        "Antalya",
        "antalya",
        [
            "Antalya Büyükşehir Belediyesi", "Kepez Belediyesi", "Muratpaşa Belediyesi",
            "Alanya Belediyesi", "Manavgat Belediyesi", "Konyaaltı Belediyesi",
            "Serik Belediyesi", "Aksu Belediyesi", "Kumluca Belediyesi",
            "Döşemealtı Belediyesi", "Kaş Belediyesi", "Korkuteli Belediyesi",
            "Gazipaşa Belediyesi", "Finike Belediyesi", "Kemer Belediyesi",
        ],
        extra_hashtags=["#antalya", "#kepez", "#muratpaşa", "#alanya", "#manavgat", "#konyaaltı"],
    ),
    _make_city_category(
        "aydin_belediye",
        "Aydın",
        "aydin",
        [
            "Aydın Büyükşehir Belediyesi", "Efeler Belediyesi", "Nazilli Belediyesi",
            "Söke Belediyesi", "Kuşadası Belediyesi", "Didim Belediyesi",
            "İncirliova Belediyesi", "Çine Belediyesi", "Germencik Belediyesi",
            "Bozdoğan Belediyesi", "Köşk Belediyesi", "Kuyucak Belediyesi", "Sultanhisar Belediyesi",
        ],
        extra_hashtags=["#aydın", "#efeler", "#nazilli", "#söke", "#kuşadası", "#didim"],
    ),
    _make_city_category(
        "balikesir_belediye",
        "Balıkesir",
        "balikesir",
        [
            "Balıkesir Büyükşehir Belediyesi", "Karesi Belediyesi", "Altıeylül Belediyesi",
            "Edremit Belediyesi", "Bandırma Belediyesi", "Gönen Belediyesi",
            "Ayvalık Belediyesi", "Burhaniye Belediyesi", "Bigadiç Belediyesi",
            "Susurluk Belediyesi", "Dursunbey Belediyesi", "Sındırgı Belediyesi",
        ],
        extra_queries=[
            "Balıkesir Büyükşehir Belediyesi Yakın Kart sosyal yardım emekli öğrenci desteği",
            "Karesi Belediyesi Altıeylül Belediyesi Edremit Bandırma Belediyesi sosyal yardım başvurusu",
        ],
        extra_hashtags=["#balıkesir", "#karesi", "#altıeylül", "#bandırma", "#edremit"],
    ),
    _make_city_category(
        "bursa_belediye",
        "Bursa",
        "bursa",
        [
            "Bursa Büyükşehir Belediyesi", "Osmangazi Belediyesi", "Yıldırım Belediyesi",
            "Nilüfer Belediyesi", "İnegöl Belediyesi", "Gemlik Belediyesi",
            "Mustafakemalpaşa Belediyesi", "Mudanya Belediyesi", "Gürsu Belediyesi",
            "Kestel Belediyesi", "Karacabey Belediyesi", "Orhangazi Belediyesi",
            "Yenişehir Belediyesi", "İznik Belediyesi",
        ],
        extra_queries=[
            "Bursa Büyükşehir Belediyesi Kart16 sosyal yardım emekli öğrenci desteği",
            "Osmangazi Yıldırım Nilüfer İnegöl Gemlik Belediyesi sosyal yardım başvurusu",
        ],
        extra_hashtags=["#bursa", "#osmangazi", "#yıldırım", "#nilüfer", "#inegöl"],
    ),
    _make_city_category(
        "denizli_belediye",
        "Denizli",
        "denizli",
        [
            "Denizli Büyükşehir Belediyesi", "Pamukkale Belediyesi", "Merkezefendi Belediyesi",
            "Çivril Belediyesi", "Acıpayam Belediyesi", "Tavas Belediyesi",
            "Honaz Belediyesi", "Sarayköy Belediyesi", "Buldan Belediyesi",
            "Kale Belediyesi", "Çal Belediyesi", "Serinhisar Belediyesi",
        ],
        extra_hashtags=["#denizli", "#pamukkale", "#merkezefendi", "#çivril", "#acıpayam"],
    ),
    _make_city_category(
        "diyarbakir_belediye",
        "Diyarbakır",
        "diyarbakir",
        [
            "Diyarbakır Büyükşehir Belediyesi", "Bağlar Belediyesi", "Kayapınar Belediyesi",
            "Yenişehir Belediyesi", "Sur Belediyesi", "Ergani Belediyesi",
            "Bismil Belediyesi", "Silvan Belediyesi", "Çınar Belediyesi",
            "Çermik Belediyesi", "Dicle Belediyesi", "Kulp Belediyesi",
        ],
        extra_hashtags=["#diyarbakır", "#bağlar", "#kayapınar", "#sur", "#ergani"],
    ),
    _make_city_category(
        "erzurum_belediye",
        "Erzurum",
        "erzurum",
        [
            "Erzurum Büyükşehir Belediyesi", "Yakutiye Belediyesi", "Palandöken Belediyesi",
            "Aziziye Belediyesi", "Horasan Belediyesi", "Oltu Belediyesi",
            "Pasinler Belediyesi", "Karayazı Belediyesi", "Hınıs Belediyesi",
            "Aşkale Belediyesi", "İspir Belediyesi", "Tortum Belediyesi",
        ],
        extra_hashtags=["#erzurum", "#yakutiye", "#palandöken", "#aziziye", "#oltu"],
    ),
    _make_city_category(
        "eskisehir_belediye",
        "Eskişehir",
        "eskisehir",
        [
            "Eskişehir Büyükşehir Belediyesi", "Odunpazarı Belediyesi", "Tepebaşı Belediyesi",
            "Sivrihisar Belediyesi", "Çifteler Belediyesi", "Seyitgazi Belediyesi",
            "Alpu Belediyesi", "Mihalıççık Belediyesi", "Mahmudiye Belediyesi", "İnönü Belediyesi",
        ],
        extra_hashtags=["#eskişehir", "#odunpazarı", "#tepebaşı", "#sivrihisar"],
    ),
    _make_city_category(
        "gaziantep_belediye",
        "Gaziantep",
        "gaziantep",
        [
            "Gaziantep Büyükşehir Belediyesi", "Şahinbey Belediyesi", "Şehitkamil Belediyesi",
            "Nizip Belediyesi", "İslahiye Belediyesi", "Nurdağı Belediyesi",
            "Oğuzeli Belediyesi", "Araban Belediyesi", "Yavuzeli Belediyesi", "Karkamış Belediyesi",
        ],
        extra_queries=[
            "Şahinbey Belediyesi Şehitkamil Belediyesi sosyal yardım destek ödemesi başvuru",
            "Gaziantep Büyükşehir Belediyesi sosyal yardım başvurusu emekli öğrenci gıda",
        ],
        extra_hashtags=["#gaziantep", "#şahinbey", "#şehitkamil", "#nizip", "#islahiye"],
    ),
    _make_city_category(
        "hatay_belediye",
        "Hatay",
        "hatay",
        [
            "Hatay Büyükşehir Belediyesi", "Antakya Belediyesi", "İskenderun Belediyesi",
            "Defne Belediyesi", "Dörtyol Belediyesi", "Samandağ Belediyesi",
            "Kırıkhan Belediyesi", "Reyhanlı Belediyesi", "Arsuz Belediyesi",
            "Payas Belediyesi", "Erzin Belediyesi", "Hassa Belediyesi", "Altınözü Belediyesi",
        ],
        extra_hashtags=["#hatay", "#antakya", "#iskenderun", "#defne", "#dörtyol"],
    ),
    _make_city_category(
        "istanbul_belediye",
        "İstanbul",
        "istanbul",
        [
            "İstanbul Büyükşehir Belediyesi", "Esenyurt Belediyesi", "Küçükçekmece Belediyesi",
            "Bağcılar Belediyesi", "Ümraniye Belediyesi", "Pendik Belediyesi",
            "Bahçelievler Belediyesi", "Sultangazi Belediyesi", "Üsküdar Belediyesi",
            "Maltepe Belediyesi", "Gaziosmanpaşa Belediyesi", "Kadıköy Belediyesi",
            "Kartal Belediyesi", "Başakşehir Belediyesi", "Esenler Belediyesi",
            "Avcılar Belediyesi", "Kağıthane Belediyesi", "Fatih Belediyesi",
            "Sancaktepe Belediyesi", "Ataşehir Belediyesi", "Eyüpsultan Belediyesi",
            "Beylikdüzü Belediyesi", "Sarıyer Belediyesi", "Sultanbeyli Belediyesi",
            "Zeytinburnu Belediyesi", "Şişli Belediyesi", "Güngören Belediyesi",
            "Arnavutköy Belediyesi", "Tuzla Belediyesi", "Çekmeköy Belediyesi",
            "Büyükçekmece Belediyesi", "Beykoz Belediyesi", "Beyoğlu Belediyesi",
            "Bakırköy Belediyesi", "Silivri Belediyesi",
        ],
        extra_queries=[
            "İstanbul Büyükşehir Belediyesi İBB sosyal yardım İstanbulkart emekli pazar desteği",
            "Esenyurt Küçükçekmece Bağcılar Ümraniye Pendik Üsküdar Belediyesi sosyal yardım başvurusu",
        ],
        extra_hashtags=["#istanbul", "#ibb", "#esenyurt", "#üsküdar", "#ümraniye", "#pendik"],
    ),
    _make_city_category(
        "izmir_belediye",
        "İzmir",
        "izmir",
        [
            "İzmir Büyükşehir Belediyesi", "Buca Belediyesi", "Karabağlar Belediyesi",
            "Bornova Belediyesi", "Konak Belediyesi", "Karşıyaka Belediyesi",
            "Bayraklı Belediyesi", "Çiğli Belediyesi", "Torbalı Belediyesi",
            "Menemen Belediyesi", "Gaziemir Belediyesi", "Ödemiş Belediyesi",
            "Kemalpaşa Belediyesi", "Bergama Belediyesi", "Aliağa Belediyesi",
            "Menderes Belediyesi", "Tire Belediyesi", "Balçova Belediyesi",
            "Narlıdere Belediyesi", "Urla Belediyesi", "Çeşme Belediyesi", "Seferihisar Belediyesi",
        ],
        extra_hashtags=["#izmir", "#buca", "#karabağlar", "#bornova", "#konak", "#karşıyaka"],
    ),
    _make_city_category(
        "kahramanmaras_belediye",
        "Kahramanmaraş",
        "kahramanmaras",
        [
            "Kahramanmaraş Büyükşehir Belediyesi", "Onikişubat Belediyesi", "Dulkadiroğlu Belediyesi",
            "Elbistan Belediyesi", "Afşin Belediyesi", "Türkoğlu Belediyesi",
            "Pazarcık Belediyesi", "Göksun Belediyesi", "Andırın Belediyesi", "Çağlayancerit Belediyesi",
        ],
        extra_queries=[
            "Kahramanmaraş Büyükşehir Belediyesi Derman Kart sosyal yardım başvurusu",
            "Onikişubat Belediyesi Dulkadiroğlu Belediyesi Elbistan Afşin sosyal yardım desteği",
        ],
        extra_hashtags=["#kahramanmaraş", "#onikişubat", "#dulkadiroğlu", "#elbistan", "#afşin"],
    ),
    _make_city_category(
        "kayseri_belediye",
        "Kayseri",
        "kayseri",
        [
            "Kayseri Büyükşehir Belediyesi", "Melikgazi Belediyesi", "Kocasinan Belediyesi",
            "Talas Belediyesi", "Develi Belediyesi", "Yahyalı Belediyesi",
            "Bünyan Belediyesi", "İncesu Belediyesi", "Pınarbaşı Belediyesi",
            "Tomarza Belediyesi", "Yeşilhisar Belediyesi", "Hacılar Belediyesi",
        ],
        extra_hashtags=["#kayseri", "#melikgazi", "#kocasinan", "#talas", "#develi"],
    ),
    _make_city_category(
        "kocaeli_belediye",
        "Kocaeli",
        "kocaeli",
        [
            "Kocaeli Büyükşehir Belediyesi", "Gebze Belediyesi", "İzmit Belediyesi",
            "Darıca Belediyesi", "Körfez Belediyesi", "Gölcük Belediyesi",
            "Derince Belediyesi", "Çayırova Belediyesi", "Kartepe Belediyesi",
            "Başiskele Belediyesi", "Karamürsel Belediyesi", "Kandıra Belediyesi", "Dilovası Belediyesi",
        ],
        extra_queries=[
            "Kocaeli Büyükşehir Belediyesi 41 Kart sosyal yardım emekli öğrenci süt desteği",
            "Gebze Belediyesi İzmit Belediyesi Darıca Körfez Gölcük sosyal yardım başvurusu",
        ],
        extra_hashtags=["#kocaeli", "#izmit", "#gebze", "#darıca", "#körfez", "#gölcük"],
    ),
    _make_city_category(
        "konya_belediye",
        "Konya",
        "konya",
        [
            "Konya Büyükşehir Belediyesi", "Selçuklu Belediyesi", "Meram Belediyesi",
            "Karatay Belediyesi", "Ereğli Belediyesi", "Akşehir Belediyesi",
            "Beyşehir Belediyesi", "Çumra Belediyesi", "Seydişehir Belediyesi",
            "Ilgın Belediyesi", "Cihanbeyli Belediyesi", "Kulu Belediyesi", "Karapınar Belediyesi",
        ],
        extra_queries=[
            "Konya Büyükşehir Belediyesi Sosyal Kart eğitim emekli gıda yardımı başvurusu",
            "Selçuklu Belediyesi Meram Belediyesi Karatay Belediyesi sosyal destek başvurusu",
        ],
        extra_hashtags=["#konya", "#selçuklu", "#meram", "#karatay", "#ereğli"],
    ),
    _make_city_category(
        "malatya_belediye",
        "Malatya",
        "malatya",
        [
            "Malatya Büyükşehir Belediyesi", "Yeşilyurt Belediyesi", "Battalgazi Belediyesi",
            "Doğanşehir Belediyesi", "Akçadağ Belediyesi", "Darende Belediyesi",
            "Hekimhan Belediyesi", "Yazıhan Belediyesi", "Pütürge Belediyesi", "Arapgir Belediyesi",
        ],
        extra_hashtags=["#malatya", "#yeşilyurt", "#battalgazi", "#doğanşehir", "#akçadağ"],
    ),
    _make_city_category(
        "manisa_belediye",
        "Manisa",
        "manisa",
        [
            "Manisa Büyükşehir Belediyesi", "Yunusemre Belediyesi", "Şehzadeler Belediyesi",
            "Akhisar Belediyesi", "Turgutlu Belediyesi", "Salihli Belediyesi",
            "Soma Belediyesi", "Alaşehir Belediyesi", "Saruhanlı Belediyesi",
            "Kula Belediyesi", "Kırkağaç Belediyesi", "Demirci Belediyesi",
        ],
        extra_hashtags=["#manisa", "#yunusemre", "#şehzadeler", "#akhisar", "#turgutlu", "#salihli"],
    ),
    _make_city_category(
        "mardin_belediye",
        "Mardin",
        "mardin",
        [
            "Mardin Büyükşehir Belediyesi", "Kızıltepe Belediyesi", "Artuklu Belediyesi",
            "Midyat Belediyesi", "Nusaybin Belediyesi", "Derik Belediyesi",
            "Mazıdağı Belediyesi", "Dargeçit Belediyesi", "Savur Belediyesi", "Yeşilli Belediyesi",
        ],
        extra_hashtags=["#mardin", "#kızıltepe", "#artuklu", "#midyat", "#nusaybin"],
    ),
    _make_city_category(
        "mersin_belediye",
        "Mersin",
        "mersin",
        [
            "Mersin Büyükşehir Belediyesi", "Akdeniz Belediyesi", "Toroslar Belediyesi",
            "Yenişehir Belediyesi", "Mezitli Belediyesi", "Tarsus Belediyesi",
            "Erdemli Belediyesi", "Silifke Belediyesi", "Anamur Belediyesi", "Mut Belediyesi",
        ],
        extra_queries=[
            "Mersin Büyükşehir Belediyesi Halk Kart sosyal yardım başvurusu",
            "Tarsus Akdeniz Toroslar Yenişehir Mezitli Belediyesi sosyal yardım desteği",
        ],
        extra_hashtags=["#mersin", "#tarsus", "#akdeniz", "#toroslar", "#yenişehir", "#mezitli"],
    ),
    _make_city_category(
        "mugla_belediye",
        "Muğla",
        "mugla",
        [
            "Muğla Büyükşehir Belediyesi", "Bodrum Belediyesi", "Fethiye Belediyesi",
            "Milas Belediyesi", "Menteşe Belediyesi", "Marmaris Belediyesi",
            "Seydikemer Belediyesi", "Ortaca Belediyesi", "Yatağan Belediyesi",
            "Dalaman Belediyesi", "Köyceğiz Belediyesi", "Ula Belediyesi", "Datça Belediyesi",
        ],
        extra_queries=[
            "Muğla Büyükşehir Belediyesi Halk Kart sosyal yardım emekli öğrenci desteği",
            "Bodrum Fethiye Milas Menteşe Marmaris Belediyesi sosyal yardım başvurusu",
        ],
        extra_hashtags=["#muğla", "#bodrum", "#fethiye", "#milas", "#menteşe", "#marmaris"],
    ),
    _make_city_category(
        "ordu_belediye",
        "Ordu",
        "ordu",
        [
            "Ordu Büyükşehir Belediyesi", "Altınordu Belediyesi", "Ünye Belediyesi",
            "Fatsa Belediyesi", "Perşembe Belediyesi", "Kumru Belediyesi",
            "Korgan Belediyesi", "Gölköy Belediyesi", "Akkuş Belediyesi", "Aybastı Belediyesi",
        ],
        extra_hashtags=["#ordu", "#altınordu", "#ünye", "#fatsa", "#perşembe"],
    ),
    _make_city_category(
        "sakarya_belediye",
        "Sakarya",
        "sakarya",
        [
            "Sakarya Büyükşehir Belediyesi", "Adapazarı Belediyesi", "Serdivan Belediyesi",
            "Akyazı Belediyesi", "Erenler Belediyesi", "Hendek Belediyesi",
            "Karasu Belediyesi", "Geyve Belediyesi", "Arifiye Belediyesi",
            "Sapanca Belediyesi", "Pamukova Belediyesi", "Ferizli Belediyesi",
        ],
        extra_queries=[
            "Sakarya Büyükşehir Belediyesi Kart54 sosyal yardım gıda eğitim desteği",
            "Adapazarı Serdivan Akyazı Erenler Hendek Belediyesi sosyal yardım başvurusu",
        ],
        extra_hashtags=["#sakarya", "#adapazarı", "#serdivan", "#akyazı", "#hendek"],
    ),
    _make_city_category(
        "samsun_belediye",
        "Samsun",
        "samsun",
        [
            "Samsun Büyükşehir Belediyesi", "İlkadım Belediyesi", "Atakum Belediyesi",
            "Bafra Belediyesi", "Çarşamba Belediyesi", "Canik Belediyesi",
            "Vezirköprü Belediyesi", "Terme Belediyesi", "Tekkeköy Belediyesi",
            "Havza Belediyesi", "Alaçam Belediyesi", "19 Mayıs Belediyesi",
        ],
        extra_hashtags=["#samsun", "#ilkadım", "#atakum", "#bafra", "#çarşamba", "#canik"],
    ),
    _make_city_category(
        "sanliurfa_belediye",
        "Şanlıurfa",
        "sanliurfa",
        [
            "Şanlıurfa Büyükşehir Belediyesi", "Haliliye Belediyesi", "Eyyübiye Belediyesi",
            "Karaköprü Belediyesi", "Siverek Belediyesi", "Viranşehir Belediyesi",
            "Suruç Belediyesi", "Akçakale Belediyesi", "Birecik Belediyesi",
            "Ceylanpınar Belediyesi", "Harran Belediyesi", "Bozova Belediyesi",
            "Hilvan Belediyesi", "Halfeti Belediyesi",
        ],
        extra_hashtags=["#şanlıurfa", "#haliliye", "#eyyübiye", "#karaköprü", "#siverek"],
    ),
    _make_city_category(
        "tekirdag_belediye",
        "Tekirdağ",
        "tekirdag",
        [
            "Tekirdağ Büyükşehir Belediyesi", "Çorlu Belediyesi", "Süleymanpaşa Belediyesi",
            "Çerkezköy Belediyesi", "Kapaklı Belediyesi", "Ergene Belediyesi",
            "Malkara Belediyesi", "Saray Belediyesi", "Hayrabolu Belediyesi",
            "Şarköy Belediyesi", "Muratlı Belediyesi", "Marmaraereğlisi Belediyesi",
        ],
        extra_hashtags=["#tekirdağ", "#çorlu", "#süleymanpaşa", "#çerkezköy", "#kapaklı"],
    ),
    _make_city_category(
        "trabzon_belediye",
        "Trabzon",
        "trabzon",
        [
            "Trabzon Büyükşehir Belediyesi", "Ortahisar Belediyesi", "Akçaabat Belediyesi",
            "Araklı Belediyesi", "Of Belediyesi", "Yomra Belediyesi",
            "Arsin Belediyesi", "Vakfıkebir Belediyesi", "Sürmene Belediyesi",
            "Maçka Belediyesi", "Beşikdüzü Belediyesi", "Çaykara Belediyesi",
        ],
        extra_hashtags=["#trabzon", "#ortahisar", "#akçaabat", "#araklı", "#of", "#yomra"],
    ),
    _make_city_category(
        "van_belediye",
        "Van",
        "van",
        [
            "Van Büyükşehir Belediyesi", "İpekyolu Belediyesi", "Erciş Belediyesi",
            "Tuşba Belediyesi", "Edremit Belediyesi", "Özalp Belediyesi",
            "Çaldıran Belediyesi", "Başkale Belediyesi", "Muradiye Belediyesi",
            "Gürpınar Belediyesi", "Gevaş Belediyesi", "Saray Belediyesi",
        ],
        extra_hashtags=["#van", "#ipekyolu", "#erciş", "#tuşba", "#edremit"],
    ),
]

# Tüm 36 kategori (6 Ulusal Yüksek TBM + 30 Büyükşehir Belediyesi)
CATEGORIES = NATIONAL_HIGH_CPC_CATEGORIES + CITY_CATEGORIES

CATEGORY_ALIASES = {
    "emekli": "emeklilik",
    "promosyon": "emeklilik",
    "kredi": "kredi_banka",
    "faizsiz_kredi": "kredi_banka",
    "edevlet": "devlet_yardimlari",
    "sosyal_yardim": "devlet_yardimlari",
    "iskur": "iskur_kamu",
    "personel_alimi": "iskur_kamu",
    "toki": "toki_konut",
    "sgk": "sgk_emeklilik_rehberi",
    "sgk_rehberi": "sgk_emeklilik_rehberi",
}


def get_category_for_current_hour(override_category_id: str | None = None) -> dict:
    """
    Yüksek TBM (High-CPC) + Keşfet Trend Rotasyonu:
    - Eğer override_category_id verilmişse doğrudan eşleşen kategoriyi döndürür.
    - Aksi halde her 2-3 saatte 1 (prime-time Keşfet saatlerinde veya son 2 yayının ikisi de yerel belediye ise)
      6 Ulusal Yüksek TBM kategorisinden en uzun süredir yayınlanmamış olanı seçer.
    - Diğer saatlerde ise 30 Büyükşehir Belediyesi sosyal yardım kategorisinden en uzun süredir
      yayınlanmamış olan ili (Round-Robin) seçer.
    """
    if override_category_id:
        clean_override = CATEGORY_ALIASES.get(override_category_id.strip().lower(), override_category_id.strip())
        for cat in CATEGORIES:
            if cat["id"] == clean_override or cat["wp_slug"] == clean_override:
                return cat

    now_tr = datetime.now(TR_TZ)
    national_ids = {c["id"] for c in NATIONAL_HIGH_CPC_CATEGORIES}

    try:
        if HISTORY_FILE.exists():
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            items = data.get("items", [])
            last_seen_index: dict[str, int] = {}
            for idx, item in enumerate(items):
                cid = item.get("category_id", "")
                if cid:
                    last_seen_index[cid] = idx

            recent_cats = [it.get("category_id", "") for it in items[-2:] if it.get("category_id")]
            last_was_national = bool(recent_cats and recent_cats[-1] in national_ids)
            last_two_were_city = len(recent_cats) >= 2 and all(cid not in national_ids for cid in recent_cats)

            # Kural: Son 2 haber üst üste Büyükşehir ise VEYA şu an Yüksek TBM Prime saatiyse (ve bir önceki haber ulusal değilse)
            use_national_slot = last_two_were_city or (
                now_tr.hour in HIGH_CPC_PRIME_HOURS and not last_was_national
            )

            target_pool = NATIONAL_HIGH_CPC_CATEGORIES if use_national_slot else CITY_CATEGORIES
            best_cat = min(
                target_pool,
                key=lambda c: last_seen_index.get(c["id"], -1),
            )
            return best_cat
    except Exception:
        pass

    total_hours = int(now_tr.timestamp() // 3600)
    if now_tr.hour in HIGH_CPC_PRIME_HOURS or (total_hours % 3 == 0):
        return NATIONAL_HIGH_CPC_CATEGORIES[(total_hours // 2) % len(NATIONAL_HIGH_CPC_CATEGORIES)]
    return CITY_CATEGORIES[total_hours % len(CITY_CATEGORIES)]
