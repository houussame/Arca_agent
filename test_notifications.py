"""
ARCA Notification Integration Test Suite

Tests the integration between ARCA Agent and ARCA_NotificationsAgent.
"""

import sys
# Force UTF-8 encoding for stdout and stderr
try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
except AttributeError:
    pass

from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from backend.notification_service import send_notification

def test_policy_upload_notification():
    """Test notification for policy upload"""
    print("\n🧪 Test 1: Policy Upload Notification")
    result = send_notification("policy_uploaded", {
        "filename": "test_policy.pdf",
        "size": 12345
    })
    print(f"   Result: {'✅ PASS' if result else '❌ FAIL'}")
    return result

def test_audit_completion_notification():
    """Test notification for audit completion"""
    print("\n🧪 Test 2: Audit Completion Notification")
    result = send_notification("audit_completed", {
        "policy_name": "test_policy.pdf",
        "compliance_score": 85,
        "conflicts": 2,
        "violations": 1,
        "missing_sections": 3
    })
    print(f"   Result: {'✅ PASS' if result else '❌ FAIL'}")
    return result

def test_conflict_detection_notification():
    """Test notification for conflict detection"""
    print("\n🧪 Test 3: Conflict Detection Notification")
    result = send_notification("conflicts_detected", {
        "count": 5,
        "severity": "HIGH",
        "policy_name": "test_policy.pdf"
    })
    print(f"   Result: {'✅ PASS' if result else '❌ FAIL'}")
    return result

def test_workflow_notifications():
    """Test workflow start and completion notifications"""
    print("\n🧪 Test 4: Workflow Notifications")
    
    # Start notification
    result1 = send_notification("workflow_started", {
        "workflow": "Test Workflow"
    })
    print(f"   Start: {'✅ PASS' if result1 else '❌ FAIL'}")
    
    # Completion notification
    result2 = send_notification("workflow_completed", {
        "workflow": "Test Workflow",
        "duration": "45s"
    })
    print(f"   Complete: {'✅ PASS' if result2 else '❌ FAIL'}")
    
    return result1 and result2

def run_all_tests():
    """Run all notification tests"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║     ARCA NOTIFICATION INTEGRATION TEST SUITE                 ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    tests = [
        test_policy_upload_notification,
        test_audit_completion_notification,
        test_conflict_detection_notification,
        test_workflow_notifications
    ]
    
    results = []
    for test in tests:
        try:
            results.append(test())
        except Exception as e:
            print(f"   ❌ ERROR: {str(e)}")
            results.append(False)
    
    print("\n" + "="*60)
    print(f"📊 Test Results: {sum(results)}/{len(results)} passed")
    print("="*60)
    
    if all(results):
        print("\n✅ All tests passed! Notification integration is working correctly.")
        print(f"📧 Check inbox: ilham.aitsaid@gmail.com")
    else:
        print("\n⚠️ Some tests failed. Check the error messages above.")
    
    return all(results)

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
