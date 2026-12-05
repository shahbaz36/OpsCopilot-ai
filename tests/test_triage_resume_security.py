import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import HTTPException
from langgraph.checkpoint.memory import MemorySaver
from pydantic import ValidationError

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

# Prevent import-time MongoDB network DNS lookup inside app.graphs.triage.graph
with (
    patch("app.core.database.get_mongo_client", return_value=MagicMock()),
    patch("langgraph.checkpoint.mongodb.MongoDBSaver", return_value=MemorySaver()),
):
    from app.api.v1 import triage as triage_route_module
    from app.main import app as fastapi_app
    from app.schemas.triage import TriageRequest, TriageResumeRequest
    from app.services import triage_services


def _run_coro(coro):
    """Steps a coroutine that awaits synchronous/AsyncMock awaitables without OS sockets."""
    try:
        while True:
            coro.send(None)
    except StopIteration as stop:
        return stop.value


class TestTriageResumeWorkspaceSecurity(unittest.TestCase):
    def test_v1_router_exposes_triage_resume_route(self):
        schema = fastapi_app.openapi()
        paths = schema.get("paths", {})
        self.assertIn("/internal/v1/chat/triage/resume", paths)
        self.assertIn("post", paths["/internal/v1/chat/triage/resume"])
        resume_schema = schema["components"]["schemas"]["TriageResumeRequest"]
        self.assertIn("workspace_id", resume_schema.get("required", []))

    def test_resume_schema_requires_non_empty_workspace_and_thread(self):
        with self.assertRaises(ValidationError):
            TriageResumeRequest(thread_id="thread_ws1_T-10001", action="approve")

        with self.assertRaises(ValidationError):
            TriageResumeRequest(
                workspace_id="   ",
                thread_id="thread_ws1_T-10001",
                action="approve",
            )

        with self.assertRaises(ValidationError):
            TriageResumeRequest(
                workspace_id="ws1",
                thread_id="   ",
                action="approve",
            )

        valid = TriageResumeRequest(
            workspace_id=" ws1 ",
            thread_id=" thread_ws1_T-10001 ",
            action="approve",
        )
        self.assertEqual(valid.workspace_id, "ws1")
        self.assertEqual(valid.thread_id, "thread_ws1_T-10001")

    def test_resume_rejects_missing_thread_with_404(self):
        missing_snapshot = SimpleNamespace(
            values={},
            next=(),
            created_at=None,
            interrupts=(),
        )
        fake_graph = SimpleNamespace(
            aget_state=AsyncMock(return_value=missing_snapshot),
            ainvoke=AsyncMock(),
        )

        payload = TriageResumeRequest(
            workspace_id="ws1",
            thread_id="thread_ws1_missing",
            action="approve",
        )
        with patch.object(triage_services, "triage_graph", fake_graph):
            with self.assertRaises(HTTPException) as ctx:
                _run_coro(triage_route_module.resume_triage_route(payload))

        self.assertEqual(ctx.exception.status_code, 404)
        fake_graph.ainvoke.assert_not_awaited()

    def test_resume_rejects_cross_workspace_access_with_403(self):
        paused_snapshot = SimpleNamespace(
            values={"workspace_id": "ws_owner"},
            next=("human_review_interrupt",),
            created_at="2026-12-05T12:00:00Z",
            interrupts=(SimpleNamespace(value={"draft_response": "hi"}),),
        )
        fake_graph = SimpleNamespace(
            aget_state=AsyncMock(return_value=paused_snapshot),
            ainvoke=AsyncMock(),
        )

        payload = TriageResumeRequest(
            workspace_id="ws_attacker",
            thread_id="thread_ws_owner_T-10001",
            action="approve",
        )
        with patch.object(triage_services, "triage_graph", fake_graph):
            with self.assertRaises(HTTPException) as ctx:
                _run_coro(triage_route_module.resume_triage_route(payload))

        self.assertEqual(ctx.exception.status_code, 403)
        fake_graph.ainvoke.assert_not_awaited()

    def test_resume_rejects_prefix_mismatch_when_state_lacks_workspace_id(self):
        legacy_snapshot = SimpleNamespace(
            values={"ticket_category": "billing"},
            next=("human_review_interrupt",),
            created_at="2026-12-05T12:00:00Z",
            interrupts=(SimpleNamespace(value={"draft_response": "hi"}),),
        )
        fake_graph = SimpleNamespace(
            aget_state=AsyncMock(return_value=legacy_snapshot),
            ainvoke=AsyncMock(),
        )

        payload = TriageResumeRequest(
            workspace_id="ws_attacker",
            thread_id="thread_ws_owner_T-10001",
            action="approve",
        )
        with patch.object(triage_services, "triage_graph", fake_graph):
            with self.assertRaises(HTTPException) as ctx:
                _run_coro(triage_route_module.resume_triage_route(payload))

        self.assertEqual(ctx.exception.status_code, 403)
        fake_graph.ainvoke.assert_not_awaited()

    def test_resume_rejects_already_completed_thread_with_409(self):
        done_snapshot = SimpleNamespace(
            values={"workspace_id": "ws1"},
            next=(),
            created_at="2026-12-05T12:00:00Z",
            interrupts=(),
        )
        fake_graph = SimpleNamespace(
            aget_state=AsyncMock(return_value=done_snapshot),
            ainvoke=AsyncMock(),
        )

        payload = TriageResumeRequest(
            workspace_id="ws1",
            thread_id="thread_ws1_T-10001",
            action="approve",
        )
        with patch.object(triage_services, "triage_graph", fake_graph):
            with self.assertRaises(HTTPException) as ctx:
                _run_coro(triage_route_module.resume_triage_route(payload))

        self.assertEqual(ctx.exception.status_code, 409)
        fake_graph.ainvoke.assert_not_awaited()

    def test_resume_succeeds_for_matching_workspace_and_paused_thread(self):
        paused_snapshot = SimpleNamespace(
            values={"workspace_id": "ws1"},
            next=("human_review_interrupt",),
            created_at="2026-12-05T12:00:00Z",
            interrupts=(SimpleNamespace(value={"draft_response": "Draft"}),),
        )
        fake_graph = SimpleNamespace(
            aget_state=AsyncMock(return_value=paused_snapshot),
            ainvoke=AsyncMock(
                return_value={
                    "execution_result": "dispatched",
                    "draft_response": "Approved reply",
                }
            ),
        )

        payload = TriageResumeRequest(
            workspace_id="ws1",
            thread_id="thread_ws1_T-10001",
            action="approve",
            edited_response="Approved reply",
            reviewer_id="user1",
        )
        with patch.object(triage_services, "triage_graph", fake_graph):
            res = _run_coro(triage_route_module.resume_triage_route(payload))

        self.assertEqual(res.status, "completed")
        self.assertEqual(res.execution_result, "dispatched")
        self.assertEqual(res.final_response, "Approved reply")
        fake_graph.ainvoke.assert_awaited_once()

    def test_initiate_without_ticket_id_generates_unique_threads(self):
        fake_graph = SimpleNamespace(
            ainvoke=AsyncMock(
                return_value={
                    "__interrupt__": [True],
                    "ticket_category": "billing",
                    "priority": "medium",
                    "issue_summary": "Refund",
                }
            )
        )

        with patch.object(triage_services, "triage_graph", fake_graph):
            res1 = _run_coro(
                triage_services.initiate_triage(
                    TriageRequest(workspace_id="ws1", raw_email="Email 1")
                )
            )
            res2 = _run_coro(
                triage_services.initiate_triage(
                    TriageRequest(workspace_id="ws1", raw_email="Email 2")
                )
            )

        self.assertNotEqual(res1.thread_id, res2.thread_id)
        self.assertTrue(res1.thread_id.startswith("thread_ws1_"))
        self.assertFalse(res1.thread_id.endswith("_new"))


if __name__ == "__main__":
    unittest.main()
