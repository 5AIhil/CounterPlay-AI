# pyrefly: ignore [missing-import]
import streamlit as st
import requests
import os
import sys

# Configure page metadata
st.set_page_config(
    page_title="Counterplay AI - Unbeatable Tic-Tac-Toe",
    page_icon="⚔️",
    layout="centered",
    initial_sidebar_state="expanded"
)

# Backend URL configuration
BACKEND_URL = os.environ.get("BACKEND_URL", "http://127.0.0.1:8000")

# Import custom styling
STYLE_PATH = os.path.join(os.path.dirname(__file__), "style.css")

def load_css(file_path):
    if os.path.exists(file_path):
        with open(file_path, "r") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    else:
        st.warning("Custom CSS file not found. Falling back to default styles.")

# Load styling
load_css(STYLE_PATH)

# Initialize Session State
if "game_id" not in st.session_state:
    st.session_state.game_id = None
if "board" not in st.session_state:
    st.session_state.board = [""] * 9
if "status" not in st.session_state:
    st.session_state.status = "PLAYER_TURN"
if "winner" not in st.session_state:
    st.session_state.winner = ""
if "player_symbol" not in st.session_state:
    st.session_state.player_symbol = "X"
if "ai_symbol" not in st.session_state:
    st.session_state.ai_symbol = "O"
if "difficulty" not in st.session_state:
    st.session_state.difficulty = "HARD"
if "last_message" not in st.session_state:
    st.session_state.last_message = "Welcome! Choose your symbol and start playing."
if "stats" not in st.session_state:
    st.session_state.stats = {"wins": 0, "losses": 0, "ties": 0}
if "game_over_processed" not in st.session_state:
    st.session_state.game_over_processed = False
if "history" not in st.session_state:
    st.session_state.history = []

def check_backend_health() -> bool:
    """Helper to check if FastAPI server is up and reachable."""
    try:
        response = requests.get(f"{BACKEND_URL}/")
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False

def initialize_new_game():
    """Calls FastAPI to initialize a new game session."""
    try:
        payload = {
            "difficulty": st.session_state.difficulty,
            "player_symbol": st.session_state.player_symbol
        }
        response = requests.post(f"{BACKEND_URL}/api/game/start", json=payload)
        if response.status_code == 200:
            data = response.json()
            state = data["game_state"]
            
            # Sync session state
            st.session_state.game_id = state["game_id"]
            st.session_state.board = state["board"]
            st.session_state.status = state["status"]
            st.session_state.winner = state["winner"]
            st.session_state.player_symbol = state["player_symbol"]
            st.session_state.ai_symbol = state["ai_symbol"]
            st.session_state.history = state.get("history", [])
            st.session_state.last_message = data["message"]
            st.session_state.game_over_processed = False
        else:
            st.error(f"Failed to start game: {response.text}")
    except Exception as e:
        st.error(f"Backend connection error: {str(e)}")

def make_player_move(position: int):
    """Sends player move to FastAPI and updates the state with the response."""
    if not st.session_state.game_id:
        st.error("No active game session found.")
        return

    try:
        payload = {
            "game_id": st.session_state.game_id,
            "position": position
        }
        response = requests.post(f"{BACKEND_URL}/api/game/move", json=payload)
        
        if response.status_code == 200:
            data = response.json()
            state = data["game_state"]
            
            # Update state
            st.session_state.board = state["board"]
            st.session_state.status = state["status"]
            st.session_state.winner = state["winner"]
            st.session_state.history = state.get("history", [])
            st.session_state.last_message = data["message"]
            
            if data.get("error"):
                st.warning(data["message"])
                
            # Process game completion statistics
            process_game_over()
        else:
            st.error(f"Error submitting move: {response.text}")
    except Exception as e:
        st.error(f"Backend communication error: {str(e)}")

def process_game_over():
    """Handles logic when the game reaches a terminal state."""
    if st.session_state.game_over_processed:
        return
        
    status = st.session_state.status
    if status == "PLAYER_WON":
        st.session_state.stats["wins"] += 1
        st.session_state.game_over_processed = True
        st.balloons()
    elif status == "AI_WON":
        st.session_state.stats["losses"] += 1
        st.session_state.game_over_processed = True
    elif status == "DRAW":
        st.session_state.stats["ties"] += 1
        st.session_state.game_over_processed = True
        st.snow()

# Main Header Design
st.markdown("<h1 class='gradient-text' style='text-align: center; margin-bottom: 0px;'>⚔️ COUNTERPLAY AI</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #8892b0; font-size: 1.1rem; margin-bottom: 30px;'>Decoupled Game Engine with Groq & LangGraph Stateful LLM Agent</p>", unsafe_allow_html=True)

# Check backend health
backend_running = check_backend_health()

if not backend_running:
    st.error("⚠️ Backend server is offline! Please start the FastAPI backend to play.")
    st.info("Run `uvicorn backend.main:app --reload` from the project root directory, then refresh this page.")
    st.stop()

