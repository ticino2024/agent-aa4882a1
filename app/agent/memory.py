"""Memory management for AI agent conversations."""

import json
from typing import List, Optional

from langchain.memory import ConversationBufferWindowMemory
from langchain.schema import BaseMessage, HumanMessage, AIMessage, SystemMessage
from redis import asyncio as aioredis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import ConversationHistory, User


class ConversationMemoryManager:
    """Manages conversation memory with Redis and database persistence."""
    
    def __init__(self, db: AsyncSession, user: User, session_id: str):
        """Initialize memory manager."""
        self.db = db
        self.user = user
        self.session_id = session_id
        self.redis_client: Optional[aioredis.Redis] = None
        self.memory = ConversationBufferWindowMemory(
            k=settings.conversation_memory_window,
            return_messages=True,
            memory_key="chat_history"
        )
    
    async def connect_redis(self):
        """Connect to Redis."""
        try:
            self.redis_client = await aioredis.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True
            )
        except Exception as e:
            print(f"Redis connection failed: {e}. Using in-memory storage only.")
            self.redis_client = None
    
    async def close_redis(self):
        """Close Redis connection."""
        if self.redis_client:
            await self.redis_client.close()
    
    def _redis_key(self) -> str:
        """Generate Redis key for this conversation."""
        return f"conversation:{self.user.id}:{self.session_id}"
    
    async def load_memory(self):
        """Load conversation history from Redis or database."""
        messages = []
        
        # Try Redis first
        if self.redis_client:
            try:
                data = await self.redis_client.get(self._redis_key())
                if data:
                    messages_data = json.loads(data)
                    messages = self._deserialize_messages(messages_data)
                    self._populate_memory(messages)
                    return
            except Exception as e:
                print(f"Error loading from Redis: {e}")
        
        # Fall back to database
        query = (
            select(ConversationHistory)
            .where(
                ConversationHistory.user_id == self.user.id,
                ConversationHistory.session_id == self.session_id
            )
            .order_by(ConversationHistory.created_at.asc())
            .limit(settings.conversation_memory_window * 2)
        )
        
        result = await self.db.execute(query)
        history_records = result.scalars().all()
        
        for record in history_records:
            if record.role == "human":
                messages.append(HumanMessage(content=record.content))
            elif record.role == "ai":
                messages.append(AIMessage(content=record.content))
            elif record.role == "system":
                messages.append(SystemMessage(content=record.content))
        
        self._populate_memory(messages)
        
        # Cache in Redis
        if self.redis_client and messages:
            try:
                await self.redis_client.setex(
                    self._redis_key(),
                    3600,  # 1 hour TTL
                    json.dumps(self._serialize_messages(messages))
                )
            except Exception as e:
                print(f"Error caching to Redis: {e}")
    
    async def save_message(self, role: str, content: str, metadata: Optional[dict] = None):
        """Save a message to memory, Redis, and database."""
        # Update in-memory
        if role == "human":
            self.memory.chat_memory.add_user_message(content)
        elif role == "ai":
            self.memory.chat_memory.add_ai_message(content)
        
        # Save to database
        history_record = ConversationHistory(
            user_id=self.user.id,
            session_id=self.session_id,
            role=role,
            content=content,
            metadata=json.dumps(metadata) if metadata else None
        )
        self.db.add(history_record)
        
        try:
            await self.db.commit()
        except Exception as e:
            await self.db.rollback()
            print(f"Error saving to database: {e}")
        
        # Update Redis cache
        if self.redis_client:
            try:
                messages = self.memory.chat_memory.messages
                await self.redis_client.setex(
                    self._redis_key(),
                    3600,
                    json.dumps(self._serialize_messages(messages))
                )
            except Exception as e:
                print(f"Error updating Redis cache: {e}")
    
    async def clear_memory(self):
        """Clear conversation memory."""
        self.memory.clear()
        
        # Clear Redis
        if self.redis_client:
            try:
                await self.redis_client.delete(self._redis_key())
            except Exception as e:
                print(f"Error clearing Redis: {e}")
    
    def get_memory(self) -> ConversationBufferWindowMemory:
        """Get the memory instance."""
        return self.memory
    
    def _populate_memory(self, messages: List[BaseMessage]):
        """Populate memory with messages."""
        self.memory.chat_memory.messages = messages
    
    def _serialize_messages(self, messages: List[BaseMessage]) -> List[dict]:
        """Serialize messages for storage."""
        return [
            {
                "type": msg.__class__.__name__,
                "content": msg.content
            }
            for msg in messages
        ]
    
    def _deserialize_messages(self, messages_data: List[dict]) -> List[BaseMessage]:
        """Deserialize messages from storage."""
        messages = []
        for msg_data in messages_data:
            msg_type = msg_data["type"]
            content = msg_data["content"]
            
            if msg_type == "HumanMessage":
                messages.append(HumanMessage(content=content))
            elif msg_type == "AIMessage":
                messages.append(AIMessage(content=content))
            elif msg_type == "SystemMessage":
                messages.append(SystemMessage(content=content))
        
        return messages
