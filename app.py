import streamlit as st
import pandas as pd
import numpy as np
from bs4 import BeautifulSoup
import cloudscraper
import re
from datetime import datetime
import json
import io
import warnings

# Uyarıları gizle
warnings.filterwarnings('ignore')

# Sayfa Ayarları
st.set_page_config(
    page_title="TÜFE Veri Botu",
    page_icon="📈",
    layout="wide"
)

st.title("📈 Detaylı Enflasyon Sepeti Veri Botu")
st.markdown(
    "Bu uygulama, tanımlı kaynaklardan (Marketler, E-Ticaret, Kurumlar) canlı fiyat verisi çekerek TÜFE sepeti oluşturur.")


# --- YARDIMCI FONKSİYONLAR ---

def create_scraper():
    # Cloudscraper'ı masaüstü tarayıcı gibi davranacak şekilde ayarlıyoruz
    return cloudscraper.create_scraper(
        browser={
            'browser': 'chrome',
            'platform': 'windows',
            'desktop': True
        }
    )


def clean_price(price_str):
    if not price_str:
        return 0.0
    try:
        # TL, boşluk ve sembolleri temizle
        clean = str(price_str).replace('₺', '').replace('TL', '').replace(' TL', '').strip()
        # Binlik ayracı (.) kaldır, ondalık ayracı (,) nokta yap
        if ',' in clean and '.' in clean:
            clean = clean.replace('.', '').replace(',', '.')
        elif ',' in clean:
            clean = clean.replace(',', '.')
        # Sadece sayı ve nokta kalsın
        clean = re.sub(r"[^0-9.]", "", clean)
        return float(clean)
    except:
        return 0.0


# --- KATEGORİ FONKSİYONLARI ---

def fetch_gida(scraper, tarih):
    st.write("🍅 Gıda ve Alkolsüz İçecekler çekiliyor (Onur Market)...")
    gida = {
        "Taze Sebzeler": {
            "Carliston Biber": "https://www.onurmarket.com/biber-carliston-kg--8101",
            "Soğan": "https://www.onurmarket.com/sogan-kuru-dokme-kg--8102",
            "Salatalık": "https://www.onurmarket.com/salatalik-kg--8140",
            "Patlıcan": "https://www.onurmarket.com/patlican-kemer-kg",
            "Taze Fasulye": "https://www.onurmarket.com/-m-fasulye-borulce-kg--8044",
            "Limon": "https://www.onurmarket.com/limon-kg--7965",
            "Maydanoz": "https://www.onurmarket.com/maydanoz-adet--8043"
        },
        "Meyveler": {
            "Domates": "https://www.onurmarket.com/domates-kg--8126",
            "Elma": "https://www.onurmarket.com/elma-starking-kg--7896",
            "Muz": "https://www.onurmarket.com/ithal-muz-kg",
            "Üzüm": "https://www.onurmarket.com/uzum-muskule-kg--7878",
            "Armut": "https://www.onurmarket.com/armut-santa-maria-kg--7997"
        },
        "Ekmek": {
            "Tost Ekmeği": "https://www.onurmarket.com/untad-premium-18-dilim-tost-ekmegi-440-gr-",
            "Tam Buğday Ekmek": "https://www.onurmarket.com/-x.untad-kepek-ekmek-500-gr--48750"
        },
        "Kırmızı Et": {
            "Dana Eti": "https://www.onurmarket.com/-ksp.et-dana-antrikot-kg--121"
        },
        "Diğer Fırıncılık Ürünleri": {
            "Baklava": "https://www.onurmarket.com/seyidoglu-helva-sade-baklava-dilimli-kg-113817",
        },
        "Beyaz Et": {
            "Tavuk Eti": "https://www.onurmarket.com/butun-pilic-kg"
        },
        "Sıvı Yağlar": {
            "Zeytin Yağı": "https://www.onurmarket.com/-komili-sizma-soguk-sikma-500-ml--21344",
            "Ayçiçek Yağı": "https://www.onurmarket.com/-komili-aycicek-pet-4-lt--69469"
        },
        "Peynir": {
            "Kaşar Peyniri": "https://www.onurmarket.com/-ekici-taze-kasar-peyniri-600-gr--70716",
            "Beyaz Peynir": "https://www.onurmarket.com/-icim-peynir-t.yagli-900-gr--60239"
        },
        "Konserve Edilmiş Ürünler": {
            "Salça": "https://www.onurmarket.com/-tat-salca-cam-710-gr--7612",
            "Turşu": "https://www.onurmarket.com/-kuhne-tursu-kornison-670gr-tuzu-az--76068"
        },
        "Diğer": {
            "Yumurta": "https://www.onurmarket.com/onur-bereket-yumurta-30lu-53-63-gr-115742",
            "Çay": "https://www.onurmarket.com/-caykur-tiryaki-1000-gr--3947",
            "Süt": "https://www.onurmarket.com/pinar-sut-25-yagli-1-lt-115056"
        },
        "Patates": {
            "Patates": "https://www.onurmarket.com/patates-kg--8095"
        }
    }

    data = []
    for kategori, urunler in gida.items():
        for urun_adi, url in urunler.items():
            try:
                resp = scraper.get(url, timeout=15)
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.content, "html.parser")
                    # İsim
                    isim_tag = soup.find("div", class_="ProductName")
                    isim = isim_tag.find("h1").get_text(strip=True) if isim_tag else urun_adi
                    # Fiyat
                    fiyat_tag = soup.find("span", class_="spanFiyat")
                    fiyat = clean_price(fiyat_tag.get_text(strip=True)) if fiyat_tag else 0.0

                    data.append({"Kategori": kategori, "Ürün İsmi": isim, f'Fiyat ({tarih})': fiyat})
                else:
                    data.append({"Kategori": kategori, "Ürün İsmi": urun_adi, f'Fiyat ({tarih})': 0.0})
            except:
                data.append({"Kategori": kategori, "Ürün İsmi": urun_adi, f'Fiyat ({tarih})': 0.0})
    return pd.DataFrame(data)


