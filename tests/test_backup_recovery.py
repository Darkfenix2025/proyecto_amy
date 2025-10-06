"""
Integration tests for the backup and recovery system.
Tests automatic backup creation and recovery procedures for all persistent data.
"""

import pytest
import asyncio
import tempfile
import shutil
import json
import sqlite3
from datetime import datetime, timezone, timedelta
from pathlib import Path

from amnesia_cero.utils.backup_recovery import (
    BackupManager, RecoveryManager, BackupScheduler,
    BackupType, BackupStatus, RecoveryStatus,
    BackupMetadata, RecoveryMetadata
)


class TestBackupManager:
    """Test the BackupManager class."""
    
    @pytest.fixture
    def temp_dirs(self):
        """Create temporary directories for testing."""
        # Create temporary directories
        backup_root = Path(tempfile.mkdtemp())
        data_root = Path(tempfile.mkdtemp())
        
        # Create test data structure
        test_data = {
            "vector_db": data_root / "chroma",
            "structured_memory": data_root / "data",
            "raw_memory": data_root / "logs",
            "config": data_root / "config"
        }
        
        # Create test files
        for name, path in test_data.items():
            path.mkdir(parents=True, exist_ok=True)
            
            if name == "vector_db":
                # Create mock ChromaDB files
                db_path = path / "chroma.sqlite3"
                conn = sqlite3.connect(str(db_path))
                cursor = conn.cursor()
                cursor.execute("CREATE TABLE collections (id INTEGER PRIMARY KEY)")
                cursor.execute("CREATE TABLE embeddings (id INTEGER PRIMARY KEY)")
                conn.commit()
                conn.close()
                (path / "index").mkdir(exist_ok=True)
                (path / "index" / "uuid.txt").write_text("test-uuid")
            elif name == "structured_memory":
                # Create JSON files
                (path / "session_summaries.json").write_text('{"sessions": []}')
                (path / "user_profile.json").write_text('{"name": "test_user"}')
            elif name == "raw_memory":
                # Create log files
                (path / "conversation.log").write_text("test conversation log")
                (path / "system.log").write_text("test system log")
            elif name == "config":
                # Create config files
                (path / "settings.py").write_text("TEST_SETTING = True")
                (path / "alert_rules.json").write_text('{"rules": []}')
        
        yield backup_root, data_root, test_data
        
        # Cleanup
        shutil.rmtree(backup_root, ignore_errors=True)
        shutil.rmtree(data_root, ignore_errors=True)
    
    @pytest.fixture
    def backup_manager(self, temp_dirs):
        """Create a BackupManager instance for testing."""
        backup_root, data_root, test_data = temp_dirs
        manager = BackupManager(backup_root)
        manager.data_paths = test_data
        return manager
    
    @pytest.mark.asyncio
    async def test_create_full_backup(self, backup_manager):
        """Test creating a full backup."""
        # Create backup
        backup_metadata = await backup_manager.create_backup(BackupType.FULL)
        
        # Verify backup metadata
        assert backup_metadata.backup_type == BackupType.FULL
        assert backup_metadata.status == BackupStatus.COMPLETED
        assert backup_metadata.file_count > 0
        assert backup_metadata.size_bytes > 0
        assert backup_metadata.checksum != ""
        assert len(backup_metadata.source_paths) > 0
        
        # Verify backup files exist
        if backup_metadata.backup_path:
            assert Path(backup_metadata.backup_path).exists()
        else:
            backup_dir = backup_manager.backup_root / backup_metadata.backup_id
            assert backup_dir.exists()
        
        # Verify backup is in history
        assert backup_metadata in backup_manager.backup_history
    
    @pytest.mark.asyncio
    async def test_backup_verification(self, backup_manager):
        """Test backup integrity verification."""
        # Create backup
        backup_metadata = await backup_manager.create_backup(BackupType.FULL)
        assert backup_metadata.status == BackupStatus.COMPLETED
        
        # Verify backup
        is_valid = await backup_manager.verify_backup(backup_metadata.backup_id)
        assert is_valid is True


