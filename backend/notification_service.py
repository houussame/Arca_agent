"""
ARCA Notification Service

Centralized service to trigger ARCA_NotificationsAgent for all system updates.
Sends immediate email notifications to ilham.aitsaid@gmail.com.

Usage:
    from notification_service import send_notification
    send_notification("policy_uploaded", {"filename": "policy.pdf"})
"""

import json
import subprocess
import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

# Force UTF-8 encoding for stdout and stderr to handle emojis
try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
except AttributeError:
    pass

# Configure logging with UTF-8 handling
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
logging.getLogger().handlers = [] # Clear existing handlers
logging.getLogger().addHandler(handler)
logging.getLogger().setLevel(logging.INFO)

logger = logging.getLogger(__name__)

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
NOTIFICATIONS_AGENT_DIR = BASE_DIR / "ARCA_NotificationsAgent"
NOTIFICATIONS_SCRIPT = NOTIFICATIONS_AGENT_DIR / "notifications_agent.py"
USER_PREFS_PATH = NOTIFICATIONS_AGENT_DIR / "user_preferences.json"

# Email configuration
TARGET_EMAIL = "assiachebli34@gmail.com"


def format_notification_payload(update_type: str, data: Dict[str, Any]) -> Dict[str, str]:
    """
    Format notification payload based on update type.
    
    Args:
        update_type: Type of update (e.g., "policy_uploaded", "audit_completed")
        data: Update-specific data
    
    Returns:
        Dictionary with 'to', 'subject', and 'message' keys
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Define notification templates
    templates = {
        "policy_uploaded": {
            "subject": "📄 New Policy Uploaded - ARCA",
            "message": f"A new policy has been uploaded to ARCA.\n\n"
                      f"Filename: {data.get('filename', 'Unknown')}\n"
                      f"Size: {data.get('size', 'Unknown')} bytes\n"
                      f"Timestamp: {timestamp}\n\n"
                      f"The policy is now available for analysis."
        },
        "policy_extracted": {
            "subject": "📝 Policy Extraction Completed - ARCA",
            "message": f"Policy text extraction has been completed.\n\n"
                      f"Policy: {data.get('filename', 'Unknown')}\n"
                      f"Extracted Text Length: {data.get('text_length', 0)} characters\n"
                      f"Timestamp: {timestamp}\n\n"
                      f"The policy is ready for audit."
        },
        "audit_completed": {
            "subject": "✅ Audit Execution Completed - ARCA",
            "message": f"A compliance audit has been completed.\n\n"
                      f"Policy: {data.get('policy_name', 'Unknown')}\n"
                      f"Compliance Score: {data.get('compliance_score', 'N/A')}%\n"
                      f"Conflicts Detected: {data.get('conflicts', 0)}\n"
                      f"Violations: {data.get('violations', 0)}\n"
                      f"Missing Sections: {data.get('missing_sections', 0)}\n"
                      f"Timestamp: {timestamp}\n\n"
                      f"Review the audit report for details."
        },
        "conflicts_detected": {
            "subject": "⚠️ New Conflicts Detected - ARCA",
            "message": f"ARCA has detected policy conflicts.\n\n"
                      f"Number of Conflicts: {data.get('count', 0)}\n"
                      f"Severity: {data.get('severity', 'Unknown')}\n"
                      f"Policy: {data.get('policy_name', 'Unknown')}\n"
                      f"Timestamp: {timestamp}\n\n"
                      f"Immediate attention required."
        },
        "conflicts_resolved": {
            "subject": "✅ Conflicts Resolved - ARCA",
            "message": f"Policy conflicts have been resolved.\n\n"
                      f"Resolved Conflicts: {data.get('count', 0)}\n"
                      f"Policy: {data.get('policy_name', 'Unknown')}\n"
                      f"Timestamp: {timestamp}\n\n"
                      f"System is now in compliance."
        },
        "analysis_updated": {
            "subject": "🔄 Last Analysis Timestamp Updated - ARCA",
            "message": f"The last analysis timestamp has been updated.\n\n"
                      f"Previous: {data.get('previous_timestamp', 'Unknown')}\n"
                      f"Current: {data.get('current_timestamp', timestamp)}\n"
                      f"Timestamp: {timestamp}\n\n"
                      f"System analysis is up to date."
        },
        "workflow_started": {
            "subject": "🚀 ARCA Workflow Started",
            "message": f"ARCA agent workflow has been initiated.\n\n"
                      f"Workflow: {data.get('workflow', 'Policy Analysis')}\n"
                      f"Timestamp: {timestamp}\n\n"
                      f"Processing in progress..."
        },
        "workflow_completed": {
            "subject": "✅ ARCA Workflow Completed",
            "message": f"ARCA agent workflow has completed successfully.\n\n"
                      f"Workflow: {data.get('workflow', 'Policy Analysis')}\n"
                      f"Duration: {data.get('duration', 'Unknown')}\n"
                      f"Timestamp: {timestamp}\n\n"
                      f"All tasks completed successfully."
        },
        "researcher_completed": {
            "subject": "📊 Research Analysis Completed - ARCA",
            "message": f"Researcher Agent has completed document analysis.\n\n"
                      f"Documents Analyzed: {data.get('document_count', 0)}\n"
                      f"Timestamp: {timestamp}\n\n"
                      f"Data is ready for audit."
        },
        "generator_completed": {
            "subject": "📋 Final Report Generated - ARCA",
            "message": f"Generator Agent has created the final report.\n\n"
                      f"Report Path: {data.get('report_path', 'Unknown')}\n"
                      f"Timestamp: {timestamp}\n\n"
                      f"Report is ready for review."
        },
        "error": {
            "subject": "❌ ARCA System Error",
            "message": f"An error occurred in the ARCA system.\n\n"
                      f"Error: {data.get('error', 'Unknown error')}\n"
                      f"Component: {data.get('component', 'Unknown')}\n"
                      f"Timestamp: {timestamp}\n\n"
                      f"Please check system logs."
        }
    }
    
    # Get template or use generic
    template = templates.get(update_type)
    
    # Generic UI handler
    if not template and update_type.startswith("ui_"):
        template = {
            "subject": f"🔔 UI Update Detected - {update_type}",
            "message": f"User interaction detected in ARCA UI.\n\n"
                      f"Event: {update_type}\n"
                      f"Details: {data.get('details', 'No details provided')}\n"
                      f"Timestamp: {timestamp}"
        }
    
    # Fallback to generic if still no template
    if not template:
        template = {
            "subject": f"🔔 ARCA System Update - {update_type}",
            "message": f"ARCA system update detected.\n\n"
                      f"Update Type: {update_type}\n"
                      f"Details: {json.dumps(data, indent=2)}\n"
                      f"Timestamp: {timestamp}"
        }
    
    return {
        "to": TARGET_EMAIL,
        "subject": template["subject"],
        "message": template["message"]
    }


def trigger_notification_agent(payload: Dict[str, str]) -> bool:
    """
    Trigger ARCA_NotificationsAgent to send email.
    
    Args:
        payload: Notification payload with 'to', 'subject', 'message'
    
    Returns:
        True if notification was triggered successfully, False otherwise
    """
    try:
        # Create temporary notification file
        temp_notification = NOTIFICATIONS_AGENT_DIR / "outputs" / "temp_notification.json"
        temp_notification.parent.mkdir(parents=True, exist_ok=True)
        
        with open(temp_notification, 'w', encoding='utf-8') as f:
            json.dump({
                "notification": payload,
                "timestamp": datetime.now().isoformat()
            }, f, indent=2)
        
        # Execute notification agent with --direct flag for immediate sending
        result = subprocess.run(
            ["python", str(NOTIFICATIONS_SCRIPT), "--direct"],
            cwd=str(NOTIFICATIONS_AGENT_DIR),
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            logger.info(f"✅ Notification sent: {payload['subject']}")
            return True
        else:
            logger.error(f"❌ Notification failed: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        logger.error("❌ Notification agent timeout")
        return False
    except Exception as e:
        logger.error(f"❌ Notification error: {str(e)}")
        return False


def send_notification(update_type: str, data: Optional[Dict[str, Any]] = None) -> bool:
    """
    Main entry point to send notification.
    
    Args:
        update_type: Type of update (e.g., "policy_uploaded", "audit_completed")
        data: Optional update-specific data
    
    Returns:
        True if notification was sent successfully, False otherwise
    
    Example:
        send_notification("policy_uploaded", {"filename": "policy.pdf", "size": 12345})
    """
    if data is None:
        data = {}
    
    try:
        # Format payload
        payload = format_notification_payload(update_type, data)
        
        logger.info(f"📧 Triggering notification: {update_type}")
        logger.info(f"   To: {payload['to']}")
        logger.info(f"   Subject: {payload['subject']}")
        
        # Trigger notification agent
        success = trigger_notification_agent(payload)
        
        if success:
            logger.info("✅ Notification triggered and sent.")
        else:
            logger.warning("⚠️ Notification triggered but may not have been sent.")
        
        return success
        
    except Exception as e:
        logger.error(f"❌ Failed to send notification: {str(e)}")
        return False


# Convenience functions for common notifications
def notify_policy_uploaded(filename: str, size: int):
    """Notify when a new policy is uploaded"""
    return send_notification("policy_uploaded", {"filename": filename, "size": size})


def notify_policy_extracted(filename: str, text_length: int):
    """Notify when policy extraction is completed"""
    return send_notification("policy_extracted", {"filename": filename, "text_length": text_length})


def notify_audit_completed(policy_name: str, compliance_score: int, conflicts: int, violations: int, missing_sections: int):
    """Notify when audit is completed"""
    return send_notification("audit_completed", {
        "policy_name": policy_name,
        "compliance_score": compliance_score,
        "conflicts": conflicts,
        "violations": violations,
        "missing_sections": missing_sections
    })


def notify_conflicts_detected(count: int, severity: str, policy_name: str):
    """Notify when conflicts are detected"""
    return send_notification("conflicts_detected", {
        "count": count,
        "severity": severity,
        "policy_name": policy_name
    })


def notify_workflow_started(workflow: str = "Policy Analysis"):
    """Notify when workflow starts"""
    return send_notification("workflow_started", {"workflow": workflow})


def notify_workflow_completed(workflow: str = "Policy Analysis", duration: str = "Unknown"):
    """Notify when workflow completes"""
    return send_notification("workflow_completed", {"workflow": workflow, "duration": duration})