def fetch_alkol_sigara(tarih):
    st.write("🚬 Alkol ve Tütün (Manuel Veri) işleniyor...")
    data_sigara = {
        'Kategori': 'Sigara',
        'Ürün İsmi': ['Marlboro Touch Blue', 'Parliament Aqua Blue Slims', 'Kent Switch', 'Winston Slender Long'],
        f'Fiyat ({tarih})': [100.00, 105.00, 97.00, 95.00]
    }
    df_sigara = pd.DataFrame(data_sigara)

    data_bira = {
        'Kategori': 'Alkol',
        'Ürün İsmi': ['50’lik Efes Pilsen Kutu', '50’lik Tuborg Gold Kutu', '50’lik Carlsberg Şişe', '50’lik Bud Şişe'],
        f'Fiyat ({tarih})': [95.00, 95.00, 98.00, 100.00]
    }
    df_bira = pd.DataFrame(data_bira)
    return pd.concat([df_sigara, df_bira], ignore_index=True)


def fetch_giyim(scraper, tarih):
    st.write("👕 Giyim ve Ayakkabı (Koton & Flo) çekiliyor...")
    # GİYİM (Koton)
    giyim = {
        "Erkek Giyim": {
            "Gömlek1": "https://www.koton.com/pamuklu-slim-fit-uzun-kollu-italyan-yaka-gomlek-lacivert-4022961-2/",
            "Gömlek2": "https://www.koton.com/pamuk-karisimli-klasik-regular-fit-uzun-kollu-dugmeli-yarim-italyan-yaka-gomlek-mavi-4027614/",
            "Gömlek3": "https://www.koton.com/pamuk-karisimli-klasik-regular-fit-uzun-kollu-dugmeli-yarim-italyan-yaka-gomlek-beyaz-4027613/",
            "Pantolon1": "https://www.koton.com/straight-fit-kot-pantolon-mark-jean-siyah-3956949/",
            "Pantolon2": "https://www.koton.com/pamuklu-dugmeli-slim-fit-jean-pantolon-brad-jean-indigo-3969839-2/",
            "Pantolon3": "https://www.koton.com/dugmeli-pamuk-karisimli-cep-detayli-kumas-pantolon-gri-4019961/"
        },
        "Kadın Giyim": {
            "Gömlek1": "https://www.koton.com/kemer-detayli-dik-yaka-midi-boy-kolsuz-elbise-siyah-3965398-1/",
            "Gömlek2": "https://www.koton.com/kolsuz-mini-polo-yaka-elbise-siyah-4030986/",
            "Gömlek3": "https://www.koton.com/dugmeli-kusakli-cepli-kolsuz-midi-boy-gomlek-elbise-lacivert-4018384/",
            "Pantolon1": "https://www.koton.com/yuksek-bel-cigarette-pantolon-cepli-slim-fit-3935102/",
            "Pantolon2": "https://www.koton.com/yuksek-bel-slim-fit-yipratilmis-ispanyol-paca-denim-pantolon-flare-jeans-dark-indigo-3965821-2/",
            "Pantolon3": "https://www.koton.com/yuksek-bel-crop-duz-paca-mom-fit-denim-pantolon-mom-jean-dark-indigo-4022625/"
        },
        "Çocuk Giyim": {
            "Tişört1": "https://www.koton.com/orumcek-adam-baskili-kisa-kollu-tisort-lisansli-bisiklet-yaka-antrasit-3693127-5/",
            "Tişört2": "https://www.koton.com/pamuklu-kalp-baskili-bisiklet-yaka-kisa-kollu-tisort-gul-4027359-1/",
            "Tişört3": "https://www.koton.com/dinozor-baskili-kisa-kollu-tisort-bisiklet-yaka-ekru-desenli-3695845-2/",
            "Takım1": "https://www.koton.com/pamuklu-uzun-kollu-bisiklet-yaka-sardonlu-basic-esofman-takimi-3931351/",
            "Takım2": "https://www.koton.com/2-li-esofman-takimi-sweatshirt-ve-esofman-alti-sardonlu-mavi-3942261/",
            "Takım3": "https://www.koton.com/2-li-sort-sweatshirt-baski-detayli-pamuklu-ekru-3873555/"
        }
    }

    data_giyim = []
    for kategori, urunler in giyim.items():
        for urun_adi, url in urunler.items():
            try:
                resp = scraper.get(url, timeout=20)
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.content, "html.parser")
                    isim = soup.find("h1", class_="product-info__header-title")
                    isim = isim.get_text(strip=True) if isim else urun_adi
                    fiyat = soup.find("div", class_="price__price")
                    fiyat_val = clean_price(fiyat.get_text(strip=True)) if fiyat else 0.0
                    data_giyim.append({"Kategori": kategori, "Ürün İsmi": isim, f'Fiyat ({tarih})': fiyat_val})
                else:
                    data_giyim.append({"Kategori": kategori, "Ürün İsmi": urun_adi, f'Fiyat ({tarih})': 0.0})
            except:
                data_giyim.append({"Kategori": kategori, "Ürün İsmi": urun_adi, f'Fiyat ({tarih})': 0.0})

    # AYAKKABI (Flo)
    ayakkabi = {
        "Erkek Ayakkabı": {
            "Ayakkabı1": "https://www.flo.com.tr/urun/inci-acel-4fx-kahverengi-erkek-klasik-ayakkabi-101544485",
            "Ayakkabı2": "https://www.flo.com.tr/urun/adidas-erkek-spor-ayakkabi-id7110-201257192",
            "Ayakkabı3": "https://www.flo.com.tr/urun/nike-air-monarch-iv-beyaz-erkek-sneaker-100320223"
        },
        "Kadın Ayakkabı": {
            "Ayakkabı1": "https://www.flo.com.tr/urun/inci-tulsi-5fx-siyah-kadin-topuklu-ayakkabi-101973694",
            "Ayakkabı2": "https://www.flo.com.tr/urun/hoops-30-bold-w-201279162",
            "Ayakkabı3": "https://www.flo.com.tr/urun/nike-court-borough-low-recraft-beyaz-unisex-sneaker-101792825"
        },
        "Çocuk Ayakkabı": {
            "Ayakkabı1": "https://www.flo.com.tr/urun/nike-nike-star-runner-4-nn-ps-siyah-erkek-cocuk-kosu-ayakkabisi-101792864",
            "Ayakkabı2": "https://www.flo.com.tr/urun/adidas-runfalcon-5-el-c-lila-kiz-cocuk-spor-ayakkabi-102230997",
            "Ayakkabı3": "https://www.flo.com.tr/urun/reebok-weebok-clasp-low-gri-ub-sneaker-101423866"
        }
    }

    data_ayakkabi = []
    for kategori, urunler in ayakkabi.items():
        for urun_adi, url in urunler.items():
            try:
                resp = scraper.get(url, timeout=20)
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.content, "html.parser")
                    isim = soup.find("span", class_="js-product-name")
                    isim = isim.get_text(strip=True) if isim else urun_adi
                    fiyat = soup.find("div", class_="product-pricing-one__price")
                    fiyat_val = clean_price(fiyat.get_text(strip=True)) if fiyat else 0.0
                    data_ayakkabi.append({"Kategori": kategori, "Ürün İsmi": isim, f'Fiyat ({tarih})': fiyat_val})
                else:
                    data_ayakkabi.append({"Kategori": kategori, "Ürün İsmi": urun_adi, f'Fiyat ({tarih})': 0.0})
            except:
                data_ayakkabi.append({"Kategori": kategori, "Ürün İsmi": urun_adi, f'Fiyat ({tarih})': 0.0})

    return pd.concat([pd.DataFrame(data_giyim), pd.DataFrame(data_ayakkabi)], ignore_index=True)


