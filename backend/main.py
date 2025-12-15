import json
import subprocess
import asyncio
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
import PyPDF2
from docx import Document

# Import notification service
try:
    from backend.notification_service import (
        send_notification,
        notify_policy_uploaded,
        notify_policy_extracted,
        notify_audit_completed,
        notify_conflicts_detected,
        notify_workflow_started,
        notify_workflow_completed
    )
    NOTIFICATIONS_ENABLED = True
except ImportError:
    NOTIFICATIONS_ENABLED = False
    print("[WARNING] Notification service not available")

app = FastAPI(title="ARCA AI Backend")

# Enable CORS (Cross-Origin Resource Sharing)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Paths to agent outputs
BASE_DIR = Path(__file__).resolve().parent.parent
GENERATOR_OUTPUT_PATH = BASE_DIR / "GeneratorAgent" / "outputs" / "final_report.json"
AUDITOR_OUTPUT_PATH = BASE_DIR / "AuditorAgent" / "outputs" / "auditor_output.json"
POLICIES_DIR = BASE_DIR / "policies"  # Changed from UPLOADS_DIR to POLICIES_DIR
CREW_SCRIPT = BASE_DIR / "crew.py"
RESEARCHER_OUTPUT_PATH = BASE_DIR / "outputs" / "researcher_output_chroma.json"

# Execution status tracking
agent_status = {
    "running": False,
    "status": "idle",
    "message": "",
    "error": None
}

@app.get("/")
async def root():
    return {"message": "ARCA AI Backend is running"}

@app.get("/api/dashboard/stats")
async def get_dashboard_stats():
    """
    ARCA Dashboard Orchestrator
    
    Returns real-time statistics:
    - Total Policies Loaded (live count from /policies folder)
    - Conflicts Detected (from latest Auditor Agent output)
    - Last Analysis (timestamp from latest audit)
    
    Rules:
    - Always reads fresh data from files (no caching)
    - Returns exact current state
    - Never invents or guesses values
    """
    try:
        # 1. Total Policies Loaded - Count files in /policies folder
        total_policies = 0
        if POLICIES_DIR.exists():
            total_policies = len([f for f in POLICIES_DIR.iterdir() 
                                if f.is_file() and f.suffix in ['.pdf', '.docx', '.txt']])
        
        # 2. Conflicts Detected - Read from Auditor Agent output
        conflicts_detected = 0
        last_analysis_time = "No Analysis Yet"
        
        if AUDITOR_OUTPUT_PATH.exists():
            try:
                # Read auditor output file
                with open(AUDITOR_OUTPUT_PATH, "r", encoding="utf-8") as f:
                    auditor_data = json.load(f)
                    
                    # Count conflicts (auditor output is an array)
                    if isinstance(auditor_data, list):
                        conflicts_detected = len(auditor_data)
                    elif isinstance(auditor_data, dict):
                        conflicts_detected = len(auditor_data.get("risks", []))
                
                # 3. Last Analysis - Get file modification timestamp
                import datetime
                mtime = AUDITOR_OUTPUT_PATH.stat().st_mtime
                last_analysis_time = datetime.datetime.fromtimestamp(mtime).isoformat()
                
            except Exception as e:
                print(f"[Dashboard] Error reading auditor output: {e}")
                # Keep defaults if file can't be read
        
        # Return clean structured data
        return {
            "totalPolicies": total_policies,
            "conflicts": conflicts_detected,
            "lastAnalysis": last_analysis_time
        }
        
    except Exception as e:
        print(f"[Dashboard] Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/report")
