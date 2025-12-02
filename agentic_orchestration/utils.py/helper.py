import yaml


def load_prompts():
    with open("agentic_orchestration/agents/prompts.yaml", "r") as f:
        return yaml.safe_load(f)
