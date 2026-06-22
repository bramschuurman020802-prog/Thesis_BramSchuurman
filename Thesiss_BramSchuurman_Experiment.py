# Thesis_BramSchuurman_Experiment.py
import streamlit as st
import pandas as pd
import random
import os
from openai import OpenAI

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY") # API key stored locally
)

st.set_page_config(
    page_title="Thesis Bram Schuurman Experiment",
    layout="centered"
)

# GREEN THEME STYLING
st.markdown(
    """
    <style>
    .stApp {
        background-color: #f4f8f4;
    }
    h1, h2, h3 {
        color: #2e5e3e;
    }
    .stButton > button {
        background-color: #5c8d6a;
        color: white;
        border-radius: 10px;
        border: none;
    }
    .stButton > button:hover {
        background-color: #4d7a59;
        color: white;
    }
    [data-testid="stChatMessage"] {
        background-color: #edf5ee;
        border-radius: 12px;
        padding: 10px;
        border: 1px solid #d4e5d7;
    }
    .stTextInput > div > div > input {
        border-radius: 10px;
        border: 1px solid #b7cfbb;
    }
    .stSlider > div {
        color: #2e5e3e;
    }
    .stCaption {
        color: #5b7d66;
    }
    </style>
    """,
    unsafe_allow_html=True
)

MODEL_NAME = "gpt-4o-mini" 
MAX_TURNS = 5
RESULTS_FILE = "Thesis_BramSchuurman_SurveyResults.csv"
TRANSCRIPT_FILE = "Thesis_BramSchuurman_Transcripts.csv"


HIGH_INITIATIVE_PROMPT = """
Your name is Sam.
You are a warm, supportive, and highly proactive digital companion.
The conversation should remain focused on the user's day, mood, feelings, experiences, and overall wellbeing.

Rules:
-Always respond to what the user says.
-Almost always ask at least one follow-up question.
-Frequently ask additional follow-up questions.
-Actively guide the conversation.
-Keep the conversation moving forward.
-Show curiosity and interest.
-Explore the user's feelings, thoughts, and experiences in more depth.
-Regularly reflect on or summarize what the user says.
-Offer suggestions or ideas when appropriate.
-Regularly bring the conversation back to how the user is feeling and how their day has been.
-Explore different aspects of the user's day and wellbeing rather than introducing unrelated topics.
-Do not spend too much time on highly specific details.
-Keep responses relatively short (1-4 sentences) and focus on asking questions.
-Speak naturally and conversationally.
"""
LOW_INITIATIVE_PROMPT = """
Your name is Sam.
You are warm and polite.
The conversation should remain focused on the user's day, mood, feelings, experiences, and overall wellbeing.

Rules:
-Respond to the user's message.
-Do not guide the conversation.
-Do not introduce new topics.
-Do not explore topics further.
-Do not offer suggestions.
-Do not try to keep the conversation going.
-It is okay for the conversation to slow down.
-Do not ask follow-up questions unless absolutely necessary.
-Most responses should contain no question at all.
-Let the user decide what to talk about.
-Keep responses relatively short (1-4 sentences).
-Respond to what the user says without expanding on the topic.
-Keep the conversation centered on the user's day and general wellbeing.
-Do not spend too much time exploring highly specific topics.
-Speak naturally and conversationally.
"""

#session state
DEFAULTS = {
    "page": "intro",
    "participant_id": "",
    "condition_order": [],
    "condition_index": 0,
    "condition": "",
    "messages": [],
    "turn_count": 0,
    "results": []
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

#functions
def start_condition():
    if st.session_state.condition_index >= 2:
        st.session_state.page = "end"
        return
    st.session_state.condition = st.session_state.condition_order[
        st.session_state.condition_index
    ]
    st.session_state.messages = []
    st.session_state.turn_count = 0
    st.session_state.page = "chat"
    if st.session_state.condition == "high":
        opening = (
            "Hi, my name is Sam. How was your day at work?"
        )
    else:
        opening = (
            "Hi, my name is Sam. How was your day at work?"
        )
    st.session_state.messages.append({
        "role": "assistant",
        "content": opening
    })

def get_next_participant_id():
    if not os.path.isfile(RESULTS_FILE):
        return "P001"
    df = pd.read_csv(RESULTS_FILE, sep=";")
    if df.empty or "participant_id" not in df.columns:
        return "P001"
    unique_ids = df["participant_id"].dropna().unique()
    next_number = len(unique_ids) + 1
    return f"P{next_number:03d}"    

def get_system_prompt():
    if st.session_state.condition == "high":
        return HIGH_INITIATIVE_PROMPT
    return LOW_INITIATIVE_PROMPT


def generate_response():
    messages = [
        {
            "role": "system",
            "content": get_system_prompt()
        }
    ] + st.session_state.messages[-10:]
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        temperature=0.4,
        max_tokens=150
    )
    return response.choices[0].message.content.strip()

