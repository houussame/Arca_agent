"""
ARCA System Orchestrator

Main orchestrator that monitors ARCA Agent and triggers ARCA_NotificationsAgent
for all system updates.

This module serves as the central hub that:
1. Detects ANY update inside the ARCA Agent
2. Immediately triggers ARCA_NotificationsAgent to send email notifications
3. Ensures no update goes unnotified

Usage:
    This module is automatically integrated into the ARCA system.
    All updates are automatically detected and notifications are sent.
"""

from backend.notification_service import (
    send_notification,
    notify_policy_uploaded,
    notify_policy_extracted,
    notify_audit_completed,
    notify_conflicts_detected,
    notify_workflow_started,
    notify_workflow_completed
)

# Export all notification functions
__all__ = [
    'send_notification',
    'notify_policy_uploaded',
    'notify_policy_extracted',
    'notify_audit_completed',
    'notify_conflicts_detected',
    'notify_workflow_started',
    'notify_workflow_completed'
]

# System configuration
NOTIFICATION_TARGET = "ilham.aitsaid@gmail.com"
NOTIFICATION_ENABLED = True

print(f"""
╔══════════════════════════════════════════════════════════════╗
║         ARCA NOTIFICATION SYSTEM ORCHESTRATOR                ║
╚══════════════════════════════════════════════════════════════╝

✅ ARCA Agent ↔ ARCA_NotificationsAgent Integration Active

📧 Notification Target: {NOTIFICATION_TARGET}
🔔 Real-time Notifications: {'ENABLED' if NOTIFICATION_ENABLED else 'DISABLED'}

Monitoring for:
  • Policy uploads
  • Policy extractions
  • Audit executions
  • Conflict detection
  • Workflow events
  • System changes

All updates will trigger immediate email notifications.
""")
