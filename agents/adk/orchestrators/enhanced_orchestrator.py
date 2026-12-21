"""Enhanced Orchestrator — AG-UI 1.0 Event Streaming & Task Lifecycle (`agents.adk.orchestrators.enhanced_orchestrator`)."""
from __future__ import annotations

import logging
import time
import uuid
from collections.abc import AsyncGenerator, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any, ClassVar

from agents.core.memory import get_default_memory_layer

from .root_agent import AgentContext, AgentDomain, AgentResponse, RootAgent

logger = logging.getLogger(__name__)


class TaskStatus(Enum):
    """Status of an orchestrated task."""

    PENDING = "pending"
    ROUTING = "routing"
    EXECUTING = "executing"
    VALIDATING = "validating"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class AgentTask:
    """A task assigned to an agent with full lifecycle tracking."""

    id: str
    domain: AgentDomain
    prompt: str
    context: dict[str, Any] = field(default_factory=dict)
    status: TaskStatus = TaskStatus.PENDING
    result: AgentResponse | None = None
    error: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_ms: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "domain": self.domain.value,
            "prompt": self.prompt[:200],
            "status": self.status.value,
            "error": self.error,
            "duration_ms": self.duration_ms,
        }


@dataclass
class OrchestratorState:
    """State of the orchestrator during execution."""

    run_id: str
    session_id: str
    current_task: AgentTask | None = None
    task_history: list[AgentTask] = field(default_factory=list)
    accumulated_context: dict[str, Any] = field(default_factory=dict)
    user_preferences: dict[str, Any] = field(default_factory=dict)
    memory_results: list[dict[str, Any]] = field(default_factory=list)

    def to_snapshot(self) -> dict[str, Any]:
        return {
            "runId": self.run_id,
            "sessionId": self.session_id,
            "tasksCompleted": len([t for t in self.task_history if t.status == TaskStatus.COMPLETED]),
            "tasksFailed": len([t for t in self.task_history if t.status == TaskStatus.FAILED]),
            "currentDomain": self.current_task.domain.value if self.current_task else None,
            "memoryResultsCount": len(self.memory_results),
        }


@dataclass
class ClassifiedIntent:
    """Classified user intent with entities."""

    primary_domain: AgentDomain
    secondary_domains: list[AgentDomain]
    requires_validation: bool
    confidence: float
    extracted_entities: dict[str, Any]


