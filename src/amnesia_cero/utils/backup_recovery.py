"""
Data backup and recovery system for the Amnesia Cero system.
Provides automatic backup creation and recovery procedures for all persistent data.
"""

import asyncio
import shutil
import json
import sqlite3
import zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field
from enum import Enum
import hashlib
import tempfile

import logging

try:
    from amnesia_cero.utils.logging import get_logger
except ImportError:
    def get_logger(name: str):
        return logging.getLogger(f"amnesia_cero.{name}")

try:
    from amnesia_cero.utils.exceptions import AmnesiaZeroException
except ImportError:
    class AmnesiaZeroException(Exception):
        """Base exception for all Amnesia Cero errors."""
        pass

try:
    from amnesia_cero.config.settings import get_settings
except ImportError:
    def get_settings():
        from types import SimpleNamespace
        return SimpleNamespace()

logger = get_logger("backup_recovery")


class BackupType(Enum):
    """Types of backups."""
    FULL = "full"
    INCREMENTAL = "incremental"
    DIFFERENTIAL = "differential"


class BackupStatus(Enum):
    """Backup operation status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class RecoveryStatus(Enum):
    """Recovery operation status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"


@dataclass
class BackupMetadata:
    """Metadata for a backup."""
    backup_id: str
    backup_type: BackupType
    timestamp: datetime
    size_bytes: int
    file_count: int
    checksum: str
    status: BackupStatus
    error_message: Optional[str] = None
    source_paths: List[str] = field(default_factory=list)
    backup_path: Optional[str] = None


@dataclass
class RecoveryMetadata:
    """Metadata for a recovery operation."""
    recovery_id: str
    backup_id: str
    timestamp: datetime
    status: RecoveryStatus
    recovered_files: int = 0
    failed_files: int = 0
    error_message: Optional[str] = None
    target_path: Optional[str] = None


