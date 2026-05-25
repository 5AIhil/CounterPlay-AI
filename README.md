# Counterplay AI: Stateful LLM Tic-Tac-Toe Game Engine

A modern, fully interactive Game AI application built using a decoupled architecture: a **FastAPI** backend for thread-safe state validation and AI decision-making, coupled with a premium **Streamlit** frontend for a high-fidelity, responsive user experience.

The application features a stateful LLM-based agent powered by **Groq (Llama-3.3-70b-Versatile)** and orchestrated with a **LangGraph StateGraph** validation pipeline, supporting customizable difficulty modes, real-time play history logs, and a glassmorphic user interface.

---

## 1. Project Overview & Rules

### Game Rules: Tic-Tac-Toe
Tic-Tac-Toe is a classic two-player game played on a $3 \times 3$ grid. 
- **Goal**: Be the first to place three of your marks (either `X` or `O`) in a horizontal, vertical, or diagonal row.
- **Turns**: `X` always moves first. Players alternate turns.
- **Draw**: If all 9 grid cells are filled without any player achieving a line of three, the game ends in a draw.

### AI Engine Strategy (Groq & LangGraph)
Rather than a deterministic algorithm (like Minimax), the AI is powered by a stateful LLM agent:
- **LLM Engine**: Calls the `llama-3.3-70b-versatile` model on **Groq** for high-speed reasoning.
- **LangGraph Orchestration**: Executes a StateGraph to ensure spatial awareness and strict validation. The LLM's move is validated. If it chooses an occupied or invalid cell, a retry loop runs (up to 3 times) passing the error feedback back to the LLM. It falls back to a random valid move only if all retries are exhausted.
- **Difficulty Modes**: Injects specific system instructions:
  - **Easy**: Prompts the LLM to play suboptimally or casually like a beginner.
  - **Medium**: Prompts the LLM to block simple lines but play beatably.
  - **Hard**: Prompts the LLM to analyze the board, block all winning lines, and play tactically.

---

## 2. Directory Tree Structure

```text
Counterplay AI/
├── backend/
│   ├── __init__.py
│   ├── main.py          # FastAPI application & entrypoint
│   ├── game_engine.py   # State structures, serialization models, session manager
│   └── ai_agent.py      # LangGraph state machine & Groq integration
├── frontend/
│   ├── __init__.py
│   ├── app.py           # Streamlit app layout, state sync, and log display
│   └── style.css        # Premium glassmorphic stylesheet overrides
├── run.py               # Combined service orchestrator script
├── requirements.txt     # Project package dependencies
├── LICENSE              # MIT License
├── documentation.md     # Deep-dive technical documentation
└── README.md            # Quick-start guide (this file)
```

---

## 3. Setup & Running Instructions

### Prerequisites
- Python 3.9 or higher.
- A **Groq API Key** (configured in the local `.env` file).

### Installation
1. Navigate to the project root directory:
   ```bash
   cd "/Users/sahilchoudhary/Desktop/Projects/Counterplay AI"
   ```
2. Configure your Groq API key inside the `.env` file. You can simply write the raw key on the first line:
   ```text
   gsk_YourGroqAPIKeyHere...
   ```
3. Install the required dependencies in your environment:
   ```bash
   pip install -r requirements.txt
   ```

### Running the Application
Launch both the FastAPI backend and Streamlit frontend concurrently using the provided `run.py` script:
```bash
python run.py
```
- The backend will start on: `http://127.0.0.1:8000`
- The frontend will open in your browser at: `http://localhost:8501`
- Press `Ctrl+C` in your terminal to stop both servers at any time.

---

## 4. API Reference Table

The FastAPI backend exposes the following endpoint routes:

| Endpoint | Method | Request Payload | Response Schema | Description |
| :--- | :--- | :--- | :--- | :--- |
| `/` | `GET` | None | `{"message": "string"}` | Health check. |
| `/api/game/start` | `POST` | `{"difficulty": "EASY/MEDIUM/HARD", "player_symbol": "X/O"}` | `{"game_state": GameStateModel, ...}` | Initializes a new thread-safe session. If the player plays as `O`, the AI goes first. |
| `/api/game/move` | `POST` | `{"game_id": "string-uuid", "position": 0-8}` | `{"game_state": GameStateModel, ...}` | Receives player move, validates it, invokes LangGraph LLM counter-move, and returns final state. |
| `/api/game/status/{game_id}` | `GET` | None | `GameStateModel` | Retrieves the raw game state for a given session. |

---

## 5. Additional Documentation & License

- **Detailed Technical Notes**: Read [documentation.md](file:///Users/sahilchoudhary/Desktop/Projects/Counterplay%20AI/documentation.md) for full design patterns, LangGraph workflow charts, and CSS styling explanations.
- **License**: Licensed under the **MIT License**. See [LICENSE](file:///Users/sahilchoudhary/Desktop/Projects/Counterplay%20AI/LICENSE) for details.
