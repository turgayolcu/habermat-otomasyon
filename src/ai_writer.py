"""
Habermat.com - Google Keşfet (Discover) Baş Editörü & Yüksek AdSense BGBG (RPM) Makale Motoru

Mimari Yenilikler:
1) Doğal Google Keşfet Manşet Sanatı (`_polish_discover_headline`):
   - Robotik "... Başvuru Şartları ve Formu 2026" şablonu tamamen kaldırılmıştır.
   - Yanıltıcı clickbait ("Şok!", "Flaş!") yapmayan, somut TL tutarı / kurum / hedef kitle içeren,
     52-72 karakter aralığında, TDK kurallarına %100 uyumlu çeşitli gazetecilik başlıkları üretir.
2) AdSense Görüntülenebilirlik (Viewability) & Okuma Süresi Odaklı Gövde:
   - Spot paragrafından (`p.habermat-spot`) hemen sonra üst katmanda (above-the-fold) yüksek okumalı
     "⚡ Haberin Özeti: Kimler, Nasıl Yararlanacak?" bilgi kartı (`div.habermat-summary-box`) yer alır.
   - `table-of-contents-plus` eklentisiyle çift TOC şişkinliği yaratmamak için eski `.habermat-toc` kaldırılmıştır.
   - Mobil ekranlarda AdSense yazı içi reklamların doğal yerleşmesi ve >%75 Viewability sağlaması için
     paragraflar kısa ve akıcı (2-3 cümle, ~25-40 kelime) tutulur; uzun bloklar otomatik bölünür.
   - Metin içinde konuyla doğal bağlamda yüksek TBM'li finansal ve resmi kavramlar (Ziraat Bankası,
     Halkbank, VakıfBank, PTT hesap sorgulama, banka maaş promosyonu, e-Devlet başvuru ekranı, IBAN,
     gelir testi vb.) doğru biçimde işlenir.
3) 2. ve 3. Sayfa Geçiş Çarpanı (Yüksek CTR İç Bağlantı Kartları):
   - Yazı ortasında (`div.habermat-mid-cta`) ve yazı sonunda (`div.habermat-action-box`) ilgili
     Büyükşehir Ana Başvuru Rehberi / Ulusal Yüksek TBM Rehberi + 2026 Yardım Sorgulama Robotu kartları bulunur.
"""

import os
import random
import re
import time
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List

import requests
from bs4 import BeautifulSoup

TR_TZ = timezone(timedelta(hours=3))

# Sabit kapanış çağrısı (Reels/Video senaryosu uyumluluğu için korunur)
MANDATORY_CTA_DISPLAY = (
    "Başvuru şartları ve detayları için Google'a habermat.com yaz çıkan ilk siteye tıkla, başvuru yapamayanlar yorum yapsın, yardımcı olacağız!"
)
MANDATORY_CTA_SPOKEN = (
    "Başvuru şartları ve detayları için Google'a habermat nokta com yaz çıkan ilk siteye tıkla, başvuru yapamayanlar yorum yapsın, yardımcı olacağız!"
)

UPPERCASE_ACRONYMS = {
    "ABB", "İBB", "TOKİ", "SYDV", "SED", "PTT", "KYK", "GSB", "TL",
    "SGK", "SSK", "İŞKUR", "KPSS", "KOSGEB", "IBAN", "ATM", "İÜP",
    "TYP", "BBVA", "ING", "QNB", "TBMM", "MEB", "KDV", "ÖTV", "BDDK",
}

SPECIAL_CASED_TERMS = {
    "e-devlet": "e-Devlet",
    "e-şube": "e-Şube",
    "bağ-kur": "Bağ-Kur",
    "vakıfbank": "VakıfBank",
    "denizbank": "DenizBank",
    "istanbulkart": "İstanbulkart",
    "dermankart": "Dermankart",
}

# Keşfet'te şablon hissini kıran 6 farklı gerçek ekonomi gazeteciliği manşet kurgusu
DISCOVER_HEADLINE_STYLES = [
    "Kurum veya Banka Odaklı Somut Duyuru (Örn: 'Ziraat ve Halkbank Duyurdu: Emekliye 24 Bin TL Promosyon Ödemesi Başladı' veya 'Ankara Büyükşehir Açıkladı: 175 Bin Aileye Başkent Kart Et Desteği Yattı')",
    "Hedef Kitle ve Tutar Odaklı Haber (Örn: 'SSK ve Bağ-Kur Emeklilerine Yeni Hesap: En Düşük Maaşta 30 Bin TL Masada' veya 'Üniversitelilere 18 Bin TL Eğitim Desteği: Başvuru Takvimi Belli Oldu')",
    "e-Devlet / Başvuru Ekranı Odaklı Sıcak Gelişme (Örn: 'e-Devlet Başvuru Ekranı Açıldı: Dar Gelirli Hanelere Doğalgaz ve Fatura Desteği')",
    "Merak Uyandıran Doğal Soru Kurgusu - Clickbait Yapmadan (Örn: 'Faizsiz Evlilik Kredisi Kimlere Verilecek? Aile Bakanlığı Şartları Güncelledi')",
    "Ödeme Takvimi ve Hesap Aktarımı Odaklı Manşet (Örn: 'PTT ve Banka Hesaplarına Yatıyor: Aralık Ayı SED ve Aile Destek Ödemeleri')",
    "Kadro ve Maaş/Kapsam Odaklı Manşet (Örn: 'İŞKUR Üzerinden KPSS Şartsız Personel Alımı: Kadro Dağılımı ve Başvuru Ekranı')",
]