class EnhancedIntentClassifier:
    """Enhanced intent classifier with entity extraction."""

    DOMAIN_PATTERNS: ClassVar[dict[AgentDomain, list[str]]] = {
        AgentDomain.CURRICULUM: [
            "curriculum", "syllabus", "learning outcome", "strand", "subject",
            "junior cycle", "leaving cert", "primary", "secondary",
            "specification", "assessment", "exam", "test", "marking scheme",
            "siollabas", "curaclam", "toradh foghlama",
            "search", "find", "look for", "documents",
        ],
        AgentDomain.GEOSPATIAL: [
            "map", "location", "where", "near", "nearby", "boundary",
            "gaeltacht", "county", "region", "area", "district",
            "school location", "dialect region", "pronunciation area",
            "ca bhfuil", "in aice le", "ceantar",
        ],
        AgentDomain.TRANSLATION: [
            "translate", "translation", "irish", "welsh", "gaelic",
            "convert", "how do you say", "what is", "in irish",
            "aistrigh", "aistriuchán", "gaeilge", "cymraeg",
            "check", "validate", "correct", "verify",
        ],
        AgentDomain.CORPUS: [
            "folklore", "story", "tale", "tradition", "custom",
            "duchas", "seanchas", "bealoideas", "sceal",
            "song", "amhran", "proverb", "seanfhocal",
            "schools collection", "bailiuchan na scol",
        ],
        AgentDomain.STATISTICS: [
            "statistics", "data", "numbers", "percentage", "rate",
            "comparison", "compare", "trend", "change", "analysis",
            "enrolment", "attainment", "performance",
            "staitistici", "sonrai", "comparaid",
        ],
    }

    ENTITY_PATTERNS: ClassVar[dict[str, list[str]]] = {
        "subject": [
            "mathematics", "maths", "english", "irish", "gaeilge",
            "science", "history", "geography", "computer science",
            "welsh", "scottish gaelic", "french", "german", "spanish",
            "music", "art", "physical education", "religion",
        ],
        "education_level": [
            "primary", "junior cycle", "junior cert", "senior cycle",
            "leaving cert", "gcse", "a level", "a-level", "third level",
            "university", "further education",
        ],
        "document_type": [
            "curriculum", "specification", "examiner report",
            "marking scheme", "guidelines", "exam paper", "syllabus",
            "learning outcomes", "assessment criteria",
        ],
        "nation": [
            "ireland", "irish", "scotland", "scottish", "wales", "welsh",
            "england", "english", "northern ireland", "uk",
        ],
        "language": [
            "irish", "gaeilge", "welsh", "cymraeg", "scottish gaelic",
            "gaidhlig", "manx", "gaelg", "english", "bearla",
        ],
    }

    def classify(self, query: str, context: AgentContext | None = None) -> ClassifiedIntent:
        query_lower = query.lower()
        domain_scores: dict[AgentDomain, float] = {}
        for domain, patterns in self.DOMAIN_PATTERNS.items():
            score = sum(1 for p in patterns if p in query_lower)
            domain_scores[domain] = score / len(patterns) if patterns else 0.0

        primary_domain = max(domain_scores, key=lambda d: domain_scores[d])
        confidence = domain_scores[primary_domain]
        if confidence < 0.05:
            primary_domain = AgentDomain.GENERAL
            confidence = 0.3

        threshold = confidence * 0.5
        secondary_domains = [
            domain
            for domain, score in domain_scores.items()
            if domain != primary_domain and score >= threshold
        ]
        requires_validation = any(
            p in query_lower for p in ("irish", "gaeilge", "as gaeilge", "translate", "check")
        )
        entities = self._extract_entities(query_lower)
        if context:
            if context.nation and "nation" not in entities:
                entities["nation"] = context.nation
            if context.language and "language" not in entities:
                entities["language"] = context.language

        return ClassifiedIntent(
            primary_domain=primary_domain,
            secondary_domains=secondary_domains,
            requires_validation=requires_validation,
            confidence=confidence,
            extracted_entities=entities,
        )

    def _extract_entities(self, query: str) -> dict[str, Any]:
        entities: dict[str, Any] = {}
        for entity_type, patterns in self.ENTITY_PATTERNS.items():
            for pattern in patterns:
                if pattern in query:
                    entities[entity_type] = pattern
                    break
        return entities


