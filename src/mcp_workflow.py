"""
mcp_workflow.py - Simple Model Context Protocol style workflow for ALM.

This is not a network MCP server. It is an in-app workflow layer inspired by
MCP: each step exposes context or a tool result, then the model consumes the
assembled context.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any


@dataclass
class WorkflowStep:
    name: str
    status: str
    detail: str


class MCPWorkflow:
    def __init__(self):
        self.steps: list[WorkflowStep] = []

    def add(self, name: str, status: str, detail: str) -> None:
        self.steps.append(WorkflowStep(name=name, status=status, detail=detail))

    def as_list(self) -> list[dict[str, Any]]:
        return [asdict(step) for step in self.steps]

    def summary(self) -> str:
        if not self.steps:
            return "No workflow steps recorded."
        return " -> ".join(f"{step.name}:{step.status}" for step in self.steps)


def build_workflow_context(steps: list[dict[str, Any]]) -> str:
    if not steps:
        return ""
    lines = ["[MCP WORKFLOW]"]
    for step in steps:
        lines.append(f"- {step['name']}: {step['status']} - {step['detail']}")
    return "\n".join(lines)
