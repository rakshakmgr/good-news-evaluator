import streamlit as st
import requests
import json

st.set_page_config(
    page_title="Good News Evaluator",
    page_icon="🗞️",
    layout="centered"
)

st.markdown("""
<style>
    .main { max-width: 680px; margin: 0 auto; }
    .score-big { font-size: 3rem; font-weight: 700; }
    .badge {
        display: inline-block;
        padding: 3px 12px;
        border-radius: 99px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    .crit-row { font-size: 0.9rem; margin: 4px 0; }
    .hist-row { font-size: 0.85rem; padding: 6px 0; border-bottom: 1px solid #eee; }
</style>
""", unsafe_allow_html=True)

GROQ_API_KEY = st.secrets.get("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", "")

SYSTEM_PROMPT = """You are a fair, balanced evaluator for a Nepali company's weekly team meeting "good news" check-in. If someone does not share genuine good news, they pay a NPR 50 penalty.

Score the update from 1-10 using these guidelines:

SCORING SCALE:
8-10: Clear, genuine good news - milestone events, meaningful achievements, family/health wins, significant experiences
6-7: Decent positive update - qualifies, counts as good news
4-5: Borderline - routine lifestyle or mildly pleasant but not meaningfully positive
2-3: Mostly neutral, no real positive element, filler content
1: Not good news at all - explicitly negative, or "no good news"

CULTURAL CONTEXT (this team is based in Nepal/Kathmandu):
- Cultural/religious events like Jatra, Lhosar, Ghode Jatra, visiting temples are valid cultural celebrations - score 5-6
- Visiting places for sightseeing/trips - score 5-6
- Family milestones (engagement, marriage, recovery from illness) - score 7-9
- Professional wins (training, IPO allocation, business learning) - score 7-9
- Just eating food, watching a movie, or routine shopping - score 3-4
- Explicitly stating "no good news" - score 1, penalty applies

FEW-SHOT EXAMPLES from this team's past meetings:
- "Got engaged" -> 9
- "Mother recovered from illness" -> 8
- "IPO allocated" -> 8
- "Recovered previously lent loan money" -> 8
- "Attended advanced HR training" -> 7
- "Celebrated Lhosar" -> 7
- "Daughter prepared kimchi fried rice for the first time" -> 7
- "Participated in his brother's engagement ceremony" -> 7
- "Learned new knowledge related to T.D." -> 6
- "Received a new coat as a gift" -> 6
- "Attended a Jatra at a friend's place" -> 6
- "Sister learned how to ride a bike" -> 6
- "Celebrated sister's birthday" -> 6
- "Visited Chitwan, Sauraha" -> 6
- "Visited with family and enjoyed Chinese cuisine" -> 5
- "Repaired bike at low cost" -> 5
- "Met with school friend" -> 5
- "Visited Pathivhara Temple" -> 5
- "Went to Diamond Restaurant with friends" -> 4
- "Tried a new Chinese dish for the first time" -> 4
- "Purchased a portable Bluetooth speaker" -> 4
- "Watched the movie Dhurandar 2" -> 3
- "Purchased a T-shirt and pants" -> 3
- "Spent time hanging out with friends" -> 3
- "Enjoyed chicken soup" -> 2
- "No good news" -> 1

Respond ONLY with a valid JSON object, no markdown, no backticks, no extra text:
{"score":7,"criteria":[{"label":"Genuinely positive","pass":true},{"label":"Specific & credible","pass":true},{"label":"Culturally relevant","pass":null},{"label":"Not forced or hollow","pass":true}],"penalty":false,"reasoning":"Your reasoning here."}"""


def evaluate_update(update_text):
    response = requests.post(
        'https://api.groq.com/openai/v1/chat/completions',
        headers={
            'Authorization': f'Bearer {GROQ_API_KEY}',
            'Content-Type': 'application/json'
        },
        json={
            'model': 'llama-3.3-70b-versatile',
            'temperature': 0.2,
            'max_tokens': 512,
            'messages': [
                {'role': 'system', 'content': SYSTEM_PROMPT},
                {'role': 'user', 'content': f'Update to evaluate: "{update_text}"'}
            ]
        }
    )
    response.raise_for_status()
    raw = response.json()['choices'][0]['message']['content']
    cleaned = raw.replace('```json', '').replace('```', '').strip()
    return json.loads(cleaned)


