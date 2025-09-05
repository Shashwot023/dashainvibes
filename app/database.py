from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, ForeignKey, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import datetime

# Create SQLite database engine
SQLALCHEMY_DATABASE_URL = "sqlite:///./langur_burja.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})

# Create sessionmaker
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create base class for models
Base = declarative_base()

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# User model
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    balance = Column(Float, default=1000.0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    
# Game model
class Game(Base):
    __tablename__ = "games"
    
    id = Column(String, primary_key=True, index=True)
    room_id = Column(String, ForeignKey("rooms.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    user = relationship("User", back_populates="games")
    room = relationship("Room", back_populates="games")
    rolls = relationship("Roll", back_populates="game", cascade="all, delete-orphan")
    bets = relationship("Bet", back_populates="game", cascade="all, delete-orphan")


class Roll(Base):
    __tablename__ = "rolls"
    
    id = Column(Integer, primary_key=True, index=True)
    game_id = Column(String, ForeignKey("games.id"))
    dice_results = Column(String)  # Stored as JSON string
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    
    game = relationship("Game", back_populates="rolls")

class Bet(Base):
    __tablename__ = "bets"
    
    id = Column(Integer, primary_key=True, index=True)
    game_id = Column(String, ForeignKey("games.id"))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    symbol = Column(String)
    amount = Column(Float)
    payout = Column(Float)
    win = Column(Boolean)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    
    game = relationship("Game", back_populates="bets")
    user = relationship("User")  # This relationship needs to be fixed - no back_populates

class Room(Base):
    __tablename__ = "rooms"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    code = Column(String, unique=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"))
    max_players = Column(Integer, default=4)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    active = Column(Boolean, default=True)

    owner = relationship("User")
    games = relationship("Game", back_populates="room")

class RoomPlayer(Base):
    __tablename__ = "room_players"

    id = Column(Integer, primary_key=True, index=True)
    room_id = Column(String, ForeignKey("rooms.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    joined_at = Column(DateTime, default=datetime.datetime.utcnow)

    room = relationship("Room")
    user = relationship("User")

User.games = relationship("Game", back_populates="user")
Room.games = relationship("Game", back_populates="room")

# Create all tables
Base.metadata.create_all(bind=engine)