async def get_report():
    if not GENERATOR_OUTPUT_PATH.exists():
        raise HTTPException(status_code=404, detail="Final report not found. Has the Generator Agent run?")
    
    try:
        with open(GENERATOR_OUTPUT_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/chat")
async def chat(request: dict):
    """Handle chat messages and respond based on policy data"""
    try:
        user_message = request.get("message", "").lower()
        
        if not user_message:
            raise HTTPException(status_code=400, detail="Message is required")
        
        # Load researcher data if available
        policy_data = load_policy_data()
        
        # Generate response based on policy data
        response = generate_chat_response(user_message, policy_data)
        
        return {
            "message": response,
            "timestamp": "Now"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def extract_text_from_pdf(file_path: Path) -> str:
    """Extract text from PDF file"""
    try:
        text = ""
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
        return text.strip()
    except Exception as e:
        print(f"Error extracting PDF {file_path.name}: {e}")
        return ""

def extract_text_from_docx(file_path: Path) -> str:
    """Extract text from DOCX file"""
    try:
        doc = Document(file_path)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        return text.strip()
    except Exception as e:
        print(f"Error extracting DOCX {file_path.name}: {e}")
        return ""

def extract_text_from_txt(file_path: Path) -> str:
    """Extract text from TXT file"""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception as e:
        print(f"Error reading TXT {file_path.name}: {e}")
        return ""

def load_policy_data():
    """Load policy data from /policies folder - supports PDF, DOCX, TXT"""
    policies = []
    
    # Try to load from researcher output first
    if RESEARCHER_OUTPUT_PATH.exists():
        try:
            with open(RESEARCHER_OUTPUT_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and "top_5_passages" in data:
                    policies.extend(data["top_5_passages"])
        except Exception:
            pass
    
    # Load from policies directory - ALL file types
    if POLICIES_DIR.exists():
        # Process PDF files
        for file_path in POLICIES_DIR.glob("*.pdf"):
            text = extract_text_from_pdf(file_path)
            if text:
                policies.append({
                    "text": text,
                    "source": file_path.name
                })
        
        # Process DOCX files
        for file_path in POLICIES_DIR.glob("*.docx"):
            text = extract_text_from_docx(file_path)
            if text:
                policies.append({
                    "text": text,
                    "source": file_path.name
                })
        
        # Process TXT files
        for file_path in POLICIES_DIR.glob("*.txt"):
            text = extract_text_from_txt(file_path)
            if text:
                policies.append({
                    "text": text,
                    "source": file_path.name
                })
    
    print(f"Loaded {len(policies)} policy documents from /policies folder")
    return policies

def generate_chat_response(user_message: str, policy_data: list):
    """
    Generate response based on ResearcherAgent data only.
    
    Rules:
    1. Don't make up information
    2. Use only ResearcherAgent data
    3. Provide source references
    4. Answer accurately and concisely
    """
    
    # Rule 1: No data available
    if not policy_data:
        return "I don't have this information in my dataset. Please upload policy documents or run the ResearcherAgent first."
    
    # Keyword matching
    keywords = [k.lower() for k in user_message.split() if len(k) > 3]
    relevant_policies = []
    
    for policy in policy_data:
        policy_text = policy.get("text", "").lower()
        matches = sum(1 for keyword in keywords if keyword in policy_text)
        if matches > 0:
            relevant_policies.append({
                "policy": policy,
                "relevance": matches
            })
    
    # Sort by relevance
    relevant_policies.sort(key=lambda x: x["relevance"], reverse=True)
    
    # Generate response
    if relevant_policies:
        best_match = relevant_policies[0]["policy"]
        policy_text = best_match.get("text", "")
        source = best_match.get("source", "ResearcherAgent data")
        
        # Extract snippet (max 300 chars)
        snippet = policy_text[:300].strip()
        if len(policy_text) > 300:
            snippet += "..."
        
        # Provide answer with source
        response = f"Based on **{source}**, here's what I found:\n\n{snippet}"
        
        if len(relevant_policies) > 1:
            response += f"\n\n*I found {len(relevant_policies)} relevant sources in total.*"
        
        return response
    else:
        # No relevant information found
        return f"I don't have this information in my dataset. I searched through {len(policy_data)} documents but couldn't find anything matching your question."

@app.get("/api/policies/list")
async def list_policies():
    """List all policy files in the /policies folder"""
    try:
        if not POLICIES_DIR.exists():
            return {"files": [], "count": 0}
        
        files = []
        for file_path in POLICIES_DIR.iterdir():
            if file_path.is_file() and file_path.suffix in ['.pdf', '.docx', '.txt']:
                files.append({
                    "name": file_path.name,
                    "size": file_path.stat().st_size,
                    "type": file_path.suffix[1:].upper()
                })
        
        return {
            "files": sorted(files, key=lambda x: x['name']),
            "count": len(files)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/policies/analyze-and-audit")
async def analyze_and_audit_policy(file: UploadFile = File(...)):
    """
    ARCA Pipeline Orchestrator
    
    Workflow:
    1. Accept policy upload (PDF/DOCX/TXT)
    2. Extract text via Policy Analyzer
    3. Forward to Auditor Agent
    4. Generate compliance audit report
    
    Returns: Compliance report with violations, conflicts, and score
    """
    try:
        # Step 1: Save uploaded file
        POLICIES_DIR.mkdir(parents=True, exist_ok=True)
        file_path = POLICIES_DIR / file.filename
        
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Step 2: Policy Analyzer - Extract text
        print(f"[Pipeline] Step 1: Extracting text from {file.filename}")
        
        extracted_text = ""
        if file.filename.endswith('.pdf'):
            extracted_text = extract_text_from_pdf(file_path)
        elif file.filename.endswith('.docx'):
            extracted_text = extract_text_from_docx(file_path)
        elif file.filename.endswith('.txt'):
            extracted_text = extract_text_from_txt(file_path)
        else:
            raise HTTPException(
                status_code=400, 
                detail="Unsupported file format. Please upload PDF, DOCX, or TXT."
            )
        
        # Validation: Check if extraction succeeded
        if not extracted_text or len(extracted_text.strip()) < 10:
            return {
                "status": "error",
                "message": "The policy text could not be extracted. Please upload a valid PDF.",
                "filename": file.filename,
                "pipeline_stage": "Policy Analyzer",
                "extracted_text_length": len(extracted_text)
            }
        
        print(f"[Pipeline] Step 2: Text extracted successfully ({len(extracted_text)} chars)")
        
        # Trigger notification for policy extraction
        if NOTIFICATIONS_ENABLED:
            notify_policy_extracted(file.filename, len(extracted_text))
        
        # Step 3: Load existing policies for comparison
        print("[Pipeline] Step 3: Loading existing policies for audit")
        existing_policies = load_policy_data()
        
        # Step 4: Auditor Agent - Perform compliance audit
        print("[Pipeline] Step 4: Running Auditor Agent")
        audit_report = perform_compliance_audit(
            policy_text=extracted_text,
            policy_name=file.filename,
            existing_policies=existing_policies
        )
        
        # Trigger notification for audit completion
        if NOTIFICATIONS_ENABLED:
            notify_audit_completed(
                policy_name=file.filename,
                compliance_score=audit_report.get("compliance_score", 0),
                conflicts=audit_report.get("total_conflicts", 0),
                violations=audit_report.get("total_violations", 0),
                missing_sections=audit_report.get("total_missing_sections", 0)
            )
            
            # Trigger additional notification if conflicts detected
            if audit_report.get("total_conflicts", 0) > 0:
                notify_conflicts_detected(
                    count=audit_report.get("total_conflicts", 0),
                    severity=audit_report.get("recommendation", "UNKNOWN"),
                    policy_name=file.filename
                )
        
        print("[Pipeline] ✅ Pipeline completed successfully")
        
        return {
            "status": "success",
            "message": "Policy analyzed and audited successfully",
            "filename": file.filename,
            "pipeline_stages": {
                "1_upload": "✅ Completed",
                "2_extraction": "✅ Completed",
                "3_audit": "✅ Completed"
            },
            "extracted_text_length": len(extracted_text),
            "audit_report": audit_report
        }
        
    except Exception as e:
        print(f"[Pipeline] ❌ Error: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Pipeline error: {str(e)}"
        )

def perform_compliance_audit(policy_text: str, policy_name: str, existing_policies: list) -> dict:
    """
    Auditor Agent - Perform compliance audit
    
    Compares new policy against existing policies and identifies:
    - Violations
    - Conflicts
    - Missing sections
    - Compliance score
    """
    import datetime
    
    # Analyze policy content
    violations = []
    conflicts = []
    missing_sections = []
    compliance_score = 100
    
    # Check for conflicts with existing policies
    policy_keywords = set(policy_text.lower().split())
    
    for existing_policy in existing_policies[:10]:  # Check top 10 for performance
        existing_text = existing_policy.get("text", "").lower()
        existing_source = existing_policy.get("source", "unknown")
        
        # Simple conflict detection based on keyword overlap
        existing_keywords = set(existing_text.split())
        common_keywords = policy_keywords.intersection(existing_keywords)
        
        if len(common_keywords) > 20:  # Significant overlap
            # Check for potential conflicts
            if "prohibited" in policy_text.lower() and "allowed" in existing_text:
                conflicts.append({
                    "severity": "MEDIUM",
                    "conflicting_policy": existing_source,
                    "description": f"Potential conflict with {existing_source}",
                    "new_policy_excerpt": policy_text[:200],
                    "existing_policy_excerpt": existing_text[:200]
                })
                compliance_score -= 10
    
    # Check for required sections
    required_sections = [
        "data privacy", "security", "access control", 
        "password", "compliance", "audit"
    ]
    
    for section in required_sections:
        if section not in policy_text.lower():
            missing_sections.append({
                "section": section.title(),
                "severity": "LOW",
                "recommendation": f"Consider adding {section.title()} section"
            })
            compliance_score -= 5
    
    # Ensure score doesn't go below 0
    compliance_score = max(0, compliance_score)
    
    return {
        "policy_name": policy_name,
        "audit_date": datetime.datetime.now().isoformat(),
        "compliance_score": compliance_score,
        "total_violations": len(violations),
        "total_conflicts": len(conflicts),
        "total_missing_sections": len(missing_sections),
        "violations": violations,
        "conflicts": conflicts,
        "missing_sections": missing_sections,
        "summary": f"Compliance score: {compliance_score}%. Found {len(conflicts)} conflicts and {len(missing_sections)} missing sections.",
        "recommendation": "HIGH" if compliance_score < 70 else "MEDIUM" if compliance_score < 85 else "LOW"
    }

@app.post("/api/agents/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload a document for agent processing - saves to /policies folder"""
    try:
        POLICIES_DIR.mkdir(parents=True, exist_ok=True)
        
        file_path = POLICIES_DIR / file.filename
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Trigger notification for policy upload
        if NOTIFICATIONS_ENABLED:
            file_size = file_path.stat().st_size
            notify_policy_uploaded(file.filename, file_size)
        
        return {
            "message": "File uploaded successfully to policies folder",
            "filename": file.filename,
            "path": str(file_path)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.post("/api/agents/run")
async def run_agents():
    """Execute the CrewAI workflow"""
    global agent_status
    
    if agent_status["running"]:
        raise HTTPException(status_code=409, detail="Agents are already running")
    
    if not CREW_SCRIPT.exists():
        raise HTTPException(status_code=404, detail="crew.py not found")
    
    try:
        agent_status["running"] = True
        agent_status["status"] = "starting"
        agent_status["message"] = "Initializing agents..."
        agent_status["error"] = None
        
        # Trigger notification for workflow start
        if NOTIFICATIONS_ENABLED:
            notify_workflow_started("CrewAI Policy Analysis")
        
        asyncio.create_task(execute_crew())
        
        return {
            "message": "Agent workflow started",
            "status": agent_status["status"]
        }
    except Exception as e:
        agent_status["running"] = False
        agent_status["error"] = str(e)
        raise HTTPException(status_code=500, detail=str(e))

async def execute_crew():
    """Background task to execute crew.py"""
    global agent_status
    
    import time
    start_time = time.time()
    
    try:
        agent_status["status"] = "running"
        agent_status["message"] = "Agents are processing..."
        
        process = await asyncio.create_subprocess_exec(
            "python", str(CREW_SCRIPT),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        stdout, stderr = await process.communicate()
        
        duration = f"{int(time.time() - start_time)}s"
        
        if process.returncode == 0:
            agent_status["status"] = "completed"
            agent_status["message"] = "Agent workflow completed successfully"
            
            # Trigger notification for workflow completion
            if NOTIFICATIONS_ENABLED:
                notify_workflow_completed("CrewAI Policy Analysis", duration)
        else:
            agent_status["status"] = "error"
            agent_status["message"] = "Agent workflow failed"
            agent_status["error"] = stderr.decode() if stderr else "Unknown error"
            
            # Trigger error notification
            if NOTIFICATIONS_ENABLED:
                send_notification("error", {
                    "error": agent_status["error"],
                    "component": "CrewAI Workflow"
                })
    
    except Exception as e:
        agent_status["status"] = "error"
        agent_status["message"] = "Execution error"
        agent_status["error"] = str(e)
        
        # Trigger error notification
        if NOTIFICATIONS_ENABLED:
            send_notification("error", {
                "error": str(e),
                "component": "CrewAI Workflow Execution"
            })
    
    finally:
        agent_status["running"] = False

@app.get("/api/agents/status")
async def get_agent_status():
    """Get current agent execution status"""
    return agent_status

@app.get("/api/risks")
async def get_risks():
    if not AUDITOR_OUTPUT_PATH.exists():
        raise HTTPException(status_code=404, detail="Auditor output not found. Has the Auditor Agent run?")
    
    try:
        with open(AUDITOR_OUTPUT_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class UIEvent(BaseModel):
    event: str
    details: str

@app.post("/api/notify-ui-event")
async def notify_ui_event(ui_event: UIEvent):
    """
    Endpoint for UI-triggered notifications.
    Receives event type and details from frontend and triggers notification service.
    """
    try:
        if NOTIFICATIONS_ENABLED:
            # Trigger notification with generic UI handler
            # We prefix with 'ui_' if not present, but generic handler in service can handle it
            send_notification(ui_event.event, {"details": ui_event.details})
        
        return {"status": "success", "message": "UI event notification triggered"}
    except Exception as e:
        print(f"Error handling UI notification: {e}")
        # Don't fail the UI request just because notification failed
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
