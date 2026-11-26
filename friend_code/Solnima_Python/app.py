import json
from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

import solnima_engine as engine

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "solnima_data.db"
EXPORT_DIR = APP_DIR / "exports"
EXPORT_DIR.mkdir(exist_ok=True)

st.set_page_config(
    page_title="Solnima — Find your frequency",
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

def landing():
    st.markdown('<div class="hero"><div class="smallcaps">Solnima · Multi-dimensional compatibility architecture</div>',unsafe_allow_html=True)
    st.title("Find the frequency you share.")
    st.markdown("Ten dimensions of taste. Six mathematical models. One honest number.")
    st.markdown('<span class="pill">10 DIMENSIONS</span>　<span class="pill">6 MATHEMATICAL MODELS</span>　<span class="pill">PRIVATE LOCAL DATABASE</span></div>',unsafe_allow_html=True)
    st.divider()
    users=db.get_users()
    m1,m2,m3=st.columns(3)
    m1.metric("Saved profiles",len(users))
    m2.metric("Dimensions",10)
    m3.metric("Scoring models",6)
    st.markdown("### Start exploring")
    a,b,c=st.columns(3)
    with a:
        st.markdown('<div class="card"><div class="smallcaps">01 · Create</div><h3>Build your profile</h3><p class="muted">Map the artists, stories, hobbies and games that make up your taste.</p></div>',unsafe_allow_html=True)
    with b:
        st.markdown('<div class="card"><div class="smallcaps">02 · Discover</div><h3>Move through the deck</h3><p class="muted">Compare profiles one at a time and find where your interests overlap.</p></div>',unsafe_allow_html=True)
    with c:
        st.markdown('<div class="card"><div class="smallcaps">03 · Understand</div><h3>Read the synthesis</h3><p class="muted">See category scores, shared interests, gaps and confidence.</p></div>',unsafe_allow_html=True)
    st.info("Solnima measures similarity in the interests people choose to share. It does not measure someone's worth, personality, or the quality of a relationship.")

def main():
    with st.sidebar:
        st.markdown("## ✳ SOLNIMA")
        st.caption("Find your frequency.")
        page=st.radio("Navigate",["Home","Create profile","Profiles","Discovery deck","Compare","History","Methodology","Data & exports"],label_visibility="collapsed")
        st.divider()
        st.caption("Python edition · Local-first")
        st.caption("Your profiles stay in the local SQLite database on this device.")
    if page=="Home":
        landing()

    elif page=="Create profile":
        st.markdown('<div class="smallcaps">Your signal · 01</div>',unsafe_allow_html=True)
        st.title("Build your profile.")
        name=st.text_input("Profile name")
        existing=db.find_user_by_name(name) if name.strip() else None
        if existing:
            st.info("A profile with this name exists. Saving will update it.")
        with st.form("profile_form",clear_on_submit=False):
            profile=user_to_form(existing["profile"] if existing else engine.DEFAULT_PROFILE.copy(),"create")
            st.markdown("### What matters to you?")
            weights=weight_editor(existing["weights"] if existing else engine.default_weights(),"create_weight")
            submitted=st.form_submit_button("Save profile")
        if submitted:
            try:
                db.save_user(name,profile,weights,existing["id"] if existing else None)
                st.success("Profile saved.")
                st.rerun()
            except Exception as e: st.error(str(e))

    elif page=="Profiles":
        st.title("Your profiles.")
        users=db.get_users()
        if not users: st.info("No profiles yet. Create the first one to get started.")
        for u in users:
            with st.expander(f"{u['name']}  ·  {engine.profile_completeness(u['profile'])*100:.0f}% profile coverage"):
                st.write("Importance settings")
                st.json(u["weights"])
                if st.button("Delete profile",key=f"del_{u['id']}"):
                    db.delete_user(u["id"]); st.success("Deleted."); st.rerun()

    elif page=="Discovery deck":
        st.markdown('<div class="smallcaps">One profile at a time · 02</div>',unsafe_allow_html=True)
        st.title("The discovery deck.")
        users=db.get_users()
        if len(users)<2:
            st.info("Save at least two profiles to use the deck.")
        else:
            names=[u["name"] for u in users]
            me=st.selectbox("Your profile",names,key="deck_me")
            candidates=[n for n in names if n!=me]
            other=st.selectbox("Discover",candidates,key="deck_other")
            a=next(x for x in users if x["name"]==me); b=next(x for x in users if x["name"]==other)
            result=engine.calculate_compatibility(a["profile"],b["profile"],a["weights"],b["weights"])
            render_result(a["name"],b["name"],result)
            if st.button("Save this comparison"):
                db.save_comparison(a["id"],b["id"],result); st.success("Added to comparison history.")

    elif page=="Compare":
        st.title("Compare two profiles.")
        users=db.get_users()
        if len(users)<2: st.info("You need at least two saved profiles.")
        else:
            names=[u["name"] for u in users]
            a_name=st.selectbox("First profile",names,key="cmp_a")
            b_name=st.selectbox("Second profile",[n for n in names if n!=a_name],key="cmp_b")
            if st.button("Calculate compatibility",type="primary"):
                a=next(x for x in users if x["name"]==a_name); b=next(x for x in users if x["name"]==b_name)
                result=engine.calculate_compatibility(a["profile"],b["profile"],a["weights"],b["weights"])
                st.session_state["last_result"]=(a,b,result)
            if "last_result" in st.session_state:
                a,b,r=st.session_state["last_result"]
                render_result(a["name"],b["name"],r)
                if st.button("Save comparison to history"):
                    db.save_comparison(a["id"],b["id"],r); st.success("Comparison saved.")

    elif page=="History":
        st.title("Comparison history.")
        rows=db.history()
        if not rows: st.info("No comparisons saved yet.")
        else:
            df=pd.DataFrame([dict(x) for x in rows])
            df["score"]=df["score"].map(lambda x:"—" if pd.isna(x) else f"{x:.1f}%")
            st.dataframe(df[["id","name_a","name_b","score","confidence","created_at"]],hide_index=True,use_container_width=True)

    elif page=="Methodology":
        st.title("Ten dimensions. Their own mathematics.")
        descriptions=[
        ("Music Artists","IDF-weighted cosine","Shared artists are weighted by rarity; niche overlap contributes more than very common artists."),
        ("Album Depth","70% Jaccard + 30% habit similarity","Shared album titles plus similarity in album-deep listening habits."),
        ("Movie Taste","TF-IDF cosine","Genres, directors and studios form a rarity-weighted feature vector."),
        ("OTT Shows","50% platform match + 50% Gaussian decay","Platform overlap and weekly viewing-hour similarity (σ = 5 hours)."),
        ("TV Series","80% genre/universe cosine + 20% pace match","Similarity across TV genres and universes, with binge/weekly preference."),
        ("Hobbies","Pairwise cross-affinity","Exact matches and configured complementary hobby pairs contribute."),
        ("Sports","50% played + 50% followed − rivalry penalty","Compares sports played and followed; explicit rivalry can deduct 0.15."),
        ("Gaming Ecosystem","40% hardware match + 60% focus similarity","Shared gaming hardware plus story-driven/competitive preference."),
        ("Multiplayer","Game-title Jaccard × schedule cosine","Shared games, adjusted by overlap in active hours when both are supplied."),
        ("Board Games","1 − complexity distance / 4","Compares preferred complexity on a 1–5 scale.")]
        for i,(name,model,desc) in enumerate(descriptions,1):
            with st.expander(f"{i:02d} · {name} — {model}",expanded=(i==1)):
                st.write(desc)
        st.markdown("### Master aggregation")
        st.latex(r"w_k = W_k / \\sum_{m=1}^{10} W_m")
        st.latex(r"S_{total}=100\\times\\sum_{k=1}^{10}(w_k\\cdot S_k)")
        st.caption("The Python engine uses mutual preference weighting: each person's normalized category weights are averaged before aggregation. Categories without comparable data are excluded and the remaining weights are renormalized. A separate data-confidence indicator reports coverage.")

    elif page=="Data & exports":
        st.title("Your data.")
        users=db.get_users()
        st.caption(f"{len(users)} profiles stored in the local SQLite database.")
        if users:
            payload=json.dumps(users,indent=2,ensure_ascii=False)
            st.download_button("Export profiles as JSON",payload,"solnima_profiles.json","application/json")
            rows=[]
            for u in users:
                rows.append({"id":u["id"],"name":u["name"],"profile":json.dumps(u["profile"],ensure_ascii=False),"weights":json.dumps(u["weights"],ensure_ascii=False)})
            st.download_button("Export profiles as CSV",pd.DataFrame(rows).to_csv(index=False),"solnima_profiles.csv","text/csv")
        st.caption(f"Database file: {DB_PATH.name}")
        st.caption("Keep a backup of solnima_data.db if you want to preserve your profiles.")

if __name__=="__main__":
    main()
