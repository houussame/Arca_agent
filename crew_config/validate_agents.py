import yaml
from pathlib import Path

AGENTS_FILE = Path(__file__).parent / "agents.yaml"

def validate_agents():
    if not AGENTS_FILE.exists():
        print(f"❌ Error: {AGENTS_FILE} not found.")
        return

    try:
        with open(AGENTS_FILE, "r") as f:
            agents = yaml.safe_load(f)
        
        required_agents = ["researcher", "auditor", "generator"]
        required_fields = ["role", "goal", "backstory", "tools", "memory"]

        all_valid = True

        for agent_name in required_agents:
            if agent_name not in agents:
                print(f"❌ Missing agent: {agent_name}")
                all_valid = False
            else:
                agent = agents[agent_name]
                for field in required_fields:
                    if field not in agent:
                        print(f"❌ Agent '{agent_name}' missing field: {field}")
                        all_valid = False
        
        if all_valid:
            print("✅ Validation Successful: All agents and fields are present.")
            print("-" * 30)
            for name, data in agents.items():
                print(f"Agent: {name}")
                print(f"  Role: {data['role'].strip()}")
                print(f"  Tools: {data['tools']}")
                print(f"  Memory: {data['memory']}")
                print("-" * 30)

    except Exception as e:
        print(f"❌ Validation Failed with error: {e}")

if __name__ == "__main__":
    validate_agents()
