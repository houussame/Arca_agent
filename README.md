ARCA Multi-Agent Compliance System

AI-powered internal compliance automation for analyzing company policies, detecting conflicts, generating reports, and sending automated notifications.

This repository contains four core agents:

Researcher Agent – extracts relevant policy passages

Auditor Agent – flags policy conflicts or compliance risks

Generator Agent – produces a structured compliance report

Notifications Agent – monitors changes and sends alerts automatically

The system is modular, clean, and fully automated.
ARCA_researcher/
│
├── ResearcherAgent/
│   └── outputs/
│       └── researcher_output_chroma.json
│
├── AuditorAgent/
│   └── outputs/
│       └── auditor_output.json
│
├── GeneratorAgent/
│   └── outputs/
│       └── generator_output.json
│
└── ARCA_NotificationsAgent/
    ├── notifications_agent.py
    ├── watcher.py
    ├── user_preferences.json
    ├── run_watcher_silent.vbs
    └── outputs/
        └── notifications_digest.json
1. Researcher Agent

Purpose
Extracts the most relevant internal policy excerpts based on a user query.

Example Output

{
    "query": "What does the company say about password security?",
    "top_5_passages": [
        {
            "file": "data_privacy_1.txt",
            "excerpt": "All employees must protect customer data and never share passwords..."
        },
        {
            "file": "VPN security_2.txt",
            "excerpt": "Passwords must be at least 12 characters long..."
        }
    ]
}

2. Auditor Agent

Purpose
Compares internal policies with the new compliance rule. Flags inconsistencies and assigns severity levels.

Example Output

{
    "policy_id": "password_security_2.txt",
    "severity": "MEDIUM",
    "divergence_summary": "Potential conflict detected",
    "conflicting_policy_excerpt": "Passwords must be at least 12 characters...",
    "new_rule_excerpt": "All passwords must follow strict security guidelines",
    "recommendation": "Review and update internal policy if needed"
}

3. Generator Agent

Purpose
Consolidates the Researcher + Auditor results and generates a clear compliance summary.

Example Output

{
  "regulation_id": "9b5d4fbb5839b376",
  "date_processed": "2025-12-04",
  "total_risks_flagged": 5,
  "risks": [...],
  "recommendation": "Medium-level conflicts detected."
}

4. Notifications Agent

Purpose
Automatically sends compliance alerts to the user when any output file changes.

Key Features

Reads all agent outputs

Builds a clean email summary

Sends via Gmail App Password

Prevents duplicate notifications

Supports silent background execution

Fully automated through Windows Task Scheduler

Configuration (user_preferences.json)
{
  "email": "YOUR_EMAIL@gmail.com",
  "email_password": "xxxx xxxx xxxx xxxx",
  "frequency": "daily",
  "subscribe_internal": true,
  "subscribe_national": true,
  "subscribe_international": true,
  "subscribe_high_risk": true,
  "attach_pdf": false,
  "smtp_host": "smtp.gmail.com",
  "smtp_port": 587
}
5. Automatic Background Monitoring

The watcher monitors:

ARCA_researcher/outputs/


Watched files:

researcher_output_chroma.json

auditor_output.json

generator_output.json

When any of these files change → one consolidated email is sent.

Silent Execution Using VBS

run_watcher_silent.vbs launches the watcher with pythonw.exe so no window is visible.

Task Scheduler

Runs watcher automatically at login.

6. Running Manually
Researcher
python researcher_agent.py

Auditor
python auditor_agent.py

Generator
python generator_agent.py

Notifications (test mode)
python notifications_agent.py --dry-run
python notifications_agent.py --send

Watcher (foreground)
python watcher.py

Watcher (silent)
wscript run_watcher_silent.vbs
7. Automatic Startup Setup

A Windows Task is created:

ARCA_Watcher


To trigger manually:

schtasks /run /tn "ARCA_Watcher"


To check if it's running:

Open Task Manager → Details

Look for: pythonw.exe

8. Gmail App Password Setup

Go to https://myaccount.google.com/security

Enable 2-Step Verification

Return to Security → choose App Passwords

Create password for:
App: Mail
Device: Windows Computer

Copy the 16-character password into user_preferences.json

9. Digest Tracking

notifications_digest.json avoids duplicate email alerts by tracking hashes of the last processed files.

Example:

{
  "generator_digest": "1764944146::3180",
  "researcher_digest": "1765102595::2187"
}

10. Troubleshooting
No emails received

Confirm Gmail app password

Try:

python notifications_agent.py --send

Too many emails

Old watcher running? Stop it.

Digest file prevents duplicates — keep it.

Windows windows appear

Ensure watcher runs via run_watcher_silent.vbs, not python.exe

Scheduled task must call the VBS file, not Python directly.

11. System Overview Diagram
 ┌───────────────┐
 │ Researcher     │
 └──────┬────────┘
        │
 ┌──────▼────────┐
 │ Auditor        │
 └──────┬────────┘
        │
 ┌──────▼────────┐
 │ Generator      │
 └──────┬────────┘
        │
 ┌──────▼────────┐
 │ Notifications  │───► Email Alerts
 └───────────────┘
12. Summary

The ARCA Multi-Agent System is fully automated and professional:

 Extracts internal policies

 Detects compliance risks

 Generates regulation reports

 Sends alerts automatically

 Runs silently in the background

 Designed with modular AI agents

Everything works together for a clean, scalable compliance workflow.
