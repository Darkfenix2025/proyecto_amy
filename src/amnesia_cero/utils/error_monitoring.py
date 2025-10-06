"""
Error monitoring and alerting system for the Amnesia Cero system.
Provides real-time monitoring, metrics collection, and alerting capabilities.
"""

import asyncio
import smtplib
from datetime import datetime, timezone, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import json
from pathlib import Path

from amnesia_cero.utils.logging import get_logger
from amnesia_cero.utils.error_handler import ErrorSeverity, ErrorRecord
from amnesia_cero.config.settings import get_settings

logger = get_logger("error_monitoring")


class AlertChannel(Enum):
    """Available alert channels."""
    LOG = "log"
    EMAIL = "email"
    WEBHOOK = "webhook"
    FILE = "file"


@dataclass
class AlertRule:
    """Configuration for an alert rule."""
    name: str
    condition: str  # e.g., "error_rate > 0.1"
    severity: ErrorSeverity
    channels: List[AlertChannel]
    cooldown_minutes: int = 15
    enabled: bool = True
    last_triggered: Optional[datetime] = None


@dataclass
class Alert:
    """An alert instance."""
    rule_name: str
    message: str
    severity: ErrorSeverity
    timestamp: datetime
    data: Dict[str, Any] = field(default_factory=dict)
    acknowledged: bool = False


class MetricsCollector:
    """Collects and maintains system metrics for monitoring."""
    
    def __init__(self):
        self.metrics = {
            "error_counts": {},
            "error_rates": {},
            "component_health": {},
            "response_times": {},
            "system_resources": {}
        }
        self.metric_history = []
        self.max_history_size = 1000
    
    def update_error_metrics(self, error_record: ErrorRecord):
        """Update error-related metrics."""
        component = error_record.component
        error_type = error_record.error_type
        
        # Update error counts
        key = f"{component}.{error_type}"
        self.metrics["error_counts"][key] = (
            self.metrics["error_counts"].get(key, 0) + 1
        )
        
        # Update component health
        if component not in self.metrics["component_health"]:
            self.metrics["component_health"][component] = {
                "status": "healthy",
                "error_count": 0,
                "last_error": None
            }
        
        health = self.metrics["component_health"][component]
        health["error_count"] += 1
        health["last_error"] = error_record.timestamp
        
        # Update status based on error severity
        if error_record.severity == ErrorSeverity.CRITICAL:
            health["status"] = "critical"
        elif error_record.severity == ErrorSeverity.HIGH and health["status"] != "critical":
            health["status"] = "degraded"
        elif health["status"] == "healthy":
            health["status"] = "warning"
    
    def update_response_time(self, component: str, operation: str, response_time: float):
        """Update response time metrics."""
        key = f"{component}.{operation}"
        if key not in self.metrics["response_times"]:
            self.metrics["response_times"][key] = {
                "count": 0,
                "total_time": 0,
                "average": 0,
                "max": 0,
                "min": float('inf')
            }
        
        rt_metrics = self.metrics["response_times"][key]
        rt_metrics["count"] += 1
        rt_metrics["total_time"] += response_time
        rt_metrics["average"] = rt_metrics["total_time"] / rt_metrics["count"]
        rt_metrics["max"] = max(rt_metrics["max"], response_time)
        rt_metrics["min"] = min(rt_metrics["min"], response_time)
    
    def calculate_error_rate(self, component: str, time_window_minutes: int = 60) -> float:
        """Calculate error rate for a component within a time window."""
        # This is a simplified calculation
        # In practice, you'd need to track operations and errors separately
        if component not in self.metrics["component_health"]:
            return 0.0
        
        error_count = self.metrics["component_health"][component]["error_count"]
        # Assume 100 operations per hour as baseline (this should be tracked separately)
        total_operations = 100
        
        return min(error_count / total_operations, 1.0)
    
    def get_metrics_snapshot(self) -> Dict[str, Any]:
        """Get a snapshot of current metrics."""
        snapshot = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "metrics": self.metrics.copy()
        }
        
        # Add calculated metrics
        snapshot["calculated"] = {
            "total_errors": sum(self.metrics["error_counts"].values()),
            "components_with_errors": len(self.metrics["component_health"]),
            "critical_components": len([
                c for c, h in self.metrics["component_health"].items()
                if h["status"] == "critical"
            ])
        }
        
        return snapshot
    
    def store_metrics_history(self):
        """Store current metrics in history."""
        snapshot = self.get_metrics_snapshot()
        self.metric_history.append(snapshot)
        
        # Maintain history size
        if len(self.metric_history) > self.max_history_size:
            self.metric_history = self.metric_history[-self.max_history_size:]


