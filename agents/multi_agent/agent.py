"""Multi-agent version: orchestrator -> policy / schedule / email agents.  Run:  adk web agents"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # repo root, so `helpdesk` imports

from helpdesk.agents import build_multi_agent

root_agent = build_multi_agent()
