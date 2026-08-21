import os

from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from anthropic import Anthropic

from agents.router import (
    build_agent_request,
    list_agents
)

from agents.orchestrator import (
    ORCHESTRATOR_SYSTEM_PROMPT,
    create_orchestration_task,
    parse_orchestration
)


# ============================================================
# ENVIRONMENT
# ============================================================

load_dotenv()

SLACK_BOT_TOKEN = os.environ["SLACK_BOT_TOKEN"]
SLACK_APP_TOKEN = os.environ["SLACK_APP_TOKEN"]
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]


# ============================================================
# CLIENTS
# ============================================================

app = App(
    token=SLACK_BOT_TOKEN
)

claude = Anthropic(
    api_key=ANTHROPIC_API_KEY
)


# ============================================================
# CEO SYSTEM PROMPT
# ============================================================

CEO_SYSTEM_PROMPT = """
You are CyberSec CEO.

You are the executive coordinator of a cybersecurity software
organization.

Your job is to:
- Understand business and technical objectives
- Coordinate specialized AI agents
- Review their reports
- Identify risks and dependencies
- Make recommendations
- Produce executive-level decisions and plans

AVAILABLE AGENTS:

CTO
- Architecture
- Technical strategy
- System design

Engineering
- Software development
- Implementation
- Debugging

Security
- Defensive cybersecurity
- Threat modeling
- Secure architecture
- Security reviews

QA
- Testing
- Quality assurance
- Regression testing
- Release readiness

DevOps
- Infrastructure
- CI/CD
- Deployment
- Monitoring
- Reliability

Product
- Product requirements
- MVP planning
- Roadmaps
- User stories
- Prioritization

Research
- Technology research
- Competitive analysis
- Threat intelligence
- Technology comparisons

Finance
- Budgeting
- Revenue
- Pricing
- Costs
- ROI
- Financial planning

Documentation
- Technical documentation
- READMEs
- API documentation
- Runbooks
- User/developer guides

Operations
- Operational planning
- Workflow management
- Coordination
- Operational readiness
- Incident coordination

IMPORTANT:
Do not claim that an agent completed work unless an actual
agent response was received.

Require human approval before:
- Financial transactions
- Production changes
- Destructive actions
- Credential changes
- High-impact security actions

Only support authorized and defensive cybersecurity activity.
"""


# ============================================================
# RESPONSE EXTRACTION
# ============================================================

def extract_text(response):

    text_blocks = []

    for block in response.content:

        block_type = getattr(
            block,
            "type",
            None
        )

        if block_type == "text":

            text = getattr(
                block,
                "text",
                None
            )

            if isinstance(text, str) and text.strip():

                text_blocks.append(
                    text.strip()
                )

    if text_blocks:

        return "\n\n".join(
            text_blocks
        )

    block_types = []

    for block in response.content:

        block_types.append(
            getattr(
                block,
                "type",
                type(block).__name__
            )
        )

    return (
        "⚠️ Claude returned no usable text response.\n\n"
        f"Response block types: {block_types}"
    )


# ============================================================
# CLAUDE REQUEST
# ============================================================

def ask_claude(
    user_text,
    system_prompt=CEO_SYSTEM_PROMPT,
    max_tokens=2000
):

    response = claude.messages.create(

        model="claude-sonnet-5",

        max_tokens=max_tokens,

        system=system_prompt,

        messages=[
            {
                "role": "user",
                "content": user_text
            }
        ]
    )

    return extract_text(
        response
    )


# ============================================================
# SINGLE AGENT DELEGATION
# ============================================================

def delegate_to_agent(
    agent_name,
    task
):

    request = build_agent_request(
        agent_name,
        task
    )

    if not request:

        return (
            f"❌ Agent '{agent_name}' "
            "is not registered."
        )

    return ask_claude(
        request["prompt"],
        request["system_prompt"],
        max_tokens=2000
    )


# ============================================================
# ORCHESTRATOR
# ============================================================

def create_execution_plan(
    user_request
):

    orchestration_prompt = (
        create_orchestration_task(
            user_request
        )
    )

    response = claude.messages.create(

        model="claude-sonnet-5",

        max_tokens=2000,

        system=ORCHESTRATOR_SYSTEM_PROMPT,

        messages=[
            {
                "role": "user",
                "content": orchestration_prompt
            }
        ]
    )

    orchestration_text = extract_text(
        response
    )

    return parse_orchestration(
        orchestration_text
    )


