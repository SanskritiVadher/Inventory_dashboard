"""
Inventory Management Dashboard
--------------------------------
A Streamlit + Plotly dashboard covering:
- Stock levels
- Low stock alerts
- Category analysis
- Supplier analysis
- Inventory valuation

Run with:
    streamlit run app.py

To deploy on Streamlit Community Cloud, push this file (plus requirements.txt)
to a GitHub repo and point Streamlit Cloud at app.py.
"""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ----------------------------------------------------------------------------
# Page config
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="Inventory Management Dashboard",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------------------------------------------------------
# Synthetic data generation (cached so it's stable across reruns)
# ----------------------------------------------------------------------------
CATEGORIES = ["Electronics", "Apparel", "Groceries", "Home & Kitchen", "Toys", "Stationery"]

SUPPLIERS = [
    "Sharma Distributors", "Global Trade Co.", "Jaipur Wholesale Hub",
    "Prime Logistics", "Bharat Supply Chain", "Metro Traders",
]

PRODUCT_NAMES = {
    "Electronics": ["Wireless Mouse", "USB-C Cable", "Bluetooth Speaker", "Power Bank", "LED Bulb Smart", "Earbuds"],
    "Apparel": ["Cotton T-Shirt", "Denim Jeans", "Formal Shirt", "Hoodie", "Socks Pack", "Cap"],
    "Groceries": ["Basmati Rice 5kg", "Sunflower Oil 1L", "Wheat Flour 10kg", "Sugar 1kg", "Tea Leaves 500g", "Pulses Mix"],
    "Home & Kitchen": ["Non-stick Pan", "Steel Water Bottle", "Storage Container Set", "Cutting Board", "Mixer Jar", "Table Lamp"],
    "Toys": ["Building Blocks", "Remote Car", "Puzzle Set", "Soft Toy Bear", "Board Game", "Action Figure"],
    "Stationery": ["Notebook A5", "Gel Pen Pack", "Sticky Notes", "Highlighter Set", "File Folder", "Desk Organizer"],
}