# Ulusal kategoriler için yüksek TBM çapraz iç link haritası
NATIONAL_HUB_LINKS = {
    "emeklilik": (
        "Emekli Maaş Zammı & Banka Promosyonları Güncel Rehberi",
        "https://www.habermat.com/category/emeklilik-haberleri/",
        "Faizsiz Kredi & Banka Destekleri",
        "https://www.habermat.com/category/kredi-haberleri/",
    ),
    "kredi_banka": (
        "Faizsiz Evlilik, Esnaf ve İhtiyaç Kredisi Kampanyaları",
        "https://www.habermat.com/category/kredi-haberleri/",
        "Emekli Banka Promosyonu Tutarları",
        "https://www.habermat.com/category/emeklilik-haberleri/",
    ),
    "devlet_yardimlari": (
        "e-Devlet & Aile Bakanlığı Sosyal Yardım Ödemeleri",
        "https://www.habermat.com/category/devlet-yardimlari/",
        "TOKİ Sosyal Konut ve Kira Desteği",
        "https://www.habermat.com/category/toki-haberleri/",
    ),
    "iskur_kamu": (
        "İŞKUR KPSS'li ve KPSS Şartsız Kamu Personel İlanları",
        "https://www.habermat.com/category/iskur-kamu-personel-alimi/",
        "e-Devlet Sosyal Yardım Ödemeleri",
        "https://www.habermat.com/category/devlet-yardimlari/",
    ),
    "toki_konut": (
        "TOKİ Sosyal Konut, Kura ve Kira Desteği Haberleri",
        "https://www.habermat.com/category/toki-haberleri/",
        "Kamu Bankaları Destek Kredileri",
        "https://www.habermat.com/category/kredi-haberleri/",
    ),
    "sgk_emeklilik_rehberi": (
        "SGK Erken Emeklilik ve Toplu Para İadesi Rehberleri",
        "https://www.habermat.com/category/sgk-emeklilik-rehberi/",
        "Güncel Emekli Maaş ve Promosyon Haberleri",
        "https://www.habermat.com/category/emeklilik-haberleri/",
    ),
}


def slugify_tr(text: str) -> str:
    """Türkçe metni kelime ortasından kesmeden temiz SEO URL slug haline getirir."""
    tr_map = str.maketrans("ğüşıöçĞÜŞİÖÇ", "gusiocgusioc")
    cleaned = text.translate(tr_map).lower()
    cleaned = re.sub(r"[^a-z0-9\s-]", "", cleaned)
    cleaned = re.sub(r"[\s-]+", "-", cleaned).strip("-")
    if len(cleaned) > 72:
        trimmed = cleaned[:72].rsplit("-", 1)[0]
        return trimmed if len(trimmed) >= 24 else cleaned[:72].strip("-")
    return cleaned


def _strip_html(html_text: str) -> str:
    if not html_text:
        return ""
    return BeautifulSoup(html_text, "html.parser").get_text(" ", strip=True)


def count_words_in_html(html_text: str) -> int:
    plain = _strip_html(html_text)
    words = re.findall(r"\b\w+\b", plain, flags=re.UNICODE)
    return len(words)


def _tr_upper(text: str) -> str:
    """Türkçe karakter kurallarına (TDK) uygun büyük harfe çevirme (i -> İ, ı -> I)."""
    return text.replace("i", "İ").replace("ı", "I").upper()


def _tr_lower(text: str) -> str:
    """Türkçe karakter kurallarına (TDK) uygun küçük harfe çevirme (İ -> i, I -> ı)."""
    return text.replace("İ", "i").replace("I", "ı").lower()


def _format_tr_token(token: str, is_first: bool = False) -> str:
    """Kelimeyi TDK başlık/imla kurallarına, kısaltmalara ve kesme işaretlerine uygun biçimlendirir."""
    if not token:
        return token

    # Noktalama önek/soneklerini ayır (örn: "Ankara'da:", "30.000", "%25")
    m = re.match(r"^([^a-zA-Z0-9ğüşıöçĞÜŞİÖÇ]*)([a-zA-Z0-9ğüşıöçĞÜŞİÖÇ'’.-]+)([^a-zA-Z0-9ğüşıöçĞÜŞİÖÇ]*)$", token)
    if not m:
        return token
    pre, core, post = m.groups()

    # Kesme işareti varsa kök ve eki ayrı işle (örn: İŞKUR'dan, Ankara'da, TL'ye)
    if "'" in core or "’" in core:
        apo = "’" if "’" in core else "'"
        parts = re.split(r"['’]", core, maxsplit=1)
        stem, suffix = parts[0], parts[1]
        formatted_stem = _format_tr_token(stem, is_first=is_first)
        return f"{pre}{formatted_stem}{apo}{_tr_lower(suffix)}{post}"

    low_core = _tr_lower(core)
    if low_core in SPECIAL_CASED_TERMS:
        return f"{pre}{SPECIAL_CASED_TERMS[low_core]}{post}"

    up_core = _tr_upper(core)
    if up_core in UPPERCASE_ACRONYMS:
        return f"{pre}{up_core}{post}"

    if not is_first and low_core in {"ve", "ile", "için", "de", "da", "mi", "mı", "mu", "mü", "veya", "ya"}:
        return f"{pre}{low_core}{post}"

    if core[0].isdigit():
        return f"{pre}{low_core}{post}"

    cap = _tr_upper(low_core[0]) + low_core[1:]
    return f"{pre}{cap}{post}"


