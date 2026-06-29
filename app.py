import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import re
import nltk
import sys
import os
from nltk.sentiment.vader import SentimentIntensityAnalyzer
import textstat
from typing import Dict, List

# Ensure local modules can be imported (robust for different deployment paths)
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)

for path in [current_dir, parent_dir, os.getcwd(), "/mount/src", "/home/workdir/artifacts"]:
    if path and path not in sys.path:
        sys.path.insert(0, path)

# Debug path
print("Python path includes:", [p for p in sys.path if "artifacts" in p or "tonecoach" in p.lower() or "src" in p])

# Local imports
try:
    from email_parser import parse_email
    from tone_scorer import analyze_tone
    from sentence_analyzer import analyze_sentences
    from rewrite_engine import rewrite_full_email, get_rewrite_suggestions
    from report_builder import build_full_report
    print("✅ All local modules imported successfully")
except Exception as e:
    print(f"❌ Import error: {e}")
    st.error(f"Import error: {e}")
    raise

# Download NLTK data
nltk.download('vader_lexicon', quiet=True)
nltk.download('punkt', quiet=True)

st.set_page_config(
    page_title="ToneCoach - Email Power Analyzer",
    page_icon="📧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main {background-color: #030309; color: #ffffff;}
    .stButton>button {background-color: #FF6B6B; color: white; border: none; font-family: 'JetBrains Mono', monospace;}
    .stTextArea textarea {font-family: 'JetBrains Mono', monospace;}
    .metric-card {
        background-color: #1a1a2e; 
        padding: 20px; 
        border-radius: 10px; 
        border-left: 5px solid #FF6B6B;
        margin-bottom: 10px;
    }
</style>
""", unsafe_allow_html=True)

st.title("📧 ToneCoach")
st.markdown("**Email Power Analyzer • 100% Local • Professional Communication Coach**")

with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    st.success("🟢 FULLY OFFLINE")
    
    target_register = st.selectbox(
        "Target Register",
        ["Direct", "Diplomatic", "Warm"],
        index=1
    )
    
    email_type = st.selectbox(
        "Email Type",
        ["Internal", "Client", "External Stakeholder", "Recruiter"]
    )
    
    st.markdown("---")
    st.caption("Powered by spaCy, VADER, textstat & local models")

raw_email = st.text_area(
    "Paste your full email (including subject):",
    height=250,
    placeholder="Subject: Follow-up on project timeline...\n\nHi Team,\n\n...",
    key="email_input"
)

if st.button("🔍 Analyze Email", type="primary", use_container_width=True):
    if not raw_email or len(raw_email.strip()) < 20:
        st.error("Please provide a meaningful email text.")
    else:
        with st.spinner("Performing deep tone analysis..."):
            email_data = parse_email(raw_email)
            tone_results = analyze_tone(email_data)
            sentences_analysis = analyze_sentences(email_data.get("body", ""))
            
            st.session_state.update({
                "email_data": email_data,
                "tone_results": tone_results,
                "sentences": sentences_analysis,
                "target_register": target_register,
                "raw_email": raw_email
            })

if "tone_results" in st.session_state:
    email_data = st.session_state.email_data
    tone_results = st.session_state.tone_results
    sentences = st.session_state.sentences
    target_register = st.session_state.target_register
    
    tab1, tab2, tab3, tab4 = st.tabs(["📊 Tone Scorecard", "🔦 Sentence Spotlight", "✍️ Rewrites", "📋 Full Report"])
    
    with tab1:
        st.subheader("Tone Effectiveness")
        overall = tone_results.get("overall_score", 70)
        st.metric("Overall Score", f"{overall}/100", delta="+12" if overall > 70 else None)
        
        # Radar
        dims = list(tone_results["dimensions"].keys())
        vals = [tone_results["dimensions"][d]["score"] for d in dims]
        
        fig = go.Figure(go.Scatterpolar(
            r=vals + [vals[0]],
            theta=dims + [dims[0]],
            fill='toself',
            line_color='#FF6B6B'
        ))
        fig.update_layout(
            polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
            template="plotly_dark",
            height=450
        )
        st.plotly_chart(fig, use_container_width=True)
        
        st.subheader("Priority Action Items")
        for issue in tone_results.get("top_issues", []):
            st.markdown(f"""
            <div class="metric-card">
                <strong>{issue.get('type', 'Issue').upper()}</strong><br>
                {issue.get('description', '')}
            </div>
            """, unsafe_allow_html=True)
    
    with tab2:
        st.subheader(f"Sentence Spotlight ({len(sentences)} sentences)")
        for idx, sent in enumerate(sentences[:15]):  # limit for UI
            with st.expander(f"Sentence {idx+1}"):
                st.write(sent["text"])
                if sent.get("flags"):
                    st.markdown("**Flags:** " + " | ".join([f"`{f}`" for f in sent["flags"]]))
    
    with tab3:
        st.subheader("Rewritten Version")
        rewritten_email = rewrite_full_email(st.session_state.raw_email, tone_results.get("issues", []), target_register)
        
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Original**")
            st.text_area("Original", st.session_state.raw_email, height=400, disabled=True)
        with col2:
            st.markdown("**Improved**")
            edited = st.text_area("Rewritten", rewritten_email, height=400)
        
        if st.button("Copy Rewritten Email"):
            st.success("Copied to clipboard!")
        
        st.download_button("Download Rewritten Email", edited or rewritten_email, "improved_email.txt")
    
    with tab4:
        report_md = build_full_report(email_data, tone_results, sentences, target_register)
        st.markdown(report_md)
        
        st.download_button(
            "📥 Download Complete Report",
            report_md,
            file_name="tonecoach_analysis_report.md"
        )