class BackupManager:
    """Manages backup operations for all system data."""
    
    def __init__(self, backup_root: Optional[Path] = None):
        self.settings = get_settings()
        self.backup_root = backup_root or Path("backups")
        self.backup_root.mkdir(parents=True, exist_ok=True)
        
        # Backup configuration
        self.max_backups = 10  # Keep last 10 backups
        self.backup_retention_days = 30
        self.compression_enabled = True
        
        # Data paths to backup
        self.data_paths = {
            "vector_db": Path("data/chroma"),
            "structured_memory": Path("data"),
            "raw_memory": Path("data/logs"),
            "user_profiles": Path("data/profiles"),
            "sessions": Path("data/sessions"),
            "config": Path("config"),
            "logs": Path("logs")
        }
        
        # Backup metadata storage
        self.metadata_file = self.backup_root / "backup_metadata.json"
        self.backup_history: List[BackupMetadata] = []
        self._load_backup_history()
    
    def _load_backup_history(self):
        """Load backup history from metadata file."""
        try:
            if self.metadata_file.exists():
                with open(self.metadata_file, 'r') as f:
                    data = json.load(f)
                    self.backup_history = [
                        BackupMetadata(
                            backup_id=item["backup_id"],
                            backup_type=BackupType(item["backup_type"]),
                            timestamp=datetime.fromisoformat(item["timestamp"]),
                            size_bytes=item["size_bytes"],
                            file_count=item["file_count"],
                            checksum=item["checksum"],
                            status=BackupStatus(item["status"]),
                            error_message=item.get("error_message"),
                            source_paths=item.get("source_paths", []),
                            backup_path=item.get("backup_path")
                        )
                        for item in data
                    ]
                logger.info(f"Loaded {len(self.backup_history)} backup records")
        except Exception as e:
            logger.error(f"Failed to load backup history: {e}")
            self.backup_history = []
    
    def _save_backup_history(self):
        """Save backup history to metadata file."""
        try:
            data = []
            for backup in self.backup_history:
                data.append({
                    "backup_id": backup.backup_id,
                    "backup_type": backup.backup_type.value,
                    "timestamp": backup.timestamp.isoformat(),
                    "size_bytes": backup.size_bytes,
                    "file_count": backup.file_count,
                    "checksum": backup.checksum,
                    "status": backup.status.value,
                    "error_message": backup.error_message,
                    "source_paths": backup.source_paths,
                    "backup_path": backup.backup_path
                })
            
            with open(self.metadata_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save backup history: {e}")
    
    async def create_backup(
        self,
        backup_type: BackupType = BackupType.FULL,
        include_paths: Optional[List[str]] = None
    ) -> BackupMetadata:
        """
        Create a backup of system data.
        
        Args:
            backup_type: Type of backup to create
            include_paths: Specific paths to include (None for all)
            
        Returns:
            BackupMetadata for the created backup
        """
        backup_id = f"backup_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
        timestamp = datetime.now(timezone.utc)
        
        # Initialize backup metadata
        backup_metadata = BackupMetadata(
            backup_id=backup_id,
            backup_type=backup_type,
            timestamp=timestamp,
            size_bytes=0,
            file_count=0,
            checksum="",
            status=BackupStatus.PENDING
        )
        
        try:
            backup_metadata.status = BackupStatus.IN_PROGRESS
            logger.info(f"Starting {backup_type.value} backup: {backup_id}")
            
            # Determine paths to backup
            if include_paths:
                paths_to_backup = {
                    name: path for name, path in self.data_paths.items()
                    if name in include_paths
                }
            else:
                paths_to_backup = self.data_paths.copy()
            
            # Create backup directory
            backup_dir = self.backup_root / backup_id
            backup_dir.mkdir(parents=True, exist_ok=True)
            
            # Perform backup based on type
            if backup_type == BackupType.FULL:
                await self._create_full_backup(backup_dir, paths_to_backup, backup_metadata)
            elif backup_type == BackupType.INCREMENTAL:
                await self._create_incremental_backup(backup_dir, paths_to_backup, backup_metadata)
            elif backup_type == BackupType.DIFFERENTIAL:
                await self._create_differential_backup(backup_dir, paths_to_backup, backup_metadata)
            
            # Create compressed archive if enabled
            if self.compression_enabled:
                await self._compress_backup(backup_dir, backup_metadata)
            
            # Calculate final checksum
            backup_metadata.checksum = await self._calculate_backup_checksum(backup_metadata.backup_path or backup_dir)
            backup_metadata.status = BackupStatus.COMPLETED
            
            logger.info(f"Backup completed: {backup_id} ({backup_metadata.size_bytes} bytes, {backup_metadata.file_count} files)")
            
        except Exception as e:
            backup_metadata.status = BackupStatus.FAILED
            backup_metadata.error_message = str(e)
            logger.error(f"Backup failed: {backup_id} - {e}")
        
        # Add to history and save
        self.backup_history.append(backup_metadata)
        self._save_backup_history()
        
        # Clean up old backups
        await self._cleanup_old_backups()
        
        return backup_metadata
    
    async def _create_full_backup(
        self,
        backup_dir: Path,
        paths_to_backup: Dict[str, Path],
        metadata: BackupMetadata
    ):
        """Create a full backup of all specified paths."""
        total_size = 0
        total_files = 0
        source_paths = []
        
        for name, source_path in paths_to_backup.items():
            if not source_path.exists():
                logger.warning(f"Source path does not exist: {source_path}")
                continue
            
            target_path = backup_dir / name
            target_path.mkdir(parents=True, exist_ok=True)
            
            if source_path.is_file():
                shutil.copy2(source_path, target_path / source_path.name)
                total_size += source_path.stat().st_size
                total_files += 1
            else:
                # Copy directory recursively
                for item in source_path.rglob("*"):
                    if item.is_file():
                        relative_path = item.relative_to(source_path)
                        target_file = target_path / relative_path
                        target_file.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(item, target_file)
                        total_size += item.stat().st_size
                        total_files += 1
            
            source_paths.append(str(source_path))
        
        metadata.size_bytes = total_size
        metadata.file_count = total_files
        metadata.source_paths = source_paths
    
    async def _create_incremental_backup(
        self,
        backup_dir: Path,
        paths_to_backup: Dict[str, Path],
        metadata: BackupMetadata
    ):
        """Create an incremental backup (only changed files since last backup)."""
        # Get last backup timestamp
        last_backup = self._get_last_successful_backup()
        if not last_backup:
            # No previous backup, create full backup
            await self._create_full_backup(backup_dir, paths_to_backup, metadata)
            return
        
        last_backup_time = last_backup.timestamp
        total_size = 0
        total_files = 0
        source_paths = []
        
        for name, source_path in paths_to_backup.items():
            if not source_path.exists():
                continue
            
            target_path = backup_dir / name
            target_path.mkdir(parents=True, exist_ok=True)
            
            # Only backup files modified since last backup
            if source_path.is_file():
                if datetime.fromtimestamp(source_path.stat().st_mtime, timezone.utc) > last_backup_time:
                    shutil.copy2(source_path, target_path / source_path.name)
                    total_size += source_path.stat().st_size
                    total_files += 1
            else:
                for item in source_path.rglob("*"):
                    if item.is_file():
                        if datetime.fromtimestamp(item.stat().st_mtime, timezone.utc) > last_backup_time:
                            relative_path = item.relative_to(source_path)
                            target_file = target_path / relative_path
                            target_file.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(item, target_file)
                            total_size += item.stat().st_size
                            total_files += 1
            
            source_paths.append(str(source_path))
        
        metadata.size_bytes = total_size
        metadata.file_count = total_files
        metadata.source_paths = source_paths
    
    async def _create_differential_backup(
        self,
        backup_dir: Path,
        paths_to_backup: Dict[str, Path],
        metadata: BackupMetadata
    ):
        """Create a differential backup (changed files since last full backup)."""
        # Get last full backup timestamp
        last_full_backup = self._get_last_full_backup()
        if not last_full_backup:
            # No previous full backup, create full backup
            await self._create_full_backup(backup_dir, paths_to_backup, metadata)
            return
        
        last_full_backup_time = last_full_backup.timestamp
        total_size = 0
        total_files = 0
        source_paths = []
        
        for name, source_path in paths_to_backup.items():
            if not source_path.exists():
                continue
            
            target_path = backup_dir / name
            target_path.mkdir(parents=True, exist_ok=True)
            
            # Only backup files modified since last full backup
            if source_path.is_file():
                if datetime.fromtimestamp(source_path.stat().st_mtime, timezone.utc) > last_full_backup_time:
                    shutil.copy2(source_path, target_path / source_path.name)
                    total_size += source_path.stat().st_size
                    total_files += 1
            else:
                for item in source_path.rglob("*"):
                    if item.is_file():
                        if datetime.fromtimestamp(item.stat().st_mtime, timezone.utc) > last_full_backup_time:
                            relative_path = item.relative_to(source_path)
                            target_file = target_path / relative_path
                            target_file.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(item, target_file)
                            total_size += item.stat().st_size
                            total_files += 1
            
            source_paths.append(str(source_path))
        
        metadata.size_bytes = total_size
        metadata.file_count = total_files
        metadata.source_paths = source_paths
    
    async def _compress_backup(self, backup_dir: Path, metadata: BackupMetadata):
        """Compress backup directory into a zip file."""
        zip_path = backup_dir.with_suffix('.zip')
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for file_path in backup_dir.rglob("*"):
                if file_path.is_file():
                    arcname = file_path.relative_to(backup_dir)
                    zipf.write(file_path, arcname)
        
        # Remove original directory and update metadata
        shutil.rmtree(backup_dir)
        metadata.backup_path = str(zip_path)
        metadata.size_bytes = zip_path.stat().st_size
    
    async def _calculate_backup_checksum(self, backup_path: Union[Path, str]) -> str:
        """Calculate checksum for backup verification."""
        backup_path = Path(backup_path)
        hasher = hashlib.sha256()
        
        if backup_path.is_file():
            # Single file (compressed backup)
            with open(backup_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hasher.update(chunk)
        else:
            # Directory
            for file_path in sorted(backup_path.rglob("*")):
                if file_path.is_file():
                    with open(file_path, 'rb') as f:
                        for chunk in iter(lambda: f.read(4096), b""):
                            hasher.update(chunk)
        
        return hasher.hexdigest()
    
    def _get_last_successful_backup(self) -> Optional[BackupMetadata]:
        """Get the last successful backup."""
        successful_backups = [
            b for b in self.backup_history
            if b.status == BackupStatus.COMPLETED
        ]
        return max(successful_backups, key=lambda b: b.timestamp) if successful_backups else None
    
    def _get_last_full_backup(self) -> Optional[BackupMetadata]:
        """Get the last successful full backup."""
        full_backups = [
            b for b in self.backup_history
            if b.backup_type == BackupType.FULL and b.status == BackupStatus.COMPLETED
        ]
        return max(full_backups, key=lambda b: b.timestamp) if full_backups else None
    
    async def _cleanup_old_backups(self):
        """Clean up old backups based on retention policy."""
        # Remove backups older than retention period
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=self.backup_retention_days)
        old_backups = [
            b for b in self.backup_history
            if b.timestamp < cutoff_date
        ]
        
        for backup in old_backups:
            try:
                if backup.backup_path and Path(backup.backup_path).exists():
                    Path(backup.backup_path).unlink()
                elif (self.backup_root / backup.backup_id).exists():
                    shutil.rmtree(self.backup_root / backup.backup_id)
                
                self.backup_history.remove(backup)
                logger.info(f"Removed old backup: {backup.backup_id}")
            except Exception as e:
                logger.error(f"Failed to remove old backup {backup.backup_id}: {e}")
        
        # Keep only max_backups most recent backups
        if len(self.backup_history) > self.max_backups:
            self.backup_history.sort(key=lambda b: b.timestamp, reverse=True)
            backups_to_remove = self.backup_history[self.max_backups:]
            
            for backup in backups_to_remove:
                try:
                    if backup.backup_path and Path(backup.backup_path).exists():
                        Path(backup.backup_path).unlink()
                    elif (self.backup_root / backup.backup_id).exists():
                        shutil.rmtree(self.backup_root / backup.backup_id)
                    
                    logger.info(f"Removed excess backup: {backup.backup_id}")
                except Exception as e:
                    logger.error(f"Failed to remove excess backup {backup.backup_id}: {e}")
            
            self.backup_history = self.backup_history[:self.max_backups]
        
        self._save_backup_history()
    
    def get_backup_list(self) -> List[BackupMetadata]:
        """Get list of all backups."""
        return sorted(self.backup_history, key=lambda b: b.timestamp, reverse=True)
    
    def get_backup_by_id(self, backup_id: str) -> Optional[BackupMetadata]:
        """Get backup metadata by ID."""
        for backup in self.backup_history:
            if backup.backup_id == backup_id:
                return backup
        return None
    
    async def verify_backup(self, backup_id: str) -> bool:
        """Verify backup integrity using checksum."""
        backup = self.get_backup_by_id(backup_id)
        if not backup:
            logger.error(f"Backup not found: {backup_id}")
            return False
        
        try:
            backup_path = Path(backup.backup_path) if backup.backup_path else (self.backup_root / backup_id)
            if not backup_path.exists():
                logger.error(f"Backup file not found: {backup_path}")
                return False
            
            current_checksum = await self._calculate_backup_checksum(backup_path)
            if current_checksum == backup.checksum:
                logger.info(f"Backup verification successful: {backup_id}")
                return True
            else:
                logger.error(f"Backup verification failed: {backup_id} (checksum mismatch)")
                return False
        except Exception as e:
            logger.error(f"Backup verification error: {backup_id} - {e}")
            return False


class RecoveryManager:
    """Manages recovery operations for system data."""
    
    def __init__(self, backup_manager: BackupManager):
        self.backup_manager = backup_manager
        self.recovery_history: List[RecoveryMetadata] = []
        self.recovery_metadata_file = backup_manager.backup_root / "recovery_metadata.json"
        self._load_recovery_history()
    
    def _load_recovery_history(self):
        """Load recovery history from metadata file."""
        try:
            if self.recovery_metadata_file.exists():
                with open(self.recovery_metadata_file, 'r') as f:
                    data = json.load(f)
                    self.recovery_history = [
                        RecoveryMetadata(
                            recovery_id=item["recovery_id"],
                            backup_id=item["backup_id"],
                            timestamp=datetime.fromisoformat(item["timestamp"]),
                            status=RecoveryStatus(item["status"]),
                            recovered_files=item.get("recovered_files", 0),
                            failed_files=item.get("failed_files", 0),
                            error_message=item.get("error_message"),
                            target_path=item.get("target_path")
                        )
                        for item in data
                    ]
                logger.info(f"Loaded {len(self.recovery_history)} recovery records")
        except Exception as e:
            logger.error(f"Failed to load recovery history: {e}")
            self.recovery_history = []
    
    def _save_recovery_history(self):
        """Save recovery history to metadata file."""
        try:
            data = []
            for recovery in self.recovery_history:
                data.append({
                    "recovery_id": recovery.recovery_id,
                    "backup_id": recovery.backup_id,
                    "timestamp": recovery.timestamp.isoformat(),
                    "status": recovery.status.value,
                    "recovered_files": recovery.recovered_files,
                    "failed_files": recovery.failed_files,
                    "error_message": recovery.error_message,
                    "target_path": recovery.target_path
                })
            
            with open(self.recovery_metadata_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save recovery history: {e}")
    
    async def recover_from_backup(
        self,
        backup_id: str,
        target_path: Optional[Path] = None,
        selective_recovery: Optional[List[str]] = None,
        overwrite_existing: bool = False
    ) -> RecoveryMetadata:
        """
        Recover data from a backup.
        
        Args:
            backup_id: ID of the backup to recover from
            target_path: Target path for recovery (None for original locations)
            selective_recovery: List of specific components to recover
            overwrite_existing: Whether to overwrite existing files
            
        Returns:
            RecoveryMetadata for the recovery operation
        """
        recovery_id = f"recovery_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
        timestamp = datetime.now(timezone.utc)
        
        # Initialize recovery metadata
        recovery_metadata = RecoveryMetadata(
            recovery_id=recovery_id,
            backup_id=backup_id,
            timestamp=timestamp,
            status=RecoveryStatus.PENDING,
            target_path=str(target_path) if target_path else None
        )
        
        try:
            recovery_metadata.status = RecoveryStatus.IN_PROGRESS
            logger.info(f"Starting recovery: {recovery_id} from backup {backup_id}")
            
            # Get backup metadata
            backup = self.backup_manager.get_backup_by_id(backup_id)
            if not backup:
                raise AmnesiaZeroException(f"Backup not found: {backup_id}")
            
            # Verify backup integrity
            if not await self.backup_manager.verify_backup(backup_id):
                raise AmnesiaZeroException(f"Backup verification failed: {backup_id}")
            
            # Determine backup path
            backup_path = Path(backup.backup_path) if backup.backup_path else (self.backup_manager.backup_root / backup_id)
            
            # Extract backup if compressed
            if backup.backup_path and backup_path.suffix == '.zip':
                temp_dir = Path(tempfile.mkdtemp())
                with zipfile.ZipFile(backup_path, 'r') as zipf:
                    zipf.extractall(temp_dir)
                backup_path = temp_dir
            
            # Perform recovery
            recovered_files, failed_files = await self._perform_recovery(
                backup_path,
                target_path,
                selective_recovery,
                overwrite_existing
            )
            
            recovery_metadata.recovered_files = recovered_files
            recovery_metadata.failed_files = failed_files
            
            if failed_files > 0:
                recovery_metadata.status = RecoveryStatus.PARTIAL
                logger.warning(f"Recovery partially completed: {recovery_id} ({recovered_files} recovered, {failed_files} failed)")
            else:
                recovery_metadata.status = RecoveryStatus.COMPLETED
                logger.info(f"Recovery completed: {recovery_id} ({recovered_files} files recovered)")
            
        except Exception as e:
            recovery_metadata.status = RecoveryStatus.FAILED
            recovery_metadata.error_message = str(e)
            logger.error(f"Recovery failed: {recovery_id} - {e}")
        
        # Add to history and save
        self.recovery_history.append(recovery_metadata)
        self._save_recovery_history()
        
        return recovery_metadata
    
    async def _perform_recovery(
        self,
        backup_path: Path,
        target_path: Optional[Path],
        selective_recovery: Optional[List[str]],
        overwrite_existing: bool
    ) -> tuple[int, int]:
        """Perform the actual recovery operation."""
        recovered_files = 0
        failed_files = 0
        
        # Determine components to recover
        components_to_recover = selective_recovery or list(self.backup_manager.data_paths.keys())
        
        for component in components_to_recover:
            component_backup_path = backup_path / component
            if not component_backup_path.exists():
                logger.warning(f"Component not found in backup: {component}")
                continue
            
            # Determine target path for this component
            if target_path:
                component_target_path = target_path / component
            else:
                component_target_path = self.backup_manager.data_paths.get(component)
                if not component_target_path:
                    logger.warning(f"Unknown component: {component}")
                    continue
            
            # Create target directory
            component_target_path.mkdir(parents=True, exist_ok=True)
            
            # Copy files
            for item in component_backup_path.rglob("*"):
                if item.is_file():
                    try:
                        relative_path = item.relative_to(component_backup_path)
                        target_file = component_target_path / relative_path
                        
                        # Check if file exists and overwrite policy
                        if target_file.exists() and not overwrite_existing:
                            logger.info(f"Skipping existing file: {target_file}")
                            continue
                        
                        # Create parent directories
                        target_file.parent.mkdir(parents=True, exist_ok=True)
                        
                        # Copy file
                        shutil.copy2(item, target_file)
                        recovered_files += 1
                        
                    except Exception as e:
                        logger.error(f"Failed to recover file {item}: {e}")
                        failed_files += 1
        
        return recovered_files, failed_files
    
    async def auto_recover_corrupted_data(self) -> Dict[str, Any]:
        """
        Automatically recover corrupted data using the most recent backup.
        
        Returns:
            Dictionary with recovery results
        """
        logger.info("Starting automatic recovery of corrupted data")
        
        # Get the most recent successful backup
        last_backup = self.backup_manager._get_last_successful_backup()
        if not last_backup:
            logger.error("No successful backup found for auto-recovery")
            return {
                "success": False,
                "error": "No backup available for recovery"
            }
        
        # Detect corrupted data paths
        corrupted_paths = await self._detect_corrupted_data()
        if not corrupted_paths:
            logger.info("No corrupted data detected")
            return {
                "success": True,
                "message": "No corrupted data detected"
            }
        
        logger.info(f"Detected corrupted data in: {corrupted_paths}")
        
        # Perform selective recovery for corrupted components
        recovery_result = await self.recover_from_backup(
            last_backup.backup_id,
            selective_recovery=corrupted_paths,
            overwrite_existing=True
        )
        
        return {
            "success": recovery_result.status in [RecoveryStatus.COMPLETED, RecoveryStatus.PARTIAL],
            "recovery_id": recovery_result.recovery_id,
            "backup_id": recovery_result.backup_id,
            "recovered_files": recovery_result.recovered_files,
            "failed_files": recovery_result.failed_files,
            "status": recovery_result.status.value,
            "error_message": recovery_result.error_message
        }
    
    async def _detect_corrupted_data(self) -> List[str]:
        """Detect corrupted or missing data components."""
        corrupted_components = []
        
        for component, path in self.backup_manager.data_paths.items():
            try:
                if not path.exists():
                    logger.warning(f"Missing data component: {component} at {path}")
                    corrupted_components.append(component)
                    continue
                
                # Check for specific corruption patterns
                if component == "vector_db":
                    # Check ChromaDB integrity
                    if not await self._check_chromadb_integrity(path):
                        corrupted_components.append(component)
                elif component == "structured_memory":
                    # Check JSON files integrity
                    if not await self._check_json_integrity(path):
                        corrupted_components.append(component)
                elif component == "config":
                    # Check config files integrity
                    if not await self._check_config_integrity(path):
                        corrupted_components.append(component)
                
            except Exception as e:
                logger.error(f"Error checking component {component}: {e}")
                corrupted_components.append(component)
        
        return corrupted_components
    
    async def _check_chromadb_integrity(self, path: Path) -> bool:
        """Check ChromaDB integrity."""
        try:
            # Check if ChromaDB directory structure exists
            if not (path / "chroma.sqlite3").exists():
                return False
            
            # Try to open the database
            db_path = path / "chroma.sqlite3"
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            conn.close()
            
            # Check if essential tables exist
            table_names = [table[0] for table in tables]
            essential_tables = ['collections', 'embeddings']
            return all(table in table_names for table in essential_tables)
            
        except Exception as e:
            logger.error(f"ChromaDB integrity check failed: {e}")
            return False
    
    async def _check_json_integrity(self, path: Path) -> bool:
        """Check JSON files integrity."""
        try:
            json_files = list(path.glob("*.json"))
            if not json_files:
                return True  # No JSON files to check
            
            for json_file in json_files:
                with open(json_file, 'r') as f:
                    json.load(f)  # This will raise an exception if JSON is invalid
            
            return True
        except Exception as e:
            logger.error(f"JSON integrity check failed: {e}")
            return False
    
    async def _check_config_integrity(self, path: Path) -> bool:
        """Check configuration files integrity."""
        try:
            # Check if essential config files exist
            essential_configs = ['settings.py', 'alert_rules.json']
            for config_file in essential_configs:
                config_path = path / config_file
                if config_path.exists():
                    if config_file.endswith('.json'):
                        with open(config_path, 'r') as f:
                            json.load(f)
            
            return True
        except Exception as e:
            logger.error(f"Config integrity check failed: {e}")
            return False
    
    def get_recovery_history(self) -> List[RecoveryMetadata]:
        """Get recovery operation history."""
        return sorted(self.recovery_history, key=lambda r: r.timestamp, reverse=True)


class BackupScheduler:
    """Schedules automatic backups."""
    
    def __init__(self, backup_manager: BackupManager):
        self.backup_manager = backup_manager
        self.scheduler_active = False
        self._scheduler_task = None
        
        # Backup schedule configuration
        self.full_backup_interval = timedelta(days=7)  # Weekly full backups
        self.incremental_backup_interval = timedelta(hours=6)  # Every 6 hours
        self.last_full_backup = None
        self.last_incremental_backup = None
    
    async def start_scheduler(self):
        """Start the backup scheduler."""
        if self.scheduler_active:
            return
        
        self.scheduler_active = True
        self._scheduler_task = asyncio.create_task(self._scheduler_loop())
        logger.info("Backup scheduler started")
    
    async def stop_scheduler(self):
        """Stop the backup scheduler."""
        self.scheduler_active = False
        if self._scheduler_task:
            self._scheduler_task.cancel()
            try:
                await self._scheduler_task
            except asyncio.CancelledError:
                pass
        logger.info("Backup scheduler stopped")
    
    async def _scheduler_loop(self):
        """Main scheduler loop."""
        while self.scheduler_active:
            try:
                await self._check_backup_schedule()
                await asyncio.sleep(3600)  # Check every hour
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in backup scheduler: {e}")
                await asyncio.sleep(3600)
    
    async def _check_backup_schedule(self):
        """Check if any backups are due."""
        now = datetime.now(timezone.utc)
        
        # Check for full backup
        last_full = self.backup_manager._get_last_full_backup()
        if not last_full or (now - last_full.timestamp) >= self.full_backup_interval:
            logger.info("Scheduled full backup starting")
            await self.backup_manager.create_backup(BackupType.FULL)
        
        # Check for incremental backup
        last_backup = self.backup_manager._get_last_successful_backup()
        if not last_backup or (now - last_backup.timestamp) >= self.incremental_backup_interval:
            logger.info("Scheduled incremental backup starting")
            await self.backup_manager.create_backup(BackupType.INCREMENTAL)


# Global instances
backup_manager = BackupManager()
recovery_manager = RecoveryManager(backup_manager)
backup_scheduler = BackupScheduler(backup_manager)