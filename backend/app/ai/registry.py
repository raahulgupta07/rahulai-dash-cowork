from typing import Dict, Callable, List, Optional, Set, Type
from dataclasses import dataclass
import importlib
import inspect
import pkgutil
import sys

from app.ai.tools.metadata import ToolMetadata
from app.ai.tools.base import Tool


@dataclass
class ToolCatalogFilter:
    """Enhanced filter for tool catalog queries."""
    plan_type: Optional[str] = None  # "research", "action", or None for all
    organization: Optional[str] = None
    required_permissions: Optional[Set[str]] = None
    tags: Optional[Set[str]] = None
    max_research_steps: int = 3  # Prevent infinite research loops
    mode: Optional[str] = None  # "chat", "deep", "training", etc.
    platform: Optional[str] = None  # "excel", "slack", "teams", etc.
    # Capabilities exposed by the report's attached connections. When set,
    # tools whose `requires_capability` is NOT in this set are filtered out.
    # None = no capability gating (legacy behaviour, include everything).
    available_capabilities: Optional[Set[str]] = None


class ToolRegistry:
    """Enhanced metadata-driven tool registry with research flow support."""

    def __init__(self) -> None:
        self._factories: Dict[str, Callable[[], Tool]] = {}
        self._metadata_cache: Dict[str, ToolMetadata] = {}

        # Auto-register all Tool subclasses found under app.ai.tools.implementations
        self._auto_register_all()

    def register(self, tool_class: type[Tool]) -> None:
        """Register a tool class with metadata extraction."""
        temp_instance = tool_class()
        metadata = temp_instance.metadata
        
        self._factories[metadata.name] = tool_class
        self._metadata_cache[metadata.name] = metadata

    def _auto_register_all(self) -> None:
        """Dynamically discover and register all Tool subclasses in implementations package."""
        try:
            import app.ai.tools.implementations as impl_pkg
        except Exception:
            return

        # Ensure all submodules are imported so classes are discoverable
        if hasattr(impl_pkg, "__path__"):
            for module_info in pkgutil.iter_modules(impl_pkg.__path__, impl_pkg.__name__ + "."):
                try:
                    importlib.import_module(module_info.name)
                except Exception:
                    # Skip modules that fail to import
                    continue

        # Iterate over loaded modules' attributes to find Tool subclasses
        for module_name, module in list(sys.modules.items()):
            if not module_name.startswith("app.ai.tools.implementations"):
                continue
            try:
                for _, obj in inspect.getmembers(module, inspect.isclass):
                    if issubclass(obj, Tool) and obj is not Tool:
                        try:
                            self.register(obj)
                        except Exception:
                            continue
            except Exception:
                continue

    def get(self, name: str) -> Optional[Tool]:
        """Get tool instance by name."""
        meta = self._metadata_cache.get(name)
        if meta and hasattr(meta, "is_active") and meta.is_active is False:
            return None
        factory = self._factories.get(name)
        return factory() if factory else None

    def get_metadata(self, name: str) -> Optional[ToolMetadata]:
        """Get tool metadata by name."""
        return self._metadata_cache.get(name)

    def list_tools(self, filter_obj: Optional[ToolCatalogFilter] = None) -> List[ToolMetadata]:
        """Get filtered list of tool metadata."""
        if filter_obj is None:
            return list(self._metadata_cache.values())
        
        filtered_tools = []
        for metadata in self._metadata_cache.values():
            if self._matches_filter(metadata, filter_obj):
                filtered_tools.append(metadata)
        
        return filtered_tools

    def get_catalog_for_plan_type(
        self,
        plan_type: str,
        organization: Optional[str] = None,
        mode: Optional[str] = None,
        platform: Optional[str] = None,
        available_capabilities: Optional[Set[str]] = None,
    ) -> List[Dict]:
        """Get tool catalog filtered by plan type with enhanced metadata.

        `available_capabilities`: set of capability names that the report's
        attached connections expose. When provided, tools whose
        `requires_capability` is not in this set are filtered out — so e.g.
        list_files / read_file / search_files only show up for agents that
        have a file-source connection attached.
        """
        filter_obj = ToolCatalogFilter(
            plan_type=plan_type, organization=organization, mode=mode,
            platform=platform, available_capabilities=available_capabilities,
        )
        metadata_list = self.list_tools(filter_obj)

        catalog = []
        for metadata in metadata_list:
            # Skip inactive tools from catalog
            if hasattr(metadata, "is_active") and metadata.is_active is False:
                continue
            catalog.append({
                "name": metadata.name,
                "description": metadata.description,
                "schema": metadata.input_schema,
                "category": metadata.category,
                "version": metadata.version,
                "research_accessible": metadata.category in ["research", "both"],
                "max_retries": metadata.max_retries,
                "timeout_seconds": metadata.timeout_seconds,
                "tags": metadata.tags,
                "is_active": getattr(metadata, "is_active", True),
                "observation_policy": getattr(metadata, "observation_policy", None),
                "allowed_modes": getattr(metadata, "allowed_modes", None),
                "allowed_platforms": getattr(metadata, "allowed_platforms", None),
            })

        # Hybrid flag gating: when the owning feature flag is OFF, the tool must
        # NOT appear in the planner catalog at all (else the planner advertises +
        # calls a self-no-op tool, burning a turn / showing a phantom step).
        # Flags are read at CALL TIME so a live flag flip is honored.
        # Skill tools split into READ (safe: surface + load catalog bodies for
        # progressive disclosure) vs EXEC (run_skill_file — sandbox code exec,
        # the path the agent can re-loop on and livelock, agent_v2.py STALL
        # guard). READ is gated on SKILLS; EXEC needs SKILLS *and* SKILL_EXEC so
        # an org can enable chat-call / skill-read WITHOUT exposing the exec loop.
        SKILL_READ_TOOLS = {"load_skill", "read_skill_file"}
        SKILL_EXEC_TOOLS = {"run_skill_file"}
        SUBAGENT_TOOLS = {"delegate_subtask"}
        FORECAST_TOOLS = {"forecast_df"}
        # LLM-as-predictor tools (HYBRID_ADV_METHODS, BI-uplift P7): zero-shot
        # forecast / classify / discover by reasoning over real numbers (no ML
        # engine). Hidden from the planner when the flag is OFF.
        ADV_METHOD_TOOLS = {"forecast_llm", "classify_llm", "discover_llm"}
        # v1.333.0: delegate_to_sandbox tool removed with OpenHands.
        SANDBOX_STEP_TOOLS = set()
        # grep_files (HYBRID_GREP_FILES): line-level regex search inside a file.
        # Hidden from the planner when the flag is OFF.
        GREP_FILES_TOOLS = {"grep_files"}
        # read_instruction (HYBRID_INSTR_CATALOG, upstream #697): fetch a catalog
        # instruction by id. Advertised ONLY when the flag is on — fail-CLOSED so an
        # unreadable flag keeps the catalog byte-identical to before this tool existed.
        INSTR_CATALOG_TOOLS = {"read_instruction"}
        # Mailbox agent tools (HYBRID_MAIL_TOOLS): list_emails / read_email /
        # search_email for Outlook/Gmail connectors. Advertised ONLY when the
        # flag is on. These are ALSO capability-gated (a mailbox connection must
        # be attached), so the flag is the org-level on/off on top of that.
        # Fail-CLOSED (see except) so an unreadable flag hides them.
        MAIL_TOOLS = {"list_emails", "read_email", "search_email"}
        # Lean tool catalog (HYBRID_LEAN_TOOLS): when ON, hide the audited
        # overlap/duplicate tools (docs/TOOL_AUDIT.md) so the planner isn't split
        # across near-identical tools ("less is more"). These are all default-chat
        # tools whose kept twin already covers the intent (O1/O2/O4/O5/O6 + the
        # discovery-in-execute fold). OFF (default) => full catalog, byte-identical.
        LEAN_RETIRE_TOOLS = {
            "remember_this",    # O1 — duplicate of remember/recall
            "describe_tables",  # O2 — fold into inspect_data
            "describe_entity",  # O2 — fold into inspect_data
            "read_artifact",    # O4 — fold into read_query
            "read_report",      # O5 — fold into search_reports
            "write_csv",        # O6 — fold into create_data
            "search_mcps",      # discovery folded into execute_mcp
        }
        try:
            from app.settings.hybrid_flags import flags
            skills_on = bool(flags.SKILLS)
            skill_exec_on = bool(flags.SKILL_EXEC)
            subagents_on = bool(flags.SUBAGENTS)
            forecast_on = bool(flags.FORECAST)
            lean_on = bool(flags.LEAN_TOOLS)
            adv_on = bool(flags.ADV_METHODS)
            sandbox_step_on = False  # v1.333.0: OpenHands removed
            grep_on = bool(flags.GREP_FILES)
            # HYBRID_CLARIFY_MULTI (upstream #693): additive per-question
            # multi_select. Fail-CLOSED so an unreadable flag keeps the clarify
            # schema/description byte-identical to today.
            clarify_multi_on = bool(flags.CLARIFY_MULTI)
            # HYBRID_INSTR_CATALOG (upstream #697): advertise read_instruction only
            # when on. Fail-CLOSED (see except).
            instr_catalog_on = bool(flags.INSTR_CATALOG)
            # HYBRID_MAIL_TOOLS: advertise the mailbox tools only when on.
            # Fail-CLOSED (see except).
            mail_tools_on = bool(flags.MAIL_TOOLS)
        except Exception:
            # Fail-open: if flags can't be read, leave the catalog unchanged.
            skills_on = True
            skill_exec_on = True
            subagents_on = True
            forecast_on = True
            lean_on = False
            adv_on = False
            sandbox_step_on = False
            grep_on = True
            clarify_multi_on = False
            instr_catalog_on = False
            mail_tools_on = False
        catalog = [
            t for t in catalog
            if not (t["name"] in SKILL_READ_TOOLS and not skills_on)
            and not (t["name"] in SKILL_EXEC_TOOLS and not (skills_on and skill_exec_on))
            and not (t["name"] in SUBAGENT_TOOLS and not subagents_on)
            and not (t["name"] in FORECAST_TOOLS and not forecast_on)
            and not (t["name"] in LEAN_RETIRE_TOOLS and lean_on)
            and not (t["name"] in ADV_METHOD_TOOLS and not adv_on)
            and not (t["name"] in SANDBOX_STEP_TOOLS and not sandbox_step_on)
            and not (t["name"] in GREP_FILES_TOOLS and not grep_on)
            and not (t["name"] in INSTR_CATALOG_TOOLS and not instr_catalog_on)
            and not (t["name"] in MAIL_TOOLS and not mail_tools_on)
        ]

        # HYBRID_CLARIFY_MULTI: re-add the per-question multi_select flag to the
        # clarify entry's advertised schema/description ONLY when the org's flag
        # is on (metadata is boot-cached with the field stripped; this is the
        # per-org, call-time re-add).
        if clarify_multi_on:
            try:
                from app.ai.tools.implementations.clarify import apply_clarify_multi_select
                for t in catalog:
                    if t["name"] == "clarify":
                        apply_clarify_multi_select(t)
                        break
            except Exception:
                pass

        return catalog

    def get_catalog(self, organization: Optional[str] = None, plan_type: str = "action") -> List[Dict]:
        """Legacy method for backward compatibility."""
        return self.get_catalog_for_plan_type(plan_type, organization)

    def get_research_tools_summary(self) -> Dict[str, str]:
        """Get summary of available research tools for prompt context."""
        research_filter = ToolCatalogFilter(plan_type="research")
        research_tools = self.list_tools(research_filter)
        
        return {
            tool.name: tool.description 
            for tool in research_tools
        }

    def get_action_tools_summary(self) -> Dict[str, str]:
        """Get summary of available action tools for prompt context."""
        action_filter = ToolCatalogFilter(plan_type="action")
        action_tools = self.list_tools(action_filter)
        
        return {
            tool.name: tool.description 
            for tool in action_tools
        }

    def _matches_filter(self, metadata: ToolMetadata, filter_obj: ToolCatalogFilter) -> bool:
        """Enhanced filter matching with research loop prevention."""

        # Plan type filtering
        if filter_obj.plan_type:
            if filter_obj.plan_type == "research" and metadata.category not in ["research", "both"]:
                return False
            elif filter_obj.plan_type == "action" and metadata.category not in ["action", "both"]:
                return False

        # Organization filtering
        if filter_obj.organization and metadata.enabled_for_orgs is not None:
            if filter_obj.organization not in metadata.enabled_for_orgs:
                return False

        # Mode filtering - if tool has allowed_modes, current mode must be in that list
        if filter_obj.mode and metadata.allowed_modes is not None:
            # Cowork (hybrid HYBRID_COWORK) inherits Deep Analytics' tool grants:
            # a tool scoped to 'deep' is available in 'cowork' too, plus any tool
            # that explicitly lists 'cowork'. Keeps the autonomous mode from being
            # starved of the file-lane / workforce tools deep already unlocks.
            effective_modes = {filter_obj.mode}
            if filter_obj.mode == "cowork":
                effective_modes.add("deep")
            if effective_modes.isdisjoint(metadata.allowed_modes):
                return False

        # Platform filtering - if tool has allowed_platforms, current platform must match
        if metadata.allowed_platforms is not None:
            if not filter_obj.platform or filter_obj.platform not in metadata.allowed_platforms:
                return False

        # Capability gating - file-source tools (list_files / read_file /
        # search_files) only appear when at least one attached connection
        # exposes the matching capability. Filter is None during catalog
        # browsing / dev tooling — only enforced when the caller passes the
        # actual report's capability set.
        required_cap = getattr(metadata, "requires_capability", None)
        if required_cap and filter_obj.available_capabilities is not None:
            if required_cap not in filter_obj.available_capabilities:
                return False

        # Permission filtering
        if filter_obj.required_permissions:
            if not filter_obj.required_permissions.issubset(set(metadata.required_permissions)):
                return False

        # Tag filtering
        if filter_obj.tags:
            if not filter_obj.tags.intersection(set(metadata.tags)):
                return False

        return True