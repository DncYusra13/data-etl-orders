import csv
import sqlite3
from collections import defaultdict
from pathlib import Path


def clean_text(value: str | None) -> str:
    return (value or "").strip().title()


def save_to_sqlite(db_path: Path, valid_orders: list[dict]) -> None:
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()

        # Tablo yoksa oluştur, varsa temizleyip güncel veriyi yükle
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clean_orders (
                order_id TEXT PRIMARY KEY,
                customer_city TEXT NOT NULL,
                product TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                total_amount REAL NOT NULL
            )
        """)
        cursor.execute("DELETE FROM clean_orders")

        cursor.executemany(
            """
            INSERT INTO clean_orders (
                order_id, customer_city, product, quantity, unit_price, total_amount
            ) VALUES (:order_id, :customer_city, :product, :quantity, :unit_price, :total_amount)
            """,
            valid_orders,
        )
        conn.commit()


def run_sql_analytics(db_path: Path) -> None:
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()

        print("\n--- SQL ANALİZ SONUÇLARI ---")
        # Sorgu 1: Şehirlere göre toplam ciro (En yüksekten en düşüğe)
        cursor.execute("""
            SELECT customer_city, COUNT(*) AS siparis_sayisi, SUM(total_amount) AS toplam_ciro
            FROM clean_orders
            GROUP BY customer_city
            ORDER BY toplam_ciro DESC
        """)
        print("1. Şehir Bazlı Ciro Sıralaması:")
        for city, count, revenue in cursor.fetchall():
            print(f"   - {city}: {count} sipariş | {revenue:.2f} TL")

        # Sorgu 2: 1000 TL üzeri yüksek tutarlı siparişler
        cursor.execute("""
            SELECT order_id, customer_city, product, total_amount
            FROM clean_orders
            WHERE total_amount >= 1000
            ORDER BY total_amount DESC
        """)
        print("\n2. 1000 TL ve Üzeri Siparişler:")
        for oid, city, product, amount in cursor.fetchall():
            print(f"   - Sipariş #{oid} ({city} - {product}): {amount:.2f} TL")


def run_etl(
    input_path: Path,
    clean_output_path: Path,
    summary_output_path: Path,
    db_path: Path,
) -> None:
    valid_orders = []
    skipped_rows = 0
    city_totals = defaultdict(float)
    city_order_counts = defaultdict(int)

    # 1. EXTRACT: Ham CSV verisini oku
    with input_path.open(mode="r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            city = clean_text(row.get("customer_city"))
            product = clean_text(row.get("product"))

            try:
                quantity = int(row.get("quantity", ""))
                unit_price = float(row.get("unit_price", ""))
            except ValueError:
                skipped_rows += 1
                continue

            # 2. TRANSFORM: Veri kalitesi kuralları ve temizleme
            if not city or not product or quantity <= 0 or unit_price <= 0:
                skipped_rows += 1
                continue

            total_amount = round(quantity * unit_price, 2)
            valid_orders.append({
                "order_id": row["order_id"].strip(),
                "customer_city": city,
                "product": product,
                "quantity": quantity,
                "unit_price": round(unit_price, 2),
                "total_amount": total_amount,
            })

            city_totals[city] = round(city_totals[city] + total_amount, 2)
            city_order_counts[city] += 1

    # 3. LOAD: CSV dosyalarına ve SQLite veritabanına yaz
    order_fields = [
        "order_id",
        "customer_city",
        "product",
        "quantity",
        "unit_price",
        "total_amount",
    ]
    with clean_output_path.open(mode="w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=order_fields)
        writer.writeheader()
        writer.writerows(valid_orders)

    summary_rows = [
        {
            "customer_city": city,
            "order_count": city_order_counts[city],
            "total_revenue": city_totals[city],
        }
        for city in sorted(city_totals.keys())
    ]
    summary_fields = ["customer_city", "order_count", "total_revenue"]
    with summary_output_path.open(mode="w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=summary_fields)
        writer.writeheader()
        writer.writerows(summary_rows)

    save_to_sqlite(db_path, valid_orders)

    total_revenue = sum(item["total_amount"] for item in valid_orders)
    print(f"Geçerli sipariş sayısı: {len(valid_orders)}")
    print(f"Elenen hatalı kayıt sayısı: {skipped_rows}")
    print(f"Toplam net ciro: {total_revenue:.2f}")
    print(f"Veritabanı güncellendi: {db_path}")

    run_sql_analytics(db_path)


if __name__ == "__main__":
    base_dir = Path(__file__).parent
    run_etl(
        input_path=base_dir / "orders_raw.csv",
        clean_output_path=base_dir / "orders_clean.csv",
        summary_output_path=base_dir / "city_summary.csv",
        db_path=base_dir / "orders.db",
    )