class AGUIEventEmitter:
    """Emits AG-UI 1.0 protocol events for frontend integration."""

    @staticmethod
    def emit(event_type: str, data: dict[str, Any]) -> dict[str, Any]:
        return {
            "type": event_type,
            "timestamp": datetime.now(tz=UTC).isoformat(),
            **data,
        }

    @staticmethod
    def run_started(run_id: str, session_id: str, agent_name: str, query: str) -> dict[str, Any]:
        return AGUIEventEmitter.emit(
            "RUN_STARTED",
            {
                "runId": run_id,
                "sessionId": session_id,
                "agentName": agent_name,
                "inputMessage": query,
            },
        )

    @staticmethod
    def run_finished(run_id: str, output: Any) -> dict[str, Any]:
        return AGUIEventEmitter.emit(
            "RUN_FINISHED",
            {
                "runId": run_id,
                "output": output if isinstance(output, (str, dict)) else str(output),
            },
        )

    @staticmethod
    def run_error(
        run_id: str,
        error: str,
        code: str = "AGENT_ERROR",
        recoverable: bool = True,
    ) -> dict[str, Any]:
        return AGUIEventEmitter.emit(
            "RUN_ERROR",
            {
                "runId": run_id,
                "error": error,
                "errorCode": code,
                "recoverable": recoverable,
            },
        )

    @staticmethod
    def step_started(step_id: str, step_name: str, step_type: str = "agent") -> dict[str, Any]:
        return AGUIEventEmitter.emit(
            "STEP_STARTED",
            {"stepId": step_id, "stepName": step_name, "stepType": step_type},
        )

    @staticmethod
    def step_finished(
        step_id: str,
        step_name: str,
        duration_ms: int,
        output: Any = None,
    ) -> dict[str, Any]:
        return AGUIEventEmitter.emit(
            "STEP_FINISHED",
            {
                "stepId": step_id,
                "stepName": step_name,
                "durationMs": duration_ms,
                "output": output,
            },
        )

    @staticmethod
    def text_message_start(message_id: str, role: str = "assistant") -> dict[str, Any]:
        return AGUIEventEmitter.emit(
            "TEXT_MESSAGE_START",
            {"messageId": message_id, "role": role},
        )

    @staticmethod
    def text_message_content(message_id: str, delta: str) -> dict[str, Any]:
        return AGUIEventEmitter.emit(
            "TEXT_MESSAGE_CONTENT",
            {"messageId": message_id, "delta": delta},
        )

    @staticmethod
    def text_message_end(message_id: str) -> dict[str, Any]:
        return AGUIEventEmitter.emit("TEXT_MESSAGE_END", {"messageId": message_id})

    @staticmethod
    def state_snapshot(state: dict[str, Any]) -> dict[str, Any]:
        return AGUIEventEmitter.emit("STATE_SNAPSHOT", {"state": state})

    @staticmethod
    def tool_call_start(tool_call_id: str, tool_name: str) -> dict[str, Any]:
        return AGUIEventEmitter.emit(
            "TOOL_CALL_START",
            {"toolCallId": tool_call_id, "toolName": tool_name},
        )

    @staticmethod
    def tool_call_args(tool_call_id: str, args: dict[str, Any]) -> dict[str, Any]:
        return AGUIEventEmitter.emit(
            "TOOL_CALL_ARGS",
            {"toolCallId": tool_call_id, "args": args},
        )

    @staticmethod
    def tool_call_end(tool_call_id: str, result: Any = None) -> dict[str, Any]:
        return AGUIEventEmitter.emit(
            "TOOL_CALL_END",
            {"toolCallId": tool_call_id, "result": result},
        )


