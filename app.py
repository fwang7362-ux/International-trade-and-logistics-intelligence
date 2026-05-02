import streamlit as st
import anthropic
import json
import re
from datetime import datetime

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Trade & Logistics Monitor",
    page_icon="🌐",
    layout="wide"
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
[data-testid="stAppViewContainer"] { background: #F5F4F1; }
[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.5rem; padding-bottom: 2rem; max-width: 1200px; }
div[data-testid="stMetric"] { background: white; border-radius: 10px; padding: 12px 16px; }

.news-card {
    background: white;
    border: 0.5px solid rgba(0,0,0,0.1);
    border-left: 4px solid #ccc;
    border-radius: 0 12px 12px 0;
    padding: 16px 18px;
    margin-bottom: 14px;
}
.card-cat {
    font-family: monospace;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-weight: 600;
}
.card-title {
    font-family: Georgia, serif;
    font-size: 15px;
    font-weight: 700;
    line-height: 1.35;
    color: #111;
    margin: 8px 0 7px;
}
.card-summary { font-size: 13px; color: #555; line-height: 1.65; margin: 0; }
.impact-box { background: #F5F4F1; border-radius: 8px; padding: 9px 12px; margin: 9px 0 10px; }
.impact-label {
    font-family: monospace; font-size: 10px; text-transform: uppercase;
    letter-spacing: 0.08em; color: #888; margin: 0 0 3px;
}
.impact-text { font-size: 13px; color: #111; line-height: 1.55; margin: 0; }
.card-footer {
    font-family: monospace; font-size: 11px; color: #aaa;
    margin-top: 10px; padding-top: 9px; border-top: 0.5px solid rgba(0,0,0,0.08);
}
.badge {
    font-size: 11px; padding: 2px 9px; border-radius: 99px;
    font-family: monospace; display: inline-block;
}
</style>
""", unsafe_allow_html=True)

# ── Constants ─────────────────────────────────────────────────────────────────
CATEGORIES = [
    "All", "Tariffs & Duties", "Interest Rates", "Trade Agreements",
    "Conflict & War", "Fuel & Energy", "Ocean Freight", "Air Freight",
    "Road & Rail", "Port & Congestion", "Sanctions", "Currency"
]

CAT_DOT = {
    "Tariffs & Duties": "#378ADD", "Interest Rates": "#7F77DD",
    "Trade Agreements": "#639922", "Conflict & War": "#E24B4A",
    "Fuel & Energy": "#BA7517", "Ocean Freight": "#1D9E75",
    "Air Freight": "#5B4FBF", "Road & Rail": "#8B5E3C",
    "Port & Congestion": "#D85A30", "Sanctions": "#D4537E",
    "Currency": "#9B59B6"
}

SEV = {
    "High":   {"bg": "#FCEBEB", "text": "#991F1F", "border": "#E24B4A"},
    "Medium": {"bg": "#FAEEDA", "text": "#7A3E00", "border": "#EF9F27"},
    "Low":    {"bg": "#EAF3DE", "text": "#1A5C30", "border": "#639922"},
}

# ── Session state ─────────────────────────────────────────────────────────────
if "news" not in st.session_state:
    st.session_state.news = []
if "last_updated" not in st.session_state:
    st.session_state.last_updated = None

# ── API fetch ─────────────────────────────────────────────────────────────────
def fetch_news():
    api_key = st.secrets.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        st.error("ANTHROPIC_API_KEY not set. Add it in Streamlit Cloud → Settings → Secrets.")
        return []

    client = anthropic.Anthropic(api_key=api_key)
    today = datetime.now().strftime("%B %d, %Y")

    # Step 1 — web search
    r1 = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=3000,
        tools=[{"type": "web_search_20250305", "name": "web_search"}],
        system=(
            "You are a global trade intelligence analyst. Search the web for the most important "
            "international trade and logistics news from this week. For each of 12-14 stories provide: "
            "exact headline, category (choose from: Tariffs & Duties, Trade Agreements, Conflict & War, "
            "Sanctions, Fuel & Energy, Ocean Freight, Air Freight, Road & Rail, Port & Congestion, "
            "Currency, Interest Rates), region affected, publication date, 2-3 sentence summary, "
            "specific trade/logistics impact, severity (High/Medium/Low), source name. "
            "Cover all transport modes and diverse global regions."
        ),
        messages=[{
            "role": "user",
            "content": f"Today is {today}. Find the most important international trade and logistics news from the past 7 days."
        }]
    )
    raw = "".join(b.text for b in r1.content if b.type == "text")

    # Step 2 — structure as JSON
    r2 = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4000,
        system=(
            "Convert trade news summaries to a JSON array. Output ONLY raw JSON starting with [ and "
            "ending with ]. No markdown, no backticks, no explanation. Each item must have: "
            "title (string), category (string), region (string), date (string), summary (string), "
            "tradeImpact (string), severity (High/Medium/Low), source (string), "
            "advice (array of 4 concise strategic action strings for exporters/logistics managers)."
        ),
        messages=[{
            "role": "user",
            "content": f"Convert these trade news items to JSON:\n\n{raw}"
        }]
    )
    text = "".join(b.text for b in r2.content if b.type == "text")

    match = re.search(r'\[[\s\S]*\]', text)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            return []
    return []

# ── Digest generator ──────────────────────────────────────────────────────────
def generate_digest(news):
    d = datetime.now().strftime("%A, %B %d, %Y")
    high = [n for n in news if n.get("severity") == "High"]
    med  = [n for n in news if n.get("severity") == "Medium"]
    low  = [n for n in news if n.get("severity") == "Low"]

    def item_html(n):
        adv = "".join(f"<li>{a}</li>" for a in n.get("advice", []))
        return f"""
        <div class="item">
            <div class="meta">
                <span class="cat">{n.get('category','')}</span>
                <span class="reg">{n.get('region','')}</span>
                <span class="dt">{n.get('date','')}</span>
            </div>
            <h3>{n.get('title','')}</h3>
            <p>{n.get('summary','')}</p>
            <div class="impact"><strong>Trade Impact:</strong> {n.get('tradeImpact','')}</div>
            <div class="actions"><strong>Strategic Actions for Exporters:</strong><ol>{adv}</ol></div>
            <p class="src">{n.get('source','')}</p>
        </div>"""

    def section(title, col, items):
        if not items:
            return ""
        body = "".join(item_html(n) for n in items)
        return f'<div class="sec"><h2 style="color:{col};border-color:{col}">{title}</h2>{body}</div>'

    exec_summary = (
        f"This week's global trade environment presents {len(high)} high-severity disruptions "
        f"requiring immediate action, {len(med)} medium-severity developments for active monitoring, "
        f"and {len(low)} strategic items for pipeline planning."
    )

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<title>Trade Intelligence Digest — {d}</title>
<style>
body{{font-family:Georgia,serif;max-width:840px;margin:0 auto;padding:36px;color:#1a1a1a;line-height:1.6;background:#fff;}}
h1{{font-size:28px;font-weight:700;margin:0 0 4px;letter-spacing:-0.5px;}}
.header{{border-bottom:2px solid #d8d6cf;padding-bottom:18px;margin-bottom:24px;}}
.label{{font-family:monospace;font-size:11px;letter-spacing:0.1em;color:#1a5fa8;text-transform:uppercase;margin:0 0 5px;}}
.sub{{font-size:14px;color:#767676;font-style:italic;margin:0;}}
.exec{{background:#f5f4f1;border-left:4px solid #1a5fa8;padding:14px 18px;margin:0 0 28px;border-radius:0 8px 8px 0;}}
.exec h2{{font-family:monospace;font-size:11px;letter-spacing:0.08em;text-transform:uppercase;color:#1a5fa8;margin:0 0 7px;}}
.exec p{{font-size:15px;line-height:1.65;margin:0;}}
.sec{{margin-bottom:30px;}}
.sec h2{{font-size:13px;font-weight:700;border-bottom:2px solid;padding-bottom:7px;margin:0 0 18px;text-transform:uppercase;letter-spacing:0.06em;font-family:monospace;}}
.item{{margin-bottom:26px;padding-bottom:26px;border-bottom:1px solid #e0ded8;}}
.item:last-child{{border-bottom:none;padding-bottom:0;}}
.meta{{display:flex;gap:10px;align-items:center;margin-bottom:7px;flex-wrap:wrap;}}
.cat{{font-family:monospace;font-size:11px;text-transform:uppercase;letter-spacing:0.06em;color:#1a5fa8;font-weight:600;}}
.reg{{font-size:12px;color:#767676;font-style:italic;}}.dt{{font-size:12px;color:#b0ada6;margin-left:auto;}}
h3{{font-size:17px;font-weight:700;margin:0 0 7px;line-height:1.3;}}
p{{font-size:14px;color:#333;margin:0 0 9px;}}
.impact{{background:#f5f4f1;border-radius:6px;padding:9px 13px;margin-bottom:9px;font-size:13px;}}
.actions{{background:#e8f1fb;border-radius:6px;padding:11px 15px;margin-bottom:9px;font-size:13px;}}
.actions ol{{margin:7px 0 0;padding-left:18px;}}.actions li{{margin-bottom:5px;line-height:1.6;}}
.src{{font-size:12px;color:#b0ada6;font-family:monospace;margin:0;}}
.footer{{margin-top:36px;padding-top:18px;border-top:1px solid #d8d6cf;font-size:12px;color:#b0ada6;text-align:center;}}
@media print{{body{{padding:18px;}}}}
</style></head><body>
<div class="header">
    <p class="label">Global Trade Intelligence — Weekly Digest</p>
    <h1>Trade & Logistics Intelligence Report</h1>
    <p class="sub">{d} &nbsp;·&nbsp; {len(news)} stories &nbsp;·&nbsp; Ocean · Air · Road & Rail</p>
</div>
<div class="exec">
    <h2>Executive Summary</h2>
    <p>{exec_summary}</p>
</div>
{section("🔴 High Severity — Immediate Action Required", "#991f1f", high)}
{section("🟡 Medium Severity — Active Monitoring", "#7a3e00", med)}
{section("🟢 Strategic Watch — Pipeline Planning", "#1a5c30", low)}
<div class="footer">
    <p>Global Trade Intelligence Dashboard &nbsp;·&nbsp; Cal Poly Pomona, College of Business Administration</p>
    <p style="margin-top:4px;">Generated {d}</p>
</div>
</body></html>"""

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Filters")
    active_cat = st.selectbox("Category", CATEGORIES)
    active_sev = st.multiselect("Severity", ["High", "Medium", "Low"], default=["High", "Medium", "Low"])
    region_q   = st.text_input("Country / Region", placeholder="e.g. China, Iran, Europe...")
    st.divider()
    st.markdown("**About**")
    st.caption(
        "This dashboard uses Claude AI to search the web for the latest international trade "
        "and logistics news. Click **↻ Fetch latest news** to refresh."
    )
    if st.session_state.last_updated:
        st.caption(f"Last updated: {st.session_state.last_updated}")

# ── Header ────────────────────────────────────────────────────────────────────
col_title, col_btns = st.columns([3, 2])

with col_title:
    st.markdown(
        '<p style="font-family:monospace;font-size:11px;letter-spacing:0.09em;'
        'color:#888;text-transform:uppercase;margin:0 0 4px;">Global Trade Intelligence</p>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<h1 style="font-family:Georgia,serif;font-size:30px;font-weight:700;'
        'letter-spacing:-0.5px;margin:0 0 4px;color:#111;">Trade & Logistics Monitor</h1>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<p style="font-size:13px;color:#777;font-style:italic;font-family:Georgia,serif;">'
        'Multi-modal disruption intelligence — ocean · air · road & rail</p>',
        unsafe_allow_html=True
    )

with col_btns:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.session_state.last_updated:
        st.markdown(
            f'<p style="font-family:monospace;font-size:11px;color:#888;text-align:right;margin:0 0 8px;">'
            f'🟢 Updated {st.session_state.last_updated}</p>',
            unsafe_allow_html=True
        )

    b1, b2 = st.columns(2)
    with b1:
        if st.session_state.news:
            st.download_button(
                "⬇ Download digest",
                data=generate_digest(st.session_state.news),
                file_name=f"trade-digest-{datetime.now().strftime('%Y-%m-%d')}.html",
                mime="text/html",
                use_container_width=True
            )
        else:
            st.button("⬇ Download digest", disabled=True, use_container_width=True)
    with b2:
        refresh = st.button("↻ Fetch latest news", type="primary", use_container_width=True)

st.divider()

# ── Fetch ─────────────────────────────────────────────────────────────────────
if refresh:
    with st.status("Fetching latest trade intelligence...", expanded=True) as status:
        st.write("🔍 Step 1 — scanning global news sources (20-40 seconds)...")
        try:
            news = fetch_news()
            if news:
                st.write(f"✅ Step 2 — structured {len(news)} intelligence items.")
                st.session_state.news = news
                st.session_state.last_updated = datetime.now().strftime("%b %d, %Y at %I:%M %p")
                status.update(label=f"✅ Intelligence updated — {len(news)} items loaded", state="complete", expanded=False)
            else:
                status.update(label="⚠️ No items returned — try again", state="error", expanded=False)
        except Exception as e:
            status.update(label=f"❌ Error: {e}", state="error", expanded=False)
            st.error(str(e))

# ── Empty state ───────────────────────────────────────────────────────────────
if not st.session_state.news:
    st.markdown("<br>", unsafe_allow_html=True)
    col_c = st.columns([1, 2, 1])[1]
    with col_c:
        st.info(
            "**No intelligence loaded yet.**\n\n"
            "Click **↻ Fetch latest news** in the top right to pull today's trade developments. "
            "This takes 20–40 seconds and searches the web in real time."
        )
    st.stop()

news = st.session_state.news

# ── Stats ─────────────────────────────────────────────────────────────────────
counts = {"High": 0, "Medium": 0, "Low": 0}
cats = {}
for n in news:
    v = n.get("severity", "Low")
    if v in counts:
        counts[v] += 1
    c = n.get("category", "Other")
    cats[c] = cats.get(c, 0) + 1

top_cat = max(cats, key=cats.get) if cats else "—"

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Items",      len(news))
m2.metric("🔴 High Severity", counts["High"])
m3.metric("🟡 Medium",        counts["Medium"])
m4.metric("📌 Top Topic",     top_cat)

st.markdown("<br>", unsafe_allow_html=True)

# ── Filter ────────────────────────────────────────────────────────────────────
filtered = news

if active_cat != "All":
    filtered = [n for n in filtered if n.get("category") == active_cat]

if active_sev:
    filtered = [n for n in filtered if n.get("severity") in active_sev]

if region_q:
    q = region_q.lower()
    filtered = [
        n for n in filtered
        if q in (n.get("region","") + n.get("title","") + n.get("summary","")).lower()
    ]

if not filtered:
    st.info("No items match the current filters. Adjust the sidebar filters.")
    st.stop()

# ── News grid ─────────────────────────────────────────────────────────────────
col_left, col_right = st.columns(2, gap="medium")

for i, item in enumerate(filtered):
    sv    = SEV.get(item.get("severity", "Low"), SEV["Low"])
    cat   = item.get("category", "Other")
    dot   = CAT_DOT.get(cat, "#888")
    sev_l = item.get("severity", "Low")

    card_html = f"""
<div class="news-card" style="border-left-color:{sv['border']};">
    <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
        <span class="card-cat" style="color:{dot};">● {cat}</span>
        <span class="badge" style="background:{sv['bg']};color:{sv['text']};">{sev_l}</span>
        <span style="margin-left:auto;font-size:11px;color:#888;font-family:monospace;">
            {item.get('region','')}</span>
    </div>
    <p class="card-title">{item.get('title','')}</p>
    <p class="card-summary">{item.get('summary','')}</p>
    <div class="impact-box">
        <p class="impact-label">Trade Impact</p>
        <p class="impact-text">{item.get('tradeImpact','')}</p>
    </div>
    <p class="card-footer">{item.get('source','')} · {item.get('date','')}</p>
</div>"""

    target = col_left if i % 2 == 0 else col_right
    with target:
        st.markdown(card_html, unsafe_allow_html=True)
        with st.expander("💡 Suggested actions for exporters"):
            for action in item.get("advice", []):
                st.markdown(f"**›** {action}")
        st.markdown("")
