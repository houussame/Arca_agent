import os
import yaml
import json
import logging
from pathlib import Path
from typing import Dict, Any, List

# CrewAI Imports
from crewai import Agent, Task, Crew, Process
from crewai_tools import FileReadTool, BaseTool

# Import notification service
try:
    from backend.notification_service import send_notification
    NOTIFICATIONS_ENABLED = True
except ImportError:
    NOTIFICATIONS_ENABLED = False
    print("[WARNING] Notification service not available")

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Constants
BASE_DIR = Path(__file__).parent
CONFIG_DIR = BASE_DIR / "crew_config"
OUTPUTS_DIR = BASE_DIR / "outputs"
AGENTS_CONFIG = CONFIG_DIR / "agents.yaml"
TASKS_CONFIG = CONFIG_DIR / "tasks.yaml"
FINAL_REPORT_PATH = OUTPUTS_DIR / "final_report.json"

# --- Custom Tool Definition ---

class JSONWriterTool(BaseTool):
    name: str = "JSON Writer Tool"
    description: str = "A tool to write content to a JSON file."

    def _run(self, content: str, filename: str = "final_report.json") -> str:
        try:
            # Ensure output directory exists
            OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
            file_path = OUTPUTS_DIR / filename
            
            # Parse content if it's a stringified JSON, otherwise wrap it
            try:
                data = json.loads(content)
            except json.JSONDecodeError:
                data = {"content": content}

            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            return f"Successfully wrote JSON to {file_path}"
        except Exception as e:
            return f"Error writing JSON file: {str(e)}"

# --- Helper Functions ---

def load_config(path: Path) -> Dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except Exception as e:
        raise ValueError(f"Error parsing YAML file {path}: {e}")

def get_tools_for_agent(tool_names: List[str]) -> List[Any]:
    tools = []
    for name in tool_names:
        if name == 'file_read_tool':
            tools.append(FileReadTool())
        elif name == 'json_writer_tool':
            tools.append(JSONWriterTool())
        else:
            logger.warning(f"Unknown tool requested: {name}")
    return tools

# --- Main Workflow ---

def main():
    logger.info("Starting CrewAI Workflow...")

    # 1. Setup Directories
    if not OUTPUTS_DIR.exists():
        try:
            OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
            logger.info(f"Created outputs directory: {OUTPUTS_DIR}")
        except Exception as e:
            logger.error(f"Failed to create outputs directory: {e}")
            return

    # 2. Load Configurations
    try:
        agents_config = load_config(AGENTS_CONFIG)
        tasks_config = load_config(TASKS_CONFIG)
        logger.info("Configurations loaded successfully.")
    except Exception as e:
        logger.error(f"Configuration Error: {e}")
        return

    # 3. Create Agents
    agents_map = {}
    try:
        for agent_name, config in agents_config.items():
            tools = get_tools_for_agent(config.get('tools', []))
            
            agent = Agent(
                role=config['role'],
                goal=config['goal'],
                backstory=config['backstory'],
                verbose=True,
                allow_delegation=False,
                memory=config.get('memory', False),
                tools=tools
            )
            agents_map[agent_name] = agent
            logger.info(f"Agent created: {agent_name}")
    except KeyError as e:
        logger.error(f"Missing required field in agent configuration: {e}")
        return

    # 4. Create Tasks
    tasks_list = []
    tasks_map = {}
    
    try:
        # Sort tasks based on manual ordering (this assumes tasks in YAML are ordered or we simply rely on context)
        # For strict ordering as per YAML key order:
        for task_name, config in tasks_config.items():
            assigned_agent = agents_map.get(config['agent'])
            if not assigned_agent:
                raise ValueError(f"Agent '{config['agent']}' referenced in task '{task_name}' does not exist.")

            task = Task(
                description=config['description'],
                expected_output=config['expected_output'],
                agent=assigned_agent,
                context=[tasks_map[t_name] for t_name in config.get('context', []) if t_name in tasks_map] 
                        if 'context' in config else None
            )
            tasks_map[task_name] = task
            tasks_list.append(task)
            logger.info(f"Task created: {task_name}")

    except Exception as e:
        logger.error(f"Error creating tasks: {e}")
        return

    # 5. Build Crew
    crew = Crew(
        agents=list(agents_map.values()),
        tasks=tasks_list,
        process=Process.sequential,
        verbose=True
    )

    # 6. Execution
    try:
        logger.info("Kicking off the crew...")
        
        # Notify workflow start
        if NOTIFICATIONS_ENABLED:
            send_notification("workflow_started", {"workflow": "CrewAI Policy Analysis"})
        
        # Since the first task expects input (uploaded documents), we can simulate or pass generic input
        # The user prompt mentions "Input: uploaded documents" which likely means the agent will look for them using FileReadTool
        result = crew.kickoff() 
        
        logger.info("Crew execution finished.")
        
        # 7. Save Final Output (if not handled by tool)
        # The GeneratorAgent has a tool to write JSON, but let's ensure we save the final result object too if returned string is JSON
        # If the result is just a string report, we might want to save it.
        # But the Requirement 5 says: Save the final JSON output from GeneratorAgent as outputs/final_report.json
        # The Agent *should* have done it via the tool, but as a fallback/validation:
        
        if not FINAL_REPORT_PATH.exists() and result:
             # If result looks like JSON, save it
             try:
                 # Check if result is a dictionary (JSON object)
                 if isinstance(result, dict):
                     json_content = result
                 else:
                     # Try parsing
                     # Clean markdown code blocks if present
                     cleaned_result = str(result).replace("```json", "").replace("```", "").strip()
                     json_content = json.loads(cleaned_result)

                 with open(FINAL_REPORT_PATH, 'w', encoding='utf-8') as f:
                     json.dump(json_content, f, indent=2, ensure_ascii=False)
                 logger.info(f"Saved final crew result to {FINAL_REPORT_PATH}")
             except Exception:
                 logger.warning("Crew result could not be parsed as JSON. It might have been saved by the agent tool directly.")
        
        if FINAL_REPORT_PATH.exists():
             logger.info(f"✅ Final report verified at: {FINAL_REPORT_PATH}")
             
             # Notify final report generation
             if NOTIFICATIONS_ENABLED:
                 send_notification("generator_completed", {
                     "report_path": str(FINAL_REPORT_PATH)
                 })
        else:
             logger.warning("⚠️ Final report file was not found. Check agent execution logs.")
        
        # Notify workflow completion
        if NOTIFICATIONS_ENABLED:
            send_notification("workflow_completed", {"workflow": "CrewAI Policy Analysis"})

    except Exception as e:
        logger.error(f"Crew execution failed: {e}")
        
        # Notify error
        if NOTIFICATIONS_ENABLED:
            send_notification("error", {
                "error": str(e),
                "component": "CrewAI Workflow"
            })

if __name__ == "__main__":
    main()