def fetch_ev_esyasi(scraper, tarih):
    st.write("🏠 Ev Eşyası (Temizlik, Mobilya, Beyaz Eşya) çekiliyor...")

    # 1. TEMİZLİK
    temizlik = {
        "Çamaşır Deterjanı": {
            "Çamaşır Deterjanı1": "https://www.onurmarket.com/omo-sivi-26-yikama-active-fresh-1690-ml",
            "Çamaşır Deterjanı2": "https://www.onurmarket.com/-x.ariel-matik-7kg-renklilere-ozel-dag--73518",
            "Çamaşır Deterjanı3": "https://www.onurmarket.com/omo-active-oxygen-toz-camasir-deterjani-beyazlar-icin-6-kg-110817"
        },
        "Yumuşatıcı": {
            "Yumuşatıcı1": "https://www.onurmarket.com/-vernel-max-yumusatici-1440-ml-taze-gul--76639",
            "Yumuşatıcı2": "https://www.onurmarket.com/-bingo-yumusatici-3000-ml-sensitive--18402",
            "Yumuşatıcı3": "https://www.onurmarket.com/-yumos-ext.yumusatici-1440-ml-lilyum--18260"
        },
        "Bulaşık Deterjanı": {
            "Bulaşık Deterjanı1": "https://www.onurmarket.com/-fairy-bulasik-sivisi-650-ml-limon--75994",
            "Bulaşık Deterjanı2": "https://www.onurmarket.com/-pril-bulasik-sivisi-675-gr-limon--75487",
            "Bulaşık Deterjanı3": "https://www.onurmarket.com/finish-quantum-ultimate-48li-bulasik-makinesi-deterjani-tableti-113435"
        }
    }
    data_temizlik = []
    for kategori, urunler in temizlik.items():
        for urun_adi, url in urunler.items():
            try:
                resp = scraper.get(url, timeout=15)
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.content, "html.parser")
                    isim = soup.select_one("div.ProductName h1 span")
                    isim = isim.get_text(strip=True) if isim else urun_adi
                    fiyat = soup.find("span", class_="spanFiyat")
                    fiyat_val = clean_price(fiyat.get_text(strip=True)) if fiyat else 0.0
                    data_temizlik.append({"Kategori": kategori, "Ürün İsmi": isim, f'Fiyat ({tarih})': fiyat_val})
            except:
                pass

    # 2. MOBİLYA (İstikbal)
    mobilya = {
        "Yemek Takımı": {
            "Yemek Takımı1": "https://www.istikbal.com.tr/urun/briella-yemek-odasi-takimi",
            "Yemek Takımı2": "https://www.istikbal.com.tr/urun/alexa-yemek-odasi-takimi",
            "Yemek Takımı3": "https://www.istikbal.com.tr/urun/mitra-yemek-odasi-takimi"
        },
        "Koltuk Takımı": {
            "Koltuk Takımı1": "https://www.istikbal.com.tr/urun/briella-koltuk-takimi",
            "Koltuk Takımı2": "https://www.istikbal.com.tr/urun/alexa-koltuk-takimi",
            "Koltuk Takımı3": "https://www.istikbal.com.tr/urun/mitra-koltuk-takimi-bej"
        },
        "Yatak Odası": {
            "Yatak Odası1": "https://www.istikbal.com.tr/urun/briella-yatak-odasi-takimi",
            "Yatak Odası2": "https://www.istikbal.com.tr/urun/alexa-yatak-odasi-takimi",
            "Yatak Odası3": "https://www.istikbal.com.tr/urun/mitra-yatak-odasi-takimi"
        }
    }
    data_mobilya = []
    for kategori, urunler in mobilya.items():
        for urun_adi, url in urunler.items():
            try:
                resp = scraper.get(url, timeout=20)
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.content, "html.parser")
                    isim = soup.find("div", class_="product-title")
                    isim = isim.get_text(strip=True) if isim else urun_adi
                    fiyat = soup.find("div", class_="product-price-new")
                    fiyat_val = clean_price(fiyat.get_text(strip=True)) if fiyat else 0.0
                    data_mobilya.append({"Kategori": kategori, "Ürün İsmi": isim, f'Fiyat ({tarih})': fiyat_val})
            except:
                data_mobilya.append({"Kategori": kategori, "Ürün İsmi": urun_adi, f'Fiyat ({tarih})': 0.0})

    # 3. BEYAZ EŞYA (Arçelik)
    beyaz_esya = {
        "Buzdolabı": {
            "Buzdolabı1": "https://www.arcelik.com.tr/statik-buzdolabi/d-154140-mb-buzdolabi",
            "Buzdolabı2": "https://www.arcelik.com.tr/alttan-donduruculu-buzdolabi/260316-mb-buzdolabi",
            "Buzdolabı3": "https://www.arcelik.com.tr/ustten-donduruculu-buzdolabi/570475-ei-buzdolabi"
        },
        "Çamaşır Makinesi": {
            "Çamaşır Makinesi1": "https://www.arcelik.com.tr/10-kg-camasir-makinesi/10140-pmf-camasir-makinesi",
            "Çamaşır Makinesi2": "https://www.arcelik.com.tr/10-kg-camasir-makinesi/10140-mp-o-camasir-makinesi",
            "Çamaşır Makinesi3": "https://www.arcelik.com.tr/9-kg-camasir-makinesi/9120-mp-o-camasir-makinesi"
        },
        "Bulaşık Makinesi": {
            "Bulaşık Makinesi1": "https://www.arcelik.com.tr/8-programli-bulasik-makinesi/6688-di-bulasik-makinesi",
            "Bulaşık Makinesi2": "https://www.arcelik.com.tr/3-programli-bulasik-makinesi/6433-bulasik-makinesi",
            "Bulaşık Makinesi3": "https://www.arcelik.com.tr/4-programli-bulasik-makinesi/6444-ok-a-bulasik-makinesi"
        }
    }
    data_beyaz = []
    for kategori, urunler in beyaz_esya.items():
        for urun_adi, url in urunler.items():
            try:
                resp = scraper.get(url, timeout=20)
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.content, "html.parser")
                    json_ld = soup.find("script", type="application/ld+json")
                    if json_ld:
                        jdata = json.loads(json_ld.string)
                        isim = jdata.get("name", urun_adi)
                        fiyat_str = jdata.get("offers", {}).get("price", 0)
                        fiyat_val = float(fiyat_str)
                        data_beyaz.append({"Kategori": kategori, "Ürün İsmi": isim, f'Fiyat ({tarih})': fiyat_val})
            except:
                pass

    return pd.concat([pd.DataFrame(data_temizlik), pd.DataFrame(data_mobilya), pd.DataFrame(data_beyaz)],
                     ignore_index=True)