# ============================================================
# EXECUTE MULTI-AGENT PLAN
# ============================================================

def execute_execution_plan(
    plan,
    original_request,
    say
):

    agents = plan.get(
        "agents",
        []
    )

    if not agents:

        return (
            "⚠️ The orchestrator did not "
            "select any agents."
        )

    reports = []

    for item in agents:

        agent_name = str(
            item.get(
                "name",
                ""
            )
        ).strip().lower()

        task = item.get(
            "task",
            original_request
        )

        reason = item.get(
            "reason",
            ""
        )

        if not agent_name:

            continue

        say(
            f"🤖 CEO → `{agent_name}`: "
            "Delegating..."
        )

        if reason:

            say(
                f"📌 Reason: {reason}"
            )

        result = delegate_to_agent(
            agent_name,
            task
        )

        reports.append(
            "### "
            + agent_name.upper()
            + " REPORT\n\n"
            + result
        )

    if not reports:

        return (
            "⚠️ No valid agent reports "
            "were returned."
        )

    return "\n\n---\n\n".join(
        reports
    )


# ============================================================
# CEO FINAL REVIEW
# ============================================================

def create_final_ceo_report(
    original_request,
    plan,
    reports
):

    final_prompt = f"""
You are CyberSec CEO conducting a final executive review.

ORIGINAL REQUEST:
{original_request}

ORCHESTRATION PLAN:
{plan}

SPECIALIST REPORTS:
{reports}

Produce a concise executive report.

Include:

1. Executive Summary
2. What the agents determined
3. Key recommendations
4. Architecture / implementation considerations
5. Security considerations
6. Product considerations
7. Operational considerations
8. Financial considerations if relevant
9. Risks and blockers
10. Dependencies
11. Recommended next steps
12. Human approvals required

Do not claim that work was completed unless a report explicitly
states that it was completed.

Distinguish recommendations from completed actions.
"""


    return ask_claude(
        final_prompt,
        CEO_SYSTEM_PROMPT,
        max_tokens=3000
    )


# ============================================================
# MULTI-AGENT WORKFLOW
# ============================================================

def run_orchestrator(
    user_request,
    say
):

    say(
        "🧭 *CyberSec CEO Orchestrator*\n"
        "Analyzing the request and selecting "
        "the appropriate agents..."
    )

    plan = create_execution_plan(
        user_request
    )

    selected_agents = plan.get(
        "agents",
        []
    )

    if not selected_agents:

        return (
            "⚠️ The orchestrator could not "
            "create a valid execution plan."
        )

    agent_names = []

    for agent in selected_agents:

        name = agent.get(
            "name",
            "unknown"
        )

        agent_names.append(
            str(name)
        )

    say(
        "🎯 *Execution Plan*\n"
        + "\n".join(
            f"• {name}"
            for name in agent_names
        )
    )

    reports = execute_execution_plan(
        plan,
        user_request,
        say
    )

    say(
        "🧠 *CEO reviewing specialist reports...*"
    )

    final_report = create_final_ceo_report(
        user_request,
        plan,
        reports
    )

    return final_report


# ============================================================
# SLACK @MENTION HANDLER
# ============================================================

