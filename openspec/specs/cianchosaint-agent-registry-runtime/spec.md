# cianchosaint-agent-registry-runtime Specification

## Purpose

`cianchosaint-agent-registry-runtime` provides the canonical runtime surface for wiring every cianchosaint ADK agent to the CopilotKit runtime + the AG-UI 17-event protocol. It mirrors cianfhoghlaim's `agents/integrations/agent_registry_runtime.py` + `agents/integrations/agent_ui_bridge.py`:

- `register_all_agents_with_copilotkit()` — calls `register_adk_agent(agent, name=name)` for every entry in `AGENT_FACTORY_REGISTRY`
- `collect_all_agui_events()` — collects the registration events emitted by `ag-ui-adk`
- `build_copilotkit_runtime_config()` — produces the canonical CopilotKit runtime configuration
- `structuredFunctionTool(func)` — wraps any `async def` Pydantic v2 Structured Output function as a Google ADK `FunctionTool`

## Requirements

### Requirement: The 3-helper runtime surface

The system SHALL provide a module at `agents/integrations/agent_registry_runtime.py` with 3 helpers:

1. `register_all_agents_with_copilotkit()` — calls `register_adk_agent(agent, name=name)` for every entry in `AGENT_FACTORY_REGISTRY`
2. `collect_all_agui_events()` — collects the registration events emitted by `ag-ui-adk`
3. `build_copilotkit_runtime_config()` — produces the canonical CopilotKit runtime configuration

#### Scenario: Every AGENT_FACTORY_REGISTRY entry is registered

- **WHEN** the operator calls `register_all_agents_with_copilotkit()`
- **THEN** every entry in `AGENT_FACTORY_REGISTRY` SHALL be wrapped as an `ag-ui-adk.ADKAgent`
- **AND** the wrapper SHALL be registered with the CopilotKit runtime

#### Scenario: The runtime config is canonical

- **WHEN** the operator calls `build_copilotkit_runtime_config()`
- **THEN** the returned dict SHALL contain `agents` (every registered agent), `tools` (every FunctionTool wrapper), `metadata` (the runtime metadata)
- **AND** the structure SHALL be compatible with the cianfhoghlaim-style CopilotKit runtime

### Requirement: The structuredFunctionTool wrapper

The system SHALL provide a `structuredFunctionTool(func)` wrapper in `agents/integrations/structured_function_tool.py` that takes any `async def` Pydantic v2 Structured Output function and exposes it as a Google ADK `FunctionTool`.

#### Scenario: Every async Pydantic v2 Structured Output function is wrapped

- **WHEN** the operator calls `structuredFunctionTool(some_async_function)`
- **THEN** the returned wrapper SHALL have `.name` (the function name), `.description` (the docstring), and `.parameters` (the type signature)
- **AND** calling `await wrapper.run_async(**kwargs)` SHALL execute the Pydantic v2 Structured Output function and return its result

#### Scenario: The LangfusePromptResolver hook is preserved

- **WHEN** the structuredFunctionTool wrapper is created
- **THEN** the wrapper SHALL register with the LangfusePromptResolver (per `cianchosaint-langfuse-prompt-management-v1`) so the Langfuse prompt name is the canonical lookup key

### Requirement: Backward compatibility with CianchosaintAgentBase

The system SHALL preserve the existing `CianchosaintAgentBase.get_active_model()` API and the OSINT allowlist gate.

#### Scenario: get_active_model() still works

- **WHEN** the operator calls `ga_root_agent_instance.get_active_model()`
- **THEN** the method SHALL return the canonical model string (delegated to the factory's `model_for(model_alias)` helper)
- **AND** no behaviour change vs the previous implementation

#### Scenario: OSINT allowlist gate is preserved

- **WHEN** the operator calls any of the factory-built agents
- **THEN** the agent SHALL preserve the existing `CianchosaintAgentBase.check_osint_source()` gate (no behaviour change vs the previous manual instantiation)

### Requirement: The `ag_ui_registration_event` helper

The system SHALL provide an `ag_ui_registration_event(agent_name, metadata)` helper in `agents/cianchosaint/tools/__init__.py` that emits the canonical AG-UI registration event for an agent.

#### Scenario: The helper emits a valid event

- **WHEN** the operator calls `ag_ui_registration_event(agent_name="ga_root_agent", metadata={"jurisdiction": "Republic of Ireland"})`
- **THEN** the returned dict SHALL contain `agent_name`, `metadata`, `event_type="agent_registered"`, and `timestamp` (ISO 8601)
- **AND** the dict SHALL be serializable to JSON