def fetch_saglik(scraper, tarih):
    st.write("💊 Sağlık (İlaç) verileri çekiliyor...")
    ilac = {
        "İlaç": {
            "Aspirin": "https://selcukecza.com.tr/sayfa/ilac-fiyat-ve-barkod-arama/ilac-ve-barkod-arama?barcode=8699546010011&firma=0&ilacname=&kdv=0&gun=01&ay=01&yil=2023",
            "Mannitol": "https://selcukecza.com.tr/sayfa/ilac-fiyat-ve-barkod-arama/ilac-ve-barkod-arama?barcode=8699606691587&firma=0&ilacname=&kdv=0&gun=01&ay=01&yil=2023",
            "Plaquenil": "https://selcukecza.com.tr/sayfa/ilac-fiyat-ve-barkod-arama/ilac-ve-barkod-arama?barcode=8699809098688&firma=0&ilacname=&kdv=0&gun=01&ay=01&yil=2023",
            "Enfluvir": "https://selcukecza.com.tr/sayfa/ilac-fiyat-ve-barkod-arama/ilac-ve-barkod-arama?barcode=8699717150027&firma=0&ilacname=&kdv=0&gun=01&ay=01&yil=2023"
        }
    }
    data_ilac = []
    for kategori, urunler in ilac.items():
        for urun_adi, url in urunler.items():
            try:
                resp = scraper.get(url, timeout=15)
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.content, "html.parser")
                    satirlar = soup.find_all("tr")
                    for satir in satirlar[1:]:
                        cols = satir.find_all("td")
                        if len(cols) > 0:
                            isim = cols[1].get_text(strip=True)
                            fiyat = clean_price(cols[2].get_text(strip=True))
                            data_ilac.append({"Kategori": kategori, "Ürün İsmi": isim, f'Fiyat ({tarih})': fiyat})
            except:
                pass
    return pd.DataFrame(data_ilac)


