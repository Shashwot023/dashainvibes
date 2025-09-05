from pydantic import BaseModel, Field, field_validator
from typing import List, Dict, Optional, Any
import datetime
import json

from app.game import SYMBOLS

class BetCreate(BaseModel):
    symbol: str
    amount: float = Field(..., gt=0)

    @field_validator("symbol")
    def validate_symbol(cls, value):
        if value not in SYMBOLS:
            raise ValueError(f"Symbol must be one of {SYMBOLS}")
        return value

class MultiBetCreate(BaseModel):
    bets: Dict[str, float] = Field(..., description="Dictionary with symbols as keys and bet amounts as values")
    
    @field_validator("bets")
    def validate_bets(cls, value):
        for symbol, amount in value.items():
            if symbol not in SYMBOLS:
                raise ValueError(f"Symbol must be one of {SYMBOLS}: {symbol}")
            if amount <= 0:
                raise ValueError(f"Bet amount must be positive: {amount}")
        return value

class GameState(BaseModel):
    game_id: str
    dice_results: List[str]
    symbol_counts: Dict[str, int]
    created_at: datetime.datetime

class RollResult(BaseModel):
    dice_results: List[str]
    symbol_counts: Dict[str, int]

class RollResult(BaseModel):
    dice_results: List[str]
    symbol_counts: Dict[str, int]

class BetResult(BaseModel):
    bet_symbol: str
    bet_amount: float
    dice_results: List[str]
    symbol_counts: Dict[str, int]
    symbol_count: int
    payout: float
    win: bool

class MultiBetResult(BaseModel):
    bets: Dict[str, Dict]
    dice_results: List[str]
    symbol_counts: Dict[str, int]
    total_payout: float
    total_win: bool

class GameDB(BaseModel):
    id: str
    created_at: datetime.datetime

    class Config:
        orm_mode = True

class RollDB(BaseModel):
    id: int
    game_id: str
    dice_results: str
    timestamp: datetime.datetime

    class Config:
        orm_mode = True

    def get_dice_results(self) ->List[str]:
        return json.loads(self.dice_results)

class BetDB(BaseModel):
    id: int
    game_id: str
    symbol: str
    amount: float
    payout: float
    win: bool
    timestamp: datetime.datetime

    class Config:
        orm_mode = True

class RoomCreate(BaseModel):
    name: str
    max_players: int = Field(default=4, ge=2, le=10)
    
class RoomJoin(BaseModel):
    room_code: str

class RoomState(BaseModel):
    id: str
    name: str
    code: str
    owner_id: int
    owner_username: str
    players: List[Dict[str, Any]]
    max_players: int
    created_at: datetime.datetime
    active: bool

class GameMessage(BaseModel):
    type: str
    data: Dict[str, Any]
