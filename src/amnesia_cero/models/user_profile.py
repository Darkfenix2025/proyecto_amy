"""
Data models for user profile and related entities.
"""

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator, ConfigDict


class UserProfile(BaseModel):
    """Model representing a user's profile with preferences and patterns."""
    
    model_config = ConfigDict(
        json_encoders={datetime: lambda v: v.isoformat()}
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: Optional[str] = Field(default=None, max_length=100)
    preferences: Dict[str, Any] = Field(default_factory=dict)
    conversation_patterns: List[str] = Field(default_factory=list)
    topics_of_interest: List[str] = Field(default_factory=list)
    communication_style: str = Field(default="neutral", max_length=50)
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    interaction_count: int = Field(default=0, ge=0)
    
    @field_validator('communication_style')
    @classmethod
    def validate_communication_style(cls, v: str) -> str:
        """Validate communication style is one of the allowed values."""
        allowed_styles = [
            'formal', 'informal', 'technical', 'casual', 'professional', 
            'friendly', 'concise', 'detailed', 'neutral'
        ]
        if v not in allowed_styles:
            raise ValueError(f'Communication style must be one of {allowed_styles}')
        return v
    
    @field_validator('name')
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        """Validate and clean name if provided."""
        if v is not None:
            v = v.strip()
            if not v:
                return None
        return v
    
    def add_preference(self, key: str, value: Any) -> None:
        """Add or update a user preference."""
        if key.strip():
            self.preferences[key.strip()] = value
            self.last_updated = datetime.now(timezone.utc)
    
    def remove_preference(self, key: str) -> bool:
        """Remove a user preference. Returns True if removed, False if not found."""
        if key in self.preferences:
            del self.preferences[key]
            self.last_updated = datetime.now(timezone.utc)
            return True
        return False
    
    def add_conversation_pattern(self, pattern: str) -> None:
        """Add a conversation pattern if not already present."""
        pattern = pattern.strip()
        if pattern and pattern not in self.conversation_patterns:
            self.conversation_patterns.append(pattern)
            self.last_updated = datetime.now(timezone.utc)
    
    def add_topic_of_interest(self, topic: str) -> None:
        """Add a topic of interest if not already present."""
        topic = topic.strip()
        if topic and topic not in self.topics_of_interest:
            self.topics_of_interest.append(topic)
            self.last_updated = datetime.now(timezone.utc)
    
    def update_communication_style(self, style: str) -> None:
        """Update communication style."""
        # Validate the style first
        allowed_styles = [
            'formal', 'informal', 'technical', 'casual', 'professional', 
            'friendly', 'concise', 'detailed', 'neutral'
        ]
        if style not in allowed_styles:
            raise ValueError(f'Communication style must be one of {allowed_styles}')
        
        self.communication_style = style
        self.last_updated = datetime.now(timezone.utc)
    
    def increment_interaction_count(self) -> None:
        """Increment the interaction count."""
        self.interaction_count += 1
        self.last_updated = datetime.now(timezone.utc)
    
    def merge_profile_updates(self, updates: Dict[str, Any]) -> None:
        """Merge profile updates from various sources."""
        if 'name' in updates and updates['name']:
            self.name = updates['name']
        
        if 'preferences' in updates and isinstance(updates['preferences'], dict):
            self.preferences.update(updates['preferences'])
        
        if 'conversation_patterns' in updates and isinstance(updates['conversation_patterns'], list):
            for pattern in updates['conversation_patterns']:
                self.add_conversation_pattern(pattern)
        
        if 'topics_of_interest' in updates and isinstance(updates['topics_of_interest'], list):
            for topic in updates['topics_of_interest']:
                self.add_topic_of_interest(topic)
        
        if 'communication_style' in updates:
            self.update_communication_style(updates['communication_style'])
        
        self.last_updated = datetime.now(timezone.utc)
    
    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the user profile for context injection."""
        return {
            'name': self.name,
            'communication_style': self.communication_style,
            'top_topics': self.topics_of_interest[:5],  # Top 5 topics
            'key_preferences': dict(list(self.preferences.items())[:5]),  # Top 5 preferences
            'interaction_count': self.interaction_count,
            'last_updated': self.last_updated.isoformat()
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'name': self.name,
            'preferences': self.preferences,
            'conversation_patterns': self.conversation_patterns,
            'topics_of_interest': self.topics_of_interest,
            'communication_style': self.communication_style,
            'last_updated': self.last_updated.isoformat(),
            'interaction_count': self.interaction_count
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'UserProfile':
        """Create instance from dictionary."""
        if 'last_updated' in data and isinstance(data['last_updated'], str):
            data['last_updated'] = datetime.fromisoformat(data['last_updated'])
        return cls(**data)
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'UserProfile':
        """Create instance from JSON string."""
        data = json.loads(json_str)
        return cls.from_dict(data)


class ProfileEmbedding(BaseModel):
    """Model for storing user profile embeddings in vector database."""
    
    model_config = ConfigDict(
        json_encoders={datetime: lambda v: v.isoformat()}
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    profile_id: str = Field(..., description="ID of the user profile")
    profile_aspect: str = Field(..., description="Aspect of profile being embedded")
    text: str = Field(..., description="Text representation of the profile aspect")
    embedding: List[float] = Field(..., description="Vector embedding of the profile aspect")
    metadata: Dict[str, Any] = Field(default_factory=dict)
    relevance_score: float = Field(default=1.0, ge=0.0, le=1.0)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    @field_validator('profile_aspect')
    @classmethod
    def validate_profile_aspect(cls, v: str) -> str:
        """Validate profile aspect is one of the allowed types."""
        allowed_aspects = [
            'preference', 'pattern', 'interest', 'communication_style', 
            'general', 'behavior', 'context'
        ]
        if v not in allowed_aspects:
            raise ValueError(f'Profile aspect must be one of {allowed_aspects}')
        return v
    
    @field_validator('text')
    @classmethod
    def validate_text(cls, v: str) -> str:
        """Ensure text is not empty."""
        if not v.strip():
            raise ValueError('Text cannot be empty')
        return v.strip()
    
    @field_validator('embedding')
    @classmethod
    def validate_embedding(cls, v: List[float]) -> List[float]:
        """Validate embedding is not empty and contains valid floats."""
        if not v:
            raise ValueError('Embedding cannot be empty')
        if not all(isinstance(x, (int, float)) for x in v):
            raise ValueError('Embedding must contain only numbers')
        return v
    
    def update_relevance_score(self, score: float) -> None:
        """Update the relevance score of this embedding."""
        if 0.0 <= score <= 1.0:
            self.relevance_score = score
            self.timestamp = datetime.now(timezone.utc)
        else:
            raise ValueError('Relevance score must be between 0.0 and 1.0')
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'profile_id': self.profile_id,
            'profile_aspect': self.profile_aspect,
            'text': self.text,
            'embedding': self.embedding,
            'metadata': self.metadata,
            'relevance_score': self.relevance_score,
            'timestamp': self.timestamp.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProfileEmbedding':
        """Create instance from dictionary."""
        if 'timestamp' in data and isinstance(data['timestamp'], str):
            data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        return cls(**data)


class ProfileUpdate(BaseModel):
    """Model for tracking profile updates and changes."""
    
    model_config = ConfigDict(
        json_encoders={datetime: lambda v: v.isoformat()}
    )
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    profile_id: str = Field(..., description="ID of the user profile")
    update_type: str = Field(..., description="Type of update performed")
    field_name: str = Field(..., description="Name of the field that was updated")
    old_value: Optional[Any] = Field(default=None, description="Previous value")
    new_value: Any = Field(..., description="New value")
    source: str = Field(..., description="Source of the update")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    @field_validator('update_type')
    @classmethod
    def validate_update_type(cls, v: str) -> str:
        """Validate update type is one of the allowed values."""
        allowed_types = [
            'add', 'update', 'remove', 'merge', 'infer', 'correct'
        ]
        if v not in allowed_types:
            raise ValueError(f'Update type must be one of {allowed_types}')
        return v
    
    @field_validator('source')
    @classmethod
    def validate_source(cls, v: str) -> str:
        """Validate source is not empty."""
        if not v.strip():
            raise ValueError('Source cannot be empty')
        return v.strip()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'profile_id': self.profile_id,
            'update_type': self.update_type,
            'field_name': self.field_name,
            'old_value': self.old_value,
            'new_value': self.new_value,
            'source': self.source,
            'confidence': self.confidence,
            'timestamp': self.timestamp.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProfileUpdate':
        """Create instance from dictionary."""
        if 'timestamp' in data and isinstance(data['timestamp'], str):
            data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        return cls(**data)