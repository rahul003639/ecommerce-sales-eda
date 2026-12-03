import pandas as pd


def clean_ecommerce_data(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Clean raw e-commerce order data for EDA and reporting."""
    df = raw_df.copy()

    # 1. Remove duplicate order records
    if "order_id" in df.columns:
        df = df.drop_duplicates(subset=["order_id"], keep="first")

    # 2. Parse dates and compute delivery turnaround days
    for col in ["order_date", "delivery_date"]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    if {"order_date", "delivery_date"}.issubset(df.columns):
        df = df[df["delivery_date"].isna() | (df["delivery_date"] >= df["order_date"])]
        df["delivery_days"] = (df["delivery_date"] - df["order_date"]).dt.days

    # 3. Handle missing values
    if "category" in df.columns:
        df["category"] = df["category"].fillna("Unknown").astype(str).str.strip()
        df.loc[df["category"] == "", "category"] = "Unknown"

    if "discount" in df.columns:
        df["discount"] = pd.to_numeric(df["discount"], errors="coerce")
        df["discount"] = df["discount"].fillna(df["discount"].median()).fillna(0.0)

    if "is_returned" in df.columns:
        df["is_returned"] = pd.to_numeric(df["is_returned"], errors="coerce").fillna(0).astype(int)

    # 4. Filter invalid prices/quantities and calculate order metrics
    if {"price", "quantity"}.issubset(df.columns):
        df["price"] = pd.to_numeric(df["price"], errors="coerce")
        df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
        df = df[(df["price"] > 0) & (df["quantity"] > 0)]

        discount_factor = 1 - df["discount"].clip(lower=0, upper=0.9) if "discount" in df.columns else 1
        df["gross_revenue"] = df["price"] * df["quantity"]
        df["net_revenue"] = (df["gross_revenue"] * discount_factor).round(2)

    return df.reset_index(drop=True)


def summarize_by_category(clean_df: pd.DataFrame) -> pd.DataFrame:
    """Generate category-level summary metrics for EDA."""
    if "category" not in clean_df.columns:
        return pd.DataFrame()

    agg_dict = {}
    if "order_id" in clean_df.columns:
        agg_dict["orders"] = ("order_id", "nunique")
    if "net_revenue" in clean_df.columns:
        agg_dict["net_revenue"] = ("net_revenue", "sum")
    if "is_returned" in clean_df.columns:
        agg_dict["return_rate_pct"] = ("is_returned", lambda s: round(s.mean() * 100, 2))

    if not agg_dict:
        return pd.DataFrame()

    summary = clean_df.groupby("category", as_index=False).agg(**agg_dict)
    if "net_revenue" in summary.columns:
        summary = summary.sort_values("net_revenue", ascending=False)
    return summary


if __name__ == "__main__":
    sample_data = pd.DataFrame({
        "order_id": ["ORD1", "ORD1", "ORD2", "ORD3", "ORD4", "ORD5"],
        "customer_id": ["C1", "C1", "C2", "C1", "C3", "C4"],
        "category": ["Apparel", "Apparel", "Electronics", None, "Home & Kitchen", "Beauty & Care"],
        "order_date": ["2026-08-01", "2026-08-01", "2026-08-02", "2026-08-05", "2026-08-06", "2026-08-07"],
        "delivery_date": ["2026-08-03", "2026-08-03", "2026-08-08", "2026-08-07", "2026-08-09", "2026-08-13"],
        "price": [1200, 1200, 3500, -500, 900, 650],
        "quantity": [1, 1, 1, 1, 2, 1],
        "discount": [0.1, 0.1, None, 0.0, 0.05, 0.0],
        "is_returned": [0, 0, 1, 0, 0, 1],
    })

    cleaned = clean_ecommerce_data(sample_data)
    print("Cleaned Rows:", len(cleaned))
    print("\nCategory Summary:")
    print(summarize_by_category(cleaned).to_string(index=False))
