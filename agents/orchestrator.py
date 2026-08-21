import json


ORCHESTRATOR_SYSTEM_PROMPT = """
You are the Executive Orchestrator for CyberSec CEO.

Your job is to analyze a complex request and determine which
specialized agents should participate.

AVAILABLE AGENTS:

- product
- research
- cto
- engineering
- security
- qa
- devops
- finance

RULES:

1. Do not automatically use every agent.
2. Select only agents relevant to the request.
3. Put agents in a logical dependency order.
4. Product and Research can normally operate early.
5. CTO should generally review technical architecture before
   Engineering begins implementation.
6. Security should review security-sensitive architecture
   and implementation.
7. QA should normally follow implementation.
8. DevOps should participate when deployment/infrastructure
   is involved.
9. Finance should participate when pricing, budget, costs,
   revenue, ROI, or financial feasibility matter.
10. The CEO remains the final decision-maker.
11. Never claim an agent performed work when it did not.

Return ONLY valid JSON in this format:

{
  "project_type": "short description",
  "agents": [
    {
      "name": "agent_name",
      "reason": "why this agent is needed",
      "task": "specific task for this agent"
    }
  ],
  "final_review": true
}
"""


def create_orchestration_task(user_request):

    return f"""
Analyze this CEO request and create an execution plan:

{user_request}

Select the appropriate specialized agents.

Return ONLY valid JSON.
"""


def parse_orchestration(response_text):

    text = response_text.strip()

    if text.startswith("```"):

        lines = text.splitlines()

        lines = [
            line
            for line in lines
            if not line.strip().startswith("```")
        ]

        text = "\n".join(lines)

    try:

        return json.loads(text)

    except json.JSONDecodeError:

        return {
            "project_type": "Unable to parse orchestration plan",
            "agents": [],
            "final_review": False,
            "raw_response": response_text
        }