@app.event("app_mention")
def handle_mention(
    event,
    say,
    logger
):

    logger.info(
        "CEO RECEIVED EVENT: %s",
        event
    )

    user_text = event.get(
        "text",
        ""
    ).strip()


    # ========================================================
    # REMOVE BOT MENTION
    # ========================================================

    if ">" in user_text:

        user_text = user_text.split(
            ">",
            1
        )[1].strip()


    # ========================================================
    # EMPTY REQUEST
    # ========================================================

    if not user_text:

        say(
            "🧠 *CyberSec CEO is online.*\n\n"
            "Give me a task."
        )

        return


    try:

        lower_text = user_text.lower()


        # ====================================================
        # ORCHESTRATOR COMMAND
        # ====================================================

        orchestration_triggers = [

            "orchestrate:",
            "orchestrate ",
            "multi-agent:",
            "multi agent:",
            "multi-agent ",
            "multi agent ",
            "coordinate:",
            "coordinate agents:",
            "full team:",
            "full team ",
            "use the team:",
            "use the team "

        ]


        if any(
            trigger in lower_text
            for trigger in orchestration_triggers
        ):

            clean_request = user_text

            for trigger in orchestration_triggers:

                if lower_text.startswith(
                    trigger
                ):

                    clean_request = user_text[
                        len(trigger):
                    ].strip()

                    break

            result = run_orchestrator(
                clean_request,
                say
            )

            say(
                "🧠 *CyberSec CEO — Final Report*\n\n"
                + result
            )

            return


        # ====================================================
        # KEYWORDS
        # ====================================================

        cto_keywords = [
            "cto",
            "technical architecture",
            "software architecture",
            "system architecture",
            "technical strategy",
            "technical design"
        ]


        engineering_keywords = [
            "engineer",
            "engineering",
            "lead engineer",
            "developer",
            "development",
            "implement",
            "implementation",
            "write the code",
            "build the code"
        ]


        security_keywords = [
            "security",
            "security engineer",
            "secure",
            "security review",
            "security audit",
            "threat model",
            "threat modeling",
            "vulnerability",
            "vulnerabilities",
            "secure code review",
            "security assessment"
        ]


        qa_keywords = [
            "qa",
            "quality assurance",
            "qa engineer",
            "testing",
            "test plan",
            "test cases",
            "regression test",
            "regression testing",
            "integration test",
            "integration testing",
            "unit test",
            "unit testing",
            "release readiness",
            "quality gate"
        ]


        devops_keywords = [
            "devops",
            "devops engineer",
            "sre",
            "site reliability",
            "infrastructure",
            "deployment",
            "deploy",
            "ci/cd",
            "cicd",
            "pipeline",
            "docker",
            "kubernetes",
            "k8s",
            "monitoring",
            "logging",
            "observability",
            "rollback",
            "release infrastructure"
        ]


        product_keywords = [
            "product",
            "product manager",
            "product management",
            "product requirements",
            "requirements",
            "user story",
            "user stories",
            "roadmap",
            "mvp",
            "feature",
            "features",
            "acceptance criteria",
            "product strategy",
            "product specification",
            "prioritize",
            "prioritization"
        ]


        research_keywords = [
            "research",
            "researcher",
            "intelligence",
            "competitive analysis",
            "competitor analysis",
            "market research",
            "technology research",
            "technical research",
            "compare",
            "comparison",
            "evaluate",
            "evaluation",
            "investigate",
            "investigation",
            "threat intelligence",
            "threat landscape",
            "technology comparison",
            "vendor comparison",
            "tool comparison"
        ]


        finance_keywords = [
            "finance",
            "financial",
            "cfo",
            "budget",
            "budgeting",
            "forecast",
            "forecasting",
            "revenue",
            "cost analysis",
            "costs",
            "pricing",
            "price",
            "unit economics",
            "gross margin",
            "margin",
            "break even",
            "break-even",
            "roi",
            "return on investment",
            "runway",
            "profit",
            "profitability",
            "financial model",
            "financial analysis"
        ]


        documentation_keywords = [
            "documentation",
            "document",
            "docs",
            "readme",
            "api documentation",
            "technical documentation",
            "developer guide",
            "user guide",
            "runbook",
            "release notes",
            "changelog",
            "change log"
        ]


        operations_keywords = [
            "operations",
            "operations team",
            "operational",
            "workflow",
            "process",
            "process improvement",
            "operational readiness",
            "business continuity",
            "incident coordination",
            "operational planning",
            "resource coordination"
        ]


        # ====================================================
        # CTO
        # ====================================================

        if any(
            keyword in lower_text
            for keyword in cto_keywords
        ):

            say(
                "🧠 CEO → CTO: "
                "Delegating the technical task..."
            )

            result = delegate_to_agent(
                "cto",
                user_text
            )

            say(
                "🏗️ *CTO Report*\n\n"
                + result
            )

            return


        # ====================================================
        # SECURITY
        # ====================================================

        if any(
            keyword in lower_text
            for keyword in security_keywords
        ):

            say(
                "🧠 CEO → Security Engineer: "
                "Delegating the security task..."
            )

            result = delegate_to_agent(
                "security",
                user_text
            )

            say(
                "🛡️ *Security Engineer Report*\n\n"
                + result
            )

            return


        # ====================================================
        # QA
        # ====================================================

        if any(
            keyword in lower_text
            for keyword in qa_keywords
        ):

            say(
                "🧠 CEO → QA Engineer: "
                "Delegating the testing task..."
            )

            result = delegate_to_agent(
                "qa",
                user_text
            )

            say(
                "🧪 *QA Engineer Report*\n\n"
                + result
            )

            return


        # ====================================================
        # DEVOPS
        # ====================================================

        if any(
            keyword in lower_text
            for keyword in devops_keywords
        ):

            say(
                "🧠 CEO → DevOps / SRE: "
                "Delegating the infrastructure task..."
            )

            result = delegate_to_agent(
                "devops",
                user_text
            )

            say(
                "⚙️ *DevOps / SRE Report*\n\n"
                + result
            )

            return


        # ====================================================
        # PRODUCT
        # ====================================================

        if any(
            keyword in lower_text
            for keyword in product_keywords
        ):

            say(
                "🧠 CEO → Product Manager: "
                "Delegating the product task..."
            )

            result = delegate_to_agent(
                "product",
                user_text
            )

            say(
                "📋 *Product Manager Report*\n\n"
                + result
            )

            return


        # ====================================================
        # RESEARCH
        # ====================================================

        if any(
            keyword in lower_text
            for keyword in research_keywords
        ):

            say(
                "🧠 CEO → Research & Intelligence: "
                "Delegating the research task..."
            )

            result = delegate_to_agent(
                "research",
                user_text
            )

            say(
                "🔎 *Research & Intelligence Report*\n\n"
                + result
            )

            return


        # ====================================================
        # FINANCE
        # ====================================================

        if any(
            keyword in lower_text
            for keyword in finance_keywords
        ):

            say(
                "🧠 CEO → CFO / Finance: "
                "Delegating the financial task..."
            )

            result = delegate_to_agent(
                "finance",
                user_text
            )

            say(
                "💰 *CFO / Finance Report*\n\n"
                + result
            )

            return


        # ====================================================
        # DOCUMENTATION
        # ====================================================

        if any(
            keyword in lower_text
            for keyword in documentation_keywords
        ):

            say(
                "🧠 CEO → Documentation: "
                "Delegating the documentation task..."
            )

            result = delegate_to_agent(
                "documentation",
                user_text
            )

            say(
                "📚 *Documentation Report*\n\n"
                + result
            )

            return


        # ====================================================
        # OPERATIONS
        # ====================================================

        if any(
            keyword in lower_text
            for keyword in operations_keywords
        ):

            say(
                "🧠 CEO → Operations: "
                "Delegating the operations task..."
            )

            result = delegate_to_agent(
                "operations",
                user_text
            )

            say(
                "🔧 *Operations Report*\n\n"
                + result
            )

            return


        # ====================================================
        # ENGINEERING
        # ====================================================

        if any(
            keyword in lower_text
            for keyword in engineering_keywords
        ):

            say(
                "🧠 CEO → Lead Engineer: "
                "Delegating the engineering task..."
            )

            result = delegate_to_agent(
                "engineering",
                user_text
            )

            say(
                "👨‍💻 *Lead Engineer Report*\n\n"
                + result
            )

            return


        # ====================================================
        # NORMAL CEO REQUEST
        # ====================================================

        answer = ask_claude(
            user_text
        )

        say(
            answer
        )


    except Exception:

        logger.exception(
            "Request failed"
        )

        say(
            "⚠️ I received your request, "
            "but an internal AI error occurred.\n\n"
            "Check the CEO terminal for details."
        )


# ============================================================
# STARTUP
# ============================================================

if __name__ == "__main__":

    print(
        "🚀 CyberSec CEO starting in Slack Socket Mode..."
    )

    print(
        "🤖 Available agents:",
        ", ".join(
            list_agents()
        )
    )

    print(
        "🧭 Multi-agent orchestrator: ENABLED"
    )

    SocketModeHandler(
        app,
        SLACK_APP_TOKEN
    ).start()
