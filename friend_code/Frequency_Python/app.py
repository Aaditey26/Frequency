import json
from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

import frequency_engine as engine
from frequency_integration import (
    profile_to_frequency_profile,
    get_default_emotional_profile,
    merge_emotional_profile,
    run_simulation_cached,
)

# Human-readable labels for situations and helps
from frequency.emotional.models import (
    EASY_SITUATION_LABELS,
    HARD_SITUATION_LABELS,
    WHAT_HELPS_LABELS,
)

# Threshold for "minor" effects (below this = not significant enough to list)
MIN_EFFECT_THRESHOLD = 0.01

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "frequency_data.db"
EXPORT_DIR = APP_DIR / "exports"
EXPORT_DIR.mkdir(exist_ok=True)

st.set_page_config(
    page_title="Frequency — Find your frequency",
    page_icon="✳",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- visual identity ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@500;600;700&display=swap');
:root { --ink:#eeeaf2; --muted:#9c96a7; --panel:#17151d; --line:#302b38; --accent:#c6a7ff; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background: radial-gradient(ellipse at 80% 0%, #292039 0%, #111016 42%, #0d0c11 100%); color:var(--ink); }
.block-container { padding-top:2rem; max-width:1400px; }
h1,h2,h3 { font-family:'Playfair Display',serif !important; letter-spacing:-.02em; }
h1 { font-size: clamp(2.5rem,5vw,4.5rem) !important; line-height:1.02 !important; }
p, label, span { color:var(--ink); }
[data-testid="stSidebar"] { background:#111016; border-right:1px solid #302b38; }
[data-testid="stSidebar"] * { color:#eeeaf2 !important; }
div[data-testid="stMetric"] { background:#17151d; border:1px solid #302b38; padding:18px; border-radius:16px; }
div[data-testid="stMetric"] label { color:#aaa2b5 !important; }
div[data-testid="stMetricValue"] { color:#e9dfff !important; }
.stButton>button, .stDownloadButton>button { border-radius:999px; border:1px solid #6e598c; background:#c6a7ff; color:#17121f; font-weight:700; padding:.55rem 1.2rem; }
.stButton>button:hover, .stDownloadButton>button:hover { border-color:#e6d8ff; background:#ddcaff; color:#17121f; }
input, textarea, [data-baseweb="select"] { background:#17151d !important; }
hr { border-color:#302b38; }
div[data-testid="stExpander"] { border:1px solid #302b38; border-radius:14px; background:#17151d; }
.smallcaps { font-family:'DM Mono',monospace; color:#b8a4d8; font-size:.72rem; letter-spacing:.18em; text-transform:uppercase; }
.muted { color:#a69eae; }
.hero { padding:2.2rem 0 1.5rem; }
.pill { display:inline-block; border:1px solid #554666; border-radius:99px; padding:5px 11px; color:#d6c3f4; font:11px 'DM Mono'; letter-spacing:.1em; }
.card { background:linear-gradient(145deg,#1d1925,#15131a); border:1px solid #342c40; border-radius:18px; padding:20px 22px; }
.score { font:600 3.4rem 'Playfair Display'; color:#e0ccff; }
</style>
""", unsafe_allow_html=True)

db = engine.Database(DB_PATH)
CATS = engine.CATEGORIES

def csv_input(label, key, help_text="Comma-separated; use names that are easy to recognise"):
    value = st.text_input(label, key=key, help=help_text)
    return engine.clean_list(value)

def user_to_form(profile, prefix):
    p = profile or engine.DEFAULT_PROFILE.copy()
    out = {}
    st.markdown("#### Music")
    out["music_artists"] = csv_input("Artists you listen to", prefix+"_artists", "e.g. Conan Gray, Frank Ocean, Radiohead")
    out["albums"] = csv_input("Albums you return to", prefix+"_albums")
    out["album_depth"] = st.slider("How deeply do you explore albums?", 0.0, 1.0, float(p.get("album_depth",.5)), .05, key=prefix+"_depth",
                                   help="0 = mostly playlists/singles; 1 = album-by-album listening")
    st.markdown("#### Movies & streaming")
    out["movie_genres"] = csv_input("Movie genres", prefix+"_mgenres")
    out["movie_directors"] = csv_input("Favourite directors", prefix+"_directors")
    out["movie_studios"] = csv_input("Studios / production houses", prefix+"_studios")
    out["ott_platforms"] = csv_input("OTT platforms you use", prefix+"_ott")
    out["weekly_watch_hours"] = st.number_input("Hours watched per week", 0.0, 168.0, float(p.get("weekly_watch_hours",5.0)), .5, key=prefix+"_watch")
    st.markdown("#### TV")
    out["tv_genres"] = csv_input("TV genres", prefix+"_tvgenres")
    out["tv_universes"] = csv_input("Series / universes / franchises", prefix+"_universes")
    out["tv_pace"] = st.selectbox("Release pace", ["binge","weekly","either"], index=["binge","weekly","either"].index(p.get("tv_pace","either")), key=prefix+"_pace")
    st.markdown("#### Hobbies & sport")
    out["hobbies"] = csv_input("Hobbies", prefix+"_hobbies")
    out["sports_played"] = csv_input("Sports you play", prefix+"_played")
    out["sports_followed"] = csv_input("Sports, leagues or teams you follow", prefix+"_followed")
    out["rival_teams"] = csv_input("Rival teams (optional)", prefix+"_rivals", "Only enter explicit rival labels if you want the rivalry adjustment")
    st.markdown("#### Gaming")
    out["gaming_hardware"] = csv_input("Gaming platforms / hardware", prefix+"_hardware")
    out["gaming_focus"] = st.slider("Gaming style: story-driven → competitive", 0.0, 1.0, float(p.get("gaming_focus",.5)), .05, key=prefix+"_focus")
    out["multiplayer_games"] = csv_input("Multiplayer games", prefix+"_games")
    hours = st.multiselect("Usual active hours", list(range(24)), default=[int(x) for x in p.get("active_hours",[])], key=prefix+"_hours",
                           format_func=lambda x: f"{x:02d}:00")
    out["active_hours"] = hours
    st.markdown("#### Board games")
    out["board_games"] = csv_input("Board games you enjoy", prefix+"_board")
    out["board_complexity"] = st.slider("Preferred complexity (BGG scale)", 1.0, 5.0, float(p.get("board_complexity",3.0)), .1, key=prefix+"_complexity")
    return out

def weight_editor(existing, prefix):
    st.caption("Set importance from 1 (low) to 5 (high).")
    cols = st.columns(2)
    result = {}
    for i, cat in enumerate(CATS):
        with cols[i % 2]:
            result[cat] = st.slider(cat, 1, 5, int((existing or {}).get(cat,3)), key=f"{prefix}_{i}")
    return result

def score_chart(result):
    labels, values = [], []
    for cat in CATS:
        score = result["scores"].get(cat)
        if score is not None:
            labels.append(cat)
            values.append(round(score*100,1))
    if not values:
        st.info("Add comparable information to both profiles to unlock the chart.")
        return
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=values+[values[0]], theta=labels+[labels[0]], fill="toself",
                                  line=dict(color="#c6a7ff",width=2), fillcolor="rgba(198,167,255,.16)"))
    fig.update_layout(polar=dict(bgcolor="rgba(0,0,0,0)", radialaxis=dict(visible=True,range=[0,100],gridcolor="#393142",tickfont=dict(color="#a9a0b3")),
                                 angularaxis=dict(gridcolor="#393142",tickfont=dict(color="#e6dff0"))),
                      paper_bgcolor="rgba(0,0,0,0)", font_color="#eeeaf2", showlegend=False,
                      margin=dict(l=45,r=45,t=30,b=30), height=420)
    st.plotly_chart(fig,use_container_width=True)

def render_result(a_name,b_name,result):
    score=result["overall"]
    st.markdown('<div class="smallcaps">Your resonance report</div>',unsafe_allow_html=True)
    left,right=st.columns([1,2])
    with left:
        st.markdown('<div class="card">',unsafe_allow_html=True)
        st.markdown(f'<div class="score">{score:.1f}%</div>' if score is not None else '<div class="score">—</div>',unsafe_allow_html=True)
        st.markdown(f"**{engine.interpret_score(score)}**")
        st.caption(f"{result['available_categories']}/10 dimensions comparable · {result['confidence']:.0f}% data confidence")
        st.markdown('</div>',unsafe_allow_html=True)
        st.metric("Dimensions with data",f"{result['available_categories']} / 10")
        st.metric("Data confidence",f"{result['confidence']:.0f}%")
    with right:
        score_chart(result)
    st.markdown("### Dimension by dimension")
    rows=[]
    for cat in CATS:
        v=result["scores"].get(cat)
        rows.append({"Dimension":cat,"Score":"Not enough data" if v is None else f"{v*100:.1f}%",
                     "Progress":0 if v is None else round(v*100,1)})
    st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
    c1,c2=st.columns(2)
    with c1:
        st.markdown("### Shared interests")
        if result["shared"]:
            for k,v in result["shared"].items():
                st.markdown(f"**{k}:** {', '.join(v)}")
        else: st.caption("No exact shared interests found in the entered data yet.")
    with c2:
        st.markdown("### Differences & discovery")
        for item in engine.recommendations_from_result(result):
            st.markdown(f"• {item}")
    with st.expander("View full text report"):
        st.code(engine.make_report(a_name,b_name,result),language="text")

def emotional_profile_form(user, prefix):
    """Render emotional profile input form."""
    from frequency import EmotionalProfile, PersonalityProfile, SocialEnergy, AttachmentStyle, ConflictStyle

    # Load existing emotional data if present
    existing_emotional = user.get("emotional", {})

    st.markdown("### Personality")
    st.caption("Optional · 0–10 scale · No right or wrong answers")
    col1, col2 = st.columns(2)
    with col1:
        openness = st.slider("Openness — curious, imaginative, open to new experiences", 0, 10,
                             int(existing_emotional.get("personality", {}).get("openness", 5)), key=f"{prefix}_openness")
        conscientiousness = st.slider("Conscientiousness — organized, disciplined, reliable", 0, 10,
                                      int(existing_emotional.get("personality", {}).get("conscientiousness", 5)), key=f"{prefix}_conscientiousness")
        extraversion = st.slider("Extraversion — outgoing, energetic, socially confident", 0, 10,
                                 int(existing_emotional.get("personality", {}).get("extraversion", 5)), key=f"{prefix}_extraversion")
    with col2:
        agreeableness = st.slider("Agreeableness — cooperative, trusting, compassionate", 0, 10,
                                  int(existing_emotional.get("personality", {}).get("agreeableness", 5)), key=f"{prefix}_agreeableness")
        neuroticism = st.slider("Emotional sensitivity — reactive, anxious, easily stressed", 0, 10,
                                int(existing_emotional.get("personality", {}).get("neuroticism", 5)), key=f"{prefix}_neuroticism")

    st.markdown("### Attachment & conflict style")
    attachment_options = [s.value for s in AttachmentStyle]
    conflict_options = [s.value for s in ConflictStyle]

    col1, col2 = st.columns(2)
    with col1:
        attachment_style = st.selectbox(
            "Attachment style",
            attachment_options,
            index=attachment_options.index(existing_emotional.get("personality", {}).get("attachment_style", "secure")),
            key=f"{prefix}_attachment",
            help="How you relate in close relationships"
        )
    with col2:
        conflict_style = st.selectbox(
            "Conflict style",
            conflict_options,
            index=conflict_options.index(existing_emotional.get("personality", {}).get("conflict_style", "talk_it_out")),
            key=f"{prefix}_conflict",
            help="How you tend to handle disagreements"
        )

    st.markdown("### Social energy")
    st.caption("Optional · 1–10 scale")
    col1, col2, col3 = st.columns(3)
    with col1:
        time_with_people = st.slider("Time with people feels good", 1, 10,
                                     int(existing_emotional.get("social_energy", {}).get("time_with_people_feels_good", 5)), key=f"{prefix}_social_good")
    with col2:
        alone_time = st.slider("Alone time needed to recharge", 1, 10,
                               int(existing_emotional.get("social_energy", {}).get("alone_time_needed", 5)), key=f"{prefix}_social_alone")
    with col3:
        meet_freq = st.slider("How often you like to meet people", 1, 10,
                              int(existing_emotional.get("social_energy", {}).get("meet_frequency", 5)), key=f"{prefix}_social_meet")

    st.markdown("### Things I find easy (energy-giving)")
    st.caption("Optional · Rate 1–10 · Add your own or choose examples")
    easy_examples = [
        "quiet dinners", "deep talks", "gaming together", "outdoor walks",
        "cooking together", "planned dates", "reading together", "listening to music",
        "morning coffee", "watching movies", "cuddling", "shared hobbies"
    ]

    existing_easy = existing_emotional.get("easy_situations", [])
    easy_dict = {item["situation"]: item["rating"] for item in existing_easy}

    # Allow adding custom situations
    easy_input = st.text_area(
        "Your easy situations (one per line, format: situation:rating)",
        value="\n".join([f"{k}:{v}" for k, v in easy_dict.items()]),
        key=f"{prefix}_easy_input",
        help="Examples: quiet_dinners:9, deep_talks:8, gaming_together:7"
    )

    easy_situations = []
    for line in easy_input.strip().split("\n"):
        line = line.strip()
        if line and ":" in line:
            try:
                situation, rating = line.rsplit(":", 1)
                situation = situation.strip()
                rating = int(rating.strip())
                if 1 <= rating <= 10 and situation:
                    easy_situations.append({"situation": situation, "rating": rating})
            except ValueError:
                pass

    st.markdown("### Things I find hard (draining)")
    st.caption("Optional · Rate 1–10 · Private — never shown to the other person")
    hard_examples = [
        "loud crowds", "surprise plans", "being ignored", "sudden schedule changes",
        "meeting new people", "long phone calls", "conflict confrontation", "unexpected visitors",
        "being criticized", "feeling rushed", "last-minute cancellations"
    ]

    existing_hard = existing_emotional.get("hard_situations", [])
    hard_dict = {item["situation"]: item["rating"] for item in existing_hard}

    hard_input = st.text_area(
        "Your hard situations (one per line, format: situation:rating)",
        value="\n".join([f"{k}:{v}" for k, v in hard_dict.items()]),
        key=f"{prefix}_hard_input",
        help="Examples: loud_crowds:7, surprise_plans:6, being_ignored:5"
    )

    hard_situations = []
    for line in hard_input.strip().split("\n"):
        line = line.strip()
        if line and ":" in line:
            try:
                situation, rating = line.rsplit(":", 1)
                situation = situation.strip()
                rating = int(rating.strip())
                if 1 <= rating <= 10 and situation:
                    hard_situations.append({"situation": situation, "rating": rating})
            except ValueError:
                pass

    st.markdown("### What helps me when things are hard")
    st.caption("Optional · Rate 1–10 · Private — only complementary helps are shared")
    helps_examples = [
        "give me space", "check in gently", "reassure me", "plan ahead",
        "listen without fixing", "use humor", "distract me", "stay present",
        "physical affection", "help me organize", "validate my feelings"
    ]

    existing_helps = existing_emotional.get("what_helps", [])
    helps_dict = {item["action"]: item["rating"] for item in existing_helps}

    helps_input = st.text_area(
        "What helps you (one per line, format: action:rating)",
        value="\n".join([f"{k}:{v}" for k, v in helps_dict.items()]),
        key=f"{prefix}_helps_input",
        help="Examples: give_me_space:9, check_in_gently:8, reassure_me:7"
    )

    what_helps = []
    for line in helps_input.strip().split("\n"):
        line = line.strip()
        if line and ":" in line:
            try:
                action, rating = line.rsplit(":", 1)
                action = action.strip()
                rating = int(rating.strip())
                if 1 <= rating <= 10 and action:
                    what_helps.append({"action": action, "rating": rating})
            except ValueError:
                pass

    # Build emotional profile dict
    emotional_data = {
        "personality": {
            "openness": openness,
            "conscientiousness": conscientiousness,
            "extraversion": extraversion,
            "agreeableness": agreeableness,
            "neuroticism": neuroticism,
            "attachment_style": attachment_style,
            "conflict_style": conflict_style,
        },
        "social_energy": {
            "time_with_people_feels_good": time_with_people,
            "alone_time_needed": alone_time,
            "meet_frequency": meet_freq,
        },
        "easy_situations": easy_situations,
        "hard_situations": hard_situations,
        "what_helps": what_helps,
    }

    return emotional_data

def render_simulation_result(result, name_a, name_b):
    """Render the Frequency simulation results page."""
    good_pct = result["good_percent"] * 100
    ci_low = result["wilson_ci_low"] * 100
    ci_high = result["wilson_ci_high"] * 100

    st.markdown('<div class="smallcaps">Frequency simulation · 90-day chemistry forecast</div>', unsafe_allow_html=True)
    st.title(f"Chemistry: {name_a} × {name_b}")

    # One-line summary
    st.markdown(
        f'<div class="card" style="margin-bottom:1rem;"><div class="smallcaps">Summary</div>'
        f'{good_pct:.1f}% chance it goes well (95% CI: [{ci_low:.1f}%, {ci_high:.1f}%])'
        f'{" ⚠ Saturated" if result.get("saturated_flag") else ""}'
        f'{" ⚠ Sensitive" if result.get("sensitivity_flag") else ""}</div>',
        unsafe_allow_html=True
    )

    # Header card
    st.markdown('<div class="card">', unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Chance it goes well (simulated)", f"{good_pct:.1f}%")
    with col2:
        st.metric("95% confidence interval", f"[{ci_low:.1f}%, {ci_high:.1f}%]")
    with col3:
        sat_flag = "⚠ Saturated" if result.get("saturated_flag") else "Normal"
        sens_flag = "⚠ Sensitive" if result.get("sensitivity_flag") else "Stable"
        st.metric("Flags", f"{sat_flag} · {sens_flag}")
    st.markdown('</div>', unsafe_allow_html=True)

    # Weekly satisfaction curve
    st.markdown("### Weekly satisfaction trend")
    weekly_a = result.get("weekly_satisfaction_a", [])
    weekly_b = result.get("weekly_satisfaction_b", [])

    if weekly_a and weekly_b:
        fig = go.Figure()
        weeks = list(range(1, len(weekly_a) + 1))
        fig.add_trace(go.Scatter(
            x=weeks, y=[s*100 for s in weekly_a],
            mode='lines+markers', name=name_a,
            line=dict(color='#c6a7ff', width=2), marker=dict(size=6)
        ))
        fig.add_trace(go.Scatter(
            x=weeks, y=[s*100 for s in weekly_b],
            mode='lines+markers', name=name_b,
            line=dict(color='#ffb3a7', width=2), marker=dict(size=6)
        ))
        fig.update_layout(
            xaxis_title="Week", yaxis_title="Satisfaction (%)",
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font_color="#eeeaf2", legend=dict(bgcolor="rgba(0,0,0,0)"),
            xaxis=dict(gridcolor="#393142"), yaxis=dict(gridcolor="#393142", range=[0, 100]),
            margin=dict(l=45,r=45,t=30,b=30), height=400
        )
        st.plotly_chart(fig, use_container_width=True)

    # Helper: get human-readable label for a factor key
    def get_label(key: str) -> str:
        """Convert snake_case key to human-readable label."""
        # Check all label maps
        for label_map in (WHAT_HELPS_LABELS, HARD_SITUATION_LABELS, EASY_SITUATION_LABELS):
            if key in label_map:
                return label_map[key]
        # Fallback: replace underscores with spaces and title-case
        return key.replace("_", " ").title()

    # Helper: filter factors by effect size threshold
    def filter_significant(factors: list, threshold: float = MIN_EFFECT_THRESHOLD) -> list:
        """Filter factors with effect size above threshold."""
        return [(f, e, c) for f, e, c in factors if abs(e) >= threshold]

    # Factors by effect size - unified display
    # "What helps" and "What hurts" use ONE consistent significance cut-off
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### What helps (positive factors)")
        pos_factors = filter_significant(result.get("top_positive_factors", []))
        if pos_factors:
            for factor, effect, count in pos_factors[:5]:
                label = get_label(factor)
                tag = " (minor)" if effect < 0.05 else ""
                st.markdown(f"• **{label}** — effect: {effect:+.3f}{tag} ({count} occurrences)")
        else:
            st.caption("No significant positive factors detected")

    with col2:
        st.markdown("### What hurts (negative factors)")
        neg_factors = filter_significant(result.get("top_negative_factors", []))
        if neg_factors:
            for factor, effect, count in neg_factors[:5]:
                label = get_label(factor)
                tag = " (minor)" if abs(effect) < 0.05 else ""
                st.markdown(f"• **{label}** — effect: {effect:+.3f}{tag} ({count} occurrences)")
        else:
            st.caption("No significant negative factors detected")

    # Common challenging moments - unified with "What hurts" cut-off
    # Only show hard moments that actually hurt (negative effect) and are above threshold
    st.markdown("### Common challenging moments")
    hard_moments = filter_significant(result.get("common_hard_moments", []))
    if hard_moments:
        for situation, effect, count in hard_moments[:5]:
            label = get_label(situation)
            tag = " (minor)" if abs(effect) < 0.05 else ""
            st.markdown(f"• **{label}** — effect: {effect:+.3f}{tag} ({count} occurrences)")
    else:
        st.caption("No recurring challenging moments detected above significance threshold")

    # Conversation starters
    st.markdown("### Conversation starters")
    starters = [
        "How do you usually recharge after a draining day?",
        "What does a perfect low-key evening look like for you?",
        "When plans change suddenly, what helps you adapt?",
        "What's something small a partner can do that means a lot?",
        "How do you prefer to work through disagreements?",
    ]
    for starter in starters:
        st.markdown(f"• {starter}")

    # Sensitivity details - expanded by default
    with st.expander("Sensitivity analysis", expanded=True):
        details = result.get("sensitivity_details", {})
        if details:
            st.write(f"Base chance it goes well: {details.get('base_good_percent', 0):.1%}")
            st.write(f"Max parameter swing: {details.get('max_swing', 0):.1%}")
            if "variations" in details:
                st.write("Parameter variations:")
                for var, data in details["variations"].items():
                    st.write(f"  • {var}: {data['good_percent']:.1%} ({data['diff_from_base']:+.1%})")

    # Disclaimer
    st.divider()
    st.info(
        "🔮 **This is a playful forecast for fun and conversation, not a verdict on your relationship.** "
        "The simulation models 90 days of daily interactions based on the preferences you both shared. "
        "Real relationships are vastly more complex. Use this as a mirror for reflection, not a crystal ball."
    )

    # Full summary
    with st.expander("View full simulation summary"):
        st.code(result.get("summary", "No summary available"), language="text")

def landing():
    st.markdown('<div class="hero"><div class="smallcaps">Frequency · Multi-dimensional compatibility architecture</div>', unsafe_allow_html=True)
    st.title("Find the frequency you share.")
    st.markdown("Ten dimensions of taste. Six mathematical models. One honest number.")
    st.markdown('<span class="pill">10 DIMENSIONS</span>　<span class="pill">6 MATHEMATICAL MODELS</span>　<span class="pill">PRIVATE LOCAL DATABASE</span>　<span class="pill">90-DAY SIMULATION</span></div>', unsafe_allow_html=True)
    st.divider()
    users = db.get_users()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Saved profiles", len(users))
    m2.metric("Dimensions", 10)
    m3.metric("Scoring models", 6)
    m4.metric("Simulation runs", 200)
    st.markdown("### Start exploring")
    a, b, c, d = st.columns(4)
    with a:
        st.markdown('<div class="card"><div class="smallcaps">01 · Create</div><h3>Build your profile</h3><p class="muted">Map the artists, stories, hobbies and games that make up your taste.</p></div>', unsafe_allow_html=True)
    with b:
        st.markdown('<div class="card"><div class="smallcaps">02 · Discover</div><h3>Move through the deck</h3><p class="muted">Compare profiles one at a time and find where your interests overlap.</p></div>', unsafe_allow_html=True)
    with c:
        st.markdown('<div class="card"><div class="smallcaps">03 · Understand</div><h3>Read the synthesis</h3><p class="muted">See category scores, shared interests, gaps and confidence.</p></div>', unsafe_allow_html=True)
    with d:
        st.markdown('<div class="card"><div class="smallcaps">04 · Simulate</div><h3>See your chemistry</h3><p class="muted">Run a 90-day relationship simulation with emotional dynamics.</p></div>', unsafe_allow_html=True)
    st.info("Frequency measures similarity in the interests people choose to share. It does not measure someone's worth, personality, or the quality of a relationship.")

def main():
    with st.sidebar:
        st.markdown("## ✳ FREQUENCY")
        st.caption("Find your frequency.")
        page = st.radio("Navigate", [
            "Home", "Create profile", "Profiles", "Discovery deck",
            "Compare", "Emotional profile", "Chemistry", "History",
            "Methodology", "Data & exports"
        ], label_visibility="collapsed")
        st.divider()
        st.caption("Python edition · Local-first")
        st.caption("Your profiles stay in the local SQLite database on this device.")

    if page == "Home":
        landing()

    elif page == "Create profile":
        st.markdown('<div class="smallcaps">Your signal · 01</div>', unsafe_allow_html=True)
        st.title("Build your profile.")
        name = st.text_input("Profile name")
        existing = db.find_user_by_name(name) if name.strip() else None
        if existing:
            st.info("A profile with this name exists. Saving will update it.")
        with st.form("profile_form", clear_on_submit=False):
            profile = user_to_form(existing["profile"] if existing else engine.DEFAULT_PROFILE.copy(), "create")
            st.markdown("### What matters to you?")
            weights = weight_editor(existing["weights"] if existing else engine.default_weights(), "create_weight")
            submitted = st.form_submit_button("Save profile")
        if submitted:
            try:
                # Save with existing emotional data if present
                emotional = existing.get("emotional", {}) if existing else {}
                user_id = db.save_user(name, profile, weights, existing["id"] if existing else None, emotional)
                st.success("Profile saved.")
                st.rerun()
            except Exception as e:
                st.error(str(e))

    elif page == "Profiles":
        st.title("Your profiles.")
        users = db.get_users()
        if not users:
            st.info("No profiles yet. Create the first one to get started.")
        for u in users:
            emotional = u.get("emotional", {})
            has_emotional = bool(emotional.get("personality") or emotional.get("easy_situations"))
            with st.expander(f"{u['name']}  ·  {engine.profile_completeness(u['profile'])*100:.0f}% profile coverage {'🧠' if has_emotional else ''}"):
                st.write("Importance settings")
                st.json(u["weights"])
                if emotional:
                    st.write("Emotional profile")
                    st.json(emotional)
                if st.button("Delete profile", key=f"del_{u['id']}"):
                    db.delete_user(u["id"]); st.success("Deleted."); st.rerun()

    elif page == "Discovery deck":
        st.markdown('<div class="smallcaps">One profile at a time · 02</div>', unsafe_allow_html=True)
        st.title("The discovery deck.")
        users = db.get_users()
        if len(users) < 2:
            st.info("Save at least two profiles to use the deck.")
        else:
            names = [u["name"] for u in users]
            me = st.selectbox("Your profile", names, key="deck_me")
            candidates = [n for n in names if n != me]
            other = st.selectbox("Discover", candidates, key="deck_other")
            a = next(x for x in users if x["name"] == me); b = next(x for x in users if x["name"] == other)
            result = engine.calculate_compatibility(a["profile"], b["profile"], a["weights"], b["weights"])
            render_result(a["name"], b["name"], result)
            if st.button("Save this comparison"):
                db.save_comparison(a["id"], b["id"], result); st.success("Added to comparison history.")

    elif page == "Compare":
        st.title("Compare two profiles.")
        users = db.get_users()
        if len(users) < 2:
            st.info("You need at least two saved profiles.")
        else:
            names = [u["name"] for u in users]
            a_name = st.selectbox("First profile", names, key="cmp_a")
            b_name = st.selectbox("Second profile", [n for n in names if n != a_name], key="cmp_b")
            if st.button("Calculate compatibility", type="primary"):
                a = next(x for x in users if x["name"] == a_name); b = next(x for x in users if x["name"] == b_name)
                result = engine.calculate_compatibility(a["profile"], b["profile"], a["weights"], b["weights"])
                st.session_state["last_result"] = (a, b, result)
            if "last_result" in st.session_state:
                a, b, r = st.session_state["last_result"]
                render_result(a["name"], b["name"], r)
                if st.button("Save comparison to history"):
                    db.save_comparison(a["id"], b["id"], r); st.success("Comparison saved.")

    elif page == "Emotional profile":
        st.markdown('<div class="smallcaps">Your inner world · 03</div>', unsafe_allow_html=True)
        st.title("Emotional profile.")
        st.markdown(
            "This section is **optional and completely private**. "
            "Your answers are never shown to the other person. "
            "Only complementary patterns (e.g., one needs space, the other offers check-ins) "
            "are used in the simulation. You can skip any question."
        )
        st.divider()

        users = db.get_users()
        if not users:
            st.info("Create a profile first, then add emotional depth here.")
        else:
            names = [u["name"] for u in users]
            selected_name = st.selectbox("Choose profile", names, key="emotional_profile_select")
            user = next(u for u in users if u["name"] == selected_name)

            with st.form("emotional_form"):
                emotional_data = emotional_profile_form(user, "emotional")
                submitted = st.form_submit_button("Save emotional profile", type="primary")

            if submitted:
                try:
                    # Merge with existing emotional data
                    existing_emotional = user.get("emotional", {})
                    merged = {**existing_emotional, **emotional_data}
                    db.save_user(user["name"], user["profile"], user["weights"], user["id"], merged)
                    st.success("Emotional profile saved.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    elif page == "Chemistry":
        st.markdown('<div class="smallcaps">90-day forecast · 04</div>', unsafe_allow_html=True)
        st.title("See your chemistry.")
        st.markdown(
            "Pick two profiles with emotional data to run a 200-run, 90-day relationship simulation. "
            "Results show percentage of 'good' runs, confidence intervals, weekly satisfaction, "
            "and what helps/hurts — all without revealing private details."
        )
        st.divider()

        users = db.get_users()
        if len(users) < 2:
            st.info("You need at least two saved profiles.")
        else:
            # Filter users with emotional data
            users_with_emotional = [u for u in users if u.get("emotional", {}).get("personality")]
            if len(users_with_emotional) < 2:
                st.warning("At least two profiles need emotional data. Go to **Emotional profile** to add it.")
            else:
                names = [u["name"] for u in users_with_emotional]
                a_name = st.selectbox("First profile", names, key="chem_a")
                b_name = st.selectbox("Second profile", [n for n in names if n != a_name], key="chem_b")

                col1, col2 = st.columns(2)
                with col1:
                    runs = st.number_input("Simulation runs", 50, 1000, 200, 50, key="chem_runs")
                with col2:
                    seed = st.number_input("Random seed", 1, 999999, 42, key="chem_seed")

                if st.button("Run simulation", type="primary"):
                    a = next(u for u in users_with_emotional if u["name"] == a_name)
                    b = next(u for u in users_with_emotional if u["name"] == b_name)

                    # Convert to Frequency profiles
                    profile_a = profile_to_frequency_profile(a["profile"], a["weights"])
                    profile_b = profile_to_frequency_profile(b["profile"], b["weights"])

                    # Build emotional profiles
                    emotional_a = get_default_emotional_profile(profile_a.user_id, a["name"])
                    emotional_b = get_default_emotional_profile(profile_b.user_id, b["name"])
                    emotional_a = merge_emotional_profile(emotional_a, a.get("emotional", {}))
                    emotional_b = merge_emotional_profile(emotional_b, b.get("emotional", {}))

                    # Progress bar
                    progress_bar = st.progress(0)
                    status_text = st.empty()

                    def progress_callback(current, total):
                        progress_bar.progress(current / total)
                        status_text.text(f"Running simulation {current}/{total}...")

                    with st.spinner("Running 90-day simulation..."):
                        result = run_simulation_cached(
                            profile_a, profile_b, emotional_a, emotional_b,
                            seed=seed, runs=runs,
                            satisfaction_threshold=0.45,
                            max_unresolved_conflicts=2,
                            progress_callback=progress_callback,
                        )

                    progress_bar.progress(1.0)
                    status_text.text("Complete!")
                    st.session_state["chem_result"] = (a, b, result)
                    st.rerun()

                if "chem_result" in st.session_state:
                    a, b, result = st.session_state["chem_result"]
                    render_simulation_result(result, a["name"], b["name"])

    elif page == "History":
        st.title("Comparison history.")
        rows = db.history()
        if not rows:
            st.info("No comparisons saved yet.")
        else:
            df = pd.DataFrame([dict(x) for x in rows])
            df["score"] = df["score"].map(lambda x: "—" if pd.isna(x) else f"{x:.1f}%")
            st.dataframe(df[["id", "name_a", "name_b", "score", "confidence", "created_at"]], hide_index=True, use_container_width=True)

    elif page == "Methodology":
        st.title("Ten dimensions. Their own mathematics.")
        descriptions = [
            ("Music Artists", "IDF-weighted cosine", "Shared artists are weighted by rarity; niche overlap contributes more than very common artists."),
            ("Album Depth", "70% Jaccard + 30% habit similarity", "Shared album titles plus similarity in album-deep listening habits."),
            ("Movie Taste", "TF-IDF cosine", "Genres, directors and studios form a rarity-weighted feature vector."),
            ("OTT Shows", "50% platform match + 50% Gaussian decay", "Platform overlap and weekly viewing-hour similarity (σ = 5 hours)."),
            ("TV Series", "80% genre/universe cosine + 20% pace match", "Similarity across TV genres and universes, with binge/weekly preference."),
            ("Hobbies", "Pairwise cross-affinity", "Exact matches and configured complementary hobby pairs contribute."),
            ("Sports", "50% played + 50% followed − rivalry penalty", "Compares sports played and followed; explicit rivalry can deduct 0.15."),
            ("Gaming Ecosystem", "40% hardware match + 60% focus similarity", "Shared gaming hardware plus story-driven/competitive preference."),
            ("Multiplayer", "Game-title Jaccard × schedule cosine", "Shared games, adjusted by overlap in active hours when both are supplied."),
            ("Board Games", "1 − complexity distance / 4", "Compares preferred complexity on a 1–5 scale.")]
        for i, (name, model, desc) in enumerate(descriptions, 1):
            with st.expander(f"{i:02d} · {name} — {model}", expanded=(i == 1)):
                st.write(desc)
        st.markdown("### Master aggregation")
        st.latex(r"w_k = W_k / \sum_{m=1}^{10} W_m")
        st.latex(r"S_{total}=100\times\sum_{k=1}^{10}(w_k\cdot S_k)")
        st.caption("The Python engine uses mutual preference weighting: each person's normalized category weights are averaged before aggregation. Categories without comparable data are excluded and the remaining weights are renormalized. A separate data-confidence indicator reports coverage.")

        st.divider()
        st.markdown("### Frequency 90-day simulation")
        st.markdown("""
        The chemistry forecast uses a separate emotional engine:
        - **Mood dynamics**: Mean-reverting Ornstein-Uhlenbeck process per person
        - **Daily events**: Situations (easy/hard) triggered by day types (date, weekend, birthday, busy week, disagreement)
        - **Partner responses**: Based on "what helps" preferences — complementary helps boost comfort
        - **Satisfaction**: 40% liking + 40% comfort + 10% mood - 10% unresolved conflicts
        - **Good run threshold**: Satisfaction ≥ 0.45, unresolved conflicts ≤ 2, both want to continue
        - **Batch runs**: 200 seeded simulations with Wilson 95% confidence interval
        - **Privacy**: Hard situations, trait ratings, and what-helps details are never shown to the other person
        """)

    elif page == "Data & exports":
        st.title("Your data.")
        users = db.get_users()
        st.caption(f"{len(users)} profiles stored in the local SQLite database.")
        if users:
            payload = json.dumps(users, indent=2, ensure_ascii=False)
            st.download_button("Export profiles as JSON", payload, "frequency_profiles.json", "application/json")
            rows = []
            for u in users:
                rows.append({"id": u["id"], "name": u["name"], "profile": json.dumps(u["profile"], ensure_ascii=False), "weights": json.dumps(u["weights"], ensure_ascii=False), "emotional": json.dumps(u.get("emotional", {}), ensure_ascii=False)})
            st.download_button("Export profiles as CSV", pd.DataFrame(rows).to_csv(index=False), "frequency_profiles.csv", "text/csv")
        st.caption(f"Database file: {DB_PATH.name}")
        st.caption("Keep a backup of frequency_data.db if you want to preserve your profiles.")

if __name__ == "__main__":
    main()