import uuid
import threading
from typing import List, Dict, Optional
# pyright: ignore [missing-import]
from pydantic import BaseModel, Field

# Constants for game status
STATUS_PLAYER_TURN = "PLAYER_TURN"
STATUS_AI_TURN = "AI_TURN"
STATUS_PLAYER_WON = "PLAYER_WON"
STATUS_AI_WON = "AI_WON"
STATUS_DRAW = "DRAW"

# Pydantic models for request/response serialization
class GameStateModel(BaseModel):
    game_id: str
    board: List[str] = Field(..., min_items=9, max_items=9)
    status: str
    winner: str
    player_symbol: str
    ai_symbol: str
    difficulty: str
    history: List[str] = Field(default=[])

class GameStartRequest(BaseModel):
    difficulty: str = "HARD"  # EASY, MEDIUM, HARD
    player_symbol: str = "X"  # X or O

class GameMoveRequest(BaseModel):
    game_id: str
    position: int = Field(..., ge=0, le=8)

class GameResponse(BaseModel):
    game_state: GameStateModel
    message: str
    ai_move: Optional[int] = None
    error: Optional[str] = None

class TicTacToeGame:
    """
    Thread-safe implementation of a Tic-Tac-Toe game session.
    """
    WINNING_COMBINATIONS = [
        (0, 1, 2), (3, 4, 5), (6, 7, 8),  # Rows
        (0, 3, 6), (1, 4, 7), (2, 5, 8),  # Columns
        (0, 4, 8), (2, 4, 6)              # Diagonals
    ]

    def __init__(self, game_id: str, difficulty: str, player_symbol: str):
        self.game_id = game_id
        self.difficulty = difficulty.upper()
        self.player_symbol = player_symbol.upper()
        self.ai_symbol = "O" if self.player_symbol == "X" else "X"
        self.board = [""] * 9
        self.winner = ""
        self.history: List[str] = []
        self.lock = threading.Lock()
        
        # X always moves first.
        if self.player_symbol == "X":
            self.status = STATUS_PLAYER_TURN
        else:
            self.status = STATUS_AI_TURN

    def make_move(self, position: int, symbol: str) -> bool:
        """
        Attempts to make a move on the board.
        Returns True if successful, False if the move is invalid (cell occupied, out of turn, etc.).
        """
        symbol = symbol.upper()
        if not (0 <= position <= 8):
            return False
            
        with self.lock:
            # Check if game is already over
            if self.status in (STATUS_PLAYER_WON, STATUS_AI_WON, STATUS_DRAW):
                return False
                
            # Check if position is occupied
            if self.board[position] != "":
                return False
                
            # Check whose turn it is
            expected_status = STATUS_PLAYER_TURN if symbol == self.player_symbol else STATUS_AI_TURN
            if self.status != expected_status:
                return False
                
            # Make the move
            self.board[position] = symbol
            mover = "Player" if symbol == self.player_symbol else "AI"
            self.history.append(f"{mover} ({symbol}) played cell {position}")
            
            # Check game status
            winner_symbol = self._check_winning_symbol()
            if winner_symbol == self.player_symbol:
                self.status = STATUS_PLAYER_WON
                self.winner = self.player_symbol
            elif winner_symbol == self.ai_symbol:
                self.status = STATUS_AI_WON
                self.winner = self.ai_symbol
            elif self._is_board_full():
                self.status = STATUS_DRAW
                self.winner = "DRAW"
            else:
                # Toggle turns
                self.status = STATUS_AI_TURN if symbol == self.player_symbol else STATUS_PLAYER_TURN
                
            return True

    def _check_winning_symbol(self) -> str:
        """
        Internal check for a winner. Returns "X", "O", or "".
        """
        for combo in self.WINNING_COMBINATIONS:
            if (self.board[combo[0]] == self.board[combo[1]] == self.board[combo[2]]) and self.board[combo[0]] != "":
                return self.board[combo[0]]
        return ""

    def _is_board_full(self) -> bool:
        """
        Checks if the board is completely full.
        """
        return all(cell != "" for cell in self.board)

    def to_model(self) -> GameStateModel:
        """
        Converts the game state into a serializable Pydantic model.
        """
        with self.lock:
            return GameStateModel(
                game_id=self.game_id,
                board=list(self.board),
                status=self.status,
                winner=self.winner,
                player_symbol=self.player_symbol,
                ai_symbol=self.ai_symbol,
                difficulty=self.difficulty,
                history=list(self.history)
            )


class GameSessionManager:
    """
    Thread-safe session manager to store active game instances in memory.
    """
    def __init__(self):
        self._games: Dict[str, TicTacToeGame] = {}
        self._lock = threading.Lock()

    def create_game(self, difficulty: str, player_symbol: str) -> TicTacToeGame:
        game_id = str(uuid.uuid4())
        game = TicTacToeGame(game_id, difficulty, player_symbol)
        with self._lock:
            self._games[game_id] = game
        return game

    def get_game(self, game_id: str) -> Optional[TicTacToeGame]:
        with self._lock:
            return self._games.get(game_id)

    def delete_game(self, game_id: str) -> bool:
        with self._lock:
            if game_id in self._games:
                del self._games[game_id]
                return True
            return False