class TestRecoveryManager:
    """Test the RecoveryManager class."""
    
    @pytest.fixture
    def recovery_setup(self, temp_dirs):
        """Set up recovery manager with backup."""
        backup_root, data_root, test_data = temp_dirs
        backup_manager = BackupManager(backup_root)
        backup_manager.data_paths = test_data
        recovery_manager = RecoveryManager(backup_manager)
        
        return backup_manager, recovery_manager, data_root, test_data
    
    @pytest.mark.asyncio
    async def test_recover_from_backup(self, recovery_setup):
        """Test recovering data from a backup."""
        backup_manager, recovery_manager, data_root, test_data = recovery_setup
        
        # Create backup
        backup_metadata = await backup_manager.create_backup(BackupType.FULL)
        assert backup_metadata.status == BackupStatus.COMPLETED
        
        # Delete some original data
        shutil.rmtree(test_data["structured_memory"])
        
        # Recover from backup
        recovery_metadata = await recovery_manager.recover_from_backup(
            backup_metadata.backup_id,
            overwrite_existing=True
        )
        
        # Verify recovery
        assert recovery_metadata.status in [RecoveryStatus.COMPLETED, RecoveryStatus.PARTIAL]
        assert recovery_metadata.recovered_files > 0
        assert recovery_metadata.backup_id == backup_metadata.backup_id
        
        # Verify data is restored
        assert test_data["structured_memory"].exists()
        assert (test_data["structured_memory"] / "session_summaries.json").exists()
    
    @pytest.mark.asyncio
    async def test_selective_recovery(self, recovery_setup):
        """Test selective recovery of specific components."""
        backup_manager, recovery_manager, data_root, test_data = recovery_setup
        
        # Create backup
        backup_metadata = await backup_manager.create_backup(BackupType.FULL)
        assert backup_metadata.status == BackupStatus.COMPLETED
        
        # Delete specific component
        shutil.rmtree(test_data["config"])
        
        # Recover only config component
        recovery_metadata = await recovery_manager.recover_from_backup(
            backup_metadata.backup_id,
            selective_recovery=["config"],
            overwrite_existing=True
        )
        
        # Verify selective recovery
        assert recovery_metadata.status in [RecoveryStatus.COMPLETED, RecoveryStatus.PARTIAL]
        assert recovery_metadata.recovered_files > 0
        
        # Verify only config is restored
        assert test_data["config"].exists()
        assert (test_data["config"] / "settings.py").exists()
    
    @pytest.mark.asyncio
    async def test_auto_recover_corrupted_data(self, recovery_setup):
        """Test automatic recovery of corrupted data."""
        backup_manager, recovery_manager, data_root, test_data = recovery_setup
        
        # Create backup
        backup_metadata = await backup_manager.create_backup(BackupType.FULL)
        assert backup_metadata.status == BackupStatus.COMPLETED
        
        # Corrupt some data
        (test_data["structured_memory"] / "session_summaries.json").write_text("invalid json {")
        shutil.rmtree(test_data["vector_db"])
        
        # Auto-recover
        result = await recovery_manager.auto_recover_corrupted_data()
        
        # Verify auto-recovery
        assert result["success"] is True
        assert "recovery_id" in result
        assert result["recovered_files"] > 0
        
        # Verify data is restored
        assert test_data["vector_db"].exists()
        assert (test_data["structured_memory"] / "session_summaries.json").exists()
        
        # Verify JSON is valid again
        with open(test_data["structured_memory"] / "session_summaries.json") as f:
            json.load(f)  # Should not raise exception