def _polish_discover_headline(ai_title: str, raw_title: str, category: dict) -> str:
    """
    Google Keşfet (Discover) Politikalarına %100 Uyumlu Doğal Haber Başlığı Denetçisi:
    - Eski robotik 'Başvuru Şartları ve Formu 2026' kalıbını kesin olarak temizler.
    - Yanıltıcı clickbait ('Şok!', 'Flaş!', 'İnanamayacaksınız!') ve TAMAMI BÜYÜK HARF bağırışlarını kaldırır.
    - Somut rakam, kurum ve hedef kitleyi koruyarak 52-74 karakter bandında doğal TDK başlığı döndürür.
    """
    candidate = _strip_html(ai_title or "").splitlines()[0].strip() if ai_title else ""
    candidate = candidate.strip('"\'“”«»*# ')
    if not candidate or len(candidate) < 24:
        candidate = _strip_html(raw_title or "").strip()

    # Eski şablon kalıntılarını ve clickbait ifadelerini temizle
    candidate = re.sub(
        r"\s*[-–—:|,]?\s*başvuru\s+şartları\s+ve\s+formu(\s*202\d)?\s*$",
        "",
        candidate,
        flags=re.IGNORECASE,
    ).strip()
    candidate = re.sub(
        r"^(şok|flaş|son\s+dakika\s+müjde|inanamayacaksınız|müjde\s+patladı)\s*[!:–—-]+\s*",
        "",
        candidate,
        flags=re.IGNORECASE,
    ).strip()
    candidate = re.sub(r'[“”"«»]', "", candidate)
    candidate = re.sub(r"!{2,}", "", candidate)
    candidate = re.sub(r"\?{2,}", "?", candidate)
    candidate = re.sub(r"\s+", " ", candidate).strip(" -–—|,;")

    # Yerel Büyükşehir haberiyse ve başlıkta ne il ne de ilçe geçiyorsa doğal biçimde ili başa ekle
    if not category.get("is_national"):
        city = category.get("city", "").strip()
        low_cand = _tr_lower(candidate)
        if city and _tr_lower(city) not in low_cand:
            has_dist = any(
                _tr_lower(d.replace("Büyükşehir Belediyesi", "").replace("Belediyesi", "").strip()) in low_cand
                for d in category.get("districts", [])
                if len(d.replace("Büyükşehir Belediyesi", "").replace("Belediyesi", "").strip()) >= 4
            )
            if not has_dist and not (_tr_lower(city) == "istanbul" and "ibb" in low_cand) and not (
                _tr_lower(city) == "ankara" and ("abb" in low_cand or "başkent kart" in low_cand)
            ):
                candidate = f"{city}'da {candidate}"

    # Çok uzunsa (> 76 karakter) anlamı bozmadan virgülden/iki noktadan veya kelime sınırından dengeli kısalt
    if len(candidate) > 76:
        # Önce iki nokta veya tire sonrası çok uzunsa kelime bazlı toparla
        words = candidate.split()
        acc: List[str] = []
        for w in words:
            projected = " ".join(acc + [w])
            if len(projected) > 74 and len(acc) >= 6:
                break
            acc.append(w)
        # Son kelime bağlaç/edat kaldıysa temizle
        while acc and _tr_lower(acc[-1].strip(":,-–—")) in {"ve", "ile", "için", "de", "da", "veya", "göre", "olan"}:
            acc.pop()
        candidate = " ".join(acc).rstrip(",;:-–— ")

    # TDK Başlık İmlası (Kısaltmaları ve kesme işaretlerini koruyarak)
    tokens = candidate.split()
    polished_tokens = [_format_tr_token(tok, is_first=(i == 0)) for i, tok in enumerate(tokens)]
    polished = " ".join(polished_tokens).strip()
    return polished


def _build_clean_tdk_reels_headline(seo_title: str) -> str:
    """Reels üst manşetini haber başlığından TDK büyük harf kurallarına uygun üretir."""
    clean = re.sub(r"\s+", " ", seo_title.strip()).replace("’", "'").replace("‘", "'")
    return _tr_upper(clean)


def _extract_tdk_news_sentences_for_reels(news_item: Dict[str, Any], spot_text: str = "") -> List[str]:
    """
    Kaynak haber metnindeki gerçek paragraflardan TDK yazım ve noktalama kurallarına
    %100 uygun 4 adet tam haber cümlesi seçer.
    """
    raw_summary = news_item.get("raw_summary", "")
    raw_title = news_item.get("raw_title", "").strip()

    kaynak_part = ""
    if "KAYNAK DETAYLARI:" in raw_summary:
        after_k = raw_summary.split("KAYNAK DETAYLARI:", 1)[1]
        kaynak_part = after_k.split("İLGİLİ GÜNDEM NOTLARI:", 1)[0].strip()

    lead_part = raw_summary.split("KAYNAK DETAYLARI:", 1)[0].strip()
    notlar_part = ""
    if "İLGİLİ GÜNDEM NOTLARI:" in raw_summary:
        notlar_part = raw_summary.split("İLGİLİ GÜNDEM NOTLARI:", 1)[1].strip()

    # Spot metnine en yüksek önceliği ver ki yapay/kopuk cümle gelmesin
    combined_blocks = [spot_text, lead_part, kaynak_part, notlar_part]
    candidates: List[str] = []

    for block in combined_blocks:
        if not block:
            continue
        for line in block.splitlines():
            line = line.strip()
            if not line:
                continue
            parts = re.split(
                r"(?<!\bDr)(?<!\bProf)(?<!\bAv)(?<!\bDoç)(?<!\bOrn)(?<!\bÖrn)(?<!\d)(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ0-9])",
                line,
            )
            for p in parts:
                s = re.sub(r"\s+", " ", p.strip())
                s = re.sub(
                    r"^(?:[A-ZÇĞİÖŞÜ0-9'’.,/%+-]+\s+){3,10}(?=[A-ZÇĞİÖŞÜ][a-zğüşıöç]{2,})",
                    "",
                    s,
                ).strip()
                if not s:
                    continue
                if "..." in s or "…" in s or s.endswith("?") or ":" in s:
                    continue
                if s[-1] not in ".!":
                    continue
                if len(s) < 45 or len(s) > 210:
                    continue
                lower_s = _tr_lower(s)
                if any(
                    bad in lower_s
                    for bad in [
                        "peki,", "işte detaylar", "merak edilenler", "haberimizde",
                        "tıklayın", "abone ol", "habermat", "ilgili gündem", "kaynak detayları",
                    ]
                ):
                    continue
                candidates.append(s)

    selected: List[str] = []
    for cand in candidates:
        cand_clean = cand.replace("’", "'").replace("‘", "'")
        cand_words = set(re.findall(r"\w{4,}", _tr_lower(cand_clean)))
        if not cand_words:
            continue
        is_dup = False
        for prev in selected:
            prev_words = set(re.findall(r"\w{4,}", _tr_lower(prev)))
            if prev_words and (len(cand_words & prev_words) / max(len(cand_words), 1)) >= 0.60:
                is_dup = True
                break
        if not is_dup:
            selected.append(cand_clean)
        if len(selected) >= 4:
            break

    cat_name = news_item.get("category_name", "Sosyal Destek")
    fallback_tdk_sentences = [
        f"{raw_title.rstrip('.!? ')}, güncel başvuru şartları ve ödeme takvimiyle vatandaşların gündeminde yer alıyor.",
        f"{cat_name} kapsamındaki başvurular ve hak sahipliği sorgulamaları e-Devlet kapısı ile resmi kurum ekranlarından yapılabiliyor.",
        "Onaylanan ödemeler hak sahiplerinin Ziraat Bankası, VakıfBank, Halkbank veya PTT hesaplarına aktarılıyor.",
    ]
    for fb in fallback_tdk_sentences:
        if len(selected) >= 4:
            break
        if fb not in selected:
            selected.append(fb)

    return selected[:4]


