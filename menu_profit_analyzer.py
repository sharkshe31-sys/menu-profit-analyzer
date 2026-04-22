# ============================================================
#  Menu Profit Analyzer  |  app.py
#  Run with:  streamlit run app.py
#  Requirements: pip install streamlit pandas matplotlib
# ============================================================

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from io import StringIO
import textwrap

# ── Page config ──────────────────────────────────────────────
st.set_page_config(
    page_title="Menu Profit Analyzer",
    page_icon="🍽️",
    layout="wide",
)

# ── Global CSS — modern, premium feel ────────────────────────
st.markdown("""
<style>
/* Font & background */
html, body, [class*="css"] {
    font-family: 'Inter', 'Segoe UI', sans-serif;
    background-color: #0f1117;
    color: #e8eaf0;
}

/* Hide Streamlit chrome clutter */
#MainMenu, footer, header { visibility: hidden; }

/* Top hero banner */
.hero {
    background: linear-gradient(135deg, #1a1f2e 0%, #232940 100%);
    border: 1px solid #2e3450;
    border-radius: 16px;
    padding: 2.2rem 2.5rem;
    margin-bottom: 2rem;
}
.hero h1 { font-size: 2.2rem; font-weight: 700; margin: 0 0 .4rem 0; color: #ffffff; }
.hero p  { font-size: 1.05rem; color: #8b93b0; margin: 0; }

/* Section headers */
.section-header {
    font-size: 1.15rem;
    font-weight: 600;
    color: #c5cadf;
    border-left: 4px solid #5b6af0;
    padding-left: .75rem;
    margin: 2rem 0 1rem 0;
    letter-spacing: .02em;
}

/* Metric cards */
.card-row { display: flex; gap: 1rem; flex-wrap: wrap; margin-bottom: 1.5rem; }
.card {
    flex: 1;
    min-width: 160px;
    background: #1a1f2e;
    border: 1px solid #2b3150;
    border-radius: 14px;
    padding: 1.2rem 1.4rem;
    text-align: center;
}
.card .label { font-size: .78rem; color: #6d758f; text-transform: uppercase; letter-spacing: .08em; }
.card .value { font-size: 1.75rem; font-weight: 700; color: #ffffff; margin-top: .3rem; }
.card .value.green  { color: #4ade80; }
.card .value.red    { color: #f87171; }
.card .value.yellow { color: #facc15; }

/* Summary box */
.summary-box {
    background: linear-gradient(135deg, #1a2340 0%, #1f2942 100%);
    border: 1px solid #2e4080;
    border-radius: 14px;
    padding: 1.6rem 2rem;
    line-height: 1.8;
    font-size: .97rem;
    color: #c8d0e8;
}
.summary-box strong { color: #a5b4fc; }

/* Alert boxes */
.alert-warning {
    background: #2a1f10; border: 1px solid #6b4200;
    border-radius: 10px; padding: .9rem 1.2rem;
    color: #fbbf24; font-size: .9rem; margin-bottom: .6rem;
}
.alert-success {
    background: #0d2218; border: 1px solid #065f46;
    border-radius: 10px; padding: .9rem 1.2rem;
    color: #34d399; font-size: .9rem; margin-bottom: .6rem;
}
.alert-info {
    background: #111c35; border: 1px solid #1e3a8a;
    border-radius: 10px; padding: .9rem 1.2rem;
    color: #93c5fd; font-size: .9rem; margin-bottom: .6rem;
}

/* Divider */
.divider { border: none; border-top: 1px solid #232940; margin: 2rem 0; }

/* Table tweaks */
.dataframe { border-radius: 10px !important; }
</style>
""", unsafe_allow_html=True)


# ── Hero Banner ───────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <h1>🍽️ Menu Profit Analyzer</h1>
  <p>Turn your sales data into profit insights — upload a CSV and get actionable recommendations instantly.</p>
