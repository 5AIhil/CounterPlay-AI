# pyrefly: ignore [missing-import]
from backend.game_engine import GameStateModel
# pyrefly: ignore [missing-import]
from fastapi import FastAPI, HTTPException, status
# pyrefly: ignore [missing-import]
from fastapi.middleware.cors import CORSMiddleware
import logging

from backend.game_engine import (
    GameSessionManager, 
    GameStartRequest, 
    GameMoveRequest, 
    GameResponse,
    STATUS_AI_TURN,
    STATUS_PLAYER_TURN,
    STATUS_PLAYER_WON,
    STATUS_AI_WON,
    STATUS_DRAW
)
from backend.ai_agent import calculate_ai_move, load_groq_key

# Load Groq key on startup
load_groq_key()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("game_backend")

app = FastAPI(
    title="Tic-Tac-Toe Game AI Engine Backend",
    description="A thread-safe FastAPI backend providing state validation and an unbeatable Minimax AI agent.",
    version="1.0.0"
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Session Manager
manager = GameSessionManager()

@app.get("/")
def read_root():
    return {"message": "Welcome to the Tic-Tac-Toe AI Backend! API is running."}

@app.post("/api/game/start", response_model=GameResponse)
def start_game(req: GameStartRequest):
    """
    Initializes a new game session.
    If the human player chose 'O', then the AI (as 'X') moves first immediately.
    """
    try:
        # Validate inputs
        difficulty = req.difficulty.upper()
        if difficulty not in ("EASY", "MEDIUM", "HARD"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="Difficulty must be EASY, MEDIUM, or HARD."
            )
            
        player_symbol = req.player_symbol.upper()
        if player_symbol not in ("X", "O"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="Player symbol must be X or O."
            )
            
        # Create game
        game = manager.create_game(difficulty, player_symbol)
        ai_move = None
        message = "Game started successfully."
        
        # If AI goes first (meaning player chose 'O' and X goes first)
        if game.status == STATUS_AI_TURN:
            # AI makes the first move
            ai_move = calculate_ai_move(game.board, game.ai_symbol, game.player_symbol, game.difficulty, game.history)
            if ai_move != -1:
                success = game.make_move(ai_move, game.ai_symbol)
                if not success:
                    logger.error(f"AI failed to make initial move at cell {ai_move}")
                else:
                    message = f"Game started. AI played first move at position {ai_move}."
            else:
                logger.error("AI was unable to find an initial move.")
                
        return GameResponse(
            game_state=game.to_model(),
            message=message,
            ai_move=ai_move
        )
        
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error starting game: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to initialize new game."
        )

@app.post("/api/game/move", response_model=GameResponse)
def player_move(req: GameMoveRequest):
    """
    Receives player's move, validates it, updates state,
    and then triggers AI counter-move (if game is still active).
    """
    game = manager.get_game(req.game_id)
    if not game:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Game session with ID {req.game_id} not found."
        )
        
    # Attempt player move
    # The human plays their player_symbol
    success = game.make_move(req.position, game.player_symbol)
    if not success:
        return GameResponse(
            game_state=game.to_model(),
            message="Invalid move. Position already occupied or not your turn.",
            error="INVALID_MOVE"
        )
        
    # Check if the game ended after player's move
    current_state = game.to_model()
    if current_state.status in (STATUS_PLAYER_WON, STATUS_DRAW):
        message = "Game Over!"
        if current_state.status == STATUS_PLAYER_WON:
            message = "Congratulations! You won!"
        elif current_state.status == STATUS_DRAW:
            message = "It's a draw!"
            
        return GameResponse(
            game_state=current_state,
            message=message
        )
        
    # Trigger AI counter-move
    ai_move = calculate_ai_move(current_state.board, current_state.ai_symbol, current_state.player_symbol, current_state.difficulty, game.history)
    if ai_move == -1:
        # No moves left (should have been caught by draw check, but safety check)
        return GameResponse(
            game_state=game.to_model(),
            message="No moves available for AI.",
            error="NO_AI_MOVES"
        )
        
    # Play AI's move
    ai_success = game.make_move(ai_move, current_state.ai_symbol)
    if not ai_success:
        logger.error(f"AI attempted invalid move at position {ai_move}")
        return GameResponse(
            game_state=game.to_model(),
            message="AI failed to make a move.",
            error="AI_MOVE_FAILED"
        )
        
    # Final game state check
    final_state = game.to_model()
    message = f"AI played at position {ai_move}."
    if final_state.status == STATUS_AI_WON:
        message = "AI wins! Better luck next time."
    elif final_state.status == STATUS_DRAW:
        message = "It's a draw!"
        
    return GameResponse(
        game_state=final_state,
        message=message,
        ai_move=ai_move
    )

@app.get("/api/game/status/{game_id}", response_model=GameStateModel)
def get_status(game_id: str):
    """
    Returns the current game state for verification or sync.
    """
    game = manager.get_game(game_id)
    if not game:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Game session with ID {game_id} not found."
        )
    return game.to_model()
