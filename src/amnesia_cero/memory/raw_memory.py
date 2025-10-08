"""
Raw memory storage implementation (Level 3 - Memory Hierarchy).
Stores conversations and profile data in plain text files as backup.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from amnesia_cero.config.settings import get_settings
from amnesia_cero.models.conversation import Conversation, Session
from amnesia_cero.models.user_profile import UserProfile, ProfileUpdate
from amnesia_cero.utils.exceptions import RawMemoryError
from amnesia_cero.utils.logging import get_logger

logger = get_logger("raw_memory")


class RawMemory:
    """
    Raw memory storage for conversations and profile data.
    This is the Level 3 (backup) storage in the memory hierarchy.
    """
    
    def __init__(self, data_dir: Optional[Path] = None):
        """
        Initialize raw memory storage.
        
        Args:
            data_dir: Directory for storing raw memory files. If None, uses settings.
        """
        self.settings = get_settings()
        self.data_dir = data_dir or self.settings.data_dir
        self.logs_dir = self.data_dir / "raw_logs"
        self.conversations_dir = self.logs_dir / "conversations"
        self.sessions_dir = self.logs_dir / "sessions"
        self.profiles_dir = self.logs_dir / "profiles"
        
        # Ensure directories exist
        self._ensure_directories()
        
        logger.info(f"RawMemory initialized with data_dir: {self.data_dir}")
    
    def _ensure_directories(self) -> None:
        """Ensure all required directories exist."""
        for directory in [self.logs_dir, self.conversations_dir, self.sessions_dir, self.profiles_dir]:
            directory.mkdir(parents=True, exist_ok=True)
    
    def _get_timestamp_str(self, dt: Optional[datetime] = None) -> str:
        """Get formatted timestamp string for filenames."""
        if dt is None:
            dt = datetime.now(timezone.utc)
        return dt.strftime("%Y%m%d_%H%M%S_%f")[:-3]  # Include milliseconds
    
    def _get_date_str(self, dt: Optional[datetime] = None) -> str:
        """Get date string for organizing files by date."""
        if dt is None:
            dt = datetime.now(timezone.utc)
        return dt.strftime("%Y%m%d")
    
    def store_conversation_log(self, conversation: Conversation, session_id: Optional[str] = None) -> str:
        """
        Store a conversation in raw log format.
        
        Args:
            conversation: Conversation object to store
            session_id: Optional session ID for organization
            
        Returns:
            Path to the stored log file
            
        Raises:
            RawMemoryError: If storage fails
        """
        try:
            # Create date-based subdirectory
            date_str = self._get_date_str(conversation.timestamp)
            date_dir = self.conversations_dir / date_str
            date_dir.mkdir(exist_ok=True)
            
            # Generate filename
            timestamp_str = self._get_timestamp_str(conversation.timestamp)
            session_part = f"_{session_id}" if session_id else ""
            filename = f"conv_{timestamp_str}{session_part}.log"
            file_path = date_dir / filename
            
            # Prepare log entry
            log_entry = {
                "timestamp": conversation.timestamp.isoformat(),
                "conversation_id": conversation.id,
                "session_id": conversation.session_id,
                "user_message": conversation.user_message,
                "assistant_response": conversation.assistant_response,
                "context_used": conversation.context_used,
                "llm_used": conversation.llm_used,
                "metadata": {
                    "stored_at": datetime.now(timezone.utc).isoformat(),
                    "file_path": str(file_path.relative_to(self.data_dir))
                }
            }
            
            # Write to file
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(log_entry, f, ensure_ascii=False, indent=2)
                f.write('\n')  # Add newline for better readability
            
            logger.debug(f"Stored conversation log: {file_path}")
            return str(file_path)
            
        except Exception as e:
            error_msg = f"Failed to store conversation log: {e}"
            logger.error(error_msg)
            raise RawMemoryError(error_msg) from e
    
    def retrieve_conversation_log(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a specific conversation log by ID.
        
        Args:
            conversation_id: ID of the conversation to retrieve
            
        Returns:
            Conversation data dict or None if not found
            
        Raises:
            RawMemoryError: If retrieval fails
        """
        try:
            # Search through date directories
            for date_dir in self.conversations_dir.iterdir():
                if not date_dir.is_dir():
                    continue
                
                for log_file in date_dir.glob("*.log"):
                    try:
                        with open(log_file, 'r', encoding='utf-8') as f:
                            log_data = json.load(f)
                            if log_data.get('conversation_id') == conversation_id:
                                logger.debug(f"Retrieved conversation log: {log_file}")
                                return log_data
                    except (json.JSONDecodeError, KeyError) as e:
                        logger.warning(f"Corrupted log file {log_file}: {e}")
                        continue
            
            logger.debug(f"Conversation log not found: {conversation_id}")
            return None
            
        except Exception as e:
            error_msg = f"Failed to retrieve conversation log {conversation_id}: {e}"
            logger.error(error_msg)
            raise RawMemoryError(error_msg) from e
    
    def get_conversation_logs(self, session_id: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get conversation logs for a session (alias for get_session_conversations).

        Args:
            session_id: ID of the session
            limit: Optional maximum number of conversations to return

        Returns:
            List of conversation data dicts
        """
        conversations = self.get_session_conversations(session_id)
        if limit is not None:
            conversations = conversations[-limit:]  # Get most recent conversations
        return conversations
    
    def get_session_conversations(self, session_id: str) -> List[Dict[str, Any]]:
        """
        Get all conversations for a specific session.
        
        Args:
            session_id: ID of the session
            
        Returns:
            List of conversation data dicts
            
        Raises:
            RawMemoryError: If retrieval fails
        """
        try:
            conversations = []
            
            # Search through all date directories
            for date_dir in self.conversations_dir.iterdir():
                if not date_dir.is_dir():
                    continue
                
                for log_file in date_dir.glob("*.log"):
                    try:
                        with open(log_file, 'r', encoding='utf-8') as f:
                            log_data = json.load(f)
                            if log_data.get('session_id') == session_id:
                                conversations.append(log_data)
                    except (json.JSONDecodeError, KeyError) as e:
                        logger.warning(f"Corrupted log file {log_file}: {e}")
                        continue
            
            # Sort by timestamp
            conversations.sort(key=lambda x: x.get('timestamp', ''))
            
            logger.debug(f"Retrieved {len(conversations)} conversations for session {session_id}")
            return conversations
            
        except Exception as e:
            error_msg = f"Failed to retrieve session conversations {session_id}: {e}"
            logger.error(error_msg)
            raise RawMemoryError(error_msg) from e
    
    def get_conversations_by_date_range(
        self, 
        start_date: datetime, 
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """
        Get conversations within a date range.
        
        Args:
            start_date: Start of date range (inclusive)
            end_date: End of date range (inclusive)
            
        Returns:
            List of conversation data dicts
            
        Raises:
            RawMemoryError: If retrieval fails
        """
        try:
            conversations = []
            
            # Generate date range
            current_date = start_date.date()
            end_date_only = end_date.date()
            
            while current_date <= end_date_only:
                date_str = current_date.strftime("%Y%m%d")
                date_dir = self.conversations_dir / date_str
                
                if date_dir.exists():
                    for log_file in date_dir.glob("*.log"):
                        try:
                            with open(log_file, 'r', encoding='utf-8') as f:
                                log_data = json.load(f)
                                
                                # Check if timestamp is within range
                                log_timestamp = datetime.fromisoformat(log_data['timestamp'])
                                if start_date <= log_timestamp <= end_date:
                                    conversations.append(log_data)
                                    
                        except (json.JSONDecodeError, KeyError, ValueError) as e:
                            logger.warning(f"Corrupted log file {log_file}: {e}")
                            continue
                
                # Move to next day
                from datetime import timedelta
                current_date += timedelta(days=1)
            
            # Sort by timestamp
            conversations.sort(key=lambda x: x.get('timestamp', ''))
            
            logger.debug(f"Retrieved {len(conversations)} conversations for date range")
            return conversations
            
        except Exception as e:
            error_msg = f"Failed to retrieve conversations by date range: {e}"
            logger.error(error_msg)
            raise RawMemoryError(error_msg) from e
    
    def store_session_log(self, session: Session) -> str:
        """
        Store a session in raw log format.
        
        Args:
            session: Session object to store
            
        Returns:
            Path to the stored log file
            
        Raises:
            RawMemoryError: If storage fails
        """
        try:
            # Create date-based subdirectory
            date_str = self._get_date_str(session.start_time)
            date_dir = self.sessions_dir / date_str
            date_dir.mkdir(exist_ok=True)
            
            # Generate filename
            timestamp_str = self._get_timestamp_str(session.start_time)
            filename = f"session_{timestamp_str}_{session.id}.log"
            file_path = date_dir / filename
            
            # Prepare log entry
            log_entry = session.to_dict()
            log_entry["metadata"] = {
                "stored_at": datetime.now(timezone.utc).isoformat(),
                "file_path": str(file_path.relative_to(self.data_dir))
            }
            
            # Write to file
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(log_entry, f, ensure_ascii=False, indent=2)
                f.write('\n')
            
            logger.debug(f"Stored session log: {file_path}")
            return str(file_path)
            
        except Exception as e:
            error_msg = f"Failed to store session log: {e}"
            logger.error(error_msg)
            raise RawMemoryError(error_msg) from e
    
    def get_all_logs_for_reconstruction(self) -> Dict[str, List[str]]:
        """
        Get paths to all log files for system reconstruction.
        
        Returns:
            Dict with 'conversations', 'sessions', 'profiles' keys containing file paths
            
        Raises:
            RawMemoryError: If retrieval fails
        """
        try:
            result = {
                'conversations': [],
                'sessions': [],
                'profiles': []
            }
            
            # Get conversation logs
            for date_dir in self.conversations_dir.iterdir():
                if date_dir.is_dir():
                    for log_file in date_dir.glob("*.log"):
                        result['conversations'].append(str(log_file))
            
            # Get session logs
            for date_dir in self.sessions_dir.iterdir():
                if date_dir.is_dir():
                    for log_file in date_dir.glob("*.log"):
                        result['sessions'].append(str(log_file))
            
            # Get profile logs
            for log_file in self.profiles_dir.glob("profile_*.log"):
                result['profiles'].append(str(log_file))
            
            # Get profile update logs
            updates_dir = self.profiles_dir / "updates"
            if updates_dir.exists():
                for date_dir in updates_dir.iterdir():
                    if date_dir.is_dir():
                        for log_file in date_dir.glob("update_*.log"):
                            result['profiles'].append(str(log_file))
            
            # Sort all lists
            for key in result:
                result[key].sort()
            
            total_files = sum(len(files) for files in result.values())
            logger.info(f"Found {total_files} total log files for reconstruction")
            
            return result
            
        except Exception as e:
            error_msg = f"Failed to get logs for reconstruction: {e}"
            logger.error(error_msg)
            raise RawMemoryError(error_msg) from e
    
    def cleanup_old_logs(self, days_to_keep: int = 90) -> int:
        """
        Clean up old log files beyond the retention period.
        
        Args:
            days_to_keep: Number of days to keep logs
            
        Returns:
            Number of files deleted
            
        Raises:
            RawMemoryError: If cleanup fails
        """
        try:
            from datetime import timedelta
            
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_to_keep)
            deleted_count = 0
            
            # Clean conversation logs
            for date_dir in self.conversations_dir.iterdir():
                if not date_dir.is_dir():
                    continue
                
                try:
                    # Parse date from directory name
                    dir_date = datetime.strptime(date_dir.name, "%Y%m%d").replace(tzinfo=timezone.utc)
                    if dir_date < cutoff_date:
                        # Delete all files in this directory
                        for log_file in date_dir.glob("*.log"):
                            log_file.unlink()
                            deleted_count += 1
                        
                        # Remove empty directory
                        if not any(date_dir.iterdir()):
                            date_dir.rmdir()
                            
                except ValueError:
                    logger.warning(f"Invalid date directory name: {date_dir.name}")
                    continue
            
            # Clean session logs (similar logic)
            for date_dir in self.sessions_dir.iterdir():
                if not date_dir.is_dir():
                    continue
                
                try:
                    dir_date = datetime.strptime(date_dir.name, "%Y%m%d").replace(tzinfo=timezone.utc)
                    if dir_date < cutoff_date:
                        for log_file in date_dir.glob("*.log"):
                            log_file.unlink()
                            deleted_count += 1
                        
                        if not any(date_dir.iterdir()):
                            date_dir.rmdir()
                            
                except ValueError:
                    logger.warning(f"Invalid date directory name: {date_dir.name}")
                    continue
            
            logger.info(f"Cleaned up {deleted_count} old log files")
            return deleted_count
            
        except Exception as e:
            error_msg = f"Failed to cleanup old logs: {e}"
            logger.error(error_msg)
            raise RawMemoryError(error_msg) from e
    
    def store_profile_log(self, profile: UserProfile) -> str:
        """
        Store a user profile in raw log format.
        
        Args:
            profile: UserProfile object to store
            
        Returns:
            Path to the stored log file
            
        Raises:
            RawMemoryError: If storage fails
        """
        try:
            # Generate filename with timestamp
            timestamp_str = self._get_timestamp_str(profile.last_updated)
            filename = f"profile_{timestamp_str}_{profile.id}.log"
            file_path = self.profiles_dir / filename
            
            # Prepare log entry
            log_entry = profile.to_dict()
            log_entry["metadata"] = {
                "stored_at": datetime.now(timezone.utc).isoformat(),
                "file_path": str(file_path.relative_to(self.data_dir)),
                "storage_type": "profile_snapshot"
            }
            
            # Write to file
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(log_entry, f, ensure_ascii=False, indent=2)
                f.write('\n')
            
            logger.debug(f"Stored profile log: {file_path}")
            return str(file_path)
            
        except Exception as e:
            error_msg = f"Failed to store profile log: {e}"
            logger.error(error_msg)
            raise RawMemoryError(error_msg) from e
    
    def store_profile_update_log(self, profile_update: ProfileUpdate) -> str:
        """
        Store a profile update in raw log format.
        
        Args:
            profile_update: ProfileUpdate object to store
            
        Returns:
            Path to the stored log file
            
        Raises:
            RawMemoryError: If storage fails
        """
        try:
            # Create date-based subdirectory for updates
            date_str = self._get_date_str(profile_update.timestamp)
            updates_dir = self.profiles_dir / "updates" / date_str
            updates_dir.mkdir(parents=True, exist_ok=True)
            
            # Generate filename
            timestamp_str = self._get_timestamp_str(profile_update.timestamp)
            filename = f"update_{timestamp_str}_{profile_update.id}.log"
            file_path = updates_dir / filename
            
            # Prepare log entry
            log_entry = profile_update.to_dict()
            log_entry["metadata"] = {
                "stored_at": datetime.now(timezone.utc).isoformat(),
                "file_path": str(file_path.relative_to(self.data_dir)),
                "storage_type": "profile_update"
            }
            
            # Write to file
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(log_entry, f, ensure_ascii=False, indent=2)
                f.write('\n')
            
            logger.debug(f"Stored profile update log: {file_path}")
            return str(file_path)
            
        except Exception as e:
            error_msg = f"Failed to store profile update log: {e}"
            logger.error(error_msg)
            raise RawMemoryError(error_msg) from e
    
    def retrieve_profile_log(self, profile_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve the most recent profile log by ID.
        
        Args:
            profile_id: ID of the profile to retrieve
            
        Returns:
            Profile data dict or None if not found
            
        Raises:
            RawMemoryError: If retrieval fails
        """
        try:
            latest_profile = None
            latest_timestamp = None
            
            # Search through profile files
            for log_file in self.profiles_dir.glob("profile_*.log"):
                try:
                    with open(log_file, 'r', encoding='utf-8') as f:
                        log_data = json.load(f)
                        if log_data.get('id') == profile_id:
                            # Check if this is the most recent
                            timestamp_str = log_data.get('last_updated')
                            if timestamp_str:
                                timestamp = datetime.fromisoformat(timestamp_str)
                                if latest_timestamp is None or timestamp > latest_timestamp:
                                    latest_timestamp = timestamp
                                    latest_profile = log_data
                                    
                except (json.JSONDecodeError, KeyError, ValueError) as e:
                    logger.warning(f"Corrupted profile log file {log_file}: {e}")
                    continue
            
            if latest_profile:
                logger.debug(f"Retrieved profile log for {profile_id}")
            else:
                logger.debug(f"Profile log not found: {profile_id}")
                
            return latest_profile
            
        except Exception as e:
            error_msg = f"Failed to retrieve profile log {profile_id}: {e}"
            logger.error(error_msg)
            raise RawMemoryError(error_msg) from e
    
    def get_profile_updates_by_date_range(
        self, 
        profile_id: str,
        start_date: datetime, 
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """
        Get profile updates for a specific profile within a date range.
        
        Args:
            profile_id: ID of the profile
            start_date: Start of date range (inclusive)
            end_date: End of date range (inclusive)
            
        Returns:
            List of profile update data dicts
            
        Raises:
            RawMemoryError: If retrieval fails
        """
        try:
            updates = []
            updates_dir = self.profiles_dir / "updates"
            
            if not updates_dir.exists():
                return updates
            
            # Generate date range
            current_date = start_date.date()
            end_date_only = end_date.date()
            
            while current_date <= end_date_only:
                date_str = current_date.strftime("%Y%m%d")
                date_dir = updates_dir / date_str
                
                if date_dir.exists():
                    for log_file in date_dir.glob("update_*.log"):
                        try:
                            with open(log_file, 'r', encoding='utf-8') as f:
                                log_data = json.load(f)
                                
                                # Check if this update is for the requested profile
                                if log_data.get('profile_id') == profile_id:
                                    # Check if timestamp is within range
                                    log_timestamp = datetime.fromisoformat(log_data['timestamp'])
                                    if start_date <= log_timestamp <= end_date:
                                        updates.append(log_data)
                                        
                        except (json.JSONDecodeError, KeyError, ValueError) as e:
                            logger.warning(f"Corrupted update log file {log_file}: {e}")
                            continue
                
                # Move to next day
                from datetime import timedelta
                current_date += timedelta(days=1)
            
            # Sort by timestamp
            updates.sort(key=lambda x: x.get('timestamp', ''))
            
            logger.debug(f"Retrieved {len(updates)} profile updates for {profile_id}")
            return updates
            
        except Exception as e:
            error_msg = f"Failed to retrieve profile updates: {e}"
            logger.error(error_msg)
            raise RawMemoryError(error_msg) from e
    
    def get_all_profile_updates(self, profile_id: str) -> List[Dict[str, Any]]:
        """
        Get all profile updates for a specific profile.
        
        Args:
            profile_id: ID of the profile
            
        Returns:
            List of all profile update data dicts
            
        Raises:
            RawMemoryError: If retrieval fails
        """
        try:
            updates = []
            updates_dir = self.profiles_dir / "updates"
            
            if not updates_dir.exists():
                return updates
            
            # Search through all date directories
            for date_dir in updates_dir.iterdir():
                if not date_dir.is_dir():
                    continue
                
                for log_file in date_dir.glob("update_*.log"):
                    try:
                        with open(log_file, 'r', encoding='utf-8') as f:
                            log_data = json.load(f)
                            if log_data.get('profile_id') == profile_id:
                                updates.append(log_data)
                    except (json.JSONDecodeError, KeyError) as e:
                        logger.warning(f"Corrupted update log file {log_file}: {e}")
                        continue
            
            # Sort by timestamp
            updates.sort(key=lambda x: x.get('timestamp', ''))
            
            logger.debug(f"Retrieved {len(updates)} total profile updates for {profile_id}")
            return updates
            
        except Exception as e:
            error_msg = f"Failed to retrieve all profile updates {profile_id}: {e}"
            logger.error(error_msg)
            raise RawMemoryError(error_msg) from e
    
    def reconstruct_profile_from_logs(self, profile_id: str) -> Optional[Dict[str, Any]]:
        """
        Reconstruct a user profile from raw logs and updates.
        This is used when structured memory is corrupted.
        
        Args:
            profile_id: ID of the profile to reconstruct
            
        Returns:
            Reconstructed profile data dict or None if not found
            
        Raises:
            RawMemoryError: If reconstruction fails
        """
        try:
            # Get the latest profile snapshot
            base_profile = self.retrieve_profile_log(profile_id)
            
            if base_profile is None:
                logger.debug(f"No base profile found for reconstruction: {profile_id}")
                return None
            
            # Get all updates since the base profile
            base_timestamp = datetime.fromisoformat(base_profile['last_updated'])
            all_updates = self.get_all_profile_updates(profile_id)
            
            # Filter updates that are newer than the base profile
            newer_updates = [
                update for update in all_updates
                if datetime.fromisoformat(update['timestamp']) > base_timestamp
            ]
            
            # Apply updates to reconstruct the profile
            reconstructed = base_profile.copy()
            
            for update in newer_updates:
                update_type = update.get('update_type')
                field_name = update.get('field_name')
                new_value = update.get('new_value')
                
                if update_type == 'add' or update_type == 'update':
                    # Handle nested field names like 'preferences.language'
                    if '.' in field_name:
                        parts = field_name.split('.')
                        current = reconstructed
                        for part in parts[:-1]:
                            if part not in current:
                                current[part] = {}
                            current = current[part]
                        current[parts[-1]] = new_value
                    else:
                        reconstructed[field_name] = new_value
                        
                elif update_type == 'remove':
                    # Remove field
                    if '.' in field_name:
                        parts = field_name.split('.')
                        current = reconstructed
                        for part in parts[:-1]:
                            if part not in current:
                                break
                            current = current[part]
                        else:
                            if parts[-1] in current:
                                del current[parts[-1]]
                    else:
                        if field_name in reconstructed:
                            del reconstructed[field_name]
                
                # Update last_updated timestamp
                reconstructed['last_updated'] = update['timestamp']
            
            logger.info(f"Reconstructed profile {profile_id} with {len(newer_updates)} updates")
            return reconstructed
            
        except Exception as e:
            error_msg = f"Failed to reconstruct profile {profile_id}: {e}"
            logger.error(error_msg)
            raise RawMemoryError(error_msg) from e
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """
        Get storage statistics for raw memory.
        
        Returns:
            Dict with storage statistics
        """
        try:
            stats = {
                'conversations': {'count': 0, 'size_bytes': 0},
                'sessions': {'count': 0, 'size_bytes': 0},
                'profiles': {'count': 0, 'size_bytes': 0},
                'total_size_bytes': 0,
                'total_files': 0
            }
            
            # Count conversation files
            for date_dir in self.conversations_dir.iterdir():
                if date_dir.is_dir():
                    for log_file in date_dir.glob("*.log"):
                        stats['conversations']['count'] += 1
                        stats['conversations']['size_bytes'] += log_file.stat().st_size
            
            # Count session files
            for date_dir in self.sessions_dir.iterdir():
                if date_dir.is_dir():
                    for log_file in date_dir.glob("*.log"):
                        stats['sessions']['count'] += 1
                        stats['sessions']['size_bytes'] += log_file.stat().st_size
            
            # Count profile files
            for log_file in self.profiles_dir.glob("profile_*.log"):
                stats['profiles']['count'] += 1
                stats['profiles']['size_bytes'] += log_file.stat().st_size
            
            # Count profile update files
            updates_dir = self.profiles_dir / "updates"
            if updates_dir.exists():
                for date_dir in updates_dir.iterdir():
                    if date_dir.is_dir():
                        for log_file in date_dir.glob("update_*.log"):
                            stats['profiles']['count'] += 1
                            stats['profiles']['size_bytes'] += log_file.stat().st_size
            
            # Calculate totals
            stats['total_size_bytes'] = (
                stats['conversations']['size_bytes'] + 
                stats['sessions']['size_bytes'] + 
                stats['profiles']['size_bytes']
            )
            stats['total_files'] = (
                stats['conversations']['count'] + 
                stats['sessions']['count'] + 
                stats['profiles']['count']
            )
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get storage stats: {e}")
            return {
                'conversations': {'count': 0, 'size_bytes': 0},
                'sessions': {'count': 0, 'size_bytes': 0},
                'profiles': {'count': 0, 'size_bytes': 0},
                'total_size_bytes': 0,
                'total_files': 0,
                'error': str(e)
            }
    
    def store_raw_data(self, data_type: str, data: Dict[str, Any]) -> str:
        """
        Store raw data with a specific type.
        
        Args:
            data_type: Type of data (e.g., "document_processing", "document_analysis")
            data: Data to store
            
        Returns:
            Path to the stored log file
            
        Raises:
            RawMemoryError: If storage fails
        """
        try:
            # Create type-specific directory
            type_dir = self.logs_dir / data_type
            type_dir.mkdir(parents=True, exist_ok=True)
            
            # Generate filename with timestamp
            timestamp = datetime.now(timezone.utc)
            timestamp_str = self._get_timestamp_str(timestamp)
            filename = f"{data_type}_{timestamp_str}.log"
            file_path = type_dir / filename
            
            # Prepare log entry
            log_entry = {
                "data_type": data_type,
                "timestamp": timestamp.isoformat(),
                "data": data,
                "metadata": {
                    "stored_at": timestamp.isoformat(),
                    "file_path": str(file_path.relative_to(self.data_dir)),
                    "storage_type": "raw_data"
                }
            }
            
            # Write to file
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(log_entry, f, ensure_ascii=False, indent=2)
                f.write('\n')
            
            logger.debug(f"Stored raw data: {file_path}")
            return str(file_path)
            
        except Exception as e:
            error_msg = f"Failed to store raw data: {e}"
            logger.error(error_msg)
            raise RawMemoryError(error_msg) from e
    
    def get_raw_data_by_type(self, data_type: str) -> List[Dict[str, Any]]:
        """
        Get all raw data entries of a specific type.
        
        Args:
            data_type: Type of data to retrieve
            
        Returns:
            List of raw data entries
            
        Raises:
            RawMemoryError: If retrieval fails
        """
        try:
            data_entries = []
            type_dir = self.logs_dir / data_type
            
            if not type_dir.exists():
                return data_entries
            
            # Read all log files in the type directory
            for log_file in type_dir.glob("*.log"):
                try:
                    with open(log_file, 'r', encoding='utf-8') as f:
                        log_data = json.load(f)
                        if log_data.get("data_type") == data_type:
                            data_entries.append(log_data.get("data", {}))
                except (json.JSONDecodeError, KeyError) as e:
                    logger.warning(f"Corrupted raw data log file {log_file}: {e}")
                    continue
            
            # Sort by timestamp if available
            data_entries.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
            
            logger.debug(f"Retrieved {len(data_entries)} raw data entries of type {data_type}")
            return data_entries
            
        except Exception as e:
            error_msg = f"Failed to get raw data by type {data_type}: {e}"
            logger.error(error_msg)
            raise RawMemoryError(error_msg) from e

    def get_statistics(self) -> Dict[str, Any]:
        """Get raw memory statistics."""
        try:
            total_size = 0
            file_count = 0
            type_counts = {}
            
            # Count log files and their sizes
            for log_file in self.logs_dir.rglob("*.log"):
                if log_file.exists():
                    total_size += log_file.stat().st_size
                    file_count += 1
                    
                    # Count by type (based on parent directory)
                    data_type = log_file.parent.name
                    if data_type != "logs":  # Skip if it's directly in logs dir
                        type_counts[data_type] = type_counts.get(data_type, 0) + 1
            
            return {
                "total_files": file_count,
                "total_size_bytes": total_size,
                "total_size_mb": round(total_size / (1024 * 1024), 2),
                "logs_directory": str(self.logs_dir),
                "type_counts": type_counts,
                "status": "healthy"
            }
        except Exception as e:
            logger.error(f"Failed to get raw memory statistics: {e}")
            return {
                "status": "error",
                "error": str(e)
            }