def fetch_ulasim(scraper, tarih):
    st.write("🚗 Ulaştırma (Araç, Yakıt, Metro) çekiliyor...")
    # Araç (Manuel)
    data_arac = {
        'Kategori': 'Araç',
        'Ürün İsmi': ['Hyundai i20', 'Hyundai Bayon', 'Hyundai Kona', 'Renault Clio', 'Renault Megane',
                      'Renault Captur', 'Toyota Corolla', 'Toyota Yaris', 'Toyota C-HR', 'Volkswagen Polo',
                      'Volkswagen Golf', 'Volkswagen Tiguan'],
        f'Fiyat ({tarih})': [1256000.00, 1398000.00, 2161000.00, 1536000.00, 1902900.00, 1900000.00, 1953000.00,
                             2124000.00, 2276000.00, 1765000.00, 2022000.00, 3049000.00]
    }
    df_arac = pd.DataFrame(data_arac)

    # Yakıt (PO)
    data_yakit = []
    yakit_url = "https://www.petrolofisi.com.tr/akaryakit-fiyatlari"
    try:
        resp = scraper.get(yakit_url, timeout=15)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.content, "html.parser")
            row = soup.find("tr", class_="price-row district-03431")
            if row:
                tds = row.find_all("td")[1:]
                adlar = ["Benzin", "Motorin", "Gaz"]
                for i, td in enumerate(tds):
                    if i < 3:
                        span = td.find("span", class_="with-tax")
                        fiyat = clean_price(span.get_text(strip=True)) if span else 0.0
                        data_yakit.append({"Kategori": "Yakıt", "Ürün İsmi": adlar[i], f'Fiyat ({tarih})': fiyat})
    except:
        pass

    # Metro (Metro Istanbul)
    data_metro = []
    metro_url = "https://www.metro.istanbul/seferdurumlari/biletucretleri"
    try:
        resp = scraper.get(metro_url, timeout=15)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.content, "html.parser")
            tabs = soup.find_all('div', class_='tab-pane')
            for tab in tabs:
                cat = tab.find('h4').text.strip() if tab.find('h4') else "Ulaşım"
                ul = tab.find('ul', class_='price2')
                if ul:
                    items = ul.find_all('li')
                    for item in items[:2]:
                        isim = item.find('span', class_='float-left').text.strip()
                        fiyat = clean_price(item.find('span', class_='float-right').text.strip())
                        data_metro.append({"Kategori": cat, "Ürün İsmi": isim, f'Fiyat ({tarih})': fiyat})
    except:
        pass

    return pd.concat([df_arac, pd.DataFrame(data_yakit), pd.DataFrame(data_metro)], ignore_index=True)