def get_score_color(score):
    if score >= 7:
        return "green"
    elif score >= 5:
        return "orange"
    return "red"


def get_verdict(score):
    if score >= 7:
        return "Qualifies", "✅"
    elif score >= 5:
        return "Borderline", "⚠️"
    return "Does not qualify", "❌"


if 'history' not in st.session_state:
    st.session_state.history = []

st.title("Good News Evaluator")
st.caption("AI-powered evaluation for your team's weekly check-in")

st.divider()

col1, col2 = st.columns(2)
with col1:
    member_name = st.text_input("Member name", placeholder="e.g. Ritik Maharjan")
with col2:
    meeting_date = st.date_input("Meeting date")

update_text = st.text_area(
    "Shared update",
    placeholder='e.g. "Got engaged last weekend!"',
    height=100
)

evaluate_clicked = st.button("Evaluate", type="primary", use_container_width=True)

if evaluate_clicked:
    if not update_text.strip():
        st.warning("Please enter an update to evaluate.")
    elif not GROQ_API_KEY:
        st.error("Groq API key not found. Please add it to your Streamlit secrets.")
    else:
        with st.spinner("Evaluating..."):
            try:
                result = evaluate_update(update_text.strip())
                score = result['score']
                color = get_score_color(score)
                verdict_text, verdict_icon = get_verdict(score)
                penalty = result['penalty']

                st.divider()

                score_col, verdict_col = st.columns([1, 3])
                with score_col:
                    st.markdown(f"<div style='font-size:3.5rem;font-weight:700;color:{color};line-height:1;'>{score}<span style='font-size:1.2rem;color:gray;'>/10</span></div>", unsafe_allow_html=True)
                with verdict_col:
                    st.markdown(f"### {verdict_icon} {verdict_text}")
                    if penalty:
                        st.error("NPR 50 penalty applies — does not qualify as good news")
                    else:
                        st.success("NPR 50 penalty waived — qualifies as good news")

                st.progress(score / 10)

                st.markdown("**Criteria**")
                crit_cols = st.columns(2)
                for i, crit in enumerate(result['criteria']):
                    with crit_cols[i % 2]:
                        if crit['pass'] is True:
                            st.markdown(f"🟢 {crit['label']}")
                        elif crit['pass'] is False:
                            st.markdown(f"🔴 {crit['label']}")
                        else:
                            st.markdown(f"⚪ {crit['label']}")

                st.markdown("**Reasoning**")
                st.info(result['reasoning'])

                st.session_state.history.insert(0, {
                    'name': member_name or 'Unknown',
                    'date': str(meeting_date),
                    'update': update_text.strip(),
                    'score': score,
                    'penalty': penalty
                })

            except Exception as e:
                st.error(f"Error: {str(e)}")

st.divider()
st.subheader("Session summary")

if st.session_state.history:
    total = len(st.session_state.history)
    qualify = sum(1 for h in st.session_state.history if not h['penalty'])
    penalties = sum(1 for h in st.session_state.history if h['penalty'])

    m1, m2, m3 = st.columns(3)
    m1.metric("Evaluated", total)
    m2.metric("Qualify", qualify)
    m3.metric("Penalties", f"NPR {penalties * 50}")

    st.markdown("**Log**")
    for h in st.session_state.history:
        color = get_score_color(h['score'])
        penalty_tag = "❌ NPR 50" if h['penalty'] else "✅ OK"
        st.markdown(
            f"<div class='hist-row'>"
            f"<b>{h['name']}</b> &nbsp;·&nbsp; "
            f"<span style='color:gray;font-size:0.8rem;'>{h['date']}</span><br>"
            f"<span style='color:gray;'>{h['update']}</span> &nbsp; "
            f"<span style='color:{color};font-weight:600;'>{h['score']}/10</span> &nbsp; {penalty_tag}"
            f"</div>",
            unsafe_allow_html=True
        )

    if st.button("Clear session"):
        st.session_state.history = []
        st.rerun()
else:
    st.caption("No evaluations yet.")