def _clean_cutoff_html(html_text: str) -> str:
    """Model çıktısının son etiketi yarım kalmışsa güvenli şekilde tamamlanmış son etikete keser."""
    html_text = html_text.strip()
    html_text = re.sub(
        r"\b(yüksek\s+)?(cpc|tbm|bgbm|bgbg|rpm)\s+(puanlı\s+|odaklı\s+|değerli\s+)?",
        "",
        html_text,
        flags=re.IGNORECASE,
    )
    last_close = max(
        html_text.rfind("</p>"),
        html_text.rfind("</ul>"),
        html_text.rfind("</li>"),
        html_text.rfind("</h2>"),
    )
    if last_close != -1 and last_close > len(html_text) - 180:
        tag_end = html_text.find(">", last_close)
        if tag_end != -1:
            return html_text[: tag_end + 1]
    return html_text


def _split_long_paragraphs_for_mobile_adsense(html_text: str) -> str:
    """
    Mobil ekranlarda AdSense yazı içi reklamların yüksek Viewability (>%75) alması ve
    okuyucunun duvar gibi metinden sıkılmaması için 3 cümleden uzun (<p> > 65 kelime)
    paragrafları cümle sınırından 2 kısa, akıcı paragrafa (2-3 cümle) böler.
    """
    def _replace_p(match: re.Match) -> str:
        attrs = match.group(1) or ""
        inner = (match.group(2) or "").strip()
        plain = _strip_html(inner)
        words = plain.split()
        if len(words) <= 62 or "habermat-spot" in attrs:
            return f"<p{attrs}>{inner}</p>"

        sentences = re.split(
            r"(?<!\bDr)(?<!\bProf)(?<!\bAv)(?<!\bDoç)(?<!\d)(?<=[.!?])\s+(?=(?:<strong>)?[A-ZÇĞİÖŞÜ0-9])",
            inner,
        )
        if len(sentences) < 4:
            return f"<p{attrs}>{inner}</p>"

        chunks: List[str] = []
        buf: List[str] = []
        for sent in sentences:
            buf.append(sent.strip())
            if len(buf) >= 2 and len(_strip_html(" ".join(buf)).split()) >= 26:
                chunks.append(" ".join(buf))
                buf = []
        if buf:
            if chunks and len(_strip_html(" ".join(buf)).split()) < 14:
                chunks[-1] = chunks[-1] + " " + " ".join(buf)
            else:
                chunks.append(" ".join(buf))

        # Bölünürken açık kalmış <strong> etiketi varsa dengele
        safe_ps: List[str] = []
        for ch in chunks:
            if ch.count("<strong>") > ch.count("</strong>"):
                ch += "</strong>"
            elif ch.count("</strong>") > ch.count("<strong>"):
                ch = "<strong>" + ch
            safe_ps.append(f"<p{attrs}>{ch}</p>")
        return "\n".join(safe_ps)

    return re.sub(r"<p(\s+[^>]*)?>(.*?)</p>", _replace_p, html_text, flags=re.DOTALL)