class TestBackupRecoveryIntegration:
    """Integration tests for complete backup and recovery workflows."""
    
    @pytest.fixture
    def integration_setup(self, temp_dirs):
        """Set up complete system for integration testing."""
        backup_root, data_root, test_data = temp_dirs
        backup_manager = BackupManager(backup_root)
        backup_manager.data_paths = test_data
        recovery_manager = RecoveryManager(backup_manager)
        scheduler = BackupScheduler(backup_manager)
        
        return backup_manager, recovery_manager, scheduler, data_root, test_data
    
    @pytest.mark.asyncio
    async def test_complete_backup_recovery_workflow(self, integration_setup):
        """Test complete backup and recovery workflow."""
        backup_manager, recovery_manager, scheduler, data_root, test_data = integration_setup
        
        # 1. Create initial data
        initial_data = "initial test data"
        test_file = test_data["raw_memory"] / "test.log"
        test_file.write_text(initial_data)
        
        # 2. Create full backup
        full_backup = await backup_manager.create_backup(BackupType.FULL)
        assert full_backup.status == BackupStatus.COMPLETED
        
        # 3. Modify data
        modified_data = "modified test data"
        test_file.write_text(modified_data)
        
        # 4. Create incremental backup
        incremental_backup = await backup_manager.create_backup(BackupType.INCREMENTAL)
        assert incremental_backup.status == BackupStatus.COMPLETED
        
        # 5. Simulate data loss
        shutil.rmtree(test_data["raw_memory"])
        
        # 6. Recover from full backup
        recovery1 = await recovery_manager.recover_from_backup(
            full_backup.backup_id,
            overwrite_existing=True
        )
        assert recovery1.status in [RecoveryStatus.COMPLETED, RecoveryStatus.PARTIAL]
        
        # 7. Verify original data is restored
        assert test_file.exists()
        assert test_file.read_text() == initial_data
        
        # 8. Recover from incremental backup
        recovery2 = await recovery_manager.recover_from_backup(
            incremental_backup.backup_id,
            overwrite_existing=True
        )
        assert recovery2.status in [RecoveryStatus.COMPLETED, RecoveryStatus.PARTIAL]
        
        # 9. Verify modified data is restored
        assert test_file.read_text() == modified_data
    
    @pytest.mark.asyncio
    async def test_disaster_recovery_scenario(self, integration_setup):
        """Test complete disaster recovery scenario."""
        backup_manager, recovery_manager, scheduler, data_root, test_data = integration_setup
        
        # 1. Create comprehensive test data
        for component, path in test_data.items():
            test_file = path / f"{component}_test.txt"
            test_file.write_text(f"Test data for {component}")
        
        # 2. Create backup
        backup = await backup_manager.create_backup(BackupType.FULL)
        assert backup.status == BackupStatus.COMPLETED
        
        # 3. Simulate complete data loss
        for path in test_data.values():
            if path.exists():
                shutil.rmtree(path)
        
        # 4. Auto-recover from most recent backup
        recovery_result = await recovery_manager.auto_recover_corrupted_data()
        assert recovery_result["success"] is True
        
        # 5. Verify all components are restored
        for component, path in test_data.items():
            assert path.exists()
            test_file = path / f"{component}_test.txt"
            assert test_file.exists()
            assert f"Test data for {component}" in test_file.read_text()


# Use the temp_dirs fixture from TestBackupManager for other test classes
@pytest.fixture
def temp_dirs():
    """Create temporary directories for testing."""
    # Create temporary directories
    backup_root = Path(tempfile.mkdtemp())
    data_root = Path(tempfile.mkdtemp())
    
    # Create test data structure
    test_data = {
        "vector_db": data_root / "chroma",
        "structured_memory": data_root / "data",
        "raw_memory": data_root / "logs",
        "config": data_root / "config"
    }
    
    # Create test files
    for name, path in test_data.items():
        path.mkdir(parents=True, exist_ok=True)
        
        if name == "vector_db":
            # Create mock ChromaDB files
            db_path = path / "chroma.sqlite3"
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()
            cursor.execute("CREATE TABLE collections (id INTEGER PRIMARY KEY)")
            cursor.execute("CREATE TABLE embeddings (id INTEGER PRIMARY KEY)")
            conn.commit()
            conn.close()
            (path / "index").mkdir(exist_ok=True)
            (path / "index" / "uuid.txt").write_text("test-uuid")
        elif name == "structured_memory":
            # Create JSON files
            (path / "session_summaries.json").write_text('{"sessions": []}')
            (path / "user_profile.json").write_text('{"name": "test_user"}')
        elif name == "raw_memory":
            # Create log files
            (path / "conversation.log").write_text("test conversation log")
            (path / "system.log").write_text("test system log")
        elif name == "config":
            # Create config files
            (path / "settings.py").write_text("TEST_SETTING = True")
            (path / "alert_rules.json").write_text('{"rules": []}')
    
    yield backup_root, data_root, test_data
    
    # Cleanup
    shutil.rmtree(backup_root, ignore_errors=True)
    shutil.rmtree(data_root, ignore_errors=True)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])