def fetch_haberlesme(scraper, tarih):
    st.write("📱 Haberleşme (Tarife & Aksesuar) çekiliyor...")
    # Tarifeler (Enuygun)
    urls = [
        "https://www.enuygun.com/gsm/tarife-karsilastir.html?key=a3a36790-e942d9bf-c708f0b0-c4339238",
        "https://www.enuygun.com/gsm/tarife-karsilastir.html?key=c91d351c-6d0b0445-b598f8ce-f14dc3d5"
    ]
    data_tarife = []
    for url in urls:
        try:
            resp = scraper.get(url, timeout=15)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.content, "html.parser")
                tarifeler = soup.find_all("div", class_="filter-col filter-col-2")
                fiyatlar = soup.find_all("span", class_="price")

                # Basit bir döngü ile ilk birkaçını alalım
                limit = min(len(tarifeler), len(fiyatlar), 4)  # Her sayfadan max 4
                for i in range(1, limit):  # 0 genelde header olur
                    try:
                        isim = tarifeler[i].find("ul").find_all("li")[1].text.strip()
                        fiyat = clean_price(fiyatlar[i].text.strip())
                        data_tarife.append({"Kategori": "Tarifeler", "Ürün İsmi": isim, f'Fiyat ({tarih})': fiyat})
                    except:
                        pass
        except:
            pass

    # Aksesuar (Manuel)
    data_aksesuar = {
        'Kategori': 'Aksesuar',
        'Ürün İsmi': ['TigerIphone 13pro Max Komple Hayalet Kırılmaz Cam Ekran Koruyucu',
                      'SamsungA24 A34 A54 A74 Süper Hızlı Şarj Adaptörü Type-c Ep-ta800n',
                      'AppleUSB-C Şarj Kablosu 1 Metre', 'SamsungOrijinal Type-C Kablo', 'Apple20W USB-C Adaptör',
                      'Samsung Powerbank 10.000mah'],
        f'Fiyat ({tarih})': [124.90, 639.00, 779.00, 299.00, 625.00, 2126.00]
    }

    return pd.concat([pd.DataFrame(data_tarife), pd.DataFrame(data_aksesuar)], ignore_index=True)


def fetch_eglence(scraper, tarih):
    st.write("🎭 Eğlence ve Kültür çekiliyor...")
    # TV (Arcelik)
    televizyonlar = {
        "Televizyon": {
            "TV1": "https://www.arcelik.com.tr/smart-tv/a55-e-795-b-smart-tv",
            "TV2": "https://www.arcelik.com.tr/smart-tv/a55-e-895-a-smart-tv",
            "TV3": "https://www.arcelik.com.tr/smart-tv/a65-qe-988-a-smart-tv",
            "TV4": "https://www.arcelik.com.tr/smart-tv/a75-e-795-b-smart-tv"
        }
    }
    data_tv = []
    for kat, urunler in televizyonlar.items():
        for ad, url in urunler.items():
            try:
                resp = scraper.get(url, timeout=20)
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.content, "html.parser")
                    json_ld = soup.find("script", type="application/ld+json")
                    if json_ld:
                        jdata = json.loads(json_ld.string)
                        isim = jdata.get("name", ad)
                        fiyat = float(jdata.get("offers", {}).get("price", 0))
                        data_tv.append({"Kategori": kat, "Ürün İsmi": isim, f'Fiyat ({tarih})': fiyat})
            except:
                pass

    # Kitap (D&R)
    kitap = {
        "Kitap": {
            "Kitap1": "https://www.dr.com.tr/kitap/beyaz-leke-2-ozgurluk/asli-arslan/edebiyat/roman/turk-romani/urunno=0002160226002",
            "Kitap2": "https://www.dr.com.tr/kitap/el-kizi/edebiyat/roman/turkiye-roman/urunno=0000000262140",
            "Kitap3": "https://www.dr.com.tr/kitap/kral-sakir-mikrop-avcilari-1/varol-yasaroglu/cocuk-ve-genclik/okul-cagi-6-10-yas/cocuk-oyku-hikaye/urunno=0001942348001",
            "Kitap4": "https://www.dr.com.tr/kitap/yds-5-plus-tamami-cozumlu-deneme-sinavi-9607/kolektif/egitim-ve-sinav-kitaplari/osym-sinavlarina-hazirlik/yds/yds-deneme-sinavi-yaprak-test/urunno=0001873748001"
        }
    }
    data_kitap = []
    for kat, urunler in kitap.items():
        for ad, url in urunler.items():
            try:
                resp = scraper.get(url, timeout=15)
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.content, "html.parser")
                    isim = soup.find("h1", class_="fs-7 mb-0 js-text-prd-name").text.strip()
                    fiyat_tag = soup.find("span", class_="current-price js-text-current-price")
                    if not fiyat_tag:
                        fiyat_tag = soup.find("span",
                                              class_="current-price js-text-current-price product-detail-prd-campaign-price-gray")
                    fiyat = clean_price(fiyat_tag.text.strip()) if fiyat_tag else 0.0
                    data_kitap.append({"Kategori": kat, "Ürün İsmi": isim, f'Fiyat ({tarih})': fiyat})
            except:
                pass

    # Manuel Eğlence
    data_sinema = {'Kategori': 'Sinema', 'Ürün İsmi': ['Tam', 'Öğrenci'], f'Fiyat ({tarih})': [299.00, 219.00]}
    data_dugun = {'Kategori': 'Düğün', 'Ürün İsmi': ['Yuvam Düğün', 'Poolside Davet', 'Violet Balo', 'Online Müzik'],
                  f'Fiyat ({tarih})': [75000.00, 375000.00, 125000.00, 10000.00]}

    return pd.concat(
        [pd.DataFrame(data_tv), pd.DataFrame(data_kitap), pd.DataFrame(data_sinema), pd.DataFrame(data_dugun)],
        ignore_index=True)