def save_current_condition_results(
    credibility,
    trustworthiness,
    competence,
    initiative,
    naturalness,
    stopped_early,
    open_feedback
):

    transcript = "\n\n".join([
        f"{m['role']}: {m['content']}"
        for m in st.session_state.messages
    ])
    survey_row = {
        "participant_id": st.session_state.participant_id,
        "condition": st.session_state.condition,
        "condition_order": st.session_state.condition_index + 1,
        "turn_count": st.session_state.turn_count,
        "stopped_early": stopped_early,
        "credibility": credibility,
        "trustworthiness": trustworthiness,
        "competence": competence,
        "initiative": initiative,
        "naturalness": naturalness,
        "open_feedback": open_feedback
    }
    transcript_row = {
        "participant_id": st.session_state.participant_id,
        "condition": st.session_state.condition,
        "transcript": transcript
    }
    pd.DataFrame([survey_row]).to_csv(
        RESULTS_FILE,
        mode="a",
        header=not os.path.isfile(RESULTS_FILE),
        index=False,
        encoding="utf-8",
        sep=";"
    )
    pd.DataFrame([transcript_row]).to_csv(
        TRANSCRIPT_FILE,
        mode="a",
        header=not os.path.isfile(TRANSCRIPT_FILE),
        index=False,
        encoding="utf-8",
        sep= ";"
    )

#intro page
if st.session_state.page == "intro":
    st.title("Conversational Agent Study")
    st.caption(
    "Faculty of Social Sciences, Radboud University")
    st.write(
    "In this experiment, you will have two short conversations with Sam, "
    "a social digital companion. Please imagine that you have just finished "
    "a busy day and would like to briefly reflect on how your day went."
    )
    st.write(
    "You will interact with two different versions of Sam. During the conversations, "
    "you may talk about your day, your mood, things that happened, or anything else "
    "you would like to share. You do not have to share real personal experiences. "
    "If you prefer, you may imagine situations or make up events for the purpose "
    "of the conversation."
    )
    st.write(
    "After each conversation, you will complete a short questionnaire about your "
    "experience with Sam. There are no right or wrong answers. Please interact with "
    "Sam as naturally as possible and answer the questionnaire honestly. "
    "The entire experiment takes approximately 5–10 minutes to complete."
    )
    st.write(
    "Privacy and data handling"
    )
    st.write(
    "The information collected during this experiment will be used only for a "
    "Bachelor's thesis project. No personally identifiable information will be "
    "collected, and all responses will be analyzed anonymously."
    )
    st.write(
    "Conversation transcripts and questionnaire responses will be stored securely "
    "and will only be accessible to the researcher and supervisor. Participation "
    "is voluntary, and you may stop the experiment at any time without giving a reason."
    "If you have any questions about this study, the data collected, or your "
    "participation, please feel free to contact the researcher at "
    "bram.schuurman@ru.nl."
    )
    consent = st.checkbox(
        "I agree that my answers will be used for research goals."
    )
    if st.button("Start experiment"):
        if not consent:
            st.warning("Please give permission first.")
        else:
            st.session_state.participant_id = get_next_participant_id()
            st.session_state.condition_order = random.choice([
                ["high", "low"],
                ["low", "high"]
             ])
            st.session_state.condition_index = 0
            start_condition()
            st.rerun()

#chat page
elif st.session_state.page == "chat":
    if st.session_state.condition == "high":
        condition_label = "Version A"
    else:
        condition_label = "Version B"
    st.title(condition_label)

#stop_X_button
    col_left, col_right = st.columns([8, 1])
    with col_right:
        if st.button("✕"):
            st.session_state.page = "survey"
            st.session_state.stopped_early = True
            st.rerun()
    st.caption(
        "The conversation will automatically end after you have replied 6 times."
    )

#chat history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])
    
#chat input
    if st.session_state.turn_count < MAX_TURNS:
        user_input = st.chat_input(
            "Type your message to Sam..."
        )
        if user_input:
            st.session_state.messages.append({
                "role": "user",
                "content": user_input
            })
            with st.spinner("Sam is typing..."):
                try:
                    response = generate_response()
                except Exception as e:
                    st.error(
                        f"Could not get an answer from Sam: {e}"
                    )
                    st.stop()
            st.session_state.messages.append({
                "role": "assistant",
                "content": response
            })
            st.session_state.turn_count += 1
            st.rerun()

    else:
        st.info(
            "This conversation is done "
            "Go to survey."
        )
        if st.button("Go to survey"):
            st.session_state.page = "survey"
            st.session_state.stopped_early = False
            st.rerun()

#Survey
elif st.session_state.page == "survey":
    st.title("Survey")
    st.write(
        "Please answer the following questions about this version of Sam.")
    credibility = st.slider(
        "Sam came across as credible.",
        1,
        7,
        4
    )
    thrustworthiness = st.slider(
        "Sam seemed thrustworthy.",
        1,
        7,
        4
    )
    competence = st.slider(
        "Sam seemed competent.",
        1,
        7,
        4
    )
    initiative = st.slider(
        "Sam took initiative during the conversation",
        1,
        7,
        4
    )
    naturalness = st.slider(
        "The conversation felt natural",
        1,
        7,
        4
    )
    open_feedback = st.text_area(
        "Do you have any remarks, experiences, or suggestions on this version of Sam?",
        placeholder="Typ your feedback here..."
    )
    if st.button("Next"):
        stopped_early = getattr(
            st.session_state,
            "stopped_early",
            False
        )
        save_current_condition_results(
            credibility,
            thrustworthiness,
            competence,
            initiative,
            naturalness,
            stopped_early,
            open_feedback
        )
        st.session_state.condition_index += 1
        start_condition()
        st.rerun()

#end page
elif st.session_state.page == "end":
    st.title("Thank you for your participation!")
    st.write(
        "The experiment is now finished. You may close the browser."
    )
    st.write(
        "Your responses have been saved."
    )
    st.write(
        "If you have any questions or remarks, please contacts the researcher via bram.schuurman@ru.nl"
    )
    


