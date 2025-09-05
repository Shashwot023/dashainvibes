from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from uuid import uuid4
from typing import Dict, List
import json

from app.models import BetCreate, MultiBetCreate, GameState, RollResult, BetResult, MultiBetResult, GameDB, BetDB, RollDB
from app.game import LangurBurjaGame, SYMBOLS
from app.database import get_db, Game, Roll, Bet as DBBet, User
from app.auth import get_current_active_user

router = APIRouter()

# Store active games (in-memory storage - would use a database in production)
active_games: Dict[str, LangurBurjaGame] = {}

def get_game(game_id: str) -> LangurBurjaGame:
    """Get a game by ID or raise an exception if not found."""
    if game_id not in active_games:
        raise HTTPException(status_code=404, detail="Game not found")
    return active_games[game_id]

@router.post("/games", response_model=GameState)
async def create_game(db: Session = Depends(get_db)):
    """Create a new game session."""
    game_id = str(uuid4())
    active_games[game_id] = LangurBurjaGame()

    # Roll dice to initialize the game
    dice_results = active_games[game_id].roll_dice()
    symbol_counts = active_games[game_id].get_results()

    # Create game in database
    db_game = Game(id=game_id)
    db.add(db_game)

    # Add roll to database
    db_roll = Roll(
            game_id=game_id,
            dice_results=json.dumps(dice_results)
            )
    db.add(db_roll)
    db.commit()

    return GameState(
            game_id=game_id,
            dice_results=dice_results,
            symbol_counts=symbol_counts, 
            created_at=db_game.created_at
            )

@router.post("/game/{game_id}/roll", response_model=RollResult)
async def roll_dice(game_id: str, db: Session = Depends(get_db)):
    """Roll the dice for a game and store thhe result."""
    game = get_game(game_id)
    dice_results = game.roll_dice()
    symbol_counts = game.get_results()

    db_roll = Roll(
            game_id=game_id,
            dice_results=json.dumps(dice_results)
            )
    db.add(db_roll)
    db.commit()

    return RollResult(
            dice_results=dice_results,
            symbol_counts=symbol_counts
            )

@router.post("/games/{game_id}/bet", response_model=BetResult)
async def place_bet(game_id: str, bet: BetCreate, db: Session = Depends(get_db)):
    """Place a bet and roll the dice."""
    game=get_game(game_id)

    # Roll the dice
    dice_results = game.roll_dice()
    symbol_counts = game.get_results()

    # Calculate the payout
    payout = game.calculate_payout(bet.symbol, bet.amount)
    symbol_count = symbol_counts.get(bet.symbol, 0)
    win = symbol_count > 0

    db_roll = Roll(
            game_id=game_id,
            dice_results=json.dumps(dice_results)
            )
    db.add(db_roll)

    # add the Bet to database
    db_bet = DBBet(
            game_id=game_id,
            symbol=bet.symbol,
            amount=bet.amount,
            payout=payout,
            win=win
            )
    db.add(db_bet)
    db.commit()

    return BetResult(
            bet_symbol=bet.symbol,
            bet_amount=bet.amount,
            dice_results=dice_results,
            symbol_counts=symbol_counts,
            symbol_count=symbol_count,
            payout=payout,
            win=win
            )
# Add this route to your existing routes.py file

@router.post("/games/{game_id}/multibet", response_model=MultiBetResult)
async def place_multiple_bets(game_id: str, multibet: MultiBetCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    """Place bets on multiple symbols at once."""
    game = get_game(game_id)
    
    # Check if user has enough balance
    total_bet_amount = sum(multibet.bets.values())
    if current_user.balance < total_bet_amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    # Roll the dice
    dice_results = game.roll_dice()
    symbol_counts = game.get_results()
    
    # Calculate payouts for all bets
    bet_results = game.calculate_multiple_bets(multibet.bets)
    total_payout = sum(result["payout"] for result in bet_results.values())
    total_win = total_payout > 0
    
    # Add roll to database
    db_roll = Roll(
        game_id=game_id,
        dice_results=json.dumps(dice_results)
    )
    db.add(db_roll)
    
    # Update user balance and add bets to database
    current_user.balance -= total_bet_amount
    current_user.balance += total_payout
    
    # Add individual bets to database
    for symbol, bet_info in bet_results.items():
        db_bet = DBBet(
            game_id=game_id,
            user_id=current_user.id,
            symbol=symbol,
            amount=bet_info["bet_amount"],
            payout=bet_info["payout"],
            win=bet_info["win"]
        )
        db.add(db_bet)
    
    db.commit()
    
    return MultiBetResult(
        bets=bet_results,
        dice_results=dice_results,
        symbol_counts=symbol_counts,
        total_payout=total_payout,
        total_win=total_win
    )

@router.get("/symbols")
async def get_symbols():
    """Get all available symbols in the game."""
    return {"symbols": SYMBOLS}

@router.get("/games", response_model=List[GameDB])
async def get_games(db: Session = Depends(get_db)):
    """Get all games."""
    return db.query(Game).all()

@router.get("/games/{game_id}", response_model=GameDB)
async def get_game_details(game_id: str, db: Session = Depends(get_db)):
    """Get details of a specific game."""
    db_game = db.query(Game).filter(Game.id == game_id).first()
    if db_game is None:
        raise HTTPException(status_code=404, details="Game not found")
    return db_game

@router.get("/games/{game_id}/rolls", response_model=List[RollDB])
async def get_game_rolls(game_id: str, db: Session = Depends(get_db)):
    """Get all rolls for a specific game."""
    return db.query(Roll).filter(Roll.game_id == game_id).all()

@router.get("/games/{game_id}/bets", response_model=List[BetDB])
async def get_game_bets(game_id: str, db: Session = Depends(get_db)):
    """Get all bets for a specific game."""
    return db.query(DBBet).filter(DBBet.game_id == game_id).all()


