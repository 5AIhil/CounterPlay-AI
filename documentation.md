# Technical Documentation: Counterplay AI

This document provides a deep-dive technical analysis of the Counterplay AI codebase, detailing the state graph implementation, the REST API endpoints, the user interface style hooks, and system prompt engineering.

---

## 1. System Architecture

The application is built on a decoupled architecture, separating stateful client views from stateless backend logic:

```mermaid
graph TD
    Streamlit[Streamlit Frontend] <-->|HTTP REST / JSON| FastAPI[FastAPI Backend]
    FastAPI <-->|Thread-Safe Sessions| Engine[Game Engine]
    FastAPI <-->|StateGraph Invocation| LangGraph[LangGraph Agent Workflow]
    LangGraph <-->|Chat Context| Groq[Groq API / Llama-3.3-70b-Versatile]
```

### Components Summary

1. **Frontend**: Streamlit client rendering a 3x3 layout, syncing state via python `requests`.
2. **Backend**: FastAPI web server hosting CRUD endpoints for session lifecycle.
3. **Game Engine**: A locking core ensuring safe mutations on the grid board.
4. **Agent Workflow**: A state machine managing context, validation loops, and LLM calls.

---

## 2. Stateful LLM Workflow (LangGraph)

Instead of running raw LLM completions, the AI counter-move calculation is structured as a **LangGraph StateGraph**. This guarantees valid output formatting and board-rule enforcement.

### The State Structure

The graph operates on a `GameState` typed dictionary defined in [ai_agent.py](file:///Users/sahilchoudhary/Desktop/Projects/Counterplay%20AI/backend/ai_agent.py#L9-L18):

```python
class GameState(TypedDict):
    board: List[str]       # Current flat representation of the grid (length 9)
    ai_symbol: str         # "X" or "O" used by the AI
    player_symbol: str     # "X" or "O" used by the human player
    history: List[str]     # Cumulative move log of the game session
    next_move: Optional[int] # The index (0-8) selected for the current turn
    attempts: int          # Counter tracking LLM syntax or validation retries
    error: Optional[str]   # Active error message explaining validation failure
    difficulty: str        # Difficulty level ("EASY", "MEDIUM", "HARD")
```

### Workflow Graph Diagram

```mermaid
stateDiagram-v2
    [*] --> llm_agent : Initialize GameState
    llm_agent --> validate_move : LLM returns cell choice
    
    state validate_move_decision <<choice>>
    validate_move --> validate_move_decision
    
    validate_move_decision --> [*] : Move is valid
    validate_move_decision --> [*] : Attempts >= 3 (Fallback to Random)
    validate_move_decision --> llm_agent : Move is occupied/invalid & Attempts < 3
```

### Graph Nodes

1. **`llm_agent` Node**:
   - Injects the system instructions (based on selected difficulty).
   - Translates the flat array into a visual 3x3 layout.
   - Enforces JSON output format from Groq using the `ChatGroq` parameters.
   - Parses the output to extract `next_move`.
2. **`validate_move` Node**:
   - Performs boundary checks: verifies that `next_move` is in the range `[0, 8]` and that `board[next_move]` is empty `""`.
   - If invalid, sets the `error` message and increments `attempts`.
   - If `attempts >= 3` are reached, it automatically overrides the LLM and selects a random valid empty space to prevent loops.

---

## 3. Prompt Engineering & Spatial Awareness

LLMs struggle with spatial reasoning in games like Tic-Tac-Toe. To assist, we use two key formatting strategies:

### Visual Grid Substitution
We replace empty indices in the prompt with their cell numbers. If the user plays cell `4` as `X`, the prompt represents the board as:
```text
0 | 1 | 2
---------
3 | X | 5
---------
6 | 7 | 8
```
This maps the valid numbers directly to the visual field.

### Dynamic Difficulty Prompts
- **EASY**: The system prompt instructs the LLM: *"You want to play casually. Make sub-optimal or random moves occasionally. Do NOT try too hard to block the player."*
- **MEDIUM**: The system prompt instructs: *"Play reasonably well... Block the player when they have two in a row, but do not play an unbeatable perfect game."*
- **HARD**: The system prompt instructs: *"You are an unbeatable Tic-Tac-Toe expert. Analyze all future positions, find winning moves, always block the player..."*

---

## 4. Frontend Styling & Streamlit Overrides

Streamlit does not support injecting custom styles directly into specific widget elements. To bypass this, we use target selectors inside [style.css](file:///Users/sahilchoudhary/Desktop/Projects/Counterplay%20AI/frontend/style.css):

```css
/* Styling Streamlit buttons inside page layout columns as game board cells */
[data-testid="column"] button {
    height: 120px !important;
    width: 100% !important;
    font-size: 2.8rem !important;
    border-radius: 16px !important;
    background: rgba(255, 255, 255, 0.02) !important;
    border: 1px solid rgba(255, 255, 255, 0.1) !important;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
}

/* Hover scales and glows */
[data-testid="column"] button:hover {
    border-color: #00f2fe !important;
    background: rgba(0, 242, 254, 0.04) !important;
    box-shadow: 0 0 25px rgba(0, 242, 254, 0.25) !important;
    transform: scale(1.03) !important;
}
```

This renders the default Streamlit button matrix as a glassmorphic dashboard grid.

---

## 5. License Information

This project is licensed under the terms of the **MIT License**.

```text
Copyright (c) 2026 Sahil Choudhary

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

...
```
*(The full license text is located in the [LICENSE](file:///Users/sahilchoudhary/Desktop/Projects/Counterplay%20AI/LICENSE) file in the root directory)*
