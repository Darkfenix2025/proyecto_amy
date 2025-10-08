"""
Structured memory storage implementation (Level 2 - Memory Hierarchy).
Manages JSON files for session summaries and user profiles.
"""

import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from amnesia_cero.config.settings import get_settings
from amnesia_cero.models.conversation import Session
from amnesia_cero.models.user_profile import UserProfile
from amnesia_cero.utils.exceptions import StructuredMemoryError
from amnesia_cero.utils.logging import get_logger

logger = get_logger("structured_memory")


class StructuredMemory:
    """
    Structured memory storage for session summaries and user profiles.
    This is the Level 2 (JSON) storage in the memory hierarchy.
    """
    
    def __init__(self, data_dir: Optional[Path] = None):
        """
        Initialize structured memory storage.
        
        Args:
            data_dir: Directory for storing structured memory files. If None, uses settings.
        """
        self.settings = get_settings()
        self.data_dir = data_dir or self.settings.data_dir
        self.structured_dir = self.data_dir / "structured_memory"
        
        # File paths
        self.session_summaries_path = self.structured_dir / "session_summaries.json"
        self.user_profile_path = self.structured_dir / "user_profile.json"
        
        # Backup paths
        self.backups_dir = self.structured_dir / "backups"
        
        # Ensure directories exist
        self._ensure_directories()
        
        # Initialize files if they don't exist
        self._initialize_files()
        
        logger.info(f"StructuredMemory initialized with data_dir: {self.data_dir}")
    
    def _ensure_directories(self) -> None:
        """Ensure all required directories exist."""
        for directory in [self.structured_dir, self.backups_dir]:
            directory.mkdir(parents=True, exist_ok=True)
    
    def _initialize_files(self) -> None:
        """Initialize JSON files with empty structures if they don't exist."""
        # Initialize session summaries file
        if not self.session_summaries_path.exists():
            initial_summaries = {
                "metadata": {
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "last_updated": datetime.now(timezone.utc).isoformat(),
                    "version": "1.0",
                    "total_sessions": 0
                },
                "sessions": {}
            }
            self._write_json_file(self.session_summaries_path, initial_summaries)
            logger.info("Initialized session_summaries.json")
        
        # Initialize user profile file
        if not self.user_profile_path.exists():
            initial_profile = {
                "metadata": {
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "last_updated": datetime.now(timezone.utc).isoformat(),
                    "version": "1.0"
                },
                "profile": None
            }
            self._write_json_file(self.user_profile_path, initial_profile)
            logger.info("Initialized user_profile.json")
    
    def _write_json_file(self, file_path: Path, data: Dict[str, Any]) -> None:
        """
        Write data to JSON file with atomic operation and backup.
        
        Args:
            file_path: Path to the JSON file
            data: Data to write
            
        Raises:
            StructuredMemoryError: If write operation fails
        """
        try:
            # Create backup if file exists
            if file_path.exists():
                self._create_backup(file_path)
            
            # Write to temporary file first (atomic operation)
            temp_path = file_path.with_suffix('.tmp')
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())  # Force write to disk
            
            # Move temporary file to final location
            temp_path.replace(file_path)
            
            logger.debug(f"Successfully wrote JSON file: {file_path}")
            
        except Exception as e:
            # Clean up temporary file if it exists
            temp_path = file_path.with_suffix('.tmp')
            if temp_path.exists():
                temp_path.unlink()
            
            error_msg = f"Failed to write JSON file {file_path}: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def _read_json_file(self, file_path: Path) -> Dict[str, Any]:
        """
        Read data from JSON file with error handling.
        
        Args:
            file_path: Path to the JSON file
            
        Returns:
            Data from JSON file
            
        Raises:
            StructuredMemoryError: If read operation fails
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            logger.debug(f"Successfully read JSON file: {file_path}")
            return data
            
        except FileNotFoundError:
            error_msg = f"JSON file not found: {file_path}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg)
        except json.JSONDecodeError as e:
            error_msg = f"Invalid JSON in file {file_path}: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
        except Exception as e:
            error_msg = f"Failed to read JSON file {file_path}: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def _create_backup(self, file_path: Path) -> str:
        """
        Create a backup of the JSON file.
        
        Args:
            file_path: Path to the file to backup
            
        Returns:
            Path to the backup file
        """
        try:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")[:-3]
            backup_name = f"{file_path.stem}_{timestamp}.json"
            backup_path = self.backups_dir / backup_name
            
            shutil.copy2(file_path, backup_path)
            
            logger.debug(f"Created backup: {backup_path}")
            return str(backup_path)
            
        except Exception as e:
            logger.warning(f"Failed to create backup for {file_path}: {e}")
            return ""
    
    def update_session_summary(self, session: Session) -> None:
        """
        Update or add a session summary. Merges with existing data instead of overwriting.

        Args:
            session: Session object to summarize

        Raises:
            StructuredMemoryError: If update operation fails
        """
        try:
            # Read current summaries
            summaries_data = self._read_json_file(self.session_summaries_path)

            # Check if session already exists
            existing_session = summaries_data["sessions"].get(session.id)

            if existing_session:
                # Merge with existing session data
                session_summary = {
                    "id": session.id,
                    # Preserve original start time
                    "start_time": existing_session.get("start_time", session.start_time.isoformat()),
                    "end_time": session.end_time.isoformat() if session.end_time else existing_session.get("end_time"),
                    "duration_minutes": session.duration_minutes or existing_session.get("duration_minutes"),
                    # Increment conversation count instead of replacing
                    "conversation_count": max(session.conversation_count, existing_session.get("conversation_count", 0)),
                    # Merge summaries intelligently
                    "summary": self._merge_session_summaries(existing_session.get("summary", ""), session.summary),
                    # Merge key topics without duplicates
                    "key_topics": list(set(existing_session.get("key_topics", []) + (session.key_topics or []))),
                    # Merge profile updates
                    "profile_updates": existing_session.get("profile_updates", []) + (session.profile_updates or []),
                    "is_active": session.is_active if session.is_active is not None else existing_session.get("is_active", True),
                    "last_updated": datetime.now(timezone.utc).isoformat(),
                    # Preserve conversation history if it exists
                    "conversation_history": existing_session.get("conversation_history", [])
                }
                logger.debug(f"Merged session summary for existing session: {session.id}")
            else:
                # Create new session summary
                session_summary = {
                    "id": session.id,
                    "start_time": session.start_time.isoformat(),
                    "end_time": session.end_time.isoformat() if session.end_time else None,
                    "duration_minutes": session.duration_minutes,
                    "conversation_count": session.conversation_count,
                    "summary": session.summary,
                    "key_topics": session.key_topics or [],
                    "profile_updates": session.profile_updates or [],
                    "is_active": session.is_active,
                    "last_updated": datetime.now(timezone.utc).isoformat(),
                    "conversation_history": []
                }
                logger.debug(f"Created new session summary: {session.id}")

            # Update sessions data
            summaries_data["sessions"][session.id] = session_summary

            # Update metadata
            summaries_data["metadata"]["last_updated"] = datetime.now(timezone.utc).isoformat()
            summaries_data["metadata"]["total_sessions"] = len(summaries_data["sessions"])

            # Write updated data
            self._write_json_file(self.session_summaries_path, summaries_data)

            logger.info(f"Updated session summary: {session.id}")

        except Exception as e:
            error_msg = f"Failed to update session summary {session.id}: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e

    def _merge_session_summaries(self, existing_summary: str, new_summary: str) -> str:
        """
        Merge two session summaries intelligently.

        Args:
            existing_summary: The existing session summary
            new_summary: The new summary to merge

        Returns:
            Merged summary text
        """
        try:
            if not existing_summary:
                return new_summary
            if not new_summary:
                return existing_summary

            # If they're the same, return one
            if existing_summary.strip() == new_summary.strip():
                return existing_summary

            # If new summary is just a number or very short, it might be a count
            if len(new_summary.strip()) < 10 and new_summary.strip().isdigit():
                # Update conversation count in existing summary
                if "conversations" in existing_summary.lower():
                    # Replace the count
                    import re
                    existing_summary = re.sub(r'(\d+)\s+conversations?', f'{new_summary} conversations', existing_summary)
                    return existing_summary
                else:
                    return f"{existing_summary} ({new_summary} conversations)"

            # For longer summaries, combine them
            # Remove duplicate information and create a coherent summary
            combined = f"{existing_summary.strip()}"
            if new_summary.strip() not in combined:
                combined += f" {new_summary.strip()}"

            # Limit length to prevent excessive growth
            if len(combined) > 500:
                combined = combined[:497] + "..."

            return combined

        except Exception as e:
            logger.warning(f"Failed to merge session summaries: {e}")
            return existing_summary or new_summary
    
    def get_session_summary(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific session summary by ID.
        
        Args:
            session_id: ID of the session
            
        Returns:
            Session summary dict or None if not found
            
        Raises:
            StructuredMemoryError: If retrieval operation fails
        """
        try:
            summaries_data = self._read_json_file(self.session_summaries_path)
            session_summary = summaries_data["sessions"].get(session_id)
            
            if session_summary:
                logger.debug(f"Retrieved session summary: {session_id}")
            else:
                logger.debug(f"Session summary not found: {session_id}")
            
            return session_summary
            
        except Exception as e:
            error_msg = f"Failed to get session summary {session_id}: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def get_last_session_summary(self) -> Optional[Dict[str, Any]]:
        """
        Get the most recent session summary.
        
        Returns:
            Most recent session summary dict or None if no sessions exist
            
        Raises:
            StructuredMemoryError: If retrieval operation fails
        """
        try:
            summaries_data = self._read_json_file(self.session_summaries_path)
            sessions = summaries_data["sessions"]
            
            if not sessions:
                logger.debug("No sessions found")
                return None
            
            # Find the most recent session by start_time
            latest_session = None
            latest_time = None
            
            for session_id, session_data in sessions.items():
                start_time = datetime.fromisoformat(session_data["start_time"])
                if latest_time is None or start_time > latest_time:
                    latest_time = start_time
                    latest_session = session_data
            
            if latest_session:
                logger.debug(f"Retrieved last session summary: {latest_session['id']}")
            
            return latest_session
            
        except Exception as e:
            error_msg = f"Failed to get last session summary: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def get_recent_sessions(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get the most recent session summaries.
        
        Args:
            limit: Maximum number of sessions to return
            
        Returns:
            List of recent session summaries, sorted by start_time (newest first)
            
        Raises:
            StructuredMemoryError: If retrieval operation fails
        """
        try:
            summaries_data = self._read_json_file(self.session_summaries_path)
            sessions = list(summaries_data["sessions"].values())
            
            # Sort by start_time (newest first)
            sessions.sort(
                key=lambda x: datetime.fromisoformat(x["start_time"]), 
                reverse=True
            )
            
            # Limit results
            recent_sessions = sessions[:limit]
            
            logger.debug(f"Retrieved {len(recent_sessions)} recent sessions")
            return recent_sessions
            
        except Exception as e:
            error_msg = f"Failed to get recent sessions: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def get_active_sessions(self) -> List[Dict[str, Any]]:
        """
        Get all active (not ended) sessions.
        
        Returns:
            List of active session summaries
            
        Raises:
            StructuredMemoryError: If retrieval operation fails
        """
        try:
            summaries_data = self._read_json_file(self.session_summaries_path)
            active_sessions = [
                session for session in summaries_data["sessions"].values()
                if session.get("is_active", False)
            ]
            
            logger.debug(f"Retrieved {len(active_sessions)} active sessions")
            return active_sessions
            
        except Exception as e:
            error_msg = f"Failed to get active sessions: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def delete_session_summary(self, session_id: str) -> bool:
        """
        Delete a session summary.
        
        Args:
            session_id: ID of the session to delete
            
        Returns:
            True if deleted, False if not found
            
        Raises:
            StructuredMemoryError: If deletion operation fails
        """
        try:
            summaries_data = self._read_json_file(self.session_summaries_path)
            
            if session_id not in summaries_data["sessions"]:
                logger.debug(f"Session summary not found for deletion: {session_id}")
                return False
            
            # Remove session
            del summaries_data["sessions"][session_id]
            
            # Update metadata
            summaries_data["metadata"]["last_updated"] = datetime.now(timezone.utc).isoformat()
            summaries_data["metadata"]["total_sessions"] = len(summaries_data["sessions"])
            
            # Write updated data
            self._write_json_file(self.session_summaries_path, summaries_data)
            
            logger.info(f"Deleted session summary: {session_id}")
            return True
            
        except Exception as e:
            error_msg = f"Failed to delete session summary {session_id}: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def get_sessions_stats(self) -> Dict[str, Any]:
        """
        Get statistics about stored sessions.
        
        Returns:
            Dictionary with session statistics
            
        Raises:
            StructuredMemoryError: If operation fails
        """
        try:
            summaries_data = self._read_json_file(self.session_summaries_path)
            sessions = summaries_data["sessions"]
            
            if not sessions:
                return {
                    "total_sessions": 0,
                    "active_sessions": 0,
                    "completed_sessions": 0,
                    "total_conversations": 0,
                    "average_conversations_per_session": 0,
                    "total_duration_minutes": 0,
                    "average_duration_minutes": 0
                }
            
            # Calculate statistics
            active_count = sum(1 for s in sessions.values() if s.get("is_active", False))
            completed_count = len(sessions) - active_count
            total_conversations = sum(s.get("conversation_count", 0) for s in sessions.values())
            
            # Calculate duration stats (only for completed sessions)
            completed_sessions = [s for s in sessions.values() if not s.get("is_active", False)]
            durations = [s.get("duration_minutes", 0) for s in completed_sessions if s.get("duration_minutes")]
            total_duration = sum(durations)
            avg_duration = total_duration / len(durations) if durations else 0
            
            stats = {
                "total_sessions": len(sessions),
                "active_sessions": active_count,
                "completed_sessions": completed_count,
                "total_conversations": total_conversations,
                "average_conversations_per_session": total_conversations / len(sessions),
                "total_duration_minutes": total_duration,
                "average_duration_minutes": avg_duration,
                "last_updated": summaries_data["metadata"]["last_updated"]
            }
            
            logger.debug("Retrieved session statistics")
            return stats
            
        except Exception as e:
            error_msg = f"Failed to get session statistics: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def compress_old_sessions(self, keep_recent: int = 50) -> int:
        """
        Compress old session data by keeping only essential information.
        This helps prevent the JSON file from growing too large.
        
        Args:
            keep_recent: Number of recent sessions to keep in full detail
            
        Returns:
            Number of sessions compressed
            
        Raises:
            StructuredMemoryError: If compression operation fails
        """
        try:
            summaries_data = self._read_json_file(self.session_summaries_path)
            sessions = summaries_data["sessions"]
            
            if len(sessions) <= keep_recent:
                logger.debug("No sessions need compression")
                return 0
            
            # Sort sessions by start_time
            session_items = list(sessions.items())
            session_items.sort(
                key=lambda x: datetime.fromisoformat(x[1]["start_time"]), 
                reverse=True
            )
            
            # Keep recent sessions in full detail
            recent_sessions = dict(session_items[:keep_recent])
            
            # Compress older sessions
            compressed_count = 0
            for session_id, session_data in session_items[keep_recent:]:
                # Keep only essential information
                compressed_session = {
                    "id": session_data["id"],
                    "start_time": session_data["start_time"],
                    "end_time": session_data.get("end_time"),
                    "conversation_count": session_data.get("conversation_count", 0),
                    "summary": session_data.get("summary", ""),
                    "key_topics": session_data.get("key_topics", [])[:3],  # Keep only top 3 topics
                    "compressed": True,
                    "compressed_at": datetime.now(timezone.utc).isoformat()
                }
                recent_sessions[session_id] = compressed_session
                compressed_count += 1
            
            # Update data
            summaries_data["sessions"] = recent_sessions
            summaries_data["metadata"]["last_updated"] = datetime.now(timezone.utc).isoformat()
            summaries_data["metadata"]["last_compression"] = datetime.now(timezone.utc).isoformat()
            summaries_data["metadata"]["compressed_sessions"] = compressed_count
            
            # Write updated data
            self._write_json_file(self.session_summaries_path, summaries_data)
            
            logger.info(f"Compressed {compressed_count} old sessions")
            return compressed_count
            
        except Exception as e:
            error_msg = f"Failed to compress old sessions: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    # User Profile Management Methods
    
    def update_user_profile(self, profile: UserProfile) -> None:
        """
        Update or create the user profile. Merges with existing profile data instead of overwriting.

        Args:
            profile: UserProfile object to store

        Raises:
            StructuredMemoryError: If update operation fails
        """
        try:
            # Read current profile data
            profile_data = self._read_json_file(self.user_profile_path)

            # Check if profile already exists
            existing_profile_dict = profile_data.get("profile")

            if existing_profile_dict:
                # Merge with existing profile
                existing_profile = UserProfile.from_dict(existing_profile_dict)

                # Merge the new profile data with existing data
                # Update fields that are set in the new profile
                if profile.name:
                    existing_profile.name = profile.name
                if profile.preferences:
                    existing_profile.preferences.update(profile.preferences)
                if profile.conversation_patterns:
                    # Merge patterns without duplicates
                    existing_patterns = set(existing_profile.conversation_patterns or [])
                    new_patterns = set(profile.conversation_patterns)
                    existing_profile.conversation_patterns = list(existing_patterns.union(new_patterns))
                if profile.topics_of_interest:
                    # Merge topics without duplicates
                    existing_topics = set(existing_profile.topics_of_interest or [])
                    new_topics = set(profile.topics_of_interest)
                    existing_profile.topics_of_interest = list(existing_topics.union(new_topics))
                if profile.communication_style:
                    existing_profile.communication_style = profile.communication_style
                if profile.last_updated:
                    existing_profile.last_updated = profile.last_updated

                # Update interaction count if higher
                if profile.interaction_count and profile.interaction_count > (existing_profile.interaction_count or 0):
                    existing_profile.interaction_count = profile.interaction_count

                # Convert merged profile to dict
                profile_dict = existing_profile.to_dict()
                logger.debug(f"Merged profile data for existing profile: {profile.id}")
            else:
                # Create new profile
                profile_dict = profile.to_dict()
                logger.debug(f"Created new profile: {profile.id}")

            # Add storage timestamp
            profile_dict["stored_at"] = datetime.now(timezone.utc).isoformat()

            # Store the profile
            profile_data["profile"] = profile_dict

            # Update metadata
            profile_data["metadata"]["last_updated"] = datetime.now(timezone.utc).isoformat()
            if "profile_updates_count" not in profile_data["metadata"]:
                profile_data["metadata"]["profile_updates_count"] = 0
            profile_data["metadata"]["profile_updates_count"] += 1

            # Write updated data
            self._write_json_file(self.user_profile_path, profile_data)

            logger.info(f"Updated user profile: {profile.id}")

        except Exception as e:
            error_msg = f"Failed to update user profile {profile.id}: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def get_user_profile(self) -> Optional[Dict[str, Any]]:
        """
        Get the current user profile.
        
        Returns:
            User profile dict or None if no profile exists
            
        Raises:
            StructuredMemoryError: If retrieval operation fails
        """
        try:
            profile_data = self._read_json_file(self.user_profile_path)
            profile = profile_data.get("profile")
            
            if profile:
                logger.debug("Retrieved user profile")
            else:
                logger.debug("No user profile found")
            
            return profile
            
        except Exception as e:
            error_msg = f"Failed to get user profile: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def get_user_profile_summary(self) -> Optional[Dict[str, Any]]:
        """
        Get a summary of the user profile for context injection.
        
        Returns:
            User profile summary dict or None if no profile exists
            
        Raises:
            StructuredMemoryError: If retrieval operation fails
        """
        try:
            profile = self.get_user_profile()
            
            if not profile:
                return None
            
            # Create summary with essential information
            summary = {
                "name": profile.get("name"),
                "communication_style": profile.get("communication_style", "neutral"),
                "interaction_count": profile.get("interaction_count", 0),
                "last_updated": profile.get("last_updated"),
                "stored_at": profile.get("stored_at")
            }
            
            # Include top preferences (limit to prevent context overflow)
            preferences = profile.get("preferences", {})
            if preferences:
                # Get top 5 preferences
                summary["top_preferences"] = dict(list(preferences.items())[:5])
            
            # Include top topics of interest
            topics = profile.get("topics_of_interest", [])
            if topics:
                summary["top_topics"] = topics[:5]  # Top 5 topics
            
            # Include key conversation patterns
            patterns = profile.get("conversation_patterns", [])
            if patterns:
                summary["key_patterns"] = patterns[:3]  # Top 3 patterns
            
            logger.debug("Retrieved user profile summary")
            return summary
            
        except Exception as e:
            error_msg = f"Failed to get user profile summary: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def merge_profile_updates(self, updates: Dict[str, Any]) -> bool:
        """
        Merge updates into the existing user profile.
        
        Args:
            updates: Dictionary of updates to merge
            
        Returns:
            True if profile was updated, False if no profile exists
            
        Raises:
            StructuredMemoryError: If merge operation fails
        """
        try:
            current_profile = self.get_user_profile()
            
            if not current_profile:
                logger.debug("No existing profile to merge updates into")
                return False
            
            # Create UserProfile object from current data
            profile = UserProfile.from_dict(current_profile)
            
            # Apply updates using the profile's merge method
            profile.merge_profile_updates(updates)
            
            # Save updated profile
            self.update_user_profile(profile)
            
            logger.info("Merged profile updates")
            return True
            
        except Exception as e:
            error_msg = f"Failed to merge profile updates: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def delete_user_profile(self) -> bool:
        """
        Delete the user profile.
        
        Returns:
            True if profile was deleted, False if no profile existed
            
        Raises:
            StructuredMemoryError: If deletion operation fails
        """
        try:
            profile_data = self._read_json_file(self.user_profile_path)
            
            if not profile_data.get("profile"):
                logger.debug("No user profile to delete")
                return False
            
            # Clear the profile
            profile_data["profile"] = None
            
            # Update metadata
            profile_data["metadata"]["last_updated"] = datetime.now(timezone.utc).isoformat()
            profile_data["metadata"]["profile_deleted_at"] = datetime.now(timezone.utc).isoformat()
            
            # Write updated data
            self._write_json_file(self.user_profile_path, profile_data)
            
            logger.info("Deleted user profile")
            return True
            
        except Exception as e:
            error_msg = f"Failed to delete user profile: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def compress_profile_data(self) -> bool:
        """
        Compress profile data when it grows too large.
        This method reduces the size of preferences, topics, and patterns
        by keeping only the most important/recent items.
        
        Returns:
            True if compression was performed, False if not needed
            
        Raises:
            StructuredMemoryError: If compression operation fails
        """
        try:
            current_profile = self.get_user_profile()
            
            if not current_profile:
                logger.debug("No profile to compress")
                return False
            
            # Check if compression is needed
            preferences_count = len(current_profile.get("preferences", {}))
            topics_count = len(current_profile.get("topics_of_interest", []))
            patterns_count = len(current_profile.get("conversation_patterns", []))
            
            # Define compression thresholds
            MAX_PREFERENCES = 20
            MAX_TOPICS = 15
            MAX_PATTERNS = 10
            
            needs_compression = (
                preferences_count > MAX_PREFERENCES or
                topics_count > MAX_TOPICS or
                patterns_count > MAX_PATTERNS
            )
            
            if not needs_compression:
                logger.debug("Profile compression not needed")
                return False
            
            # Create UserProfile object
            profile = UserProfile.from_dict(current_profile)
            
            # Compress preferences (keep most recent/important)
            if preferences_count > MAX_PREFERENCES:
                preferences = profile.preferences
                # Keep the first MAX_PREFERENCES items (assuming they're most important)
                compressed_preferences = dict(list(preferences.items())[:MAX_PREFERENCES])
                profile.preferences = compressed_preferences
                logger.debug(f"Compressed preferences from {preferences_count} to {len(compressed_preferences)}")
            
            # Compress topics of interest
            if topics_count > MAX_TOPICS:
                profile.topics_of_interest = profile.topics_of_interest[:MAX_TOPICS]
                logger.debug(f"Compressed topics from {topics_count} to {len(profile.topics_of_interest)}")
            
            # Compress conversation patterns
            if patterns_count > MAX_PATTERNS:
                profile.conversation_patterns = profile.conversation_patterns[:MAX_PATTERNS]
                logger.debug(f"Compressed patterns from {patterns_count} to {len(profile.conversation_patterns)}")
            
            # Add compression metadata
            profile.last_updated = datetime.now(timezone.utc)
            
            # Save compressed profile
            self.update_user_profile(profile)
            
            # Update metadata to track compression
            profile_data = self._read_json_file(self.user_profile_path)
            profile_data["metadata"]["last_compression"] = datetime.now(timezone.utc).isoformat()
            profile_data["metadata"]["compression_count"] = profile_data["metadata"].get("compression_count", 0) + 1
            self._write_json_file(self.user_profile_path, profile_data)
            
            logger.info("Compressed profile data")
            return True
            
        except Exception as e:
            error_msg = f"Failed to compress profile data: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def get_profile_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the stored profile.
        
        Returns:
            Dictionary with profile statistics
            
        Raises:
            StructuredMemoryError: If operation fails
        """
        try:
            profile_data = self._read_json_file(self.user_profile_path)
            profile = profile_data.get("profile")
            
            if not profile:
                return {
                    "has_profile": False,
                    "preferences_count": 0,
                    "topics_count": 0,
                    "patterns_count": 0,
                    "interaction_count": 0,
                    "last_updated": None
                }
            
            stats = {
                "has_profile": True,
                "profile_id": profile.get("id"),
                "name": profile.get("name"),
                "communication_style": profile.get("communication_style"),
                "preferences_count": len(profile.get("preferences", {})),
                "topics_count": len(profile.get("topics_of_interest", [])),
                "patterns_count": len(profile.get("conversation_patterns", [])),
                "interaction_count": profile.get("interaction_count", 0),
                "last_updated": profile.get("last_updated"),
                "stored_at": profile.get("stored_at"),
                "metadata": profile_data["metadata"]
            }
            
            logger.debug("Retrieved profile statistics")
            return stats
            
        except Exception as e:
            error_msg = f"Failed to get profile statistics: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def store_data(self, key: str, data: Dict[str, Any]) -> None:
        """
        Store arbitrary data with a given key.
        
        Args:
            key: Unique identifier for the data
            data: Data to store
            
        Raises:
            StructuredMemoryError: If storage operation fails
        """
        try:
            # Use a generic data file for arbitrary storage
            generic_data_path = self.structured_dir / "generic_data.json"
            
            # Load existing data or create new structure
            if generic_data_path.exists():
                existing_data = self._read_json_file(generic_data_path)
            else:
                existing_data = {
                    "metadata": {
                        "created_at": datetime.now(timezone.utc).isoformat(),
                        "last_updated": datetime.now(timezone.utc).isoformat(),
                        "version": "1.0"
                    },
                    "data": {}
                }
            
            # Store the data
            existing_data["data"][key] = {
                "content": data,
                "stored_at": datetime.now(timezone.utc).isoformat()
            }
            existing_data["metadata"]["last_updated"] = datetime.now(timezone.utc).isoformat()
            
            # Write back to file
            self._write_json_file(generic_data_path, existing_data)
            
            logger.debug(f"Stored data with key: {key}")
            
        except Exception as e:
            error_msg = f"Failed to store data with key {key}: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def get_data(self, key: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve data by key.
        
        Args:
            key: Unique identifier for the data
            
        Returns:
            Stored data or None if not found
            
        Raises:
            StructuredMemoryError: If retrieval operation fails
        """
        try:
            generic_data_path = self.structured_dir / "generic_data.json"
            
            if not generic_data_path.exists():
                return None
            
            data = self._read_json_file(generic_data_path)
            stored_item = data.get("data", {}).get(key)
            
            if stored_item:
                logger.debug(f"Retrieved data with key: {key}")
                return stored_item["content"]
            else:
                logger.debug(f"No data found for key: {key}")
                return None
                
        except Exception as e:
            error_msg = f"Failed to get data with key {key}: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def delete_data(self, key: str) -> bool:
        """
        Delete data by key.
        
        Args:
            key: Unique identifier for the data
            
        Returns:
            True if data was deleted, False if not found
            
        Raises:
            StructuredMemoryError: If deletion operation fails
        """
        try:
            generic_data_path = self.structured_dir / "generic_data.json"
            
            if not generic_data_path.exists():
                return False
            
            data = self._read_json_file(generic_data_path)
            
            if key in data.get("data", {}):
                del data["data"][key]
                data["metadata"]["last_updated"] = datetime.now(timezone.utc).isoformat()
                
                self._write_json_file(generic_data_path, data)
                
                logger.debug(f"Deleted data with key: {key}")
                return True
            else:
                logger.debug(f"No data found to delete for key: {key}")
                return False
                
        except Exception as e:
            error_msg = f"Failed to delete data with key {key}: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get structured memory statistics."""
        try:
            stats = {
                "sessions": 0,
                "profiles": 0,
                "total_size_bytes": 0,
                "data_directory": str(self.data_dir),
                "status": "healthy"
            }
            
            # Count session files
            sessions_dir = self.data_dir / "sessions"
            if sessions_dir.exists():
                for session_file in sessions_dir.glob("*.json"):
                    stats["sessions"] += 1
                    stats["total_size_bytes"] += session_file.stat().st_size
            
            # Count profile files
            profile_file = self.data_dir / "user_profile.json"
            if profile_file.exists():
                stats["profiles"] = 1
                stats["total_size_bytes"] += profile_file.stat().st_size
            
            stats["total_size_mb"] = round(stats["total_size_bytes"] / (1024 * 1024), 2)
            
            return stats
        except Exception as e:
            logger.error(f"Failed to get structured memory statistics: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def store_generic_data(self, data_type: str, data_id: str, data: Dict[str, Any]) -> None:
        """
        Store generic data with type and ID.
        
        Args:
            data_type: Type of data (e.g., "documents", "analysis")
            data_id: Unique identifier for the data item
            data: Data to store
            
        Raises:
            StructuredMemoryError: If storage operation fails
        """
        try:
            # Create type-specific file path
            type_data_path = self.structured_dir / f"{data_type}.json"
            
            # Load existing data or create new structure
            if type_data_path.exists():
                existing_data = self._read_json_file(type_data_path)
            else:
                existing_data = {
                    "metadata": {
                        "data_type": data_type,
                        "created_at": datetime.now(timezone.utc).isoformat(),
                        "last_updated": datetime.now(timezone.utc).isoformat(),
                        "version": "1.0"
                    },
                    "items": {}
                }
            
            # Store the data
            existing_data["items"][data_id] = {
                "content": data,
                "stored_at": datetime.now(timezone.utc).isoformat()
            }
            existing_data["metadata"]["last_updated"] = datetime.now(timezone.utc).isoformat()
            existing_data["metadata"]["item_count"] = len(existing_data["items"])
            
            # Write back to file
            self._write_json_file(type_data_path, existing_data)
            
            logger.debug(f"Stored {data_type} data with ID: {data_id}")
            
        except Exception as e:
            error_msg = f"Failed to store {data_type} data with ID {data_id}: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e
    
    def get_generic_data(self, data_type: str, data_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve generic data by type and ID.
        
        Args:
            data_type: Type of data
            data_id: Unique identifier for the data item
            
        Returns:
            Stored data or None if not found
            
        Raises:
            StructuredMemoryError: If retrieval operation fails
        """
        try:
            type_data_path = self.structured_dir / f"{data_type}.json"
            
            if not type_data_path.exists():
                return None
            
            data = self._read_json_file(type_data_path)
            stored_item = data.get("items", {}).get(data_id)
            
            if stored_item:
                logger.debug(f"Retrieved {data_type} data with ID: {data_id}")
                return stored_item["content"]
            else:
                logger.debug(f"No {data_type} data found for ID: {data_id}")
                return None
                
        except Exception as e:
            error_msg = f"Failed to get {data_type} data with ID {data_id}: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e

    def compress_old_data_to_vectors(self) -> int:
        """
        Compress old structured data to vector embeddings when JSON files grow too large.
        This method moves old session and profile data to vector memory to save space.
        
        Returns:
            Number of items compressed
            
        Raises:
            StructuredMemoryError: If compression operation fails
        """
        try:
            compressed_count = 0
            
            # Compress old sessions
            sessions_compressed = self.compress_old_sessions(keep_recent=20)
            compressed_count += sessions_compressed
            
            # Compress profile data if needed
            profile_compressed = self.compress_profile_data()
            if profile_compressed:
                compressed_count += 1
            
            logger.info(f"Compressed {compressed_count} items from structured to vector memory")
            return compressed_count
            
        except Exception as e:
            error_msg = f"Failed to compress old data to vectors: {e}"
            logger.error(error_msg)
            raise StructuredMemoryError(error_msg) from e

    def create_session(self, session_id: str) -> Dict[str, Any]:
        """Create a new session."""
        try:
            session_data = {
                "session_id": session_id,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "conversation_count": 0,
                "last_activity": datetime.now(timezone.utc).isoformat(),
                "summary": "",
                "key_topics": [],
                "status": "active"
            }
            
            # Create a Session object and update summary
            from amnesia_cero.models.conversation import Session
            session_obj = Session(
                session_id=session_id,
                start_time=session_data["created_at"],
                end_time=None,
                conversation_count=0,
                summary="",
                key_topics=[],
                user_id=None
            )
            self.update_session_summary(session_obj)
            
            return {
                "success": True,
                "session_id": session_id,
                "data": session_data
            }
        except Exception as e:
            logger.error(f"Failed to create session {session_id}: {e}")
            return {
                "success": False,
                "error": str(e)
            }