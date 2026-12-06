import csv
from collections import defaultdict
from pathlib import Path


def clean_text(value: str | None) -> str:
    return (value or "").strip().title()


def run_etl(
    input_path: Path,
    clean_output_path: Path,
    summary_output_path: Path,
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

    # 3. LOAD: Temiz sipariş verisini yaz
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

    # Şehir bazlı özet tablosunu yaz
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

    total_revenue = sum(item["total_amount"] for item in valid_orders)
    print(f"Geçerli sipariş sayısı: {len(valid_orders)}")
    print(f"Elenen hatalı kayıt sayısı: {skipped_rows}")
    print(f"Toplam net ciro: {total_revenue:.2f}")
    print(f"Temiz çıktı: {clean_output_path}")
    print(f"Şehir özeti: {summary_output_path}")


if __name__ == "__main__":
    base_dir = Path(__file__).parent
    run_etl(
        input_path=base_dir / "orders_raw.csv",
        clean_output_path=base_dir / "orders_clean.csv",
        summary_output_path=base_dir / "city_summary.csv",
    )