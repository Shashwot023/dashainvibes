from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session
from typing import List, Optional
import random
import string
from uuid import uuid4

from app.models import RoomCreate, RoomState, RoomJoin
from app.database import get_db, Room, RoomPlayer, User
from app.auth import get_current_active_user
from app.websocket_manager import manager

router = APIRouter()

# Generate a random room code
def generate_room_code(length=6):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

@router.post("/rooms", response_model=RoomState)
async def create_room(
    room_data: RoomCreate, 
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_active_user)
):
    """Create a new game room."""
    room_code = generate_room_code()
    
    # Make sure the code is unique
    while db.query(Room).filter(Room.code == room_code).first() is not None:
        room_code = generate_room_code()
    
    # Create the room
    room_id = str(uuid4())
    db_room = Room(
        id=room_id,
        name=room_data.name,
        code=room_code,
        owner_id=current_user.id,
        max_players=room_data.max_players
    )
    db.add(db_room)
    
    # Add the creator as the first player
    db_room_player = RoomPlayer(
        room_id=room_id,
        user_id=current_user.id
    )
    db.add(db_room_player)
    db.commit()
    
    return RoomState(
        id=room_id,
        name=room_data.name,
        code=room_code,
        owner_id=current_user.id,
        owner_username=current_user.username,
        players=[{
            "id": current_user.id,
            "username": current_user.username
        }],
        max_players=room_data.max_players,
        created_at=db_room.created_at,
        active=True
    )

@router.post("/rooms/join", response_model=RoomState)
async def join_room(
    join_data: RoomJoin,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Join an existing game room by code."""
    # Find the room
    db_room = db.query(Room).filter(Room.code == join_data.room_code, Room.active == True).first()
    if db_room is None:
        raise HTTPException(status_code=404, detail="Room not found or inactive")
    
    # Check if the room is full
    player_count = db.query(RoomPlayer).filter(RoomPlayer.room_id == db_room.id).count()
    if player_count >= db_room.max_players:
        raise HTTPException(status_code=400, detail="Room is full")
    
    # Check if the user is already in the room
    existing_player = db.query(RoomPlayer).filter(
        RoomPlayer.room_id == db_room.id,
        RoomPlayer.user_id == current_user.id
    ).first()
    
    if not existing_player:
        # Add user to the room
        db_room_player = RoomPlayer(
            room_id=db_room.id,
            user_id=current_user.id
        )
        db.add(db_room_player)
        db.commit()
    
    # Get all players in the room
    room_players = db.query(User).join(
        RoomPlayer, RoomPlayer.user_id == User.id
    ).filter(
        RoomPlayer.room_id == db_room.id
    ).all()
    
    player_list = [{
        "id": player.id,
        "username": player.username
    } for player in room_players]
    
    # Get room owner
    owner = db.query(User).filter(User.id == db_room.owner_id).first()
    
    return RoomState(
        id=db_room.id,
        name=db_room.name,
        code=db_room.code,
        owner_id=db_room.owner_id,
        owner_username=owner.username if owner else "Unknown",
        players=player_list,
        max_players=db_room.max_players,
        created_at=db_room.created_at,
        active=db_room.active
    )

@router.get("/rooms/active", response_model=List[RoomState])
async def get_active_rooms(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get all active rooms."""
    rooms = db.query(Room).filter(Room.active == True).all()
    result = []
    
    for room in rooms:
        # Get all players in the room
        room_players = db.query(User).join(
            RoomPlayer, RoomPlayer.user_id == User.id
        ).filter(
            RoomPlayer.room_id == room.id
        ).all()
        
        player_list = [{
            "id": player.id,
            "username": player.username
        } for player in room_players]
        
        # Get room owner
        owner = db.query(User).filter(User.id == room.owner_id).first()
        
        result.append(RoomState(
            id=room.id,
            name=room.name,
            code=room.code,
            owner_id=room.owner_id,
            owner_username=owner.username if owner else "Unknown",
            players=player_list,
            max_players=room.max_players,
            created_at=room.created_at,
            active=room.active
        ))
    
    return result

@router.get("/rooms/my", response_model=List[RoomState])
async def get_my_rooms(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get rooms that the current user has joined."""
    room_ids = db.query(RoomPlayer.room_id).filter(
        RoomPlayer.user_id == current_user.id
    ).all()
    
    room_ids = [id[0] for id in room_ids]  # Extract ids from result tuples
    
    if not room_ids:
        return []
    
    rooms = db.query(Room).filter(Room.id.in_(room_ids), Room.active == True).all()
    result = []
    
    for room in rooms:
        # Get all players in the room
        room_players = db.query(User).join(
            RoomPlayer, RoomPlayer.user_id == User.id
        ).filter(
            RoomPlayer.room_id == room.id
        ).all()
        
        player_list = [{
            "id": player.id,
            "username": player.username
        } for player in room_players]
        
        # Get room owner
        owner = db.query(User).filter(User.id == room.owner_id).first()
        
        result.append(RoomState(
            id=room.id,
            name=room.name,
            code=room.code,
            owner_id=room.owner_id,
            owner_username=owner.username if owner else "Unknown",
            players=player_list,
            max_players=room.max_players,
            created_at=room.created_at,
            active=room.active
        ))
    
    return result

@router.websocket("/ws/room/{room_code}")
async def websocket_endpoint(websocket: WebSocket, room_code: str, token: str):
    # Get user from token
    try:
        from app.auth import jwt, SECRET_KEY, ALGORITHM, get_user
        from sqlalchemy.orm import sessionmaker
        from app.database import engine
        
        # Create a session
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = SessionLocal()
        
        # Verify token and get username
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            await websocket.close(code=1008)  # Policy violation
            return
            
        # Get user from database
        user = get_user(db, username)
        if user is None:
            await websocket.close(code=1008)
            return
            
        # Check if room exists
        room = db.query(Room).filter(Room.code == room_code, Room.active == True).first()
        if room is None:
            await websocket.close(code=1008)
            return
            
        # Add connection
        await manager.connect(
            websocket, 
            room_code, 
            {
                "id": user.id,
                "username": user.username,
                "connection_id": id(websocket)
            }
        )
        
        try:
            while True:
                # Wait for messages from this client
                data = await websocket.receive_json()
                
                # Process different message types
                message_type = data.get("type", "")
                
                if message_type == "chat":
                    # Broadcast chat message to room
                    await manager.broadcast_to_room(
                        room_code,
                        {
                            "type": "chat",
                            "data": {
                                "sender_id": user.id,
                                "sender_username": user.username,
                                "message": data.get("message", "")
                            }
                        }
                    )
                elif message_type == "game_action":
                    # Handle game actions (dice roll, bet, etc.)
                    # This will be implemented in the game logic
                    pass
                
        except WebSocketDisconnect:
            await manager.disconnect(websocket)
            
    except Exception as e:
        print(f"WebSocket error: {e}")
        await websocket.close(code=1011)  # Internal error
        
    finally:
        if 'db' in locals():
            db.close()