class EnhancedOrchestrator:
    """Enhanced orchestrator with full AG-UI 1.0 event streaming and MemoryLayer lookup."""

    def __init__(
        self,
        root_agent: RootAgent | None = None,
        classifier: EnhancedIntentClassifier | None = None,
    ) -> None:
        self.root_agent = root_agent or RootAgent()
        self.classifier = classifier or EnhancedIntentClassifier()
        self.emit = AGUIEventEmitter()
        self._memory_service: Any = None

    def _get_memory_service(self) -> Any:
        if self._memory_service is None:
            self._memory_service = get_default_memory_layer()
        return self._memory_service

    async def process_with_events(
        self,
        query: str,
        context: AgentContext | None = None,
        session_id: str | None = None,
        stream_callback: Callable[[dict[str, Any]], None] | None = None,
    ) -> AsyncGenerator[dict[str, Any]]:
        run_id = str(uuid.uuid4())
        session_id = session_id or str(uuid.uuid4())
        if context is None:
            context = AgentContext(query=query, session_id=session_id)

        state = OrchestratorState(
            run_id=run_id,
            session_id=session_id,
            user_preferences=context.metadata.get("preferences", {}),
        )

        event = self.emit.run_started(run_id, session_id, "enhanced_orchestrator", query)
        yield event
        if stream_callback:
            stream_callback(event)

        try:
            step_id = f"{run_id}-classify"
            yield self.emit.step_started(step_id, "intent_classification", "orchestrator")
            start = time.time()
            intent = self.classifier.classify(query, context)
            duration_ms = int((time.time() - start) * 1000)
            yield self.emit.step_finished(
                step_id,
                "intent_classification",
                duration_ms,
                {
                    "primaryDomain": intent.primary_domain.value,
                    "confidence": intent.confidence,
                    "entities": intent.extracted_entities,
                    "requiresValidation": intent.requires_validation,
                },
            )

            memory = self._get_memory_service()
            if memory is not None:
                step_id = f"{run_id}-memory"
                yield self.emit.step_started(step_id, "memory_retrieval", "memory")
                start = time.time()
                try:
                    hits = await memory.search(query=query, top_k=5)
                    state.memory_results = [
                        {
                            "content": h.get("content", "") if isinstance(h, dict) else str(h),
                            "score": h.get("score", 1.0) if isinstance(h, dict) else 1.0,
                        }
                        for h in hits
                    ]
                except Exception as exc:
                    logger.debug("Memory search skipped: %s", exc)
                    state.memory_results = []
                duration_ms = int((time.time() - start) * 1000)
                yield self.emit.step_finished(
                    step_id,
                    "memory_retrieval",
                    duration_ms,
                    {"resultsCount": len(state.memory_results)},
                )
                if state.memory_results:
                    state.accumulated_context["memory"] = state.memory_results

            task = AgentTask(
                id=f"{run_id}-primary",
                domain=intent.primary_domain,
                prompt=query,
                context={**state.accumulated_context, "entities": intent.extracted_entities},
                status=TaskStatus.PENDING,
            )
            state.current_task = task

            async for ev in self._execute_task(task, context, state):
                yield ev
                if stream_callback:
                    stream_callback(ev)

            if intent.requires_validation and task.status == TaskStatus.COMPLETED:
                validation_task = AgentTask(
                    id=f"{run_id}-validate",
                    domain=AgentDomain.TRANSLATION,
                    prompt=f"Validate Irish language content: {task.result.content if task.result else ''}",
                    context={"original_task": task.to_dict()},
                    status=TaskStatus.PENDING,
                )
                async for ev in self._execute_task(
                    validation_task,
                    AgentContext(query=validation_task.prompt, session_id=session_id),
                    state,
                    is_validation=True,
                ):
                    yield ev
                    if stream_callback:
                        stream_callback(ev)

            yield self.emit.state_snapshot(state.to_snapshot())
            final_output = task.result.content if task.result else None
            yield self.emit.run_finished(run_id, final_output)
        except Exception as exc:
            logger.error("Orchestrator error: %s", exc)
            yield self.emit.run_error(run_id, str(exc), "ORCHESTRATOR_ERROR", True)

    async def _execute_task(
        self,
        task: AgentTask,
        context: AgentContext,
        state: OrchestratorState,
        is_validation: bool = False,
    ) -> AsyncGenerator[dict[str, Any]]:
        task.status = TaskStatus.EXECUTING
        task.started_at = datetime.now(tz=UTC)
        step_name = f"{task.domain.value}_{'validation' if is_validation else 'agent'}"
        yield self.emit.step_started(task.id, step_name, "agent")

        try:
            agent = self.root_agent._get_agent(task.domain)
            message_id = f"{task.id}-msg"
            yield self.emit.text_message_start(message_id)

            if hasattr(agent, "stream"):
                accumulated = ""
                async for chunk in agent.stream(context):
                    delta = chunk if isinstance(chunk, str) else getattr(chunk, "content", str(chunk))
                    yield self.emit.text_message_content(message_id, delta)
                    accumulated += delta
                task.result = AgentResponse(content=accumulated, domain=task.domain)
            else:
                raw = await agent.process(context)
                response = (
                    raw
                    if isinstance(raw, AgentResponse)
                    else AgentResponse(content=getattr(raw, "content", str(raw)), domain=task.domain)
                )
                task.result = response
                yield self.emit.text_message_content(message_id, response.content)

            yield self.emit.text_message_end(message_id)
            task.status = TaskStatus.COMPLETED
        except Exception as exc:
            task.status = TaskStatus.FAILED
            task.error = str(exc)
            logger.error("Task execution failed: %s", exc)
            yield self.emit.run_error(
                state.run_id,
                str(exc),
                f"{task.domain.value.upper()}_AGENT_ERROR",
                True,
            )
        finally:
            task.completed_at = datetime.now(tz=UTC)
            if task.started_at and task.completed_at:
                task.duration_ms = int((task.completed_at - task.started_at).total_seconds() * 1000)
            state.task_history.append(task)
            if task.result:
                state.accumulated_context[f"{task.domain.value}_result"] = task.result.content
            yield self.emit.step_finished(
                task.id,
                step_name,
                task.duration_ms,
                {"content": task.result.content[:500] if task.result else None},
            )

    async def process(self, context: AgentContext) -> AgentResponse:
        response: AgentResponse | None = None
        async for event in self.process_with_events(
            query=context.query,
            context=context,
            session_id=context.session_id,
        ):
            if event["type"] == "TEXT_MESSAGE_CONTENT":
                if response is None:
                    response = AgentResponse(content="", domain=AgentDomain.GENERAL)
                response.content += event.get("delta", "")
            elif event["type"] == "STATE_SNAPSHOT" and response is not None:
                response.metadata["state"] = event.get("state", {})

        return response or AgentResponse(content="No response generated", domain=AgentDomain.GENERAL)