def fetch_egitim_lokanta(scraper, tarih):
    st.write("🍔 Lokanta, Otel ve Eğitim verileri işleniyor...")
    # Eğitim (Manuel)
    data_egitim = {
        'Kategori': 'Eğitim',
        'Ürün İsmi': ['Anaokulu', 'İlkokul', 'Ortaokul', 'Lise', 'Üniversite Hazırlık (Peşin)',
                      'Üniversite Mühendislik (Peşin)'],
        f'Fiyat ({tarih})': [432000.00, 380800.00, 373800.00, 400700.00, 374000.00, 572000.00]
    }

    # Yemek (Manuel)
    data_yemek = {
        'Kategori': 'Yemek',
        'Ürün İsmi': ['Burger Menü 1', 'Burger Menü 2', 'İskender', 'Köfte Pilav', 'Lahmacun', 'Çorba'],
        f'Fiyat ({tarih})': [400.00, 310.00, 325.00, 255.00, 100.00, 55.00]
    }

    # İçecek (Manuel)
    data_icecek = {'Kategori': 'İçecek', 'Ürün İsmi': ['Coca-Cola', 'Ayran', 'Fuse Tea'],
                   f'Fiyat ({tarih})': [50.00, 45.00, 60.00]}

    # Yurt (İTÜ)
    data_yurt = []
    try:
        resp = scraper.get("https://yurtburs.itu.edu.tr/yurt/yurt-ucretleri", timeout=15)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.content, "html.parser")
            rows = soup.find("table").find_all("tr")
            for row in rows[2:5]:  # İlk 3 yurt
                cols = row.find_all("td")
                if len(cols) > 0:
                    isim = cols[1].text.strip()
                    fiyat = clean_price(cols[-1].text.strip())
                    data_yurt.append({"Kategori": "Yurt", "Ürün İsmi": isim, f'Fiyat ({tarih})': fiyat})
    except:
        pass

    return pd.concat(
        [pd.DataFrame(data_egitim), pd.DataFrame(data_yemek), pd.DataFrame(data_icecek), pd.DataFrame(data_yurt)],
        ignore_index=True)


def fetch_cesitli(scraper, tarih):
    st.write("💈 Çeşitli Mal ve Hizmetler (Bakım, Hukuk, Konut) çekiliyor...")
    # Bakım (Onur)
    bakim = {
        "Deodorant": {"Deo1": "https://www.onurmarket.com/-axe-deo-sprey-150ml-apollo--25028"},
        "Şampuan": {"Şampuan1": "https://www.onurmarket.com/elidor-avokado-sampuan-200-ml-bakim-yagi-80-ml"},
        "Tuvalet Kağıdı": {"TK1": "https://www.onurmarket.com/papia-tuvalet-kagidi-24lu-3-katli-116268"},
        "Traş Köpüğü": {"Köpük1": "https://www.onurmarket.com/-derby-tiras-kopuk-200ml-normal--10198"}
    }
    data_bakim = []
    for cat, urunler in bakim.items():
        for ad, url in urunler.items():
            try:
                resp = scraper.get(url, timeout=15)
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.content, "html.parser")
                    isim = soup.select_one("div.ProductName h1 span").text.strip()
                    fiyat = clean_price(soup.find("span", class_="spanFiyat").text.strip())
                    data_bakim.append({"Kategori": cat, "Ürün İsmi": isim, f'Fiyat ({tarih})': fiyat})
            except:
                pass

    # Avukat (Baro)
    data_avukat = []
    try:
        resp = scraper.get("https://www.istanbulbarosu.org.tr/ucrettarifeleri.aspx", timeout=15)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.content, "html.parser")
            rows = soup.find_all("tr")
            for row in rows:
                cols = row.find_all("td")
                if len(cols) == 3:
                    hizmet = cols[1].text.strip()
                    if "Resmî Gazete" not in hizmet:
                        fiyat = clean_price(cols[2].text.strip())
                        if fiyat > 0:
                            data_avukat.append(
                                {"Kategori": "Avukatlık", "Ürün İsmi": hizmet, f'Fiyat ({tarih})': fiyat})
    except:
        pass

    # Noter (Kadim)
    data_noter = []
    try:
        resp = scraper.get("https://kadimhukuk.com.tr/makale/noter-ucretleri/", timeout=15)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.content, "html.parser")
            rows = soup.find_all("tr")
            for row in rows:
                cols = row.find_all("td")
                if len(cols) == 2:
                    hizmet = cols[0].text.strip()
                    if "Sözleşme" in hizmet or "Vekaletname" in hizmet:
                        fiyat = clean_price(cols[1].text.strip())
                        data_noter.append({"Kategori": "Noter", "Ürün İsmi": hizmet, f'Fiyat ({tarih})': fiyat})
    except:
        pass

    # Manuel Konut/Saat
    data_diger = {
        'Kategori': 'Diğer',
        'Ürün İsmi': ['Saat', 'Elektrik (Düşük)', 'Doğalgaz Birim'],
        f'Fiyat ({tarih})': [1799.00, 2.07, 9.88]
    }

    # Su (İSKİ)
    data_su = []
    try:
        resp = scraper.get("https://iski.istanbul/abone-hizmetleri/abone-rehberi/su-birim-fiyatlari/", timeout=15)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.content, "html.parser")
            rows = soup.find("tbody").find_all("tr")
            for row in rows:
                cols = row.find_all("td")
                if len(cols) >= 4 and "Konut 1" in cols[0].text:
                    fiyat = clean_price(cols[3].text.strip())
                    data_su.append({"Kategori": "Su", "Ürün İsmi": cols[0].text.strip(), f'Fiyat ({tarih})': fiyat})
    except:
        pass

    return pd.concat(
        [pd.DataFrame(data_bakim), pd.DataFrame(data_avukat), pd.DataFrame(data_noter), pd.DataFrame(data_diger),
         pd.DataFrame(data_su)], ignore_index=True)


