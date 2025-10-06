"""
Data models for conversations and related entities.
"""

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator, ConfigDict


class Conversation(BaseModel):
    """Model representing a single conversation exchange."""
    
    model_config = ConfigDict(
        json_encoders={datetime: lambda v: v.isoformat()}
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    user_message: str = Field(..., min_length=1, max_length=10000)
    assistant_response: str = Field(..., min_length=1, max_length=50000)
    context_used: List[str] = Field(default_factory=list)
    llm_used: str = Field(..., description="LLM that generated the response")
    session_id: str = Field(..., description="ID of the session this conversation belongs to")
    
    @field_validator('llm_used')
    @classmethod
    def validate_llm_used(cls, v: str) -> str:
        """Validate that LLM used is one of the supported options."""
        allowed_llms = ['ollama', 'gemini', 'fallback']
        if v not in allowed_llms:
            raise ValueError(f'LLM must be one of {allowed_llms}')
        return v
    
    @field_validator('user_message', 'assistant_response')
    @classmethod
    def validate_non_empty_strings(cls, v: str) -> str:
        """Ensure messages are not just whitespace."""
        if not v.strip():
            raise ValueError('Message cannot be empty or just whitespace')
        return v.strip()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'timestamp': self.timestamp.isoformat(),
            'user_message': self.user_message,
            'assistant_response': self.assistant_response,
            'context_used': self.context_used,
            'llm_used': self.llm_used,
            'session_id': self.session_id
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Conversation':
        """Create instance from dictionary."""
        if 'timestamp' in data and isinstance(data['timestamp'], str):
            data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        return cls(**data)
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'Conversation':
        """Create instance from JSON string."""
        data = json.loads(json_str)
        return cls.from_dict(data)


class ConversationEmbedding(BaseModel):
    """Model for storing conversation embeddings in vector database."""
    
    model_config = ConfigDict(
        json_encoders={datetime: lambda v: v.isoformat()}
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    conversation_id: str = Field(..., description="ID of the original conversation")
    text: str = Field(..., description="Text that was embedded")
    embedding: List[float] = Field(..., description="Vector embedding of the text")
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    @field_validator('embedding')
    @classmethod
    def validate_embedding(cls, v: List[float]) -> List[float]:
        """Validate embedding is not empty and contains valid floats."""
        if not v:
            raise ValueError('Embedding cannot be empty')
        if not all(isinstance(x, (int, float)) for x in v):
            raise ValueError('Embedding must contain only numbers')
        return v
    
    @field_validator('text')
    @classmethod
    def validate_text(cls, v: str) -> str:
        """Ensure text is not empty."""
        if not v.strip():
            raise ValueError('Text cannot be empty')
        return v.strip()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'conversation_id': self.conversation_id,
            'text': self.text,
            'embedding': self.embedding,
            'metadata': self.metadata,
            'timestamp': self.timestamp.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ConversationEmbedding':
        """Create instance from dictionary."""
        if 'timestamp' in data and isinstance(data['timestamp'], str):
            data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        return cls(**data)


class Session(BaseModel):
    """Model representing a conversation session."""
    
    model_config = ConfigDict(
        json_encoders={datetime: lambda v: v.isoformat()}
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    start_time: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    end_time: Optional[datetime] = Field(default=None)
    conversation_count: int = Field(default=0, ge=0)
    summary: str = Field(default="", description="Summary of the session")
    key_topics: List[str] = Field(default_factory=list)
    profile_updates: List[str] = Field(default_factory=list)
    
    @field_validator('end_time')
    @classmethod
    def validate_end_time(cls, v: Optional[datetime], info) -> Optional[datetime]:
        """Ensure end_time is after start_time if provided."""
        if v is not None and hasattr(info, 'data') and 'start_time' in info.data:
            if v <= info.data['start_time']:
                raise ValueError('End time must be after start time')
        return v
    
    @property
    def is_active(self) -> bool:
        """Check if session is currently active."""
        return self.end_time is None
    
    @property
    def duration_minutes(self) -> Optional[float]:
        """Get session duration in minutes."""
        if self.end_time is None:
            return None
        delta = self.end_time - self.start_time
        return delta.total_seconds() / 60
    
    def end_session(self) -> None:
        """Mark session as ended."""
        if self.end_time is None:
            self.end_time = datetime.now(timezone.utc)
    
    def add_conversation(self) -> None:
        """Increment conversation count."""
        self.conversation_count += 1
    
    def add_topic(self, topic: str) -> None:
        """Add a key topic to the session."""
        if topic.strip() and topic not in self.key_topics:
            self.key_topics.append(topic.strip())
    
    def add_profile_update(self, update: str) -> None:
        """Add a profile update note."""
        if update.strip():
            self.profile_updates.append(update.strip())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'conversation_count': self.conversation_count,
            'summary': self.summary,
            'key_topics': self.key_topics,
            'profile_updates': self.profile_updates
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Session':
        """Create instance from dictionary."""
        if 'start_time' in data and isinstance(data['start_time'], str):
            data['start_time'] = datetime.fromisoformat(data['start_time'])
        if 'end_time' in data and data['end_time'] and isinstance(data['end_time'], str):
            data['end_time'] = datetime.fromisoformat(data['end_time'])
        return cls(**data)
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'Session':
        """Create instance from JSON string."""
        data = json.loads(json_str)
        return cls.from_dict(data)