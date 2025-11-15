import streamlit as st
import pandas as pd
import os
import json
from datetime import datetime, date
import calendar
import plotly.express as px

# ---------------------------
# Constants
# ---------------------------
DATA_FILE = "expenses.csv"
SETTINGS_FILE = "settings.json"
CURRENCY_SYMBOL = "₹"

# ---------------------------
# Data Handling
# ---------------------------
def load_data():
    """Load expenses data from CSV (no caching to avoid stale reads)."""
    if os.path.exists(DATA_FILE):
        # parse_dates ensures Date column becomes datetime64
        return pd.read_csv(DATA_FILE, parse_dates=["Date"])
    else:
        # create with Date as datetime dtype for consistency
        df = pd.DataFrame(columns=["Date", "Category", "Amount", "Method"])
        return df

def save_data(df: pd.DataFrame):
    """Save expenses data to CSV (ensure Date column is in ISO format)."""
    if "Date" in df.columns:
        # convert to date-only ISO strings so CSV is consistent
        try:
            df = df.copy()
            df["Date"] = pd.to_datetime(df["Date"], errors="coerce").dt.date
        except Exception:
            pass
    df.to_csv(DATA_FILE, index=False)



st.write("")


def load_settings():
    """Load or initialize settings from JSON."""
    default = {
        "currency": "₹",
        "categories": ["Food", "Transport", "Entertainment", "Bills", "Shopping", "Other"],
        "budgets": {}
    }
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                for k, v in default.items():
                    if k not in data:
                        data[k] = v
                return data
        except Exception:
            return default
    return default

def save_settings(settings: dict):
    """Save settings to JSON."""
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)

def get_month_start_end(d: date) -> tuple[datetime, datetime]:
    """Get start and end of month for given date."""
    start = datetime(d.year, d.month, 1)
    last_day = calendar.monthrange(d.year, d.month)[1]
    end = datetime(d.year, d.month, last_day, 23, 59, 59)
    return start, end

# ---------------------------
# UI Sections
# ---------------------------
def budget_page(settings: dict):
    st.header("Budget")
    st.caption(f"Set monthly budgets per category (currency: {CURRENCY_SYMBOL})")

    categories = settings.get("categories", [])
    if not categories:
        categories = ["Food", "Transport", "Entertainment", "Bills", "Shopping", "Other"]

    budgets = settings.get("budgets", {})
    cols = st.columns(2)
    new_budgets = {}

    for idx, cat in enumerate(categories):
        with cols[idx % 2]:
            new_budgets[cat] = st.number_input(
                f"Budget for {cat} ({CURRENCY_SYMBOL})",
                min_value=0.0,
                value=float(budgets.get(cat, 0.0)),
                step=100.0
            )

    if st.button("Save Budgets"):
        settings["budgets"] = new_budgets
        save_settings(settings)
        st.success("Budgets saved successfully!")