def _call_ai_text(prompt: str, system_msg: str) -> str:
    """Önce GEMINI_API_KEY, yoksa Pollinations OpenAI servisini çağırır."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if api_key:
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=api_key)
            for model_name in ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]:
                try:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=f"{system_msg}\n\n{prompt}",
                        config=types.GenerateContentConfig(temperature=0.65),
                    )
                    if response and response.text:
                        return response.text.strip()
                except Exception:
                    continue
        except Exception:
            pass

    for attempt in range(8):
        if attempt > 0:
            time.sleep(8 + 4 * attempt)
        try:
            resp = requests.post(
                "https://text.pollinations.ai/openai",
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": f"HabermatEditorBot/3.0 (Run-{random.randint(100,999)})",
                    "Referer": "https://habermat.com",
                },
                json={
                    "model": "openai-fast",
                    "reasoning_effort": "low",
                    "seed": random.randint(1000, 999999),
                    "messages": [
                        {"role": "system", "content": system_msg},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.65,
                },
                timeout=90,
            )
            if resp.status_code in (402, 429, 502, 503):
                print(f"[BİLGİ] AI servisi yoğun ({resp.status_code}), 10 saniye beklenip tekrar deneniyor...")
                time.sleep(10)
                continue
            resp.raise_for_status()
            res_json = resp.json()
            msg = res_json.get("choices", [{}])[0].get("message", {})
            content = (msg.get("content") or "").strip()
            if not content:
                content = (msg.get("reasoning") or "").strip()
            if content and len(content) > 80:
                return (
                    content.replace("\u202f", " ")
                    .replace("\u00a0", " ")
                    .replace("\u200b", "")
                )
        except Exception as exc:
            print(f"[UYARI] AI çağrısı denemesi #{attempt + 1} uyarısı: {exc}")
    raise RuntimeError("AI servisinden yanıt alınamadı.")


def _extract_block(text: str, tag: str) -> str:
    pattern = rf"==={tag}===\s*(.*?)(?=\n===[A-Z0-9_]+===|\Z)"
    m = re.search(pattern, text, flags=re.DOTALL)
    return m.group(1).strip() if m else ""


def _build_summary_box_html(summary_block: str, table_block: str, category: dict) -> str:
    """
    İlk paragraftan (Spot) hemen sonra üst katmanda (above-the-fold) yer alan
    '⚡ Haberin Özeti: Kimler, Nasıl Yararlanacak?' kutusunu üretir.
    Not: İçinde <p> kullanılmaz ki Ad Inserter paragraf sayacı bozulmasın!
    """
    bullets: List[str] = []
    for line in (summary_block or "").splitlines():
        cleaned = line.strip().lstrip("-*•1234. ")
        if not cleaned or len(cleaned) < 12:
            continue
        if ":" in cleaned:
            label, val = cleaned.split(":", 1)
            bullets.append(
                f'<li style="margin-bottom:7px;line-height:1.5;"><strong>{_strip_html(label.strip())}:</strong> {_strip_html(val.strip())}</li>'
            )
        else:
            bullets.append(f'<li style="margin-bottom:7px;line-height:1.5;">{_strip_html(cleaned)}</li>')

    # Eğer AI özet bloğunu eksik bıraktıysa tablo verisinden otomatik 4 madde tamamla
    if len(bullets) < 3 and table_block:
        for line in table_block.splitlines():
            if "|" in line:
                k, v = [p.strip().lstrip("-*• ") for p in line.split("|", 1)]
                if k and v:
                    bullets.append(
                        f'<li style="margin-bottom:7px;line-height:1.5;"><strong>{_strip_html(k)}:</strong> {_strip_html(v)}</li>'
                    )
            if len(bullets) >= 4:
                break

    if not bullets:
        bullets = [
            f'<li style="margin-bottom:7px;line-height:1.5;"><strong>Kapsam:</strong> {category["name"]} güncel ödeme ve başvuru detayları.</li>',
            '<li style="margin-bottom:7px;line-height:1.5;"><strong>Başvuru Ekranı:</strong> e-Devlet Kapısı ve ilgili resmi kurum başvuru portalı.</li>',
            '<li style="margin-bottom:7px;line-height:1.5;"><strong>Ödeme Kanalı:</strong> PTT, Ziraat Bankası, VakıfBank, Halkbank veya Sosyal Destek Kartı.</li>',
        ]

    items_html = "".join(bullets[:4])
    return (
        '\n<div class="habermat-summary-box" style="background:#FFFBEB;border:1px solid #FDE68A;'
        'border-left:5px solid #D97706;border-radius:10px;padding:16px 20px;margin:18px 0 22px 0;">'
        '<div style="font-size:16px;font-weight:800;color:#92400E;margin-bottom:10px;">'
        "⚡ Haberin Özeti: Kimler, Nasıl Yararlanacak?"
        "</div>"
        f'<ul style="margin:0;padding-left:20px;color:#1E293B;font-size:15px;">{items_html}</ul>'
        "</div>\n"
    )


def _build_adsense_table_html(table_block: str, category_name: str) -> str:
    rows_html = ""
    for line in table_block.splitlines():
        line = line.strip().lstrip("-*• ")
        if "|" in line:
            parts = [p.strip() for p in line.split("|", 1)]
            if len(parts) == 2 and parts[0] and parts[1]:
                rows_html += (
                    f"<tr>"
                    f'<td style="padding:10px 14px;border:1px solid #CBD5E1;font-weight:700;background:#F1F5F9;width:38%;">{_strip_html(parts[0])}</td>'
                    f'<td style="padding:10px 14px;border:1px solid #CBD5E1;">{_strip_html(parts[1])}</td>'
                    f"</tr>"
                )
    if not rows_html:
        return ""
    return (
        '\n<figure class="wp-block-table" style="margin:24px 0;">'
        '<table style="width:100%;border-collapse:collapse;font-size:15px;">'
        "<thead><tr>"
        '<th colspan="2" style="background:#0B132B;color:#FFFFFF;padding:12px 14px;text-align:left;">'
        f"📊 {category_name} – Güncel Tutar, Kapsam ve Ödeme Özeti"
        "</th></tr></thead>"
        f"<tbody>{rows_html}</tbody></table></figure>\n"
    )


def _build_recirculation_cards(category: dict) -> tuple[str, str]:
    """
    Okuyucuyu sitede 2. ve 3. sayfaya geçiren (Sayfa Görüntüleme & AdSense BGBG Çarpanı)
    Yüksek CTR'li Yazı Ortası (`habermat-mid-cta`) ve Yazı Sonu (`habermat-action-box`) kartlarını üretir.
    Not: İçlerinde <p> etiketi yerine <div> kullanılır.
    """
    tool_url = "https://www.habermat.com/devlet-ve-belediye-yardimi-sorgulama-robotu/"
    cat_id = category.get("id", "")

    if cat_id.endswith("_belediye"):
        city_slug = cat_id.replace("_belediye", "").replace("_", "-")
        city_label = category.get("city") or category.get("name", "").replace(" Belediye Yardımları", "").strip()
        primary_url = f"https://www.habermat.com/{city_slug}-buyuksehir-belediyesi-yardim-basvurusu/"
        primary_title = f"{city_label} Büyükşehir Sosyal Kart, Nakdi Destek ve Erzak Başvuru Rehberi"
        mid_badge = f"🔥 { _tr_upper(city_label) } ÖZEL BAŞVURU REHBERİ"
        mid_question = f"{city_label}'da Hangi Belediye Yardımlarına Başvurabilirsiniz?"
    else:
        hub_info = NATIONAL_HUB_LINKS.get(
            cat_id,
            (
                "e-Devlet & Bakanlık Sosyal Yardım Ödemeleri Rehberi",
                "https://www.habermat.com/category/devlet-yardimlari/",
                "Emekli Maaş ve Banka Promosyonları",
                "https://www.habermat.com/category/emeklilik-haberleri/",
            ),
        )
        primary_title, primary_url, secondary_title, secondary_url = hub_info
        mid_badge = "🔥 EN ÇOK OKUNAN CÜZDAN REHBERİ"
        mid_question = "Hane Gelirinize Göre Kaç TL Destek ve Ödeme Alabilirsiniz?"

    mid_card_html = (
        '\n<div class="habermat-mid-cta" style="background:#EFF6FF;border:1px solid #BFDBFE;'
        'border-left:5px solid #1D4ED8;border-radius:10px;padding:16px 20px;margin:24px 0;">'
        f'<div style="font-size:12px;font-weight:800;color:#1E40AF;letter-spacing:0.4px;margin-bottom:4px;">{mid_badge}</div>'
        f'<div style="font-size:17px;font-weight:800;color:#0F172A;margin-bottom:10px;">{mid_question}</div>'
        '<div style="display:flex;flex-wrap:wrap;gap:10px;">'
        f'<a href="{primary_url}" style="display:inline-block;background:#1D4ED8;color:#FFFFFF!important;'
        'padding:9px 15px;border-radius:8px;font-size:14px;font-weight:700;text-decoration:none!important;">'
        f"👉 {primary_title}</a>"
        f'<a href="{tool_url}" style="display:inline-block;background:#EA580C;color:#FFFFFF!important;'
        'padding:9px 15px;border-radius:8px;font-size:14px;font-weight:700;text-decoration:none!important;">'
        "🧮 30 Saniyede Hak Sahipliği Hesapla</a>"
        "</div></div>\n"
    )

    if cat_id.endswith("_belediye"):
        second_btn_url = "https://www.habermat.com/category/emeklilik-haberleri/"
        second_btn_label = "💰 Güncel Emekli & Banka Promosyonları"
    else:
        _, _, secondary_title, secondary_url = NATIONAL_HUB_LINKS.get(
            cat_id,
            ("", "", "Emekli Maaş ve Banka Promosyonları", "https://www.habermat.com/category/emeklilik-haberleri/"),
        )
        second_btn_url = secondary_url
        second_btn_label = f"💳 {secondary_title}"

    end_card_html = (
        '\n<div class="habermat-action-box" style="background:#0F172A;color:#F8FAFC;padding:20px 22px;'
        'border-left:6px solid #EA580C;border-radius:12px;margin:28px 0 18px 0;">'
        '<div style="font-size:18px;font-weight:800;color:#FFFFFF;margin-bottom:8px;">'
        "📌 Sizin İçin Uygun Destek ve Ödemeleri Hemen Sorgulayın"
        "</div>"
        '<div style="font-size:14px;line-height:1.55;color:#CBD5E1;margin-bottom:14px;">'
        "Gelir durumunuza ve ikamet ettiğiniz ile göre başvurabileceğiniz tüm devlet ödemelerini, "
        "sosyal kart bakiyelerini ve banka destek paketlerini ücretsiz hesaplama robotumuzla kontrol edin:"
        "</div>"
        '<div style="display:flex;flex-wrap:wrap;gap:10px;">'
        f'<a href="{tool_url}" style="display:inline-block;background:#EA580C;color:#FFFFFF!important;'
        'padding:11px 16px;border-radius:8px;font-size:14px;font-weight:800;text-decoration:none!important;">'
        "🔍 2026 Devlet &amp; Belediye Yardımı Sorgulama Robotu</a>"
        f'<a href="{primary_url}" style="display:inline-block;background:#2563EB;color:#FFFFFF!important;'
        'padding:11px 16px;border-radius:8px;font-size:14px;font-weight:700;text-decoration:none!important;">'
        f"📋 {primary_title}</a>"
        f'<a href="{second_btn_url}" style="display:inline-block;background:#0D9488;color:#FFFFFF!important;'
        'padding:11px 16px;border-radius:8px;font-size:14px;font-weight:700;text-decoration:none!important;">'
        f"{second_btn_label}</a>"
        "</div></div>\n"
    )

    return mid_card_html, end_card_html


def _assemble_adsense_body(article_html: str, table_html: str, mid_cta_html: str) -> str:
    """
    Makale gövdesinde:
    - Mükerrer `.habermat-toc` basmaz (`table-of-contents-plus` eklentisi zaten mevcut).
    - 2. H2 bölümünün sonuna (3. H2'den hemen önce) Özet Tablosunu ve Yazı Ortası Yüksek CTR
      2. Sayfa Geçiş Kartını (`habermat-mid-cta`) yerleştirir.
    """
    raw = _split_long_paragraphs_for_mobile_adsense(article_html.strip())
    mid_bundle = (table_html or "") + (mid_cta_html or "")
    if mid_bundle:
        h2_positions = [m.start() for m in re.finditer(r"<h2\b", raw)]
        if len(h2_positions) >= 3:
            pos = h2_positions[2]
            raw = raw[:pos] + mid_bundle + raw[pos:]
        elif len(h2_positions) == 2:
            pos = h2_positions[1]
            raw = raw[:pos] + mid_bundle + raw[pos:]
        else:
            raw = raw + "\n" + mid_bundle
    return raw


def generate_news_and_reels_package(news_item: Dict[str, Any], category: dict) -> Dict[str, Any]:
    """
    Google Keşfet Baş Editörü & Yüksek AdSense BGBG (RPM) Makale Mimarisiyle:
    - Aşama 1: Doğal Keşfet Manşeti (52-72 kr.), SEO Meta, '⚡ Haberin Özeti' maddeleri,
               Karşılaştırmalı Tablo ve Makalenin 1. Yarısı (Kısa 2-3 cümlelik mobil paragraflarla)
    - Aşama 2: Makalenin 2. Yarısı (e-Devlet / Mobil Şube Başvuru Adımları + Ziraat/VakıfBank/Halkbank/PTT
               Ödeme Kanalı & Takvimi + 3 Detaylı SSS)
    """
    now_tr = datetime.now(TR_TZ)
    headline_style = DISCOVER_HEADLINE_STYLES[
        (now_tr.hour + sum(ord(c) for c in category.get("id", "hm"))) % len(DISCOVER_HEADLINE_STYLES)
    ]
    cpc_terms = ", ".join(
        category.get("cpc_focus_terms")
        or [
            "e-Devlet başvuru ekranı",
            "Ziraat Bankası, Halkbank ve VakıfBank IBAN ödemesi",
            "PTT hesap sorgulama",
            "banka maaş promosyonu",
            "hane gelir testi",
        ]
    )

    system_msg = (
        "Sen habermat.com'un Google Keşfet (Discover) Baş Editörü ve Yüksek AdSense Gelir Mimarı "
        "Ekonomi Gazetecisisin. Robotik kalıplardan uzak, gerçek ulusal ekonomi gazetesi (NTV, Ekonomim, "
        "Habertürk Ekonomi) kalitesinde, TDK kurallarına %100 uyumlu, kısa ve akıcı mobil paragraflarla "
        "istenen ===BLOK=== formatında özgün haber üretirsin."
    )

    # =========================================================================
    # AŞAMA 1: Keşfet Manşeti, Haberin Özeti Kutusu, Tablo ve Makalenin 1. Yarısı
    # =========================================================================
    prompt_p1 = f"""
Aşağıdaki güncel kaynak haber verilerini kullanarak **habermat.com** için Google Keşfet'e (Discover) düşecek güçte haber başlığını, özet kutusunu, SEO meta verilerini ve makalenin **1. Yarısını** hazırla.

GÜNCEL KAYNAK HABER VERİLERİ:
- Kategori: {category['name']}
- Kaynak Başlık: {news_item['raw_title']}
- Kaynak Haber Metni ve Detayları:
{news_item['raw_summary'][:2500]}
- Tarih: {now_tr.strftime('%d.%m.%Y')}

KRİTİK EDİTÖRYAL VE ADSENSE KURALLARI:
1. **ROBOTİK ŞABLON YASAĞI:** Başlığın sonuna ASLA `"Başvuru Şartları ve Formu 2026"` EKLEME! Ayrıca `"Şok!"`, `"Flaş!"`, `"Bu yazıda ele alıyoruz"`, `"Detaylar ve Kapsam"` gibi yapay veya ucuz clickbait ifadeler ASLA KULLANMA!
2. **GOOGLE KEŞFET MANŞET KURALI (52 - 72 Karakter):** Yanıltıcı olmayan ama güçlü merak ve cüzdan ilgisi uyandıran, varsa somut TL tutarını/oranı, resmi kurumu/bankayı ve hedef kitleyi net belirten doğal bir Türkçe haber başlığı yaz. Bu saat için önerilen gazetecilik kalıbı:
   -> {headline_style}
3. **MOBİL OKUNABİLİRLİK (KISA PARAGRAFLAR):** Her `<p>` paragrafı **yalnızca 2 veya 3 kısa, akıcı cümleden (28-42 kelime)** oluşsun! Uzun metin duvarları kurma.
4. **DOĞAL FİNANSAL & RESMİ BAĞLAM:** Konuyla alakalı olduğu ölçüde şu kavramları haber akışında doğal biçimde geçir ve önemli rakam/kurumları `<strong>...</strong>` ile vurgula: *{cpc_terms}*.

Lütfen yanıtını SADECE aşağıdaki `===BLOK===` sırasıyla ver:

===SEO_TITLE===
(52 ile 72 karakter arasında, doğal, güçlü, TDK uyumlu tek satır Türkçe Keşfet haber başlığı. Sonuna ASLA 'Başvuru Şartları ve Formu 2026' yazma!)

===META_DESC===
(145-158 karakter arası, merak uyandıran ve somut bilgi içeren TDK uyumlu SEO meta açıklaması)

===SPOT===
(32-44 kelimelik, 2 net cümleden oluşan, haberin en sıcak bilgisini veren düz metin spot giriş; HTML etiketi kullanma)

===SUMMARY_BULLETS===
Destek / Ödeme Kapsamı: (Somut TL tutarı, zam oranı, kredi veya kadro bilgisi - tek net cümle)
Kimler Yararlanabilir?: (Hak sahipleri ve temel uygunluk kriteri - tek net cümle)
Başvuru Ekranı: (e-Devlet, İŞKUR e-Şube, banka mobil şube veya ilgili belediye başvuru kanalı)
Ödeme ve Hak Kanalı: (Ziraat Bankası, Halkbank, VakıfBank, PTT IBAN veya Sosyal Destek Kartı bilgisi)

===VISUAL_QUERIES===
(Her satırda 1 adet olmak üzere, haberle doğrudan alakalı gerçek fotoğraf araması için 4 adet Türkçe görsel arama sorgusu)

===TAGS===
(Virgülle ayrılmış 6 adet SEO etiketi)

===TABLE===
İlgili Kurum / Banka | (Kurum, belediye veya banka adı)
Hedef Kitle / Hak Sahipleri | (Kimleri kapsadığı)
Ödeme / Destek / Finansman Tutarı | (Güncel rakam, oran veya destek türü)
Başvuru ve Ödeme Kanalı | (e-Devlet / PTT / Kamu ve Özel Banka IBAN)

===ARTICLE_PART1_HTML===
(Makalenin ilk yarısını -en az 260-330 kelime- sadece `<p>`, `<h2>`, `<ul>`, `<li>`, `<strong>` etiketleriyle ve 2-3 cümlelik kısa mobil paragraflarla yaz:
1. Giriş için 2 adet kısa ve doyurucu `<p>...</p>` paragrafı (her biri 2-3 cümle, 30-42 kelime)
2. Konuya özel, somut gelişmeyi ve rakamları anlatan doğal 1. `<h2>` alt başlığı + altında 3 adet kısa `<p>` paragrafı (her biri 2-3 cümle) + `<ul><li>` öne çıkan rakam/kapsam maddeleri
3. Konuya özel, kimlerin yararlanabileceğini ve gelir/hak sahipliği şartlarını anlatan doğal 2. `<h2>` alt başlığı + altında 2 adet kısa `<p>` paragrafı + `<ul><li>` temel başvuru kriterleri)
"""

    raw_p1 = _call_ai_text(prompt_p1, system_msg)

    raw_clean_title = news_item["raw_title"].strip()
    ai_seo_title = _extract_block(raw_p1, "SEO_TITLE").strip()
    seo_title = _polish_discover_headline(ai_seo_title, raw_clean_title, category)

    meta_desc = _strip_html(_extract_block(raw_p1, "META_DESC")).strip()
    spot_text = _strip_html(_extract_block(raw_p1, "SPOT")).strip()
    summary_bullets_raw = _extract_block(raw_p1, "SUMMARY_BULLETS").strip()

    reels_headline = _build_clean_tdk_reels_headline(seo_title)

    visual_queries_raw = _extract_block(raw_p1, "VISUAL_QUERIES").strip()
    tags_raw = _extract_block(raw_p1, "TAGS").strip()
    table_block = _extract_block(raw_p1, "TABLE").strip()
    part1_html = _clean_cutoff_html(_extract_block(raw_p1, "ARTICLE_PART1_HTML"))

    # =========================================================================
    # AŞAMA 2: Başvuru Ekranı, Banka/PTT Ödeme Planı ve 3 Detaylı SSS
    # =========================================================================
    time.sleep(4)
    prompt_p2 = f"""
"{seo_title}" başlıklı haber makalemizin **2. Yarısını** (en az 270-340 kelime) yazıyorsun.
Kaynak Bilgiler:
{news_item['raw_summary'][:2100]}

KURALLAR:
- İlk yarıda anlatılan genel giriş ve kimlerin başvurabileceği kısmını tekrar etme!
- Mobil ekranlarda yüksek okunabilirlik için **her `<p>` paragrafını 2 veya 3 kısa, net cümleden (28-42 kelime)** oluştur!
- Konuyla doğal bağlamda *{cpc_terms}* terimlerini doğru yerde geçir ve önemli kurum/tutar ifadelerini `<strong>` ile vurgula:
  1. Konuya özel **e-Devlet kapısı, mobil bankacılık veya resmi kurum başvuru ve sorgulama adımlarını** anlatan doğal `<h2>` başlığı + altında **3 adet kısa, net `<p>` paragrafı** (her biri 2-3 cümle).
  2. Konuya özel **ödeme takvimi, Ziraat Bankası / VakıfBank / Halkbank / PTT IBAN hesap aktarımı veya kart bakiye yükleme sürecini** anlatan doğal `<h2>` başlığı + altında **3 adet kısa, net `<p>` paragrafı** (her biri 2-3 cümle).
  3. Konuya özel **Sıkça Sorulan Sorular** `<h2>` başlığı + altında vatandaşların Google'da en çok aradığı **3 adet soru işaretiyle biten `<h3>Soru?</h3>`** ve her birinin altında **2-3 cümlelik net `<p>Cevap...</p>`** paragrafı.

Sadece saf HTML (`<h2>`, `<h3>`, `<p>`, `<strong>`) döndür, hiçbir cümleyi yarım bırakma:
"""
    raw_p2 = _call_ai_text(prompt_p2, system_msg)
    part2_html = re.sub(r"^```html\s*|\s*```$", "", raw_p2, flags=re.MULTILINE).strip()
    part2_html = _clean_cutoff_html(part2_html)

    full_article_html = part1_html + "\n" + part2_html
    summary_box_html = _build_summary_box_html(summary_bullets_raw, table_block, category)
    table_html = _build_adsense_table_html(table_block, category["name"])
    mid_cta_html, end_cta_html = _build_recirculation_cards(category)
    enriched_body_html = _assemble_adsense_body(full_article_html, table_html, mid_cta_html)

    tdk_sentences = _extract_tdk_news_sentences_for_reels(news_item, spot_text)
    if not spot_text or len(spot_text) < 40:
        if len(tdk_sentences) >= 2:
            spot_text = f"{tdk_sentences[0]} {tdk_sentences[1]}"

    spot_html = f'<p class="habermat-spot"><strong>{spot_text}</strong></p>\n' if spot_text else ""
    full_wp_html = spot_html + summary_box_html + enriched_body_html + end_cta_html

    final_word_count = count_words_in_html(full_wp_html)
    p_count = len(BeautifulSoup(full_wp_html, "html.parser").find_all("p"))
    print(
        f"      -> Üretilen Keşfet & AdSense Makalesi: {final_word_count} kelime "
        f"({p_count} kısa mobil paragraf | Başlık: {len(seo_title)} karakter)"
    )

    slug = slugify_tr(seo_title)

    script_segments: List[Dict[str, Any]] = []
    for sent in tdk_sentences[:4]:
        script_segments.append(
            {
                "spoken": sent,
                "subtitle": sent,
                "is_cta": False,
            }
        )

    script_segments.append(
        {
            "spoken": MANDATORY_CTA_SPOKEN,
            "subtitle": MANDATORY_CTA_DISPLAY,
            "is_cta": True,
        }
    )

    ig_summary = " ".join(tdk_sentences[:3])

    visual_queries = [
        line.strip().lstrip("-*•1234567890. ")
        for line in visual_queries_raw.splitlines()
        if len(line.strip()) > 4
    ][:4]

    tags = [t.strip() for t in tags_raw.split(",") if t.strip()][:6]
    if not tags:
        tags = [category["name"], "Sosyal Yardım", "e-Devlet", "Ekonomi"]

    hashtags_list = list(dict.fromkeys(category.get("hashtags", []) + ["#habermat", "#sondakika", "#gündem"]))
    hashtags_str = " ".join(hashtags_list)

    instagram_caption = (
        f"🚨 {reels_headline}\n\n"
        f"{ig_summary}\n\n"
        f"👉 Detaylar ve başvuru ekranı için Google'a \"habermat.com\" yaz çıkan ilk siteye tıkla, sorularınızı yorumlara yazın!\n\n"
        f"🔔 Günlük emekli promosyon, faizsiz kredi, TOKİ ve sosyal yardım haberleri için @habermat5 sayfasını takip edin!\n\n"
        f"{hashtags_str}"
    )

    is_job = bool(
        category.get("id") == "iskur_kamu"
        or any(
            jk in _tr_lower(seo_title)
            for jk in ("personel alımı", "işçi alımı", "memur alımı", "işkur", "zabıta alımı")
        )
    )

    clean_meta = (meta_desc or spot_text).strip()
    if len(clean_meta) > 160:
        first_sent = re.split(r"(?<=[.!?])\s+", clean_meta)[0].strip()
        if 75 <= len(first_sent) <= 160:
            clean_meta = first_sent
        else:
            clean_meta = clean_meta[:157].rsplit(" ", 1)[0].rstrip(",;:- ") + "..."

    return {
        "seo_title": seo_title,
        "slug": slug,
        "meta_description": clean_meta,
        "spot": spot_text,
        "wp_html_content": full_wp_html,
        "word_count": final_word_count,
        "tags": tags,
        "is_job_posting": is_job,
        "reels_headline": reels_headline,
        "reels_badge": category.get("badge", "SON DAKİKA • HABERMAT"),
        "script_segments": script_segments,
        "visual_queries": visual_queries,
        "instagram_caption": instagram_caption,
    }