# --- ANA AKIŞ ---

bugun_tarih = datetime.today().strftime('%Y-%m-%d')
st.info(f"📅 İşlem Tarihi: **{bugun_tarih}**")

if st.button("Verileri Çek ve Hesapla", type="primary"):

    scraper = create_scraper()
    all_dataframes = []

    with st.status("Veri çekme işlemi başladı...", expanded=True) as status:

        try:
            # 1. Gıda
            df1 = fetch_gida(scraper, bugun_tarih)
            all_dataframes.append(df1)

            # 2. Alkol/Sigara
            df2 = fetch_alkol_sigara(bugun_tarih)
            all_dataframes.append(df2)

            # 3. Giyim/Ayakkabı
            df3 = fetch_giyim(scraper, bugun_tarih)
            all_dataframes.append(df3)

            # 4. Ev Eşyası
            df4 = fetch_ev_esyasi(scraper, bugun_tarih)
            all_dataframes.append(df4)

            # 5. Sağlık
            df5 = fetch_saglik(scraper, bugun_tarih)
            all_dataframes.append(df5)

            # 6. Ulaşım
            df6 = fetch_ulasim(scraper, bugun_tarih)
            all_dataframes.append(df6)

            # 7. Haberleşme
            df7 = fetch_haberlesme(scraper, bugun_tarih)
            all_dataframes.append(df7)

            # 8. Eğlence
            df8 = fetch_eglence(scraper, bugun_tarih)
            all_dataframes.append(df8)

            # 9. Eğitim/Lokanta
            df9 = fetch_egitim_lokanta(scraper, bugun_tarih)
            all_dataframes.append(df9)

            # 10. Çeşitli
            df10 = fetch_cesitli(scraper, bugun_tarih)
            all_dataframes.append(df10)

            # BİRLEŞTİRME
            st.write("📊 Veriler birleştiriliyor...")

            valid_dfs = [df for df in all_dataframes if not df.empty]

            if valid_dfs:
                df_final = pd.concat(valid_dfs, ignore_index=True)

                # NaN temizliği
                col_price = f'Fiyat ({bugun_tarih})'
                if col_price in df_final.columns:
                    df_final[col_price] = df_final[col_price].fillna(0.0)

                status.update(label="Tamamlandı!", state="complete", expanded=False)

                st.success(f"Toplam {len(df_final)} ürün verisi çekildi.")

                tab1, tab2 = st.tabs(["Veri Tablosu", "Kategori Özeti"])

                with tab1:
                    st.dataframe(df_final, use_container_width=True)

                with tab2:
                    st.bar_chart(df_final["Kategori"].value_counts())

                # Excel İndir
                buffer = io.BytesIO()
                with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
                    df_final.to_excel(writer, index=False, sheet_name='TUFE_Sepeti')

                st.download_button(
                    label="📥 Excel Olarak İndir",
                    data=buffer.getvalue(),
                    file_name=f"tufe_verisi_{bugun_tarih}.xlsx",
                    mime="application/vnd.ms-excel"
                )
            else:
                st.error("Veri oluşturulamadı.")
                status.update(label="Hata", state="error")

        except Exception as e:
            st.error(f"Genel Hata: {e}")
            status.update(label="Hata", state="error")