def add_expense(settings: dict):
    st.header("Add Expense")
    with st.form("add_expense_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            in_date = st.date_input("Date", datetime.today())
            category = st.selectbox("Category", settings["categories"])
        with col2:
            amount = st.number_input("Amount", min_value=0.0, format="%.2f")
            method = st.selectbox("Payment Method", ["Card", "Cash", "UPI", "Bank", "Other"])

        submitted = st.form_submit_button("Add Expense")

    if submitted:
        # Ensure Date is stored as a pandas-compatible datetime
        new_expense = pd.DataFrame(
            [[pd.to_datetime(in_date), category, float(amount), method]],
            columns=["Date", "Category", "Amount", "Method"]
        )

        # Read the latest file, append and save
        df = load_data()
        # if df has no Date dtype yet, ensure dtype consistency
        if "Date" in df.columns and not pd.api.types.is_datetime64_any_dtype(df["Date"]):
            df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

        df = pd.concat([df, new_expense], ignore_index=True)
        save_data(df)

        st.success("✅ Expense added successfully!")

        # Rerun to show fresh data immediately
        st.rerun()


def view_expenses(settings: dict):
    st.header("View Expenses")

    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("🔄 Refresh", help="Reload latest data"):
            st.experimental_rerun()

    df = load_data()

    if df.empty:
        st.info("No expenses recorded yet.")
        return

    # Ensure datetime dtype
    if "Date" in df.columns and not pd.api.types.is_datetime64_any_dtype(df["Date"]):
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

    with st.expander("Filters", expanded=True):
        colf1, colf2 = st.columns(2)
        with colf1:
            category_filter = st.multiselect("Filter by Category", sorted(df["Category"].dropna().unique().tolist()))
        with colf2:
            today = datetime.today().date()
            month_start, month_end = get_month_start_end(today)
            # streamlit date_input returns date objects
            date_range = st.date_input("Select Date Range", [month_start.date(), month_end.date()])

    if category_filter:
        df = df[df["Category"].isin(category_filter)]
    if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
        # convert date_range to datetimes for comparison
        start = pd.to_datetime(date_range[0])
        end = pd.to_datetime(date_range[1])
        df = df[(df["Date"] >= start) & (df["Date"] <= end)]

    st.subheader("All Expenses")
    primary_cols = [c for c in ["Date", "Category", "Amount", "Method"] if c in df.columns]
    df_display = df.sort_values("Date", ascending=False)[primary_cols].copy()

    # Show formatted Date column as date-only for readability
    if "Date" in df_display.columns:
        df_display["Date"] = pd.to_datetime(df_display["Date"], errors="coerce").dt.date

    edited = st.data_editor(
        df_display,
        use_container_width=True,
        num_rows="dynamic",
        hide_index=True,
    )

    if st.button("Save Changes"):
        # Convert edited Date back to ISO before saving
        if "Date" in edited.columns:
            edited["Date"] = pd.to_datetime(edited["Date"], errors="coerce").dt.date
        save_data(edited)
        st.success("Changes saved successfully!")
        st.experimental_rerun()

    c1, c2 = st.columns(2)
    with c1:
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button("Download CSV", data=csv, file_name="expenses_filtered.csv", mime="text/csv")
    with c2:
        if st.button("Clear All Data", type="secondary"):
            save_data(pd.DataFrame(columns=["Date", "Category", "Amount", "Method"]))
            st.warning("All data cleared.")
            st.experimental_rerun()

def analytics(settings: dict):
    st.header("Analytics")

    df = load_data()

    if df.empty:
        st.info("No data available for analytics.")
        return

    # Ensure datetime dtype
    if "Date" in df.columns and not pd.api.types.is_datetime64_any_dtype(df["Date"]):
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

    currency = CURRENCY_SYMBOL
    today = datetime.today().date()
    month_start, month_end = get_month_start_end(today)
    # consider transactions within the current month
    df_month = df[(df["Date"] >= month_start) & (df["Date"] <= month_end)]

    total = df["Amount"].sum()
    total_month = df_month["Amount"].sum()

    # Average spend per day so far this month (including zero-spend days)
    days_passed = (today - month_start.date()).days + 1
    avg_daily = total_month / max(1, days_passed)

    k1, k2, k3 = st.columns(3)
    with k1:
        st.metric("Total Spent", f"{currency}{total:,.2f}")
    with k2:
        st.metric("This Month", f"{currency}{total_month:,.2f}")
    with k3:
        st.metric("Avg Daily Spend (so far)", f"{currency}{avg_daily:,.2f}")

    st.subheader("Budgets (This Month)")
    budgets = settings.get("budgets", {})
    if budgets:
        for cat, budget in budgets.items():
            if budget and budget > 0:
                spent = df_month[df_month["Category"] == cat]["Amount"].sum()
                pct = min(100, int(spent / budget * 100)) if budget else 0
                st.progress(pct, text=f"{cat}: {currency}{spent:,.2f} / {currency}{budget:,.2f} ({pct}%)")
    else:
        st.caption("No budgets set yet. Configure them in the Budget tab.")

    st.markdown("---")

    # Category breakdown uses full data
    cat_fig = px.pie(df, values="Amount", names="Category", title="Expenses by Category")
    st.plotly_chart(cat_fig, use_container_width=True)

    # Monthly trend (fill missing months with 0 and show at least last 6 months)
    df_sorted = df.sort_values("Date").copy()
    df_sorted["Month"] = df_sorted["Date"].dt.to_period("M").dt.to_timestamp()
    monthly_series = (
        df_sorted.groupby("Month")["Amount"].sum().sort_index()
    )

    if not monthly_series.empty:
        start_idx = monthly_series.index.min()
        # ensure at least 6 months of context (including months with zero spend)
        start_idx = (start_idx - pd.offsets.MonthBegin(5))
        end_idx = monthly_series.index.max()
        full_index = pd.date_range(start=start_idx, end=end_idx, freq="MS")
        monthly_filled = (
            monthly_series.reindex(full_index, fill_value=0.0)
            .rename_axis("Month")
            .reset_index()
        )
        line_fig = px.line(
            monthly_filled,
            x="Month",
            y="Amount",
            title="Monthly Expense Trend",
            markers=True,
        )
        st.plotly_chart(line_fig, use_container_width=True)

# ---------------------------
# Main App
# ---------------------------
st.set_page_config(page_title="Expense Tracker", layout="wide")
st.title("Expense Tracker")

settings = load_settings()

with st.sidebar:
    st.header("Menu")
    menu = st.radio("Navigate", ["Add Expense", "View Expenses", "Analytics", "Budget"])

if menu == "Add Expense":
    add_expense(settings)
elif menu == "View Expenses":
    view_expenses(settings)
elif menu == "Analytics":
    analytics(settings)
else:
    budget_page(settings)
