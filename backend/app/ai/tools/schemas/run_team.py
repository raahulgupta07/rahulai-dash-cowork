"""Schemas for the ``run_team`` tool (auto sub-agent team).

The calling model proposes a TEAM of role specialists; the orchestrator spawns
them concurrently (Data / Analysis / Chart / Doc / Deck), each scoped to its
department's skills, and returns a merged brief.
"""
from typing import List, Optional
from pydantic import BaseModel, Field


class TeamRole(BaseModel):
    """One specialist sub-agent the team should spawn."""

    key: str = Field(
        ...,
        description="Short unique id for this role (e.g. 'data', 'analysis', 'deck').",
        max_length=64,
    )
    name: str = Field(
        ...,
        description="Human title shown per sub-agent (e.g. 'Data Agent', 'Finance Analyst').",
        max_length=120,
    )
    department: Optional[str] = Field(
        None,
        description=(
            "Department whose skills scope this role (e.g. Finance, HR, Marketing, "
            "Sales, IT, Legal, Operations, Analytics, Documents). Skills whose "
            "category matches are injected as guidance for this role."
        ),
    )
    task: str = Field(
        ...,
        description="The self-contained task this specialist should complete.",
        max_length=2000,
    )
    depends_on: Optional[List[str]] = Field(
        None,
        description=(
            "Keys of roles that must run first. Roles with no dependency run in "
            "the first parallel wave; dependent roles run after."
        ),
    )
    lane: Optional[str] = Field(
        None,
        description=(
            "Execution lane for this role. Omit (or 'native') for a normal "
            "analyst sub-agent. Set to 'coder' for a role that must write & run "
            "code or transform files — it runs on the isolated sandbox (requires "
            "the Coder sub-agent role to be enabled; otherwise runs native)."
        ),
    )


class RunTeamInput(BaseModel):
    """Input for ``run_team`` — the model proposes the team composition."""

    roles: List[TeamRole] = Field(
        ...,
        description="The specialist roles to spawn in parallel.",
        min_length=1,
        max_length=6,
    )


class RunTeamOutput(BaseModel):
    success: bool
    merged_summary: str = ""
    roles: List[dict] = Field(default_factory=list)
    message: str = ""