class ValidationWorkflow:
    """Multi-agent validation workflow for Celtic language content."""

    def __init__(self, orchestrator: EnhancedOrchestrator) -> None:
        self.orchestrator = orchestrator

    async def validate_content(
        self,
        content: str,
        language: str = "irish",
        session_id: str | None = None,
    ) -> AsyncGenerator[dict[str, Any]]:
        run_id = str(uuid.uuid4())
        session_id = session_id or str(uuid.uuid4())
        yield self.orchestrator.emit.run_started(run_id, session_id, "validation_workflow", content[:100])

        validation_stages = [
            ("grammar_check", f"Check grammar and spelling in {language}: {content}"),
            ("terminology_verify", f"Verify terminology is correct for {language}: {content}"),
            ("style_review", f"Review style consistency for {language}: {content}"),
        ]

        for stage_name, prompt in validation_stages:
            step_id = f"{run_id}-{stage_name}"
            yield self.orchestrator.emit.step_started(step_id, stage_name, "validation")
            start = time.time()
            ctx = AgentContext(query=prompt, language=language, session_id=session_id)
            try:
                resp = await self.orchestrator.root_agent.process(ctx)
                duration_ms = int((time.time() - start) * 1000)
                yield self.orchestrator.emit.step_finished(
                    step_id,
                    stage_name,
                    duration_ms,
                    {
                        "passed": "error" not in resp.content.lower(),
                        "feedback": resp.content[:200],
                    },
                )
            except Exception as exc:
                duration_ms = int((time.time() - start) * 1000)
                yield self.orchestrator.emit.step_finished(
                    step_id,
                    stage_name,
                    duration_ms,
                    {"passed": False, "error": str(exc)},
                )

        yield self.orchestrator.emit.run_finished(run_id, {"validated": True})


def create_enhanced_orchestrator(root_agent: RootAgent | None = None) -> EnhancedOrchestrator:
    return EnhancedOrchestrator(root_agent=root_agent)


_orchestrator: EnhancedOrchestrator | None = None


def get_enhanced_orchestrator() -> EnhancedOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = create_enhanced_orchestrator()
    return _orchestrator


def create_validation_workflow(orchestrator: EnhancedOrchestrator | None = None) -> ValidationWorkflow:
    return ValidationWorkflow(orchestrator or get_enhanced_orchestrator())


def enhance_root_agent(root_agent: RootAgent) -> EnhancedOrchestrator:
    return EnhancedOrchestrator(root_agent=root_agent)


__all__ = [
    "AGUIEventEmitter",
    "AgentTask",
    "ClassifiedIntent",
    "EnhancedIntentClassifier",
    "EnhancedOrchestrator",
    "OrchestratorState",
    "TaskStatus",
    "ValidationWorkflow",
    "create_enhanced_orchestrator",
    "create_validation_workflow",
    "enhance_root_agent",
    "get_enhanced_orchestrator",
]