# Sidebar: Controls & Metrics
with st.sidebar:
    st.markdown("<h2 class='gradient-text-pink'>⚙️ Game Controls</h2>", unsafe_allow_html=True)
    st.write("Configure your match parameters:")
    
    # AI Difficulty
    difficulty_map = {"Easy": "EASY", "Medium": "MEDIUM", "Hard (Minimax)": "HARD"}
    selected_diff_label = st.selectbox(
        "Select Difficulty:",
        options=list(difficulty_map.keys()),
        index=2  # Defaults to Hard (Minimax)
    )
    new_difficulty = difficulty_map[selected_diff_label]
    
    # Player Symbol selection
    symbol_map = {"Play as X (Moves First)": "X", "Play as O (AI Moves First)": "O"}
    selected_sym_label = st.radio(
        "Choose Your Symbol:",
        options=list(symbol_map.keys()),
        index=0
    )
    new_symbol = symbol_map[selected_sym_label]
    
    # Check if configurations have changed
    config_changed = (new_difficulty != st.session_state.difficulty) or (new_symbol != st.session_state.player_symbol)
    
    if config_changed or st.session_state.game_id is None:
        st.session_state.difficulty = new_difficulty
        st.session_state.player_symbol = new_symbol
        initialize_new_game()
        st.rerun()

    st.markdown("<hr style='border-color: rgba(255,255,255,0.08);'/>", unsafe_allow_html=True)
    st.markdown("<h3>📊 Live Statistics</h3>", unsafe_allow_html=True)
    
    # Custom HTML stats layout
    col_w, col_l, col_d = st.columns(3)
    with col_w:
        st.markdown(f"<div class='stat-card'><span style='color: #2ed573;'>Wins</span><div class='stat-value'>{st.session_state.stats['wins']}</div></div>", unsafe_allow_html=True)
    with col_l:
        st.markdown(f"<div class='stat-card'><span style='color: #ff4757;'>Losses</span><div class='stat-value'>{st.session_state.stats['losses']}</div></div>", unsafe_allow_html=True)
    with col_d:
        st.markdown(f"<div class='stat-card'><span style='color: #ced6e0;'>Draws</span><div class='stat-value'>{st.session_state.stats['ties']}</div></div>", unsafe_allow_html=True)
        
    st.markdown("<br/>", unsafe_allow_html=True)
    
    # Sidebar Actions
    col_act1, col_act2 = st.columns(2)
    with col_act1:
        if st.button("🔄 Reset Board", use_container_width=True):
            initialize_new_game()
            st.rerun()
    with col_act2:
        if st.button("🗑️ Reset Stats", use_container_width=True):
            st.session_state.stats = {"wins": 0, "losses": 0, "ties": 0}
            st.session_state.game_over_processed = False
            st.rerun()

    st.markdown("<hr style='border-color: rgba(255,255,255,0.08);'/>", unsafe_allow_html=True)
    st.markdown("<h3>📜 Move History</h3>", unsafe_allow_html=True)
    if st.session_state.history:
        for log in st.session_state.history:
            st.write(f"- {log}")
    else:
        st.write("No moves recorded yet.")

# Determine game status message and banner styles
status = st.session_state.status
winner = st.session_state.winner
message = st.session_state.last_message

if status == "PLAYER_TURN":
    status_class = "status-your-turn"
    status_msg = f"🟢 Your Turn ({st.session_state.player_symbol})"
elif status == "AI_TURN":
    status_class = "status-ai-turn"
    status_msg = f"⚡ AI is thinking... ({st.session_state.ai_symbol})"
elif status == "PLAYER_WON":
    status_class = "status-won"
    status_msg = "🎉 Game Over: You Won!"
elif status == "AI_WON":
    status_class = "status-lost"
    status_msg = "💀 Game Over: AI Won!"
else:
    status_class = "status-draw"
    status_msg = "🤝 Game Over: It's a Draw!"

# Render Status Indicator
st.markdown(f"<div class='status-banner {status_class}'>{status_msg}</div>", unsafe_allow_html=True)

# Render System Message log
st.info(f"ℹ️ {message}")

# Render Tic-Tac-Toe 3x3 Grid
st.markdown("<div style='margin: 20px 0;'>", unsafe_allow_html=True)

# Iterate rows
for row_idx in range(3):
    cols = st.columns(3)
    for col_idx in range(3):
        cell_idx = row_idx * 3 + col_idx
        cell_value = st.session_state.board[cell_idx]
        
        # Color coding for symbols in display
        display_label = cell_value if cell_value != "" else " "
        
        # Disable button if cell is already occupied or the game is in a terminal state
        is_disabled = (cell_value != "") or (status in ("PLAYER_WON", "AI_WON", "DRAW"))
        
        # Unique key for Streamlit button
        button_key = f"btn_{cell_idx}"
        
        with cols[col_idx]:
            if st.button(display_label, key=button_key, disabled=is_disabled, use_container_width=True):
                make_player_move(cell_idx)
                st.rerun()

st.markdown("</div>", unsafe_allow_html=True)

# Footer instructions
st.markdown("<hr style='border-color: rgba(255,255,255,0.05); margin-top: 50px;'/>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #57606f; font-size: 0.85rem;'>Developed using Python, FastAPI, and Streamlit. Custom HSL theme, glassmorphic layout, and LangGraph LLM Agent.</p>", unsafe_allow_html=True)