@st.cache_data
def generate_inventory_data(seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    sku_counter = 1000

    for category in CATEGORIES:
        for product in PRODUCT_NAMES[category]:
            sku_counter += 1
            supplier = rng.choice(SUPPLIERS)
            unit_cost = round(rng.uniform(50, 2500), 2)
            markup = rng.uniform(1.2, 2.0)
            unit_price = round(unit_cost * markup, 2)

            reorder_point = int(rng.integers(15, 60))
            stock_qty = int(rng.integers(0, 200))

            # Bias some products deliberately low/out of stock for realism
            if rng.random() < 0.15:
                stock_qty = int(rng.integers(0, reorder_point))  # low stock
            if rng.random() < 0.05:
                stock_qty = 0  # out of stock

            lead_time_days = int(rng.integers(2, 21))
            last_restock_days_ago = int(rng.integers(1, 90))

            rows.append(
                {
                    "SKU": f"SKU-{sku_counter}",
                    "Product": product,
                    "Category": category,
                    "Supplier": supplier,
                    "Stock Qty": stock_qty,
                    "Reorder Point": reorder_point,
                    "Unit Cost (₹)": unit_cost,
                    "Unit Price (₹)": unit_price,
                    "Lead Time (days)": lead_time_days,
                    "Last Restock (days ago)": last_restock_days_ago,
                }
            )

    df = pd.DataFrame(rows)
    df["Inventory Value (₹)"] = (df["Stock Qty"] * df["Unit Cost (₹)"]).round(2)
    df["Potential Revenue (₹)"] = (df["Stock Qty"] * df["Unit Price (₹)"]).round(2)

    def status(row):
        if row["Stock Qty"] == 0:
            return "Out of Stock"
        elif row["Stock Qty"] <= row["Reorder Point"]:
            return "Low Stock"
        else:
            return "In Stock"

    df["Stock Status"] = df.apply(status, axis=1)
    return df


df = generate_inventory_data()

# ----------------------------------------------------------------------------
# Sidebar filters
# ----------------------------------------------------------------------------
st.sidebar.title("📦 Filters")

selected_categories = st.sidebar.multiselect(
    "Category", options=sorted(df["Category"].unique()), default=sorted(df["Category"].unique())
)

selected_suppliers = st.sidebar.multiselect(
    "Supplier", options=sorted(df["Supplier"].unique()), default=sorted(df["Supplier"].unique())
)

selected_status = st.sidebar.multiselect(
    "Stock Status",
    options=["In Stock", "Low Stock", "Out of Stock"],
    default=["In Stock", "Low Stock", "Out of Stock"],
)

search_term = st.sidebar.text_input("Search product or SKU")

st.sidebar.markdown("---")
st.sidebar.caption("Data is synthetically generated for demo purposes. Replace `generate_inventory_data()` with a real data source (CSV, database, or API) to go live.")

# Apply filters
filtered_df = df[
    df["Category"].isin(selected_categories)
    & df["Supplier"].isin(selected_suppliers)
    & df["Stock Status"].isin(selected_status)
]

if search_term:
    mask = (
        filtered_df["Product"].str.contains(search_term, case=False, na=False)
        | filtered_df["SKU"].str.contains(search_term, case=False, na=False)
    )
    filtered_df = filtered_df[mask]

# ----------------------------------------------------------------------------
# Header + KPI row
# ----------------------------------------------------------------------------
st.title("📦 Inventory Management Dashboard")
st.caption("Stock levels, low stock alerts, category & supplier analysis, and inventory valuation — all in one place.")

total_skus = len(filtered_df)
total_units = int(filtered_df["Stock Qty"].sum())
total_value = filtered_df["Inventory Value (₹)"].sum()
low_stock_count = (filtered_df["Stock Status"] == "Low Stock").sum()
out_of_stock_count = (filtered_df["Stock Status"] == "Out of Stock").sum()

kpi_cols = st.columns(5)
kpi_cols[0].metric("Total SKUs", f"{total_skus:,}")
kpi_cols[1].metric("Total Units in Stock", f"{total_units:,}")
kpi_cols[2].metric("Inventory Value", f"₹{total_value:,.0f}")
kpi_cols[3].metric("Low Stock Items", f"{low_stock_count:,}", delta=None)
kpi_cols[4].metric("Out of Stock Items", f"{out_of_stock_count:,}", delta=None)

st.markdown("---")

# ----------------------------------------------------------------------------
# Tabs
# ----------------------------------------------------------------------------
tab_stock, tab_alerts, tab_category, tab_supplier, tab_valuation = st.tabs(
    ["📊 Stock Levels", "🚨 Low Stock Alerts", "🗂️ Category Analysis", "🤝 Supplier Analysis", "💰 Inventory Valuation"]
)

# --- Tab 1: Stock Levels -----------------------------------------------------
with tab_stock:
    st.subheader("Stock Levels by Product")

    col1, col2 = st.columns([2, 1])

    with col1:
        fig_stock = px.bar(
            filtered_df.sort_values("Stock Qty", ascending=True),
            x="Stock Qty",
            y="Product",
            color="Stock Status",
            orientation="h",
            color_discrete_map={
                "In Stock": "#2E8B57",
                "Low Stock": "#F4A300",
                "Out of Stock": "#D62728",
            },
            hover_data=["SKU", "Category", "Supplier", "Reorder Point"],
            height=max(400, 20 * len(filtered_df)),
        )
        fig_stock.update_layout(margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig_stock, use_container_width=True)

    with col2:
        status_counts = filtered_df["Stock Status"].value_counts().reset_index()
        status_counts.columns = ["Stock Status", "Count"]
        fig_donut = px.pie(
            status_counts,
            names="Stock Status",
            values="Count",
            hole=0.55,
            color="Stock Status",
            color_discrete_map={
                "In Stock": "#2E8B57",
                "Low Stock": "#F4A300",
                "Out of Stock": "#D62728",
            },
        )
        fig_donut.update_layout(margin=dict(l=0, r=0, t=10, b=0), showlegend=True)
        st.plotly_chart(fig_donut, use_container_width=True)

    st.subheader("Full Inventory Table")
    st.dataframe(
        filtered_df[
            [
                "SKU", "Product", "Category", "Supplier", "Stock Qty",
                "Reorder Point", "Stock Status", "Unit Cost (₹)", "Unit Price (₹)",
                "Lead Time (days)", "Last Restock (days ago)",
            ]
        ].sort_values("Stock Qty"),
        use_container_width=True,
        hide_index=True,
    )

# --- Tab 2: Low Stock Alerts --------------------------------------------------
with tab_alerts:
    st.subheader("🚨 Items Needing Attention")

    alert_df = filtered_df[filtered_df["Stock Status"].isin(["Low Stock", "Out of Stock"])].sort_values(
        "Stock Qty"
    )

    if alert_df.empty:
        st.success("No low stock or out-of-stock items match the current filters. 🎉")
    else:
        out_of_stock_df = alert_df[alert_df["Stock Status"] == "Out of Stock"]
        low_stock_df = alert_df[alert_df["Stock Status"] == "Low Stock"]

        if not out_of_stock_df.empty:
            st.error(f"⛔ {len(out_of_stock_df)} item(s) are OUT OF STOCK")
            st.dataframe(
                out_of_stock_df[["SKU", "Product", "Category", "Supplier", "Reorder Point", "Lead Time (days)"]],
                use_container_width=True,
                hide_index=True,
            )

        if not low_stock_df.empty:
            st.warning(f"⚠️ {len(low_stock_df)} item(s) are LOW ON STOCK (at or below reorder point)")
            st.dataframe(
                low_stock_df[
                    ["SKU", "Product", "Category", "Supplier", "Stock Qty", "Reorder Point", "Lead Time (days)"]
                ],
                use_container_width=True,
                hide_index=True,
            )

        fig_alert = px.scatter(
            alert_df,
            x="Reorder Point",
            y="Stock Qty",
            color="Stock Status",
            size="Lead Time (days)",
            hover_data=["Product", "Supplier"],
            color_discrete_map={"Low Stock": "#F4A300", "Out of Stock": "#D62728"},
            title="Stock Qty vs Reorder Point (bubble size = lead time)",
        )
        fig_alert.add_shape(
            type="line",
            x0=0, y0=0,
            x1=alert_df["Reorder Point"].max() + 5,
            y1=alert_df["Reorder Point"].max() + 5,
            line=dict(color="gray", dash="dash"),
        )
        st.plotly_chart(fig_alert, use_container_width=True)

# --- Tab 3: Category Analysis -------------------------------------------------
with tab_category:
    st.subheader("Category Breakdown")

    cat_summary = (
        filtered_df.groupby("Category")
        .agg(
            SKUs=("SKU", "count"),
            Total_Units=("Stock Qty", "sum"),
            Inventory_Value=("Inventory Value (₹)", "sum"),
            Avg_Unit_Price=("Unit Price (₹)", "mean"),
        )
        .reset_index()
        .sort_values("Inventory_Value", ascending=False)
    )

    col1, col2 = st.columns(2)

    with col1:
        fig_cat_value = px.bar(
            cat_summary,
            x="Category",
            y="Inventory_Value",
            color="Category",
            text_auto=".2s",
            title="Inventory Value by Category",
        )
        fig_cat_value.update_layout(showlegend=False)
        st.plotly_chart(fig_cat_value, use_container_width=True)

    with col2:
        fig_cat_units = px.bar(
            cat_summary,
            x="Category",
            y="Total_Units",
            color="Category",
            text_auto=True,
            title="Total Units by Category",
        )
        fig_cat_units.update_layout(showlegend=False)
        st.plotly_chart(fig_cat_units, use_container_width=True)

    fig_treemap = px.treemap(
        filtered_df,
        path=["Category", "Product"],
        values="Inventory Value (₹)",
        color="Stock Status",
        color_discrete_map={
            "In Stock": "#2E8B57",
            "Low Stock": "#F4A300",
            "Out of Stock": "#D62728",
            "(?)": "#CCCCCC",
        },
        title="Inventory Value Treemap (Category → Product)",
    )
    st.plotly_chart(fig_treemap, use_container_width=True)

    st.subheader("Category Summary Table")
    st.dataframe(
        cat_summary.rename(
            columns={
                "SKUs": "SKUs",
                "Total_Units": "Total Units",
                "Inventory_Value": "Inventory Value (₹)",
                "Avg_Unit_Price": "Avg Unit Price (₹)",
            }
        ).round(2),
        use_container_width=True,
        hide_index=True,
    )

# --- Tab 4: Supplier Analysis --------------------------------------------------
with tab_supplier:
    st.subheader("Supplier Performance")

    sup_summary = (
        filtered_df.groupby("Supplier")
        .agg(
            SKUs=("SKU", "count"),
            Total_Units=("Stock Qty", "sum"),
            Inventory_Value=("Inventory Value (₹)", "sum"),
            Avg_Lead_Time=("Lead Time (days)", "mean"),
            Low_Stock_Items=("Stock Status", lambda s: (s == "Low Stock").sum()),
            Out_of_Stock_Items=("Stock Status", lambda s: (s == "Out of Stock").sum()),
        )
        .reset_index()
        .sort_values("Inventory_Value", ascending=False)
    )

    col1, col2 = st.columns(2)

    with col1:
        fig_sup_value = px.bar(
            sup_summary,
            x="Supplier",
            y="Inventory_Value",
            color="Supplier",
            text_auto=".2s",
            title="Inventory Value by Supplier",
        )
        fig_sup_value.update_layout(showlegend=False, xaxis_tickangle=-30)
        st.plotly_chart(fig_sup_value, use_container_width=True)

    with col2:
        fig_lead = px.bar(
            sup_summary,
            x="Supplier",
            y="Avg_Lead_Time",
            color="Supplier",
            text_auto=".1f",
            title="Average Lead Time by Supplier (days)",
        )
        fig_lead.update_layout(showlegend=False, xaxis_tickangle=-30)
        st.plotly_chart(fig_lead, use_container_width=True)

    fig_risk = px.scatter(
        sup_summary,
        x="Avg_Lead_Time",
        y="Inventory_Value",
        size="SKUs",
        color="Supplier",
        hover_data=["Low_Stock_Items", "Out_of_Stock_Items"],
        title="Supplier Risk Map: Lead Time vs Inventory Value (bubble size = # SKUs)",
    )
    st.plotly_chart(fig_risk, use_container_width=True)

    st.subheader("Supplier Summary Table")
    st.dataframe(
        sup_summary.rename(
            columns={
                "SKUs": "SKUs",
                "Total_Units": "Total Units",
                "Inventory_Value": "Inventory Value (₹)",
                "Avg_Lead_Time": "Avg Lead Time (days)",
                "Low_Stock_Items": "Low Stock Items",
                "Out_of_Stock_Items": "Out of Stock Items",
            }
        ).round(2),
        use_container_width=True,
        hide_index=True,
    )

# --- Tab 5: Inventory Valuation ------------------------------------------------
with tab_valuation:
    st.subheader("Inventory Valuation Overview")

    val_col1, val_col2, val_col3 = st.columns(3)
    val_col1.metric("Total Cost Value", f"₹{filtered_df['Inventory Value (₹)'].sum():,.0f}")
    val_col2.metric("Potential Revenue (if sold)", f"₹{filtered_df['Potential Revenue (₹)'].sum():,.0f}")
    potential_profit = filtered_df["Potential Revenue (₹)"].sum() - filtered_df["Inventory Value (₹)"].sum()
    val_col3.metric("Potential Gross Profit", f"₹{potential_profit:,.0f}")

    col1, col2 = st.columns(2)

    with col1:
        top_value_products = filtered_df.nlargest(10, "Inventory Value (₹)")
        fig_top_value = px.bar(
            top_value_products,
            x="Inventory Value (₹)",
            y="Product",
            orientation="h",
            color="Category",
            title="Top 10 Products by Inventory Value",
        )
        fig_top_value.update_layout(yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig_top_value, use_container_width=True)

    with col2:
        fig_cost_vs_price = px.scatter(
            filtered_df,
            x="Unit Cost (₹)",
            y="Unit Price (₹)",
            color="Category",
            size="Stock Qty",
            hover_data=["Product", "Supplier"],
            title="Unit Cost vs Unit Price (bubble size = stock qty)",
        )
        max_val = max(filtered_df["Unit Cost (₹)"].max(), filtered_df["Unit Price (₹)"].max())
        fig_cost_vs_price.add_shape(
            type="line", x0=0, y0=0, x1=max_val, y1=max_val, line=dict(color="gray", dash="dash")
        )
        st.plotly_chart(fig_cost_vs_price, use_container_width=True)

    fig_value_by_status = px.bar(
        filtered_df.groupby("Stock Status")["Inventory Value (₹)"].sum().reset_index(),
        x="Stock Status",
        y="Inventory Value (₹)",
        color="Stock Status",
        color_discrete_map={
            "In Stock": "#2E8B57",
            "Low Stock": "#F4A300",
            "Out of Stock": "#D62728",
        },
        text_auto=".2s",
        title="Inventory Value Locked in Each Stock Status",
    )
    st.plotly_chart(fig_value_by_status, use_container_width=True)

    st.download_button(
        "⬇️ Download Filtered Inventory as CSV",
        data=filtered_df.to_csv(index=False).encode("utf-8"),
        file_name="inventory_filtered.csv",
        mime="text/csv",
    )

st.markdown("---")
st.caption("Built with Streamlit + Plotly · Synthetic demo data")
