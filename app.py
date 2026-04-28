import streamlit as st
import google.generativeai as genai
import json

# ── API Setup ──────────────────────────────────────────────────────────────────
API_KEY = "AIzaSyC-QOd7DwqWqul6l7DT6hDtREZCwTxTD6o"  # your key

genai.configure(api_key=API_KEY)
model = genai.GenerativeModel('gemini-2.5-flash')  # ✅ FIXED: 1.5-flash is deprecated

# ── Page Config ────────────────────────────────────────────────────────────────
st.set_page_config(page_title="Relief-AI Hub", page_icon="🆘", layout="wide")

# ── Custom Styling ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .big-title { font-size: 2.5rem; font-weight: 800; color: #cc0000; }
    .section-box {
        padding: 16px 20px;
        border-radius: 10px;
        margin-bottom: 12px;
    }
    .critical { background-color: #ffe5e5; border-left: 5px solid #cc0000; }
    .high     { background-color: #fff3e0; border-left: 5px solid #ff6600; }
    .medium   { background-color: #fffde7; border-left: 5px solid #f5c518; }
    .low      { background-color: #e8f5e9; border-left: 5px solid #2e7d32; }
</style>
""", unsafe_allow_html=True)

# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown('<div class="big-title">🆘 Relief-AI: Rapid Crisis Dispatcher</div>', unsafe_allow_html=True)
st.markdown("##### Turning unstructured disaster reports into organized rescue data.")
st.divider()

# ── Sample Reports for Demo ────────────────────────────────────────────────────
SAMPLES = [
    "Help! Huge flood in Sector 4, Agra. 5 families trapped on rooftops near the water tank. Need boat rescue immediately!",
    "Fire broke out at Agra Fort market. 3 shops burning, people are stuck on upper floor. No fire brigade yet.",
    "Old man collapsed near Taj Mahal east gate. Needs ambulance urgently. He is unconscious.",
    "Water supply is low in refugee camp at Delhi Road. 200 people have no drinking water for 2 days.",
    "Just saw heavy rain lol. Streets flooded but no one is hurt.",
]

# ── Session State: keep history of analyzed reports ────────────────────────────
if "history" not in st.session_state:
    st.session_state.history = []

# ── Input Section ──────────────────────────────────────────────────────────────
col_input, col_samples = st.columns([2, 1])

with col_input:
    user_input = st.text_area(
        "📋 Paste Emergency Report / Tweet here:",
        height=160,
        placeholder="Example: Help! Huge flood in Sector 4. 5 families trapped on roofs near the water tank. Need immediate boat rescue!",
    )
    analyze_btn = st.button("🔍 Analyze & Prioritize", use_container_width=True, type="primary")

with col_samples:
    st.markdown("**💡 Try a sample report:**")
    for i, sample in enumerate(SAMPLES):
        if st.button(f"Sample {i+1}", key=f"sample_{i}", use_container_width=True):
            st.session_state["prefill"] = sample
            st.rerun()

# Pre-fill text area if sample was clicked
if "prefill" in st.session_state:
    user_input = st.session_state.pop("prefill")

# ── AI Analysis ────────────────────────────────────────────────────────────────
if analyze_btn and user_input.strip():
    with st.spinner("🤖 AI is triaging the report..."):

        prompt = f"""
        You are an emergency triage AI. Analyze this disaster report and return ONLY a valid JSON object.
        No markdown, no explanation, just raw JSON.

        Report: "{user_input}"

        Return this exact JSON structure:
        {{
          "status": "active" or "ignore",
          "category": one of "Medical", "Rescue", "Food", "Fire", "Other",
          "location": "extracted location or Unknown",
          "people_count": number of people affected (integer, 0 if unknown),
          "priority": integer from 1 to 10,
          "summary": "one sentence plain-English summary",
          "action": "specific dispatch instruction for first responders",
          "urgency_reason": "one sentence explaining why this priority score"
        }}

        Priority scoring guide:
        9-10 = Immediate threat to life, time-critical
        7-8  = High risk, confirmed injuries or trapped persons
        4-6  = Moderate need (shelter, food, supplies)
        1-3  = Low urgency, informational only
        status=ignore = spam, rumour, or already resolved
        """

        try:
            response = model.generate_content(prompt)
            raw_json = response.text.strip().replace("```json", "").replace("```", "").strip()
            data = json.loads(raw_json)

            # Add timestamp and save to history
            data["_input"] = user_input
            data["_time"] = __import__("datetime").datetime.now().strftime("%H:%M:%S")
            st.session_state.history.insert(0, data)  # newest first

        except json.JSONDecodeError:
            st.error("⚠️ AI returned an unexpected format. Please try again.")
        except Exception as e:
            st.error(f"⚠️ API Error: {e}")

elif analyze_btn:
    st.warning("Please enter a report before clicking Analyze.")

# ── Display Results ────────────────────────────────────────────────────────────
if st.session_state.history:
    st.divider()

    # Summary stats
    active = [r for r in st.session_state.history if r.get("status") == "active"]
    critical = [r for r in active if r.get("priority", 0) >= 9]
    high = [r for r in active if 7 <= r.get("priority", 0) <= 8]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Reports", len(st.session_state.history))
    m2.metric("🔴 Critical (9-10)", len(critical))
    m3.metric("🟠 High (7-8)", len(high))
    m4.metric("✅ Active Cases", len(active))

    st.divider()
    st.markdown("### 📊 Incident Dashboard (sorted by priority)")

    if st.button("🗑️ Clear All Reports"):
        st.session_state.history = []
        st.rerun()

    # Sort by priority descending
    sorted_reports = sorted(
        [r for r in st.session_state.history if r.get("status") == "active"],
        key=lambda x: x.get("priority", 0),
        reverse=True
    )
    ignored = [r for r in st.session_state.history if r.get("status") == "ignore"]

    # ── Active Reports ──
    for report in sorted_reports:
        p = report.get("priority", 0)

        # Choose color class
        if p >= 9:
            box_class = "critical"
            badge = "🔴 CRITICAL"
        elif p >= 7:
            box_class = "high"
            badge = "🟠 HIGH"
        elif p >= 4:
            box_class = "medium"
            badge = "🟡 MEDIUM"
        else:
            box_class = "low"
            badge = "🟢 LOW"

        st.markdown(f"""
        <div class="section-box {box_class}">
            <b>{badge} — Priority {p}/10</b> &nbsp;&nbsp;
            <span style="font-size:0.8rem; color:#888;">⏱ {report.get('_time','')}</span><br>
            <b>Type:</b> {report.get('category','—')} &nbsp;|&nbsp;
            <b>Location:</b> {report.get('location','Unknown')} &nbsp;|&nbsp;
            <b>People:</b> {report.get('people_count', '?')}
        </div>
        """, unsafe_allow_html=True)

        with st.expander(f"📝 {report.get('summary', 'View details')}"):
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**🗺️ Original Report**")
                st.info(report.get("_input", ""))
                st.markdown("**📌 Why this priority?**")
                st.write(report.get("urgency_reason", "—"))
            with c2:
                st.markdown("**🚨 Dispatch Instruction**")
                st.error(report.get("action", "—"))
                st.markdown("**🤖 AI Summary**")
                st.success(report.get("summary", "—"))

    # ── Ignored Reports ──
    if ignored:
        with st.expander(f"🚫 Ignored / Non-emergency reports ({len(ignored)})"):
            for r in ignored:
                st.markdown(f"- _{r.get('_input', '')}_")

else:
    st.info("👆 Paste an emergency report above and click **Analyze & Prioritize** to get started.")

# ── Footer ─────────────────────────────────────────────────────────────────────
st.divider()
st.caption("Relief-AI · Built for Hack2Skill — Build with AI Challenge · Powered by Gemini 2.0 Flash")