</div>
""", unsafe_allow_html=True)


# ── Expected columns ─────────────────────────────────────────
REQUIRED_COLS = {"Item Name", "Quantity Sold", "Selling Price", "Cost Price", "Date"}


# ── Helper: matplotlib dark chart style ──────────────────────
def set_chart_style(ax, fig):
    fig.patch.set_facecolor("#1a1f2e")
    ax.set_facecolor("#1a1f2e")
    ax.tick_params(colors="#8b93b0", labelsize=9)
    ax.xaxis.label.set_color("#8b93b0")
    ax.yaxis.label.set_color("#8b93b0")
    ax.title.set_color("#c5cadf")
    for spine in ax.spines.values():
        spine.set_edgecolor("#2e3450")


# ── Helper: generate business summary ────────────────────────
def generate_summary(df, enriched):
    total_revenue  = enriched["Revenue"].sum()
    total_profit   = enriched["Profit"].sum()
    overall_margin = (total_profit / total_revenue * 100) if total_revenue else 0
    top_item       = enriched.sort_values("Profit", ascending=False).iloc[0]
    worst_item     = enriched.sort_values("Profit Margin %").iloc[0]
    best_seller    = enriched.sort_values("Quantity Sold", ascending=False).iloc[0]

    hidden_losers = enriched[
        (enriched["Quantity Sold"] >= enriched["Quantity Sold"].quantile(0.6)) &
        (enriched["Profit Margin %"] < 20)
    ]

    margin_label = (
        "healthy" if overall_margin >= 30 else
        "moderate — there is room to improve" if overall_margin >= 15 else
        "concerning and needs immediate attention"
    )

    summary_lines = [
        f"Your menu generated <strong>AED {total_revenue:,.0f}</strong> in revenue "
        f"with a total profit of <strong>AED {total_profit:,.0f}</strong>. "
        f"Your overall profit margin is <strong>{overall_margin:.1f}%</strong>, which is {margin_label}.",

        f"<strong>{top_item['Item Name']}</strong> is your most profitable item "
        f"(margin: {top_item['Profit Margin %']:.1f}%) — consider featuring it prominently on your menu "
        f"and training staff to upsell it.",

        f"<strong>{best_seller['Item Name']}</strong> is your best-seller by volume. "
        + (
            f"Since its margin is {best_seller['Profit Margin %']:.1f}%, it's a strong performer — keep it front and center."
            if best_seller["Profit Margin %"] >= 25
            else f"However, its margin is only {best_seller['Profit Margin %']:.1f}% — review its cost structure or adjust its price slightly."
        ),

        f"<strong>{worst_item['Item Name']}</strong> has the lowest profit margin "
        f"({worst_item['Profit Margin %']:.1f}%). Consider raising its price, reducing its ingredient cost, "
        f"or removing it from the menu entirely.",
    ]

    if not hidden_losers.empty:
        names = ", ".join(f"<strong>{n}</strong>" for n in hidden_losers["Item Name"].tolist()[:3])
        summary_lines.append(
            f"Watch out for hidden losers: {names} sell well but deliver thin margins. "
            f"These items can quietly drain your profits — renegotiate supplier costs or reprice them."
        )

    if overall_margin < 25:
        summary_lines.append(
            "Overall, focus on <strong>reducing food cost</strong> on your top sellers and "
            "<strong>eliminating or repricing</strong> low-margin items. Even a 5% margin improvement "
            "across your top 5 items can significantly boost your monthly profit."
        )

    return "<br><br>".join(f"▸ {line}" for line in summary_lines)


# ── Sidebar: upload ───────────────────────────────────────────
with st.sidebar:
    st.markdown("### 📂 Upload Sales Data")
    uploaded = st.file_uploader("CSV file only", type=["csv"])
    st.markdown("---")
    st.markdown("**Expected columns:**")
    for c in sorted(REQUIRED_COLS):
        st.markdown(f"- `{c}`")
    st.markdown("---")
    st.markdown("**Sample date formats:**  \n`2024-01-15` or `15/01/2024`")

    # Download sample CSV
    sample = textwrap.dedent("""\
        Item Name,Quantity Sold,Selling Price,Cost Price,Date
        Grilled Chicken,45,55,20,2024-01-01
        Beef Burger,38,48,22,2024-01-01
        Caesar Salad,20,35,10,2024-01-02
        Margherita Pizza,60,42,15,2024-01-02
        Lamb Chops,15,110,65,2024-01-03
        Veggie Wrap,28,30,12,2024-01-03
        Cheesecake,50,30,8,2024-01-04
        Pasta Carbonara,33,45,18,2024-01-04
        Fish & Chips,22,52,28,2024-01-05
        Mango Juice,80,18,5,2024-01-05
    """)
    st.download_button(
        "⬇️ Download Sample CSV",
        sample,
        file_name="sample_menu_data.csv",
        mime="text/csv",
    )


# ── Main logic ────────────────────────────────────────────────
if uploaded is None:
    st.info("👈  Upload a CSV file from the sidebar to get started.")
    st.stop()

# ── Load & validate ───────────────────────────────────────────
try:
    df = pd.read_csv(uploaded)
except Exception:
    st.error("❌ Could not read the file. Make sure it is a valid CSV.")
    st.stop()

df.columns = df.columns.str.strip()
missing = REQUIRED_COLS - set(df.columns)
if missing:
    st.error(f"❌ Missing columns: **{', '.join(missing)}**. Please check your CSV.")
    st.stop()

# ── Clean data ────────────────────────────────────────────────
df["Date"] = pd.to_datetime(df["Date"], dayfirst=False, errors="coerce")
for col in ["Quantity Sold", "Selling Price", "Cost Price"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

bad_rows = df[df[["Date","Quantity Sold","Selling Price","Cost Price"]].isnull().any(axis=1)]
if not bad_rows.empty:
    st.warning(f"⚠️ {len(bad_rows)} row(s) had invalid values and were skipped.")
df.dropna(subset=["Date","Quantity Sold","Selling Price","Cost Price"], inplace=True)

if df.empty:
    st.error("No valid data found after cleaning. Please check your file.")
    st.stop()


# ── Enrich: per-item aggregation ─────────────────────────────
enriched = (
    df.groupby("Item Name")
    .agg(
        Quantity_Sold=("Quantity Sold", "sum"),
        Avg_Selling=("Selling Price", "mean"),
        Avg_Cost=("Cost Price", "mean"),
    )
    .reset_index()
    .rename(columns={"Quantity_Sold": "Quantity Sold",
                     "Avg_Selling": "Selling Price",
                     "Avg_Cost": "Cost Price"})
)

enriched["Revenue"]         = enriched["Quantity Sold"] * enriched["Selling Price"]
enriched["Cost"]            = enriched["Quantity Sold"] * enriched["Cost Price"]
enriched["Profit"]          = enriched["Revenue"] - enriched["Cost"]
enriched["Profit Margin %"] = (enriched["Profit"] / enriched["Revenue"] * 100).round(1)


# ── KPI cards ─────────────────────────────────────────────────
total_rev    = enriched["Revenue"].sum()
total_profit = enriched["Profit"].sum()
avg_margin   = (total_profit / total_rev * 100) if total_rev else 0
n_items      = len(enriched)

st.markdown('<div class="section-header">📊 Key Metrics</div>', unsafe_allow_html=True)
st.markdown(f"""
<div class="card-row">
  <div class="card">
    <div class="label">Total Revenue</div>
    <div class="value">AED {total_rev:,.0f}</div>
  </div>
  <div class="card">
    <div class="label">Total Profit</div>
    <div class="value green">AED {total_profit:,.0f}</div>
  </div>
  <div class="card">
    <div class="label">Avg Profit Margin</div>
    <div class="value {'green' if avg_margin>=30 else 'yellow' if avg_margin>=15 else 'red'}">{avg_margin:.1f}%</div>
  </div>
  <div class="card">
    <div class="label">Menu Items</div>
    <div class="value">{n_items}</div>
  </div>
