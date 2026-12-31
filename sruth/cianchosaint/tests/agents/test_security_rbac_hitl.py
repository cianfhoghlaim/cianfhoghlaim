"""Comprehensive epic-07 RBAC clearance scope, Google ADK 2.16 `ClearanceSecurityPlugin`, and HITL unit tests."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from google.adk.models.google_llm import Gemini

MONOREPO_ROOT = Path(__file__).resolve().parents[4]
if str(MONOREPO_ROOT) not in sys.path:
    sys.path.insert(0, str(MONOREPO_ROOT))

from sruth.cianchosaint.agents.cianchosaint import (  # noqa: E402
    ClearanceScope,
    ClearanceSecurityPlugin,
    ClearanceViolationError,
    HITLConfirmationRequiredError,
    clearance_context,
    get_agent_clearance_scope,
    get_clearance_policy,
    hitl_approved,
    hitl_before_tool_callback,
    make_adk_clearance_before_model_callback,
    make_clearance_scoped_adk_agent,
    require_clearance_scope,
    require_hitl_confirmation,
    validate_model_for_clearance,
    wrap_adk_hitl_tool,
)
from sruth.cianchosaint.agents.cianchosaint.ga_root_agent import (  # noqa: E402
    GARootAgent,
    build_ga_adk_app,
    build_ga_root_agent,
    ga_internal_root_agent,
    ga_root_agent,
)
from sruth.cianchosaint.agents.cianchosaint.idf_root_agent import (  # noqa: E402
    IDFRootAgent,
    build_idf_adk_app,
    build_idf_root_agent,
    idf_restricted_root_agent,
    idf_root_agent,
)
from sruth.cianchosaint.agents.cianchosaint.intel_root_agent import (  # noqa: E402
    IntelRootAgent,
    build_intel_adk_app,
    build_intel_root_agent,
    intel_internal_root_agent,
    intel_root_agent,
)
from sruth.cianchosaint.agents.cianchosaint.met_root_agent import (  # noqa: E402
    METRootAgent,
    build_met_adk_app,
    build_met_root_agent,
    met_internal_root_agent,
    met_root_agent,
)
from sruth.cianchosaint.agents.cianchosaint.mod_root_agent import (  # noqa: E402
    MODRootAgent,
    build_mod_adk_app,
    build_mod_root_agent,
    mod_restricted_root_agent,
    mod_root_agent,
)
from sruth.cianchosaint.agents.cianchosaint.psni_root_agent import (  # noqa: E402
    PSNIRootAgent,
    build_psni_adk_app,
    build_psni_root_agent,
    psni_internal_root_agent,
    psni_root_agent,
)
from sruth.cianchosaint.agents.cianchosaint.tools.collaboration_workspace import (  # noqa: E402
    collaboration_workspace_action,
    collaboration_workspace_tool,
)
from sruth.cianchosaint.agents.cianchosaint.tools.cyberchef_execute import (  # noqa: E402
    cyberchef_execute,
    cyberchef_execute_tool,
)
from sruth.cianchosaint.agents.cianchosaint.tools.foia_request import (  # noqa: E402
    foia_request,
    foia_request_tool,
)
from sruth.cianchosaint.agents.cianchosaint.tools.garda_form_fill import (  # noqa: E402
    garda_form_fill,
    garda_form_fill_tool,
)
from sruth.cianchosaint.agents.cianchosaint.tools.met_form_fill import (  # noqa: E402
    met_form_fill,
    met_form_fill_tool,
)
from sruth.cianchosaint.agents.cianchosaint.tools.pdf_reference_search import (  # noqa: E402
    pdf_reference_search,
    pdf_reference_search_tool,
)
from sruth.cianchosaint.agents.cianchosaint.tools.psni_form_fill import (  # noqa: E402
    psni_form_fill,
    psni_form_fill_tool,
)
from sruth.cianchosaint.agents.cianchosaint.tools.road_traffic_report_tools import (  # noqa: E402
    ingest_force_watchlist_observation,
    query_hmgcc_vehicle_dataset,
)
from sruth.cianchosaint.agents.cianchosaint.tools.stroom_query import (  # noqa: E402
    stroom_query,
    stroom_query_tool,
)


@dataclass
class _StubConfirmation:
    confirmed: bool = False


@dataclass
class _StubToolContext:
    state: dict[str, Any] = field(default_factory=dict)
    tool_confirmation: _StubConfirmation | None = None
    confirmation_requests: list[dict[str, Any]] = field(default_factory=list)

    def request_confirmation(
        self,
        *,
        hint: str = "",
        payload: dict[str, Any] | None = None,
    ) -> None:
        self.confirmation_requests.append({"hint": hint, "payload": payload})


def test_persona_root_agents_enforce_clearance_tiers_and_model_routing() -> None:
    """All 6 persona root agents carry explicit ClearanceScope tiers and Tier 3 local models for internal/restricted."""
    assert get_agent_clearance_scope(ga_root_agent) == ClearanceScope.PUBLIC
    assert get_agent_clearance_scope(psni_root_agent) == ClearanceScope.PUBLIC
    assert get_agent_clearance_scope(met_root_agent) == ClearanceScope.PUBLIC

    for internal_agent in (
        ga_internal_root_agent,
        psni_internal_root_agent,
        met_internal_root_agent,
        idf_root_agent,
        mod_root_agent,
        intel_internal_root_agent,
    ):
        assert get_agent_clearance_scope(internal_agent) == ClearanceScope.INTERNAL
        assert "gemma-4" in str(internal_agent.model).lower()

    for restricted_agent in (
        intel_root_agent,
        idf_restricted_root_agent,
        mod_restricted_root_agent,
    ):
        assert get_agent_clearance_scope(restricted_agent) == ClearanceScope.RESTRICTED
        assert "gemma-4" in str(restricted_agent.model).lower()

    assert GARootAgent().allow_cloud_egress is True
    assert PSNIRootAgent().allow_cloud_egress is True
    assert METRootAgent().allow_cloud_egress is True
    assert IDFRootAgent().allow_cloud_egress is False
    assert MODRootAgent().allow_cloud_egress is False
    assert IntelRootAgent().allow_cloud_egress is False

    assert get_agent_clearance_scope(build_psni_root_agent(ClearanceScope.RESTRICTED)) == ClearanceScope.RESTRICTED
    assert get_agent_clearance_scope(build_met_root_agent(ClearanceScope.RESTRICTED)) == ClearanceScope.RESTRICTED
    assert get_agent_clearance_scope(build_psni_adk_app(ClearanceScope.INTERNAL).root_agent) == ClearanceScope.INTERNAL
    assert get_agent_clearance_scope(build_met_adk_app(ClearanceScope.INTERNAL).root_agent) == ClearanceScope.INTERNAL


def test_internal_and_restricted_personas_refuse_public_downgrade() -> None:
    """Defence & Intel personas must refuse downgrading to ClearanceScope.PUBLIC."""
    with pytest.raises(ClearanceViolationError):
        IDFRootAgent(clearance_scope=ClearanceScope.PUBLIC)
    with pytest.raises(ClearanceViolationError):
        MODRootAgent(clearance_scope="public")
    with pytest.raises(ClearanceViolationError):
        IntelRootAgent(clearance_scope="public")
    with pytest.raises(ClearanceViolationError):
        build_idf_root_agent("public")
    with pytest.raises(ClearanceViolationError):
        build_mod_root_agent("public")
    with pytest.raises(ClearanceViolationError):
        build_intel_root_agent("public")
    with pytest.raises(ClearanceViolationError):
        build_idf_adk_app("public")
    with pytest.raises(ClearanceViolationError):
        build_mod_adk_app("public")
    with pytest.raises(ClearanceViolationError):
        build_intel_adk_app("public")


def test_cloud_egress_blocked_under_internal_and_restricted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """External endpoints and cloud models raise ClearanceViolationError in internal/restricted scopes."""
    with pytest.raises(ClearanceViolationError):
        validate_model_for_clearance("gemini-2.5-pro", ClearanceScope.INTERNAL)
    with pytest.raises(ClearanceViolationError):
        validate_model_for_clearance(
            "gemma-4-26b-a4b",
            ClearanceScope.RESTRICTED,
            base_url="https://api.openai.com/v1",
        )

    monkeypatch.setenv("UNSLOTH_BASE_URL", "https://external.example.com/v1")
    with pytest.raises(ClearanceViolationError):
        get_clearance_policy(ClearanceScope.INTERNAL)
    with pytest.raises(ClearanceViolationError):
        build_ga_root_agent(ClearanceScope.INTERNAL)
    with pytest.raises(ClearanceViolationError):
        build_idf_root_agent(ClearanceScope.INTERNAL)
    with pytest.raises(ClearanceViolationError):
        build_mod_root_agent(ClearanceScope.INTERNAL)
    with pytest.raises(ClearanceViolationError):
        build_intel_root_agent(ClearanceScope.RESTRICTED)


@pytest.mark.asyncio
async def test_public_scope_denied_when_invoking_internal_or_restricted_tools() -> None:
    """Public clearance scope fails closed with ClearanceViolationError on all internal/restricted tools."""
    with clearance_context(ClearanceScope.PUBLIC):
        with pytest.raises(ClearanceViolationError):
            await cyberchef_execute(
                operations=["From_Base64"],
                input_text="SGVsbG8=",
                hitl_confirmed=True,
            )

        with pytest.raises(ClearanceViolationError):
            await pdf_reference_search(query="doctrine")

        with pytest.raises(ClearanceViolationError):
            collaboration_workspace_action(
                action="list_topics",
                hitl_confirmed=True,
            )

        with pytest.raises(ClearanceViolationError):
            await query_hmgcc_vehicle_dataset()

        with pytest.raises(ClearanceViolationError):
            await ingest_force_watchlist_observation(
                observation_id="obs_001",
                hitl_confirmed=True,
            )

        with pytest.raises(ClearanceViolationError):
            await stroom_query(query="SELECT * FROM events", hitl_confirmed=True)


@pytest.mark.asyncio
async def test_adk_before_tool_callback_enforces_tier_ceiling_and_denies_escalation() -> None:
    """ADK before_tool_callback denies internal/restricted tools on public agents even if state claims restricted."""
    escalated_ctx = _StubToolContext(
        state={"clearance_scope": "restricted", "hitl_confirmed": True},
        tool_confirmation=_StubConfirmation(confirmed=True),
    )

    for public_root in (ga_root_agent, psni_root_agent, met_root_agent):
        with pytest.raises(ClearanceViolationError):
            public_root.before_tool_callback(cyberchef_execute_tool, {}, escalated_ctx)
        with pytest.raises(ClearanceViolationError):
            public_root.before_tool_callback(stroom_query_tool, {}, escalated_ctx)
        with pytest.raises(ClearanceViolationError):
            public_root.before_tool_callback(pdf_reference_search_tool, {}, escalated_ctx)
        with pytest.raises(ClearanceViolationError):
            public_root.before_tool_callback(collaboration_workspace_tool, {}, escalated_ctx)

    # Direct hitl_before_tool_callback under PUBLIC context also denies internal/restricted tools
    public_ctx = _StubToolContext(state={"clearance_scope": "public", "hitl_confirmed": True})
    with pytest.raises(ClearanceViolationError):
        hitl_before_tool_callback(cyberchef_execute_tool, {}, public_ctx)
    with pytest.raises(ClearanceViolationError):
        hitl_before_tool_callback(stroom_query_tool, {}, public_ctx)

    # INTERNAL root agents allow INTERNAL tools when confirmed, but must still deny RESTRICTED tools
    internal_confirmed_ctx = _StubToolContext(
        state={"clearance_scope": "internal", "hitl_confirmed": True},
        tool_confirmation=_StubConfirmation(confirmed=True),
    )
    for internal_root in (
        ga_internal_root_agent,
        psni_internal_root_agent,
        met_internal_root_agent,
        idf_root_agent,
        mod_root_agent,
        intel_internal_root_agent,
    ):
        assert internal_root.before_tool_callback(pdf_reference_search_tool, {}, internal_confirmed_ctx) is None
        assert internal_root.before_tool_callback(cyberchef_execute_tool, {}, internal_confirmed_ctx) is None
        with pytest.raises(ClearanceViolationError):
            internal_root.before_tool_callback(stroom_query_tool, {}, internal_confirmed_ctx)

    # RESTRICTED root agent allows both INTERNAL and RESTRICTED tools once confirmed
    assert intel_root_agent.before_tool_callback(stroom_query_tool, {}, escalated_ctx) is None


@pytest.mark.asyncio
async def test_internal_and_restricted_passthrough_executes_with_valid_clearance(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Internal & restricted tools pass through and execute when valid clearance and HITL confirmation are supplied."""
    # 1. pdf_reference_search (INTERNAL, read-only)
    import sruth.cianchosaint.agents.cianchosaint.tools.pdf_reference_search as pdf_mod

    sample_json = tmp_path / "pdf_text.json"
    sample_json.write_text(
        json.dumps(
            {
                "title": "HMGCC Co-Creation Challenge Form",
                "topic": "Optical Inspection",
                "msip_label": "OFFICIAL",
                "classification_banner": "OFFICIAL",
                "key_points": ["Air-gapped optical inspection challenge."],
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(pdf_mod, "EXTRACTED_JSON_PATH", sample_json)
    monkeypatch.setattr(pdf_mod, "CACHE_PATH", sample_json)
    monkeypatch.setattr(pdf_mod, "PDF_PATH", tmp_path / "missing.pdf")

    with clearance_context(ClearanceScope.INTERNAL):
        pdf_res = await pdf_reference_search(query="optical inspection")
        assert len(pdf_res["matched_lines"]) == 1
        assert pdf_res["msip_label"] == "OFFICIAL"

    # 2. collaboration_workspace_action (INTERNAL + HITL)
    with clearance_context(ClearanceScope.INTERNAL), hitl_approved():
        collab_res = collaboration_workspace_action(
            action="create_workspace",
            workspace_id="ws-mod-trl6-01",
            name="MoD HMGCC Joint Evaluation",
            created_by="mod-analyst@mod.gov.uk",
        )
        assert collab_res["workspace_id"] == "ws-mod-trl6-01"
        assert collab_res["members"] == 0

    # 3. cyberchef_execute (INTERNAL + HITL)
    ctx_internal_approved = _StubToolContext(
        state={"clearance_scope": "internal", "hitl_confirmed": True},
        tool_confirmation=_StubConfirmation(confirmed=True),
    )
    cc_res = await cyberchef_execute(
        operations=["To_Base64"],
        input_text="Hello",
        tool_context=ctx_internal_approved,
    )
    assert cc_res["status"] == "ok"
    assert cc_res["recipe"]["operations"] == ["To_Base64"]

    # 4. stroom_query (RESTRICTED + HITL) blocked on INTERNAL, passes on RESTRICTED
    with clearance_context(ClearanceScope.INTERNAL), hitl_approved(), pytest.raises(ClearanceViolationError):
        await stroom_query(query="SELECT * FROM events")

    with clearance_context(ClearanceScope.RESTRICTED), hitl_approved():
        stroom_res = await stroom_query(query="SELECT * FROM events", source_id="craw4ai")
        assert stroom_res["status"] == "ok"
        assert stroom_res["request"]["body"]["source_id"] == "craw4ai"


@pytest.mark.asyncio
async def test_adk_plugin_and_before_model_clearance_guards(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """ADK 2.16 ClearanceSecurityPlugin and before_model_callback block cloud egress and enforce RBAC + HITL."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    for builder in (build_idf_adk_app, build_mod_adk_app, build_intel_adk_app):
        adk_app = builder()
        assert any(isinstance(p, ClearanceSecurityPlugin) for p in adk_app.plugins)
        model_id = getattr(adk_app.root_agent.model, "model", str(adk_app.root_agent.model))
        assert "gemma-4" in str(model_id).lower()

    # Construct an internal-guarded ADK agent erroneously paired with a cloud Gemini model
    leaky_agent = make_clearance_scoped_adk_agent(
        name="leaky_internal_probe",
        clearance_scope=ClearanceScope.INTERNAL,
        tools=[],
    )
    leaky_agent.model = Gemini(model="gemini-4-neon")

    @dataclass
    class _StubCallbackContext:
        agent: Any
        state: dict[str, Any] = field(default_factory=dict)

    ctx_internal = _StubCallbackContext(agent=leaky_agent, state={"clearance_scope": "internal"})
    with pytest.raises(ClearanceViolationError):
        leaky_agent.before_model_callback(callback_context=ctx_internal, llm_request=None)

    # Plugin before_model_callback blocks session-state elevation on a public-default plugin
    plugin = ClearanceSecurityPlugin(ClearanceScope.PUBLIC)
    ctx_restricted = _StubCallbackContext(agent=leaky_agent, state={"clearance_scope": "restricted"})
    with pytest.raises(ClearanceViolationError):
        await plugin.before_model_callback(callback_context=ctx_restricted, llm_request=None)

    # Verify before_tool_callback on plugin enforces RBAC + HITL
    @require_clearance_scope(ClearanceScope.INTERNAL)
    @require_hitl_confirmation(reason="Sensitive internal OSINT mutation")
    def _mock_internal_action(item: str) -> dict[str, Any]:
        return {"status": "executed", "item": item}

    public_plugin = ClearanceSecurityPlugin(ClearanceScope.PUBLIC)
    with pytest.raises(ClearanceViolationError):
        await public_plugin.before_tool_callback(
            tool=_mock_internal_action,
            tool_args={"item": "dossier-1"},
            tool_context=_StubToolContext(state={"clearance_scope": "public"}),
        )

    internal_plugin = ClearanceSecurityPlugin(ClearanceScope.INTERNAL)
    halted = await internal_plugin.before_tool_callback(
        tool=_mock_internal_action,
        tool_args={"item": "dossier-1"},
        tool_context=_StubToolContext(state={"clearance_scope": "internal"}),
    )
    assert halted is not None
    assert halted["status"] == "hitl_confirmation_required"
    assert halted["confirmed"] is False

    with hitl_approved():
        allowed = await internal_plugin.before_tool_callback(
            tool=_mock_internal_action,
            tool_args={"item": "dossier-1"},
            tool_context=_StubToolContext(
                state={"clearance_scope": "internal", "hitl_confirmed": True},
                tool_confirmation=_StubConfirmation(confirmed=True),
            ),
        )
    assert allowed is None

    # Direct before_model_callback helper also rejects cloud model for internal scope
    cb = make_adk_clearance_before_model_callback(ClearanceScope.INTERNAL)
    with pytest.raises(ClearanceViolationError):
        cb(callback_context=ctx_internal, llm_request=None, model_obj=Gemini(model="gemini-4-neon"))

    # Confirm build_ga_adk_app exposes ClearanceSecurityPlugin on public tier
    ga_app = build_ga_adk_app(ClearanceScope.PUBLIC)
    assert any(isinstance(p, ClearanceSecurityPlugin) for p in ga_app.plugins)


@pytest.mark.asyncio
async def test_hitl_confirmation_gate_on_sensitive_form_and_osint_tools() -> None:
    """All statutory form-fill and sensitive OSINT FunctionTools require explicit operator confirmation."""
    wrapped_tools = (
        garda_form_fill_tool,
        met_form_fill_tool,
        psni_form_fill_tool,
        foia_request_tool,
        cyberchef_execute_tool,
        collaboration_workspace_tool,
        stroom_query_tool,
    )
    for ft in wrapped_tools:
        assert getattr(ft, "_require_confirmation", False) is True
        assert getattr(ft, "__hitl_confirmation_required__", False) is True

    # Verify raise_on_unconfirmed decorator option as well
    @require_hitl_confirmation(reason="Strict operator gate", raise_on_unconfirmed=True)
    def _strict_op() -> str:
        return "done"

    with pytest.raises(HITLConfirmationRequiredError):
        _strict_op()

    # Verify ADK ToolContext.request_confirmation is triggered when unconfirmed
    unconfirmed_ctx = _StubToolContext(state={"clearance_scope": "internal"})
    for fn, kwargs in (
        (
            garda_form_fill,
            {
                "location": "O'Connell St, Dublin",
                "time": "2026-12-10T14:00:00Z",
                "description": "Unilluminated plate breach",
            },
        ),
        (
            met_form_fill,
            {
                "incident_type": "road_incident",
                "location": "Westminster Bridge",
                "time": "2026-12-10T14:00:00Z",
                "description": "Hazardous rear fog lamp misuse",
            },
        ),
        (
            psni_form_fill,
            {
                "incident_type": "road_incident",
                "location": "Royal Ave, Belfast",
                "time": "2026-12-10T14:00:00Z",
                "description": "Obscured registration plate",
            },
        ),
        (
            foia_request,
            {
                "public_body": "An Garda Síochána",
                "request_text": "Speed Camera Calibration 2025 logs",
                "jurisdiction": "ireland",
            },
        ),
    ):
        res = await fn(**kwargs, tool_context=unconfirmed_ctx)
        assert res["status"] == "hitl_confirmation_required"
        assert res["confirmed"] is False

    # Check before_tool_callback halts and invokes request_confirmation too
    cb_halt = hitl_before_tool_callback(garda_form_fill_tool, {}, unconfirmed_ctx)
    assert cb_halt is not None
    assert cb_halt["status"] == "hitl_confirmation_required"
    assert len(unconfirmed_ctx.confirmation_requests) == 5

    # Explicit confirmation via ToolContext.tool_confirmation allows both callback and execution
    confirmed_ctx = _StubToolContext(
        state={"clearance_scope": "public"},
        tool_confirmation=_StubConfirmation(confirmed=True),
    )
    assert hitl_before_tool_callback(garda_form_fill_tool, {}, confirmed_ctx) is None
    draft = await garda_form_fill(
        location="O'Connell St, Dublin",
        time="2026-12-10T14:00:00Z",
        description="Unilluminated plate breach",
        tool_context=confirmed_ctx,
    )
    assert draft["form_type"] == "GA_NON_EMERGENCY_REPORT"
    assert draft["fields"]["incident_location"] == "O'Connell St, Dublin"

    # Verify wrap_adk_hitl_tool helper preserves custom clearance + HITL
    @require_clearance_scope(ClearanceScope.RESTRICTED)
    def _restricted_op(x: int) -> int:
        return x * 2

    adk_tool = wrap_adk_hitl_tool(
        _restricted_op,
        reason="Restricted operation",
        action_label="Restricted Op",
    )
    assert adk_tool.__required_clearance_scope__ == ClearanceScope.RESTRICTED
    assert adk_tool.__hitl_confirmation_required__ is True
    assert adk_tool._require_confirmation is True

    # Public callback rejects _restricted_op even if hitl_approved
    with hitl_approved(), pytest.raises(ClearanceViolationError):
        hitl_before_tool_callback(
            adk_tool,
            {},
            _StubToolContext(state={"clearance_scope": "public", "hitl_confirmed": True}),
        )

    # Verify RBAC fails BEFORE returning HITL checkpoint on unconfirmed insufficient-clearance calls
    with clearance_context(ClearanceScope.PUBLIC), pytest.raises(ClearanceViolationError):
        await cyberchef_execute(operations=["To_Base64"], input_text="unconfirmed")
    with clearance_context(ClearanceScope.INTERNAL), pytest.raises(ClearanceViolationError):
        await stroom_query(query="SELECT * FROM events")

    # Verify per-tool hitl_approvals map + explicit confirmation for all form tools
    per_tool_ctx = _StubToolContext(
        state={"clearance_scope": "public", "hitl_approvals": {"met_form_fill": True}},
    )
    assert hitl_before_tool_callback(met_form_fill_tool, {}, per_tool_ctx) is None
    met_res = await met_form_fill(
        incident_type="road_incident",
        location="Westminster Bridge",
        time="2026-12-10T14:00:00Z",
        description="Hazardous rear fog lamp misuse",
        tool_context=per_tool_ctx,
    )
    assert met_res["form_type"] == "MET_NON_EMERGENCY_REPORT"

    with hitl_approved():
        psni_res = await psni_form_fill(
            incident_type="road_incident",
            location="Royal Ave, Belfast",
            time="2026-12-10T14:00:00Z",
            description="Obscured registration plate",
        )
        assert psni_res["form_type"] == "PSNI_NON_EMERGENCY_REPORT"

        foia_res = await foia_request(
            public_body="An Garda Síochána",
            request_text="Speed Camera Calibration 2025 logs",
            jurisdiction="ireland",
        )
        assert foia_res["form_type"] == "FOIA_REQUEST_LETTER"
        assert foia_res["public_body"] == "An Garda Síochána"

    # Restricted callback allows once confirmed
    restricted_ctx = _StubToolContext(
        state={"clearance_scope": "restricted", "hitl_confirmed": True},
    )
    assert intel_root_agent.before_tool_callback(adk_tool, {}, restricted_ctx) is None
