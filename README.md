# Sipariş Verisi ETL Hattı (Python)

Bu proje, ham CSV sipariş verisini okuyup temizleyen, geçersiz kayıtları eleyen ve hem temiz sipariş listesi hem de şehir bazlı ciro özeti üreten basit bir **ETL (Extract – Transform – Load)** uygulamasıdır.

## Veri Akışı

1. **Extract:** `orders_raw.csv` dosyasındaki ham kayıtları okur.
2. **Transform:** Metinlerdeki fazla boşlukları ve harf uyumsuzluklarını düzeltir; eksik şehir/fiyat veya negatif/sıfır adet gibi hatalı kayıtları eler ve sipariş toplam tutarını hesaplar.
3. **Load:** Geçerli kayıtları `orders_clean.csv` dosyasına, şehir bazlı sipariş sayısı ve ciro özetini ise `city_summary.csv` dosyasına yazar.

## Çalıştırma

```bash
python etl_pipeline.py
## Veritabanı ve SQL Analizi

Temizlenen kayıtlar `orders.db` içindeki `clean_orders` tablosuna yüklenir ve çalıştırıldığında şehir bazlı ciro sıralaması ile `1000 TL` ve üzeri siparişleri SQL sorgularıyla raporlar.