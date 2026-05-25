import os
import random
import json
from typing import List, Optional, TypedDict
# pyrefly: ignore [missing-import]
from langgraph.graph import StateGraph, END
# pyrefly: ignore [missing-import]
from langchain_groq import ChatGroq
# pyrefly: ignore [missing-import]
from langchain_core.messages import SystemMessage, HumanMessage

# Define the State representing the LangGraph workflow
class GameState(TypedDict):
    board: List[str]
    ai_symbol: str
    player_symbol: str
    history: List[str]
    next_move: Optional[int]
    attempts: int
    error: Optional[str]
    difficulty: str

def load_groq_key():
    """
    Checks environment variables or the local .env file to load the Groq API key.
    Handles both 'GROQ_API_KEY=key' formats and raw key strings.
    """
    if "GROQ_API_KEY" in os.environ:
        return True
        
    env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            content = f.read().strip()
        if content.startswith("gsk_"):
            os.environ["GROQ_API_KEY"] = content
            return True
        elif "=" in content:
            parts = content.split("=", 1)
            if parts[0].strip() == "GROQ_API_KEY":
                os.environ["GROQ_API_KEY"] = parts[1].strip()
                return True
                
    return False

def format_visual_board(board: List[str]) -> str:
    """
    Formats the board state as a readable 3x3 grid.
    Empty cells are replaced with their respective index number (0-8) to guide the LLM.
    """
    rows = []
    for r in range(3):
        row_cells = []
        for c in range(3):
            idx = r * 3 + c
            val = board[idx]
            row_cells.append(val if val != "" else str(idx))
        rows.append(" | ".join(row_cells))
    return "\n---------\n".join(rows)

def llm_agent_node(state: GameState) -> GameState:
    """
    Invokes the Groq LLM to analyze the board state and decide the next move.
    """
    if not load_groq_key():
        # If key is missing, fail over to random move immediately
        state["error"] = "Missing Groq API Key"
        state["next_move"] = None
        return state

    # Select the model and set temperature
    llm = ChatGroq(model_name="llama-3.3-70b-versatile", temperature=0.2)
    
    # Enable JSON mode
    llm_json = llm.bind(response_format={"type": "json_object"})

    visual_board = format_visual_board(state["board"])
    empty_cells = [i for i, cell in enumerate(state["board"]) if cell == ""]
    
    # Establish dynamic prompt instructions based on selected difficulty level
    diff = state["difficulty"].upper()
    if diff == "EASY":
        difficulty_instruction = (
            "You want to play casually. Make sub-optimal or random moves occasionally. "
            "Do NOT try too hard to block the player or find winning lines. Play like a beginner who makes mistakes."
        )
    elif diff == "MEDIUM":
        difficulty_instruction = (
            "You want to play moderately. Play reasonably well, but you do not need to calculate perfectly. "
            "Block the player when they have two in a row, but do not play an unbeatable perfect game."
        )
    else:  # HARD
        difficulty_instruction = (
            "You are an unbeatable Tic-Tac-Toe expert. Analyze all future positions, find winning moves, "
            "always block the player if they have 2 symbols in a row, and make the absolute optimal tactical move."
        )

    system_prompt = f"""You are an AI playing Tic-Tac-Toe on a 3x3 grid.
You play as the symbol '{state['ai_symbol']}'. The player is '{state['player_symbol']}'.

{difficulty_instruction}

You MUST choose one of the available cell indices and return your choice as a JSON object.
Format your output exactly as:
{{
  "reasoning": "Explain your tactical reasoning in a single brief sentence",
  "move": <integer_index_of_cell_0_to_8>
}}
Do NOT write any text outside of the JSON block."""

    history_str = "\n".join(state["history"]) if state["history"] else "No moves recorded yet."
    error_feedback = f"\n⚠️ PREVIOUS ATTEMPT ERROR: {state['error']}\nPlease choose a different index that is listed in the 'Available cell indices' and is empty!" if state["error"] else ""

    human_prompt = f"""Current Game State:
{visual_board}

Available cell indices: {empty_cells}
History of moves:
{history_str}
{error_feedback}

Choose your next move from {empty_cells}:"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=human_prompt)
    ]

    try:
        response = llm_json.invoke(messages)
        data = json.loads(response.content)
        
        # Extracted choice validation
        move = data.get("move")
        if move is not None:
            state["next_move"] = int(move)
        else:
            state["next_move"] = None
            state["error"] = "JSON did not contain 'move' key"
            
    except Exception as e:
        state["next_move"] = None
        state["error"] = f"LLM error or bad JSON: {str(e)}"
        
    return state

def validate_move_node(state: GameState) -> GameState:
    """
    Validates if the move chosen by the LLM is within bounds and not occupied.
    If invalid, sets an error to prompt the LLM to try again.
    """
    move = state["next_move"]
    board = state["board"]
    empty_cells = [i for i, cell in enumerate(board) if cell == ""]
    
    if not empty_cells:
        state["next_move"] = -1
        state["error"] = None
        return state
        
    if move is not None and 0 <= move <= 8 and board[move] == "":
        # Valid move found
        state["error"] = None
    else:
        # Invalid move chosen
        state["attempts"] += 1
        if move is None:
            state["error"] = f"Invalid format choice. Must choose from empty indices: {empty_cells}"
        else:
            state["error"] = f"Cell {move} is invalid or already occupied. Choose from: {empty_cells}"
            
        # Failover mechanism if attempts run out
        if state["attempts"] >= 3:
            fallback = random.choice(empty_cells)
            state["next_move"] = fallback
            state["error"] = None  # Clear error to proceed
            
    return state

# Conditional routing logic for LangGraph
def route_validation(state: GameState):
    if state["error"] is not None and state["attempts"] < 3:
        return "llm_agent"
    return END

# Build the LangGraph
builder = StateGraph(GameState)
builder.add_node("llm_agent", llm_agent_node)
builder.add_node("validate_move", validate_move_node)

builder.set_entry_point("llm_agent")
builder.add_edge("llm_agent", "validate_move")
builder.add_conditional_edges("validate_move", route_validation)

# Compile graph
graph = builder.compile()

def calculate_ai_move(board: List[str], ai_symbol: str, player_symbol: str, difficulty: str, history: List[str]) -> int:
    """
    Main entry point for calculating AI move. Invokes the stateful LangGraph agent workflow.
    """
    initial_state = GameState(
        board=list(board),
        ai_symbol=ai_symbol,
        player_symbol=player_symbol,
        history=list(history),
        next_move=None,
        attempts=0,
        error=None,
        difficulty=difficulty
    )
    
    result = graph.invoke(initial_state)
    move = result.get("next_move")
    return move if move is not None else -1