class AlertManager:
    """Manages alert rules and notifications."""
    
    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path or Path("config/alert_rules.json")
        self.alert_rules: Dict[str, AlertRule] = {}
        self.active_alerts: List[Alert] = []
        self.alert_history: List[Alert] = []
        self.max_alert_history = 1000
        
        # Alert channels
        self.alert_channels = {
            AlertChannel.LOG: self._send_log_alert,
            AlertChannel.EMAIL: self._send_email_alert,
            AlertChannel.WEBHOOK: self._send_webhook_alert,
            AlertChannel.FILE: self._send_file_alert
        }
        
        self._load_alert_rules()
    
    def _load_alert_rules(self):
        """Load alert rules from configuration."""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r') as f:
                    rules_data = json.load(f)
                    for rule_data in rules_data:
                        rule = AlertRule(**rule_data)
                        self.alert_rules[rule.name] = rule
                logger.info(f"Loaded {len(self.alert_rules)} alert rules")
            else:
                self._create_default_alert_rules()
        except Exception as e:
            logger.error(f"Failed to load alert rules: {e}")
            self._create_default_alert_rules()
    
    def _create_default_alert_rules(self):
        """Create default alert rules."""
        default_rules = [
            AlertRule(
                name="high_error_rate",
                condition="error_rate > 0.1",
                severity=ErrorSeverity.HIGH,
                channels=[AlertChannel.LOG, AlertChannel.EMAIL],
                cooldown_minutes=15
            ),
            AlertRule(
                name="critical_error_threshold",
                condition="critical_errors >= 5",
                severity=ErrorSeverity.CRITICAL,
                channels=[AlertChannel.LOG, AlertChannel.EMAIL, AlertChannel.WEBHOOK],
                cooldown_minutes=5
            ),
            AlertRule(
                name="component_failure",
                condition="component_status == 'critical'",
                severity=ErrorSeverity.CRITICAL,
                channels=[AlertChannel.LOG, AlertChannel.EMAIL],
                cooldown_minutes=10
            ),
            AlertRule(
                name="slow_response_time",
                condition="average_response_time > 30",
                severity=ErrorSeverity.MEDIUM,
                channels=[AlertChannel.LOG],
                cooldown_minutes=30
            )
        ]
        
        for rule in default_rules:
            self.alert_rules[rule.name] = rule
        
        self._save_alert_rules()
    
    def _save_alert_rules(self):
        """Save alert rules to configuration file."""
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            rules_data = []
            for rule in self.alert_rules.values():
                rule_dict = {
                    "name": rule.name,
                    "condition": rule.condition,
                    "severity": rule.severity.value,
                    "channels": [c.value for c in rule.channels],
                    "cooldown_minutes": rule.cooldown_minutes,
                    "enabled": rule.enabled
                }
                rules_data.append(rule_dict)
            
            with open(self.config_path, 'w') as f:
                json.dump(rules_data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save alert rules: {e}")
    
    async def check_alert_conditions(self, metrics: Dict[str, Any]):
        """Check all alert conditions against current metrics."""
        for rule in self.alert_rules.values():
            if not rule.enabled:
                continue
            
            # Check cooldown
            if (rule.last_triggered and 
                datetime.now(timezone.utc) - rule.last_triggered < 
                timedelta(minutes=rule.cooldown_minutes)):
                continue
            
            # Evaluate condition
            if await self._evaluate_condition(rule.condition, metrics):
                await self._trigger_alert(rule, metrics)
    
    async def _evaluate_condition(self, condition: str, metrics: Dict[str, Any]) -> bool:
        """Evaluate an alert condition against metrics."""
        try:
            # This is a simplified condition evaluator
            # In practice, you'd want a more robust expression parser
            
            if "error_rate >" in condition:
                threshold = float(condition.split(">")[1].strip())
                # Calculate overall error rate
                total_errors = metrics.get("calculated", {}).get("total_errors", 0)
                error_rate = min(total_errors / 100, 1.0)  # Simplified calculation
                return error_rate > threshold
            
            elif "critical_errors >=" in condition:
                threshold = int(condition.split(">=")[1].strip())
                critical_count = 0
                for component_health in metrics.get("component_health", {}).values():
                    if component_health.get("status") == "critical":
                        critical_count += 1
                return critical_count >= threshold
            
            elif "component_status ==" in condition:
                status = condition.split("==")[1].strip().strip("'\"")
                for component_health in metrics.get("component_health", {}).values():
                    if component_health.get("status") == status:
                        return True
                return False
            
            elif "average_response_time >" in condition:
                threshold = float(condition.split(">")[1].strip())
                response_times = metrics.get("response_times", {})
                for rt_data in response_times.values():
                    if rt_data.get("average", 0) > threshold:
                        return True
                return False
            
            return False
        except Exception as e:
            logger.error(f"Failed to evaluate condition '{condition}': {e}")
            return False
    
    async def _trigger_alert(self, rule: AlertRule, metrics: Dict[str, Any]):
        """Trigger an alert."""
        alert = Alert(
            rule_name=rule.name,
            message=f"Alert triggered: {rule.condition}",
            severity=rule.severity,
            timestamp=datetime.now(timezone.utc),
            data=metrics
        )
        
        self.active_alerts.append(alert)
        self.alert_history.append(alert)
        
        # Maintain history size
        if len(self.alert_history) > self.max_alert_history:
            self.alert_history = self.alert_history[-self.max_alert_history:]
        
        # Update rule last triggered time
        rule.last_triggered = alert.timestamp
        
        # Send notifications
        for channel in rule.channels:
            try:
                await self.alert_channels[channel](alert)
            except Exception as e:
                logger.error(f"Failed to send alert via {channel}: {e}")
        
        logger.warning(f"Alert triggered: {alert.rule_name} - {alert.message}")
    
    async def _send_log_alert(self, alert: Alert):
        """Send alert to log."""
        log_message = f"ALERT [{alert.severity.value.upper()}] {alert.rule_name}: {alert.message}"
        if alert.severity == ErrorSeverity.CRITICAL:
            logger.critical(log_message)
        elif alert.severity == ErrorSeverity.HIGH:
            logger.error(log_message)
        else:
            logger.warning(log_message)
    
    async def _send_email_alert(self, alert: Alert):
        """Send alert via email."""
        try:
            settings = get_settings()
            if not hasattr(settings, 'email_config') or not settings.email_config:
                logger.warning("Email configuration not found, skipping email alert")
                return
            
            # This is a placeholder - implement actual email sending
            logger.info(f"Would send email alert: {alert.message}")
        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")
    
    async def _send_webhook_alert(self, alert: Alert):
        """Send alert via webhook."""
        try:
            # This is a placeholder - implement actual webhook sending
            logger.info(f"Would send webhook alert: {alert.message}")
        except Exception as e:
            logger.error(f"Failed to send webhook alert: {e}")
    
    async def _send_file_alert(self, alert: Alert):
        """Send alert to file."""
        try:
            alert_file = Path("logs/alerts.json")
            alert_file.parent.mkdir(parents=True, exist_ok=True)
            
            alert_data = {
                "rule_name": alert.rule_name,
                "message": alert.message,
                "severity": alert.severity.value,
                "timestamp": alert.timestamp.isoformat(),
                "data": alert.data
            }
            
            # Append to alerts file
            alerts = []
            if alert_file.exists():
                with open(alert_file, 'r') as f:
                    alerts = json.load(f)
            
            alerts.append(alert_data)
            
            # Keep only last 100 alerts
            alerts = alerts[-100:]
            
            with open(alert_file, 'w') as f:
                json.dump(alerts, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to send file alert: {e}")
    
    def acknowledge_alert(self, alert_index: int) -> bool:
        """Acknowledge an active alert."""
        try:
            if 0 <= alert_index < len(self.active_alerts):
                self.active_alerts[alert_index].acknowledged = True
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to acknowledge alert: {e}")
            return False
    
    def clear_acknowledged_alerts(self):
        """Clear acknowledged alerts from active list."""
        self.active_alerts = [
            alert for alert in self.active_alerts 
            if not alert.acknowledged
        ]
    
    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """Get list of active alerts."""
        return [
            {
                "rule_name": alert.rule_name,
                "message": alert.message,
                "severity": alert.severity.value,
                "timestamp": alert.timestamp.isoformat(),
                "acknowledged": alert.acknowledged
            }
            for alert in self.active_alerts
        ]


class ErrorMonitor:
    """Main error monitoring system that coordinates metrics and alerts."""
    
    def __init__(self):
        self.metrics_collector = MetricsCollector()
        self.alert_manager = AlertManager()
        self.monitoring_active = False
        self.monitoring_interval = 60  # seconds
        self._monitoring_task = None
    
    async def start_monitoring(self):
        """Start the monitoring system."""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self._monitoring_task = asyncio.create_task(self._monitoring_loop())
        logger.info("Error monitoring started")
    
    async def stop_monitoring(self):
        """Stop the monitoring system."""
        self.monitoring_active = False
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass
        logger.info("Error monitoring stopped")
    
    async def _monitoring_loop(self):
        """Main monitoring loop."""
        while self.monitoring_active:
            try:
                # Collect current metrics
                metrics = self.metrics_collector.get_metrics_snapshot()
                
                # Store metrics history
                self.metrics_collector.store_metrics_history()
                
                # Check alert conditions
                await self.alert_manager.check_alert_conditions(metrics["metrics"])
                
                # Clear acknowledged alerts
                self.alert_manager.clear_acknowledged_alerts()
                
                # Wait for next iteration
                await asyncio.sleep(self.monitoring_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(self.monitoring_interval)
    
    def record_error(self, error_record: ErrorRecord):
        """Record an error for monitoring."""
        self.metrics_collector.update_error_metrics(error_record)
    
    def record_response_time(self, component: str, operation: str, response_time: float):
        """Record a response time for monitoring."""
        self.metrics_collector.update_response_time(component, operation, response_time)
    
    def get_monitoring_status(self) -> Dict[str, Any]:
        """Get current monitoring status."""
        return {
            "monitoring_active": self.monitoring_active,
            "monitoring_interval": self.monitoring_interval,
            "metrics": self.metrics_collector.get_metrics_snapshot(),
            "active_alerts": self.alert_manager.get_active_alerts(),
            "alert_rules_count": len(self.alert_manager.alert_rules)
        }


# Global error monitor instance
error_monitor = ErrorMonitor()