</div>
""", unsafe_allow_html=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)


# ── Data Preview ──────────────────────────────────────────────
with st.expander("🗂️ Raw Data Preview", expanded=False):
    st.dataframe(df.sort_values("Date").reset_index(drop=True), use_container_width=True)


# ── Profitability Table ───────────────────────────────────────
st.markdown('<div class="section-header">💰 Item Profitability Breakdown</div>', unsafe_allow_html=True)
display_cols = ["Item Name","Quantity Sold","Selling Price","Cost Price","Revenue","Cost","Profit","Profit Margin %"]
st.dataframe(
    enriched[display_cols]
    .sort_values("Profit", ascending=False)
    .reset_index(drop=True)
    .style.format({
        "Selling Price": "AED {:.2f}",
        "Cost Price":    "AED {:.2f}",
        "Revenue":       "AED {:.0f}",
        "Cost":          "AED {:.0f}",
        "Profit":        "AED {:.0f}",
        "Profit Margin %": "{:.1f}%",
    })
    .background_gradient(subset=["Profit Margin %"], cmap="RdYlGn"),
    use_container_width=True,
)

st.markdown('<hr class="divider">', unsafe_allow_html=True)


# ── Charts: Top 5 Profitable & Best Sellers ───────────────────
st.markdown('<div class="section-header">📈 Performance Charts</div>', unsafe_allow_html=True)

col1, col2 = st.columns(2)

ACCENT  = "#5b6af0"
GREEN   = "#4ade80"
RED     = "#f87171"
YELLOW  = "#facc15"

with col1:
    st.markdown("**🏆 Top 5 Most Profitable Items**")
    top5 = enriched.nlargest(5, "Profit").sort_values("Profit")
    fig, ax = plt.subplots(figsize=(5.5, 3.5))
    bars = ax.barh(top5["Item Name"], top5["Profit"], color=GREEN, height=0.55)
    ax.bar_label(bars, fmt="AED %.0f", padding=4, color="#c5cadf", fontsize=8)
    ax.set_xlabel("Profit (AED)")
    set_chart_style(ax, fig)
    st.pyplot(fig, use_container_width=True)
    plt.close()

with col2:
    st.markdown("**📉 Top 5 Least Profitable Items**")
    bot5 = enriched.nsmallest(5, "Profit Margin %").sort_values("Profit Margin %")
    fig, ax = plt.subplots(figsize=(5.5, 3.5))
    bars = ax.barh(bot5["Item Name"], bot5["Profit Margin %"], color=RED, height=0.55)
    ax.bar_label(bars, fmt="%.1f%%", padding=4, color="#c5cadf", fontsize=8)
    ax.set_xlabel("Profit Margin %")
    set_chart_style(ax, fig)
    st.pyplot(fig, use_container_width=True)
    plt.close()

col3, col4 = st.columns(2)

with col3:
    st.markdown("**🛒 Best-Selling Items (by Quantity)**")
    top_qty = enriched.nlargest(5, "Quantity Sold").sort_values("Quantity Sold")
    fig, ax = plt.subplots(figsize=(5.5, 3.5))
    bars = ax.barh(top_qty["Item Name"], top_qty["Quantity Sold"], color=ACCENT, height=0.55)
    ax.bar_label(bars, fmt="%d units", padding=4, color="#c5cadf", fontsize=8)
    ax.set_xlabel("Units Sold")
    set_chart_style(ax, fig)
    st.pyplot(fig, use_container_width=True)
    plt.close()

with col4:
    st.markdown("**⚠️ High Sales, Low Margin (Hidden Losers)**")
    threshold_qty    = enriched["Quantity Sold"].quantile(0.6)
    hidden_losers    = enriched[
        (enriched["Quantity Sold"] >= threshold_qty) &
        (enriched["Profit Margin %"] < 20)
    ].sort_values("Profit Margin %")
    if hidden_losers.empty:
        st.success("✅ No hidden losers found — great margin discipline!")
    else:
        fig, ax = plt.subplots(figsize=(5.5, 3.5))
        bars = ax.barh(hidden_losers["Item Name"], hidden_losers["Profit Margin %"],
                       color=YELLOW, height=0.55)
        ax.bar_label(bars, fmt="%.1f%%", padding=4, color="#c5cadf", fontsize=8)
        ax.set_xlabel("Profit Margin %")
        ax.axvline(20, color="#f87171", linestyle="--", linewidth=1, label="20% threshold")
        ax.legend(fontsize=8, labelcolor="#8b93b0", facecolor="#1a1f2e", edgecolor="#2e3450")
        set_chart_style(ax, fig)
        st.pyplot(fig, use_container_width=True)
        plt.close()

st.markdown('<hr class="divider">', unsafe_allow_html=True)


# ── Sales Trend ───────────────────────────────────────────────
st.markdown('<div class="section-header">📅 Sales Trend</div>', unsafe_allow_html=True)

view = st.radio("Group by:", ["Daily", "Weekly"], horizontal=True, label_visibility="collapsed")
df["Revenue_row"] = df["Quantity Sold"] * df["Selling Price"]
df["Profit_row"]  = df["Quantity Sold"] * (df["Selling Price"] - df["Cost Price"])

if view == "Weekly":
    trend = df.groupby(df["Date"].dt.to_period("W").dt.start_time).agg(
        Revenue=("Revenue_row","sum"), Profit=("Profit_row","sum")).reset_index()
else:
    trend = df.groupby("Date").agg(
        Revenue=("Revenue_row","sum"), Profit=("Profit_row","sum")).reset_index()

fig, ax = plt.subplots(figsize=(10, 3.5))
ax.fill_between(trend["Date"], trend["Revenue"], alpha=0.15, color=ACCENT)
ax.fill_between(trend["Date"], trend["Profit"],  alpha=0.15, color=GREEN)
ax.plot(trend["Date"], trend["Revenue"], color=ACCENT, linewidth=2, label="Revenue")
ax.plot(trend["Date"], trend["Profit"],  color=GREEN,  linewidth=2, label="Profit")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"AED {x:,.0f}"))
ax.legend(fontsize=9, labelcolor="#c5cadf", facecolor="#1a1f2e", edgecolor="#2e3450")
set_chart_style(ax, fig)
plt.xticks(rotation=30, ha="right")
st.pyplot(fig, use_container_width=True)
plt.close()

st.markdown('<hr class="divider">', unsafe_allow_html=True)


# ── Rule-based Recommendations ───────────────────────────────
st.markdown('<div class="section-header">💡 Recommendations</div>', unsafe_allow_html=True)

# Promote high-margin items
high_margin = enriched[enriched["Profit Margin %"] >= 40].nlargest(3, "Profit Margin %")
for _, row in high_margin.iterrows():
    st.markdown(
        f'<div class="alert-success">✅ <strong>Promote "{row["Item Name"]}"</strong> — '
        f'{row["Profit Margin %"]:.1f}% margin. Feature it on your menu header, train staff to upsell it.</div>',
        unsafe_allow_html=True,
    )

# Remove / reprice low-margin
low_margin = enriched[enriched["Profit Margin %"] < 15].nsmallest(3, "Profit Margin %")
for _, row in low_margin.iterrows():
    st.markdown(
        f'<div class="alert-warning">⚠️ <strong>Review "{row["Item Name"]}"</strong> — '
        f'only {row["Profit Margin %"]:.1f}% margin. Consider raising price or cutting ingredient cost.</div>',
        unsafe_allow_html=True,
    )

# Hidden losers warning
for _, row in hidden_losers.iterrows():
    st.markdown(
        f'<div class="alert-warning">🔍 <strong>Hidden Loser: "{row["Item Name"]}"</strong> — '
        f'sells well ({int(row["Quantity Sold"])} units) but margin is only {row["Profit Margin %"]:.1f}%. '
        f'Fix the cost or reprice before it quietly erodes your profits.</div>',
        unsafe_allow_html=True,
    )

if high_margin.empty and low_margin.empty and hidden_losers.empty:
    st.markdown('<div class="alert-info">ℹ️ Your menu looks balanced. Monitor trends weekly.</div>',
                unsafe_allow_html=True)

st.markdown('<hr class="divider">', unsafe_allow_html=True)


# ── Business Summary ─────────────────────────────────────────
st.markdown('<div class="section-header">📝 Business Summary</div>', unsafe_allow_html=True)
summary_html = generate_summary(df, enriched)
st.markdown(f'<div class="summary-box">{summary_html}</div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
st.caption("Menu Profit Analyzer • Built for restaurant owners • Data stays on your device")
