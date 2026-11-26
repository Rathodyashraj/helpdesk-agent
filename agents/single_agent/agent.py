"""Base version: single helpdesk agent with RAG + all tools.  Run:  adk web agents"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # repo root, so `helpdesk` imports

from helpdesk.agents import build_single_agent

root_agent = build_single_agent()
