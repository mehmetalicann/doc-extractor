"""Generate 24 diverse synthetic Turkish invoice eval cases (zero leakage from few-shot)."""

import json
from pathlib import Path
from typing import Any

from src.schemas import InvoiceData

EVAL_DATA_DIR = Path(__file__).parent / "data"

CASES: list[tuple[str, str, dict[str, Any]]] = [
    (
        "inv_01",
        """SATICI: Çınar Yazılım A.Ş. | VKN: 3120045678
ALICI: Doruk İnşaat Ltd. Şti.
FATURA NO: CNR-2026-0011 | TARİH: 04.01.2026
- ERP Danışmanlık Hizmeti | 1 Adet | Birim: 4.500,00 TL | Tutar: 4.500,00 TL
KDV (%20): 900,00 TL
GENEL TOPLAM: 5.400,00 TL""",
        {
            "vendor": "Çınar Yazılım A.Ş.",
            "buyer": "Doruk İnşaat Ltd. Şti.",
            "invoice_no": "CNR-2026-0011",
            "date": "2026-01-04",
            "items": [{"name": "ERP Danışmanlık Hizmeti", "quantity": 1.0, "unit_price": 4500.0, "total": 4500.0}],
            "tax_amount": 900.0,
            "total_amount": 5400.0,
        },
    ),
    (
        "inv_02",
        """SATICI: Pınar Medikal San. Tic. A.Ş.
ALICI: Umut Polikliniği
Fatura No: PNR20260045 | Tarih: 15/02/2026
1) Steril Eldiven Kutusu - 5 Adet x 180,00 TL = 900,00 TL
2) Yüz Maskesi Paketi - 10 Adet x 45,00 TL = 450,00 TL
Ara Toplam: 1.350,00 TL | KDV (%10): 135,00 TL | Genel Toplam: 1.485,00 TL""",
        {
            "vendor": "Pınar Medikal San. Tic. A.Ş.",
            "buyer": "Umut Polikliniği",
            "invoice_no": "PNR20260045",
            "date": "2026-02-15",
            "items": [
                {"name": "Steril Eldiven Kutusu", "quantity": 5.0, "unit_price": 180.0, "total": 900.0},
                {"name": "Yüz Maskesi Paketi", "quantity": 10.0, "unit_price": 45.0, "total": 450.0},
            ],
            "tax_amount": 135.0,
            "total_amount": 1485.0,
        },
    ),
    (
        "inv_03",
        """Mavi Deniz Kafe ve Fırın
Tarih: 28.02.2026
Filtre Kahve 4 adet toplam 360,00 ₺
Ödenecek Tutar: 360,00 ₺""",
        {
            "vendor": "Mavi Deniz Kafe ve Fırın",
            "buyer": None,
            "invoice_no": None,
            "date": "2026-02-28",
            "items": [{"name": "Filtre Kahve", "quantity": 4.0, "unit_price": None, "total": 360.0}],
            "tax_amount": None,
            "total_amount": 360.0,
        },
    ),
    (
        "inv_04",
        """SAYIN: Atlas Enerji A.Ş.
Düzenleme Tarihi: 12 Mart 2026
Fatura Numarası: EGE-2026-889
Satıcı Firma: Ege Solar Mühendislik Ltd. Şti.
Kalemler:
- Güneş Paneli Bakımı (2 adet x 1.750,00 TL): 3.500,00 TL
- İnvertör Testi (1 adet x 1.000,00 TL): 1.000,00 TL
KDV: 900,00 TL
Toplam Ödenecek: 5.400,00 TL""",
        {
            "vendor": "Ege Solar Mühendislik Ltd. Şti.",
            "buyer": "Atlas Enerji A.Ş.",
            "invoice_no": "EGE-2026-889",
            "date": "2026-03-12",
            "items": [
                {"name": "Güneş Paneli Bakımı", "quantity": 2.0, "unit_price": 1750.0, "total": 3500.0},
                {"name": "İnvertör Testi", "quantity": 1.0, "unit_price": 1000.0, "total": 1000.0},
            ],
            "tax_amount": 900.0,
            "total_amount": 5400.0,
        },
    ),
    (
        "inv_05",
        """e-ARŞİV FATURA
Satıcı: Kanyon Elektronik Tic. A.Ş. | IBAN: TR120001000200030004000506
Alıcı: Mert Kaya
Fatura No: KYN-7741 | Tarih: 2026-04-09
Ürün: Mekanik Klavye | Miktar: 1 | Birim Fiyat: 2.200,00 TL | Tutar: 2.200,00 TL
Ürün: Kablosuz Fare | Miktar: 1 | Birim Fiyat: 800,00 TL | Tutar: 800,00 TL
Ürün: USB-C Hub | Miktar: 2 | Birim Fiyat: 450,00 TL | Tutar: 900,00 TL
KDV (%20): 780,00 TL
GENEL TOPLAM: 4.680,00 TL""",
        {
            "vendor": "Kanyon Elektronik Tic. A.Ş.",
            "buyer": "Mert Kaya",
            "invoice_no": "KYN-7741",
            "date": "2026-04-09",
            "items": [
                {"name": "Mekanik Klavye", "quantity": 1.0, "unit_price": 2200.0, "total": 2200.0},
                {"name": "Kablosuz Fare", "quantity": 1.0, "unit_price": 800.0, "total": 800.0},
                {"name": "USB-C Hub", "quantity": 2.0, "unit_price": 450.0, "total": 900.0},
            ],
            "tax_amount": 780.0,
            "total_amount": 4680.0,
        },
    ),
    (
        "inv_06",
        """Toros Nakliyat Ltd. Şti.
Müşteri: Beyaz Mobilya A.Ş.
Belge Tarihi: 18.04.2026 | Belge No: TRS-2026-302
Ankara-İstanbul Parça Yük Taşıma - 1 Sefer - 6.250,50 TL
KDV %20: 1.250,10 TL
Genel Toplam: 7.500,60 TL""",
        {
            "vendor": "Toros Nakliyat Ltd. Şti.",
            "buyer": "Beyaz Mobilya A.Ş.",
            "invoice_no": "TRS-2026-302",
            "date": "2026-04-18",
            "items": [{"name": "Ankara-İstanbul Parça Yük Taşıma", "quantity": 1.0, "unit_price": 6250.5, "total": 6250.5}],
            "tax_amount": 1250.1,
            "total_amount": 7500.6,
        },
    ),
    (
        "inv_07",
        """Zirve Temizlik Hizmetleri
Alıcı: Panorama Plaza Yönetimi
Fatura No: ZRV-550 | Tarih: 02.05.2026
Ofis Genel Temizliği (4 gün x 1.100,00 TL) = 4.400,00 TL
KDV: 880,00 TL | Toplam: 5.280,00 TL""",
        {
            "vendor": "Zirve Temizlik Hizmetleri",
            "buyer": "Panorama Plaza Yönetimi",
            "invoice_no": "ZRV-550",
            "date": "2026-05-02",
            "items": [{"name": "Ofis Genel Temizliği", "quantity": 4.0, "unit_price": 1100.0, "total": 4400.0}],
            "tax_amount": 880.0,
            "total_amount": 5280.0,
        },
    ),
    (
        "inv_08",
        """Fatura No: GDK-2026-019
Tarih: 19/05/2026
Satıcı: Gedik Tarım Ürünleri A.Ş.
Alıcı: Lezzet Market Ltd. Şti.
1) Zeytinyağı 5L Teneke | 6 Adet | Birim: 950,00 TL | Toplam: 5.700,00 TL
KDV (%1): 57,00 TL
Ödenecek Genel Toplam: 5.757,00 TL""",
        {
            "vendor": "Gedik Tarım Ürünleri A.Ş.",
            "buyer": "Lezzet Market Ltd. Şti.",
            "invoice_no": "GDK-2026-019",
            "date": "2026-05-19",
            "items": [{"name": "Zeytinyağı 5L Teneke", "quantity": 6.0, "unit_price": 950.0, "total": 5700.0}],
            "tax_amount": 57.0,
            "total_amount": 5757.0,
        },
    ),
    (
        "inv_09",
        """SİMGE MATBAA VE BASKI
Tarih: 07.06.2026
Kartvizit Baskısı 500 adet Toplam 750 TL
KDV Dahil Toplam: 750 TL
Not: Müşteri adı belirtilmedi, fatura numarası sistemde oluşacaktır.""",
        {
            "vendor": "SİMGE MATBAA VE BASKI",
            "buyer": None,
            "invoice_no": None,
            "date": "2026-06-07",
            "items": [{"name": "Kartvizit Baskısı", "quantity": 500.0, "unit_price": None, "total": 750.0}],
            "tax_amount": None,
            "total_amount": 750.0,
        },
    ),
    (
        "inv_10",
        """SATICI: Trakya Tekstil San. A.Ş.
ALICI: Moda Vitrin Mağazacılık Ltd. Şti.
FATURA NO: TRK-2026-0912 | TARİH: 21.06.2026
- Pamuklu Tişört: 25 Adet x 220,00 TL = 5.500,00 TL
- Keten Gömlek: 10 Adet x 480,00 TL = 4.800,00 TL
KDV (%10): 1.030,00 TL
GENEL TOPLAM: 11.330,00 TL""",
        {
            "vendor": "Trakya Tekstil San. A.Ş.",
            "buyer": "Moda Vitrin Mağazacılık Ltd. Şti.",
            "invoice_no": "TRK-2026-0912",
            "date": "2026-06-21",
            "items": [
                {"name": "Pamuklu Tişört", "quantity": 25.0, "unit_price": 220.0, "total": 5500.0},
                {"name": "Keten Gömlek", "quantity": 10.0, "unit_price": 480.0, "total": 4800.0},
            ],
            "tax_amount": 1030.0,
            "total_amount": 11330.0,
        },
    ),
    (
        "inv_11",
        """ALICI: Denizli Seramik A.Ş.
SATICI: Fırat Endüstriyel Otomasyon Ltd. Şti.
Fatura No: FRT-408 | Tarih: 03 Temmuz 2026
PLC Sensör Modülü - 3 Adet x 3.200,00 TL = 9.600,00 TL
KDV (%20): 1.920,00 TL
Genel Toplam: 11.520,00 TL""",
        {
            "vendor": "Fırat Endüstriyel Otomasyon Ltd. Şti.",
            "buyer": "Denizli Seramik A.Ş.",
            "invoice_no": "FRT-408",
            "date": "2026-07-03",
            "items": [{"name": "PLC Sensör Modülü", "quantity": 3.0, "unit_price": 3200.0, "total": 9600.0}],
            "tax_amount": 1920.0,
            "total_amount": 11520.0,
        },
    ),
    (
        "inv_12",
        """Bursa Oto Servis ve Bakım Ltd. Şti.
Fatura No: BRS-2026-112 | Tarih: 16.07.2026
Sayın: Selin Demir
1. Motor Yağı Değişimi | 1 Adet | 1.400,00 TL | Toplam: 1.400,00 TL
2. Hava Filtresi | 1 Adet | 450,00 TL | Toplam: 450,00 TL
3. İşçilik | 2 Saat | 500,00 TL | Toplam: 1.000,00 TL
KDV (%20): 570,00 TL
Toplam Tutar: 3.420,00 TL""",
        {
            "vendor": "Bursa Oto Servis ve Bakım Ltd. Şti.",
            "buyer": "Selin Demir",
            "invoice_no": "BRS-2026-112",
            "date": "2026-07-16",
            "items": [
                {"name": "Motor Yağı Değişimi", "quantity": 1.0, "unit_price": 1400.0, "total": 1400.0},
                {"name": "Hava Filtresi", "quantity": 1.0, "unit_price": 450.0, "total": 450.0},
                {"name": "İşçilik", "quantity": 2.0, "unit_price": 500.0, "total": 1000.0},
            ],
            "tax_amount": 570.0,
            "total_amount": 3420.0,
        },
    ),
    (
        "inv_13",
        """Satici: Konya Tarim Makinalari A.S.
Alici: Orta Anadolu Ciftligi
Fatura No: KNY-2026-77 | Tarih: 01.08.2026
Sulama Pompasi Bakimi - 1 Adet - Birim: 2.800,00 TL - Tutar: 2.800,00 TL
KDV (%20): 560,00 TL
Genel Toplam: 3.360,00 TL""",
        {
            "vendor": "Konya Tarim Makinalari A.S.",
            "buyer": "Orta Anadolu Ciftligi",
            "invoice_no": "KNY-2026-77",
            "date": "2026-08-01",
            "items": [{"name": "Sulama Pompasi Bakimi", "quantity": 1.0, "unit_price": 2800.0, "total": 2800.0}],
            "tax_amount": 560.0,
            "total_amount": 3360.0,
        },
    ),
    (
        "inv_14",
        """SATICI: Bilge Eğitim ve Yayıncılık A.Ş.
ALICI: Çankaya Özel Okulları
FATURA NO: BLG-2026-610 | TARİH: 14/08/2026
Matematik Ders Kitabı - 30 Adet x 120,00 TL = 3.600,00 TL
KDV (%0 - İstisna): 0,00 TL
GENEL TOPLAM: 3.600,00 TL""",
        {
            "vendor": "Bilge Eğitim ve Yayıncılık A.Ş.",
            "buyer": "Çankaya Özel Okulları",
            "invoice_no": "BLG-2026-610",
            "date": "2026-08-14",
            "items": [{"name": "Matematik Ders Kitabı", "quantity": 30.0, "unit_price": 120.0, "total": 3600.0}],
            "tax_amount": 0.0,
            "total_amount": 3600.0,
        },
    ),
    (
        "inv_15",
        """Ufuk Tercüme Bürosu
Müşteri: Global Patent Ofisi
Tarih: 29.08.2026
İngilizce-Türkçe Teknik Çeviri (15 sayfa x 140,00 TL) = 2.100,00 TL
KDV (%20): 420,00 TL
Ödenecek Toplam: 2.520,00 TL""",
        {
            "vendor": "Ufuk Tercüme Bürosu",
            "buyer": "Global Patent Ofisi",
            "invoice_no": None,
            "date": "2026-08-29",
            "items": [{"name": "İngilizce-Türkçe Teknik Çeviri", "quantity": 15.0, "unit_price": 140.0, "total": 2100.0}],
            "tax_amount": 420.0,
            "total_amount": 2520.0,
        },
    ),
    (
        "inv_16",
        """SATICI: İzmit Kimya Sanayi A.Ş.
ALICI: Boya Dünyası Tic. Ltd. Şti.
FATURA NO: IZM-2026-0520 | TARİH: 2026-09-05
Solvent Bidon 20L - 4 Adet x 1.350,00 TL = 5.400,00 TL
Koruyucu Eldiven - 5 Adet x 90,00 TL = 450,00 TL
KDV (%20): 1.170,00 TL
GENEL TOPLAM: 7.020,00 TL""",
        {
            "vendor": "İzmit Kimya Sanayi A.Ş.",
            "buyer": "Boya Dünyası Tic. Ltd. Şti.",
            "invoice_no": "IZM-2026-0520",
            "date": "2026-09-05",
            "items": [
                {"name": "Solvent Bidon 20L", "quantity": 4.0, "unit_price": 1350.0, "total": 5400.0},
                {"name": "Koruyucu Eldiven", "quantity": 5.0, "unit_price": 90.0, "total": 450.0},
            ],
            "tax_amount": 1170.0,
            "total_amount": 7020.0,
        },
    ),
    (
        "inv_17",
        """Fatura No: ANK-993 | Tarih: 17.09.2026
Satıcı: Başkent Hukuk Danışmanlık
Alıcı: Vega Teknoloji A.Ş.
Sözleşme İnceleme Hizmeti - 1 Adet - 8.500,00 TRY
KDV (%20): 1.700,00 TRY
Genel Toplam: 10.200,00 TRY""",
        {
            "vendor": "Başkent Hukuk Danışmanlık",
            "buyer": "Vega Teknoloji A.Ş.",
            "invoice_no": "ANK-993",
            "date": "2026-09-17",
            "items": [{"name": "Sözleşme İnceleme Hizmeti", "quantity": 1.0, "unit_price": 8500.0, "total": 8500.0}],
            "tax_amount": 1700.0,
            "total_amount": 10200.0,
        },
    ),
    (
        "inv_18",
        """Kardelen Çiçekçilik
Fatura No: KRD-2026-44 | Tarih: 03 Ekim 2026
Orkide Aranjmanı 2 adet toplam 1.900,00 TL
KDV (%20): 380,00 TL
Toplam: 2.280,00 TL""",
        {
            "vendor": "Kardelen Çiçekçilik",
            "buyer": None,
            "invoice_no": "KRD-2026-44",
            "date": "2026-10-03",
            "items": [{"name": "Orkide Aranjmanı", "quantity": 2.0, "unit_price": None, "total": 1900.0}],
            "tax_amount": 380.0,
            "total_amount": 2280.0,
        },
    ),
    (
        "inv_19",
        """SATICI: Çukurova Ambalaj Ltd. Şti.
ALICI: Güney İhracat A.Ş.
FATURA NO: CKR-2026-218 | TARİH: 15.10.2026
Oluklu Mukavva Koli | 200 Adet | Birim: 18,50 TL | Tutar: 3.700,00 TL
Streç Film Rulo | 20 Adet | Birim: 95,00 TL | Tutar: 1.900,00 TL
KDV (%20): 1.120,00 TL | GENEL TOPLAM: 6.720,00 TL""",
        {
            "vendor": "Çukurova Ambalaj Ltd. Şti.",
            "buyer": "Güney İhracat A.Ş.",
            "invoice_no": "CKR-2026-218",
            "date": "2026-10-15",
            "items": [
                {"name": "Oluklu Mukavva Koli", "quantity": 200.0, "unit_price": 18.5, "total": 3700.0},
                {"name": "Streç Film Rulo", "quantity": 20.0, "unit_price": 95.0, "total": 1900.0},
            ],
            "tax_amount": 1120.0,
            "total_amount": 6720.0,
        },
    ),
    (
        "inv_20",
        """SATICI: Siber Kalkan Güvenlik A.Ş.
ALICI: Finansal Çözümler A.Ş.
FATURA NO: SKG-2026-701 | TARİH: 27.10.2026
Sızma Testi (Penetration Test) - 1 Adet x 14.500,00 TL = 14.500,00 TL
Güvenlik Raporlama - 1 Adet x 2.500,00 TL = 2.500,00 TL
KDV (%20): 3.400,00 TL
GENEL TOPLAM: 20.400,00 TL""",
        {
            "vendor": "Siber Kalkan Güvenlik A.Ş.",
            "buyer": "Finansal Çözümler A.Ş.",
            "invoice_no": "SKG-2026-701",
            "date": "2026-10-27",
            "items": [
                {"name": "Sızma Testi (Penetration Test)", "quantity": 1.0, "unit_price": 14500.0, "total": 14500.0},
                {"name": "Güvenlik Raporlama", "quantity": 1.0, "unit_price": 2500.0, "total": 2500.0},
            ],
            "tax_amount": 3400.0,
            "total_amount": 20400.0,
        },
    ),
    (
        "inv_21",
        """SAYIN: Elif Yılmaz
FATURA NO: RTY-2026-083 | TARİH: 08/11/2026
Satıcı: Rota Turizm Seyahat Acentesi
Otel Konaklama (3 Gece x 2.100,00 TL) = 6.300,00 TL
KDV (%10): 630,00 TL
Toplam Ödeme: 6.930,00 TL""",
        {
            "vendor": "Rota Turizm Seyahat Acentesi",
            "buyer": "Elif Yılmaz",
            "invoice_no": "RTY-2026-083",
            "date": "2026-11-08",
            "items": [{"name": "Otel Konaklama", "quantity": 3.0, "unit_price": 2100.0, "total": 6300.0}],
            "tax_amount": 630.0,
            "total_amount": 6930.0,
        },
    ),
    (
        "inv_22",
        """Lodos Elektrik Malzemeleri Ltd. Şti.
Alıcı: Şafak Yapı Kooperatifi
Fatura No: LDS-519 | Tarih: 19.11.2026
LED Panel Armatür - 12 Adet x 275,00 TL = 3.300,00 TL
Bakır Kablo (Metre) - 50 Adet x 32,00 TL = 1.600,00 TL
KDV (%20): 980,00 TL
GENEL TOPLAM: 5.880,00 TL""",
        {
            "vendor": "Lodos Elektrik Malzemeleri Ltd. Şti.",
            "buyer": "Şafak Yapı Kooperatifi",
            "invoice_no": "LDS-519",
            "date": "2026-11-19",
            "items": [
                {"name": "LED Panel Armatür", "quantity": 12.0, "unit_price": 275.0, "total": 3300.0},
                {"name": "Bakır Kablo (Metre)", "quantity": 50.0, "unit_price": 32.0, "total": 1600.0},
            ],
            "tax_amount": 980.0,
            "total_amount": 5880.0,
        },
    ),
    (
        "inv_23",
        """Marmaris Yat Bakım Atölyesi
Fatura No: MYB-2026-014 | Tarih: 02.12.2026
Alıcı: Ege Marin Kulübü
Tekne Zehirli Boya Uygulaması | 2.5 Saat | Birim: 1.200,00 TL | Tutar: 3.000,00 TL
KDV (%20): 600,00 TL
Genel Toplam: 3.600,00 TL""",
        {
            "vendor": "Marmaris Yat Bakım Atölyesi",
            "buyer": "Ege Marin Kulübü",
            "invoice_no": "MYB-2026-014",
            "date": "2026-12-02",
            "items": [{"name": "Tekne Zehirli Boya Uygulaması", "quantity": 2.5, "unit_price": 1200.0, "total": 3000.0}],
            "tax_amount": 600.0,
            "total_amount": 3600.0,
        },
    ),
    (
        "inv_24",
        """SATICI: Doğu Veri Merkezi A.Ş.
ALICI: Yeni Nesil Fintech A.Ş.
FATURA NO: DVM-2026-1024 | TARİH: 14.12.2026
Kabin Kiralama (42U) - 1 Adet x 12.000,00 TL = 12.000,00 TL
10 Gbps Hat Ücreti - 1 Adet x 3.500,00 TL = 3.500,00 TL
KDV (%20): 3.100,00 TL
GENEL TOPLAM: 18.600,00 TL""",
        {
            "vendor": "Doğu Veri Merkezi A.Ş.",
            "buyer": "Yeni Nesil Fintech A.Ş.",
            "invoice_no": "DVM-2026-1024",
            "date": "2026-12-14",
            "items": [
                {"name": "Kabin Kiralama (42U)", "quantity": 1.0, "unit_price": 12000.0, "total": 12000.0},
                {"name": "10 Gbps Hat Ücreti", "quantity": 1.0, "unit_price": 3500.0, "total": 3500.0},
            ],
            "tax_amount": 3100.0,
            "total_amount": 18600.0,
        },
    ),
]


def main() -> None:
    """Validate and write all 24 synthetic invoice cases to eval/data/."""
    EVAL_DATA_DIR.mkdir(parents=True, exist_ok=True)
    for case_id, raw_text, expected in CASES:
        InvoiceData.model_validate(expected)
        case_dir = EVAL_DATA_DIR / case_id
        case_dir.mkdir(parents=True, exist_ok=True)
        (case_dir / "input.txt").write_text(raw_text.strip() + "\n", encoding="utf-8")
        (case_dir / "expected.json").write_text(
            json.dumps(expected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print(f"Generated and schema-validated {len(CASES)} cases in {EVAL_DATA_DIR}")


if __name__ == "__main__":
    main()
