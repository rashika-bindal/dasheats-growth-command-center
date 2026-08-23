import streamlit as st
import pandas as pd
import numpy as np
from engine import analyze, build_llm_prompt

st.set_page_config(page_title="DashEats Growth Command Center", page_icon="🍽️", layout="wide", initial_sidebar_state="expanded")

# ---------- Styling ----------
st.markdown("""
<style>
:root { --ink:#17202a; --muted:#687385; --card:#ffffff; --line:#e7eaf0; --accent:#00a86b; }
.block-container { padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1400px; }
.hero { background: linear-gradient(135deg,#101828 0%,#172b3a 55%,#0b7a52 100%); padding: 28px 32px; border-radius: 20px; color:white; margin-bottom: 18px; }
.hero h1 { margin:0; font-size:34px; letter-spacing:-.7px; }
.hero p { margin:.35rem 0 0; color:#d5e1e8; font-size:15px; }
.kpi { background:white; border:1px solid var(--line); border-radius:16px; padding:18px 20px; min-height:125px; box-shadow:0 4px 18px rgba(16,24,40,.04); }
.kpi-label { color:#687385; font-size:13px; font-weight:600; text-transform:uppercase; letter-spacing:.5px; }
.kpi-value { color:#17202a; font-size:29px; font-weight:750; margin-top:6px; }
.kpi-sub { color:#687385; font-size:13px; margin-top:4px; }
.section { margin-top:26px; margin-bottom:10px; }
.section h2 { font-size:21px; color:#17202a; margin-bottom:2px; }
.section p { color:#687385; margin-top:0; }
.brief { background:#f8fafc; border:1px solid #e6eaf0; border-left:5px solid #00a86b; border-radius:14px; padding:20px 22px; }
.signal { padding:12px 14px; border:1px solid #e8ebf0; border-radius:12px; margin-bottom:9px; background:#fff; }
.signal strong { color:#17202a; }
.action { background:#ecfdf5; border:1px solid #b7ebd2; border-radius:14px; padding:18px; }
.small { font-size:12px; color:#687385; }
.badge { display:inline-block; padding:5px 10px; border-radius:999px; font-size:12px; font-weight:700; background:#fff3cd; color:#8a5a00; }
</style>
""", unsafe_allow_html=True)

# ---------- Helpers ----------
def money_m(v): return f"AED {v/1e6:.2f}M"
def pct(v): return f"{v:+.1f}%"
def direction(v): return "↑" if v >= 0 else "↓"

def decision_brief(r):
    x = r['latest']; d = r['data']; week = int(x.week)
    gap = abs(x.revenue_variance)
    return {
        "headline": f"Revenue is {abs(x.revenue_variance_pct):.1f}% below plan, a {money_m(gap)} gap.",
        "takeaways": [
            f"Monetisation is under pressure: ARPU is {money_m(x.ARPU * x.MAU)} total implied revenue per MAU basis? No — ARPU is AED {x.ARPU:.2f}, down {abs(r['driver_changes']['ARPU']):.1f}% from Week 1.",
            f"Customer growth is weakening: MAU is {x.MAU/1000:.1f}K and new customers are {x.new_customers/1000:.1f}K in Week {week}.",
            f"Promo investment is elevated at {money_m(x.promo_spend)}, while repeat customers are {x.repeat_customers/1000:.1f}K, increasing the need to protect promotion efficiency and retention."
        ]
    }

# ---------- Load data ----------
with st.sidebar:
    st.markdown("### Data source")
    uploaded = st.file_uploader("Upload weekly growth CSV", type=["csv"])
    st.markdown("---")
    st.markdown("**Expected columns**")
    st.code("week, city, MAU, orders, OPU, ARPU, revenue, revenue_plan, promo_spend, new_customers, repeat_customers", language="text")
    st.markdown("---")
    st.caption("Fictional DashEats data created for the Careem Growth Manager challenge. No Careem data is used.")

if uploaded:
    df = pd.read_csv(uploaded)
    source_label = uploaded.name
else:
    df = pd.read_csv("dasheats_dubai_weekly.csv")
    source_label = "Built-in DashEats Dubai demo dataset"

try:
    r = analyze(df)
except Exception as e:
    st.error(f"Could not analyse this file: {e}")
    st.stop()

x = r['latest']; d = r['data']; week = int(x.week)

# ---------- Header ----------
st.markdown(f"""
<div class="hero">
  <h1>🍽️ DashEats Growth Command Center</h1>
  <p>Dubai weekly performance → diagnosis → decision brief &nbsp; | &nbsp; Reviewing Week {week}</p>
</div>
""", unsafe_allow_html=True)
st.caption(f"Source: {source_label}  •  Fictional decision-support prototype")

# ---------- KPI row ----------
st.markdown('<div class="section"><h2>Executive snapshot</h2><p>What a Growth Manager needs to know first.</p></div>', unsafe_allow_html=True)
cols = st.columns(4)
metrics = [
    ("Revenue", money_m(x.revenue), f"{x.revenue_variance_pct:+.1f}% vs plan"),
    ("MAU", f"{x.MAU/1000:.1f}K", f"{r['driver_changes']['MAU']:+.1f}% vs Week 1"),
    ("OPU", f"{x.OPU:.3f}", f"{r['driver_changes']['OPU']:+.1f}% vs Week 1"),
    ("ARPU", f"AED {x.ARPU:.2f}", f"{r['driver_changes']['ARPU']:+.1f}% vs Week 1"),
]
for c,(label,value,sub) in zip(cols,metrics):
    with c:
        st.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div><div class="kpi-sub">{sub}</div></div>', unsafe_allow_html=True)

