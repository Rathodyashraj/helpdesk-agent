"""Factories for the single-agent (base) and multi-agent helpdesk, built with Google ADK.

The LLM is served by Ollama and reached through ADK's LiteLLM connector.
"""
from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm
from google.genai import types

from helpdesk import config, prompts
from helpdesk.tools import ALL_TOOLS, EMAIL_TOOLS, POLICY_TOOLS, SCHEDULE_TOOLS


def _model(model_name: str | None) -> LiteLlm:
    return LiteLlm(model=model_name or config.CHAT_MODEL)


def _instruction(text: str, model_name: str | None) -> str:
    # Qwen3 is a hybrid "thinking" model; "/no_think" turns thinking off so the
    # answer is not preceded by long reasoning traces (faster on a laptop).
    if "qwen3" in (model_name or config.CHAT_MODEL):
        return text + "\n/no_think"
    return text


def _gen_config() -> types.GenerateContentConfig | None:
    if config.TEMPERATURE:
        return types.GenerateContentConfig(temperature=float(config.TEMPERATURE))
    return None


def build_single_agent(model_name: str | None = None) -> LlmAgent:
    """Base version: one agent with the RAG tool and all other tools."""
    return LlmAgent(
        name="helpdesk_agent",
        model=_model(model_name),
        description="Student helpdesk assistant for rules, curriculum, time table and instructor contacts.",
        instruction=_instruction(prompts.SINGLE_AGENT, model_name),
        tools=ALL_TOOLS,
        generate_content_config=_gen_config(),
    )


def build_multi_agent(model_name: str | None = None) -> LlmAgent:
    """Multi-agent version: a helpdesk orchestrator that transfers to three specialist agents."""
    policy_agent = LlmAgent(
        name="policy_agent",
        model=_model(model_name),
        description="Answers questions on academic rules and regulations, examinations and the curriculum.",
        instruction=_instruction(prompts.POLICY_AGENT, model_name),
        tools=POLICY_TOOLS,
        generate_content_config=_gen_config(),
        disallow_transfer_to_peers=True,
    )
    schedule_agent = LlmAgent(
        name="schedule_agent",
        model=_model(model_name),
        description="Answers questions on time-table slots, class timings and clashes.",
        instruction=_instruction(prompts.SCHEDULE_AGENT, model_name),
        tools=SCHEDULE_TOOLS,
        generate_content_config=_gen_config(),
        disallow_transfer_to_peers=True,
    )
    email_agent = LlmAgent(
        name="email_agent",
        model=_model(model_name),
        description="Finds instructor contact details and drafts e-mails to instructors.",
        instruction=_instruction(prompts.EMAIL_AGENT, model_name),
        tools=EMAIL_TOOLS,
        generate_content_config=_gen_config(),
        disallow_transfer_to_peers=True,
    )
    return LlmAgent(
        name="helpdesk_orchestrator",
        model=_model(model_name),
        description="Routes student questions to the policy, schedule or email agent.",
        instruction=_instruction(prompts.ORCHESTRATOR, model_name),
        sub_agents=[policy_agent, schedule_agent, email_agent],
        generate_content_config=_gen_config(),
    )
