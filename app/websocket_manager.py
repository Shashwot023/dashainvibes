from typing import Dict, List, Set, Any
from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        # room_code -> set of connected websockets
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # websocket -> room_code
        self.connection_rooms: Dict[WebSocket, str] = {}
        # room_code -> list of player info
        self.room_players: Dict[str, List[Dict[str, Any]]] = {}
        
    async def connect(self, websocket: WebSocket, room_code: str, player_info: Dict[str, Any]):
        await websocket.accept()
        
        if room_code not in self.active_connections:
            self.active_connections[room_code] = set()
            self.room_players[room_code] = []
            
        self.active_connections[room_code].add(websocket)
        self.connection_rooms[websocket] = room_code
        self.room_players[room_code].append(player_info)
        
        # Notify everyone in the room about the new player
        await self.broadcast_to_room(
            room_code, 
            {
                "type": "player_joined",
                "data": {
                    "player": player_info,
                    "players": self.room_players[room_code]
                }
            }
        )
    
    async def disconnect(self, websocket: WebSocket):
        room_code = self.connection_rooms.get(websocket)
        if room_code:
            # Find and remove the player from room_players
            connections = self.active_connections.get(room_code, set())
            if websocket in connections:
                connections.remove(websocket)
                
                player_to_remove = None
                for i, player in enumerate(self.room_players[room_code]):
                    if player.get("connection_id") == id(websocket):
                        player_to_remove = player
                        self.room_players[room_code].pop(i)
                        break
                
                # Notify others in the room
                if player_to_remove:
                    await self.broadcast_to_room(
                        room_code,
                        {
                            "type": "player_left",
                            "data": {
                                "player": player_to_remove,
                                "players": self.room_players[room_code]
                            }
                        }
                    )
                
            # Clean up empty rooms
            if not self.active_connections.get(room_code, set()):
                self.active_connections.pop(room_code, None)
                self.room_players.pop(room_code, None)
                
            self.connection_rooms.pop(websocket, None)
            
    async def broadcast_to_room(self, room_code: str, message: Dict[str, Any]):
        connections = self.active_connections.get(room_code, set())
        disconnected = set()
        
        for connection in connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.add(connection)
                
        # Remove disconnected connections
        for conn in disconnected:
            await self.disconnect(conn)

    async def send_personal_message(self, websocket: WebSocket, message: Dict[str, Any]):
        try:
            await websocket.send_json(message)
        except Exception:
            await self.disconnect(websocket)
    
    def get_players_in_room(self, room_code: str) -> List[Dict[str, Any]]:
        return self.room_players.get(room_code, [])

# Create a single instance to be imported by the routes
manager = ConnectionManager()