# ---------- Performance ----------
st.markdown('<div class="section"><h2>1. Performance diagnosis</h2><p>Start with the plan gap, then explain the drivers.</p></div>', unsafe_allow_html=True)
left,right = st.columns([1.7,1])
with left:
    chart = d[['week','revenue','revenue_plan']].copy().set_index('week')
    chart.columns = ['Actual revenue','Revenue plan']
    st.line_chart(chart, height=300)
with right:
    status = r['severity']
    st.markdown(f"**Current status:** <span class='badge'>{status}</span>", unsafe_allow_html=True)
    st.metric("Revenue gap", money_m(x.revenue_variance), f"{x.revenue_variance_pct:+.1f}%")
    st.markdown("**Verified signals**")
    for s in r['signals']:
        st.markdown(f'<div class="signal">{s}</div>', unsafe_allow_html=True)

# ---------- Driver diagnosis ----------
st.markdown('<div class="section"><h2>2. Revenue driver diagnosis</h2><p>Revenue is decomposed into MAU × OPU × ARPU before any AI interpretation.</p></div>', unsafe_allow_html=True)
driver = pd.DataFrame({
    "Driver": ["MAU", "OPU", "ARPU"],
    "Change %": [r['driver_changes']['MAU'], r['driver_changes']['OPU'], r['driver_changes']['ARPU']]
}).set_index("Driver")
left,right = st.columns([1.1,1])
with left:
    st.bar_chart(driver, height=250)
with right:
    st.markdown("**Week 1 → latest week**")
    for name in ["MAU","OPU","ARPU"]:
        val = r['driver_changes'][name]
        label = "improved" if val >= 0 else "declined"
        st.markdown(f"**{name}** {direction(val)} {abs(val):.1f}% — {label}")
    st.markdown(f"<div class='action'><b>Primary driver:</b> {r['primary_driver']}<br><span class='small'>Largest negative movement across the three core revenue drivers.</span></div>", unsafe_allow_html=True)

# ---------- Customer + promo health ----------
st.markdown('<div class="section"><h2>3. Customer & promotion health</h2><p>Supporting signals help distinguish acquisition, retention and monetisation issues.</p></div>', unsafe_allow_html=True)
left,right = st.columns(2)
with left:
    customer_chart = d[['week','new_customers','repeat_customers']].set_index('week')
    customer_chart.columns = ['New customers','Repeat customers']
    st.line_chart(customer_chart, height=260)
with right:
    promo_chart = d[['week','promo_spend']].set_index('week')
    promo_chart.columns = ['Promo spend']
    st.line_chart(promo_chart, height=260)

# ---------- Decision brief ----------
st.markdown('<div class="section"><h2>4. Weekly decision brief</h2><p>The management output: what happened, what matters, and what to do.</p></div>', unsafe_allow_html=True)
st.markdown(f"<div class='brief'><h3>Week {week}: {money_m(x.revenue)} revenue vs {money_m(x.revenue_plan)} plan</h3><p><b>{abs(x.revenue_variance_pct):.1f}% below plan.</b> The diagnostic layer identifies {len(r['signals'])} verified business signals before AI is asked to summarise them.</p></div>", unsafe_allow_html=True)

st.markdown("#### Three key takeaways")
# Keep wording factual and avoid the awkward internal helper phrase.
takeaways = [
    f"**Revenue gap:** Actual revenue is {money_m(x.revenue)} versus {money_m(x.revenue_plan)} plan ({x.revenue_variance_pct:+.1f}%).",
    f"**Monetisation:** ARPU is AED {x.ARPU:.2f}, down {abs(r['driver_changes']['ARPU']):.1f}% from Week 1, while promo spend is {money_m(x.promo_spend)}.",
    f"**Customer health:** Repeat customers are {x.repeat_customers/1000:.1f}K and new customers are {x.new_customers/1000:.1f}K, indicating pressure on both retention and acquisition."
]
for t in takeaways:
    st.markdown(f"- {t}")

st.markdown("#### Recommended action")
st.markdown(f"<div class='action'><b>{r['recommended_action']}</b><br><br><b>Owner:</b> {r['owner']}<br><b>Success metric:</b> {r['success_metric']}<br><b>Review:</b> 2 weeks</div>", unsafe_allow_html=True)

# ---------- AI handoff ----------
st.markdown('<div class="section"><h2>5. AI hand-off</h2><p>AI receives verified calculations and signals — not unstructured raw data.</p></div>', unsafe_allow_html=True)
prompt = build_llm_prompt(r)
st.code(prompt, language="text")
st.download_button("Download verified AI prompt", prompt, file_name=f"dasheats_week_{week}_decision_brief_prompt.txt", mime="text/plain")

# ---------- Data QA ----------
with st.expander("Data QA & source rows"):
    qa = pd.DataFrame({
        "Check": ["Orders = MAU × OPU", "Revenue = MAU × ARPU", "Missing values"],
        "Result": [
            "PASS" if d['order_check_diff'].abs().max() <= 1 else "CHECK",
            "PASS" if d['revenue_check_diff'].abs().max() <= 1 else "CHECK",
            "PASS" if int(df.isna().sum().sum()) == 0 else "CHECK"
        ],
        "Detail": [
            f"Max rounding difference: {d['order_check_diff'].abs().max():.0f}",
            f"Max difference: AED {d['revenue_check_diff'].abs().max():.0f}",
            f"Total missing cells: {int(df.isna().sum().sum())}"
        ]
    })
    st.dataframe(qa, use_container_width=True, hide_index=True)
    st.dataframe(df, use_container_width=True, hide_index=True)
