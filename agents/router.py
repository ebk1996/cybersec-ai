from agents.cto import (
    CTO_SYSTEM_PROMPT,
    create_cto_task
)

from agents.engineering import (
    ENGINEERING_SYSTEM_PROMPT,
    create_engineering_task
)

from agents.security import (
    SECURITY_SYSTEM_PROMPT,
    create_security_task
)

from agents.qa import (
    QA_SYSTEM_PROMPT,
    create_qa_task
)

from agents.devops import (
    DEVOPS_SYSTEM_PROMPT,
    create_devops_task
)

from agents.product import (
    PRODUCT_SYSTEM_PROMPT,
    create_product_task
)

from agents.research import (
    RESEARCH_SYSTEM_PROMPT,
    create_research_task
)

from agents.finance import (
    FINANCE_SYSTEM_PROMPT,
    create_finance_task
)

from agents.documentation import (
    DOCUMENTATION_SYSTEM_PROMPT,
    create_documentation_task
)

from agents.operations import (
    OPERATIONS_SYSTEM_PROMPT,
    create_operations_task
)


# ============================================================
# AGENT REGISTRY
# ============================================================

AGENTS = {

    "cto": {
        "name": "CTO",
        "system_prompt": CTO_SYSTEM_PROMPT,
        "task_builder": create_cto_task,
    },

    "engineering": {
        "name": "Lead Engineer",
        "system_prompt": ENGINEERING_SYSTEM_PROMPT,
        "task_builder": create_engineering_task,
    },

    "security": {
        "name": "Security Engineer",
        "system_prompt": SECURITY_SYSTEM_PROMPT,
        "task_builder": create_security_task,
    },

    "qa": {
        "name": "QA Engineer",
        "system_prompt": QA_SYSTEM_PROMPT,
        "task_builder": create_qa_task,
    },

    "devops": {
        "name": "DevOps / SRE",
        "system_prompt": DEVOPS_SYSTEM_PROMPT,
        "task_builder": create_devops_task,
    },

    "product": {
        "name": "Product Manager",
        "system_prompt": PRODUCT_SYSTEM_PROMPT,
        "task_builder": create_product_task,
    },

    "research": {
        "name": "Research & Intelligence",
        "system_prompt": RESEARCH_SYSTEM_PROMPT,
        "task_builder": create_research_task,
    },

    "finance": {
        "name": "CFO / Finance",
        "system_prompt": FINANCE_SYSTEM_PROMPT,
        "task_builder": create_finance_task,
    },

    "documentation": {
        "name": "Documentation",
        "system_prompt": DOCUMENTATION_SYSTEM_PROMPT,
        "task_builder": create_documentation_task,
    },

    "operations": {
        "name": "Operations",
        "system_prompt": OPERATIONS_SYSTEM_PROMPT,
        "task_builder": create_operations_task,
    }

}


# ============================================================
# LIST AGENTS
# ============================================================

def list_agents():
    return list(AGENTS.keys())


# ============================================================
# GET AGENT
# ============================================================

def get_agent(agent_name):

    if not agent_name:
        return None

    return AGENTS.get(
        agent_name.lower().strip()
    )


# ============================================================
# BUILD AGENT REQUEST
# ============================================================

def build_agent_request(agent_name, task):

    agent = get_agent(agent_name)

    if not agent:
        return None

    return {
        "name": agent["name"],
        "system_prompt": agent["system_prompt"],
        "prompt": agent["task_builder"](task),
    }
