import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

AI_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = AI_ROOT.parent
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.graphs.crag.nodes.format_citations import format_citations
from app.graphs.crag.nodes.grade_documents import _chunk_key
from app.graphs.triage.nodes.evaluate_policy import evaluate_policy
from app.main import app as fastapi_app
from app.pipelines.extractor import extract_pdf, extract_pdf_from_bytes
from app.schemas.ingest import IngestRequest
from app.schemas.readPolicy import Citation, ReadResponse
from app.services.ingest_services import download_pdf_bytes, run_ingestion_pipeline
from app.vectorstore.db_client import vector_search
from app.vectorstore.embedding import generate_embeddings


def _load_ingest_module():
    spec = importlib.util.spec_from_file_location(
        "ingest_route_under_test", AI_ROOT / "app" / "api" / "v1" / "ingest.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


ingest_module = _load_ingest_module()
ingest_router = ingest_module.router


class TestIngestSchema(unittest.TestCase):
    def test_accepts_presigned_url_without_mutation(self):
        signed_url = (
            "https://acc123.r2.cloudflarestorage.com/opscopilot-docs/"
            "workspaces/ws1/docs/doc1.pdf?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Signature=deadbeef"
        )
        req = IngestRequest(
            documentId="doc1",
            workspaceId="ws1",
            fileName="Policy.pdf",
            fileUrl=signed_url,
        )
        self.assertEqual(req.fileUrl, signed_url)
        self.assertIsNone(req.filePath)

    def test_accepts_local_file_path_fallback(self):
        req = IngestRequest(
            documentId="doc1",
            workspaceId="ws1",
            fileName="Policy.pdf",
            filePath="/tmp/Policy.pdf",
        )
        self.assertEqual(req.filePath, "/tmp/Policy.pdf")
        self.assertIsNone(req.fileUrl)

    def test_rejects_missing_source_and_non_http_url(self):
        with self.assertRaises(ValidationError):
            IngestRequest(documentId="doc1", workspaceId="ws1", fileName="Policy.pdf")

        with self.assertRaises(ValidationError):
            IngestRequest(
                documentId="doc1",
                workspaceId="ws1",
                fileName="Policy.pdf",
                fileUrl="file:///etc/passwd",
            )

        with self.assertRaises(ValidationError):
            IngestRequest(
                documentId="doc1",
                workspaceId="ws1",
                fileName="Policy.pdf",
                fileUrl="https://",
            )

    def test_normalizes_whitespace_source_and_rejects_blank_metadata(self):
        req = IngestRequest(
            documentId=" doc1 ",
            workspaceId=" ws1 ",
            fileName=" Policy.pdf ",
            fileUrl="   ",
            filePath=" /tmp/Policy.pdf ",
        )
        self.assertEqual(req.documentId, "doc1")
        self.assertEqual(req.workspaceId, "ws1")
        self.assertEqual(req.fileName, "Policy.pdf")
        self.assertIsNone(req.fileUrl)
        self.assertEqual(req.filePath, "/tmp/Policy.pdf")

        for bad_kwargs in (
            {"documentId": "   ", "workspaceId": "ws1", "fileName": "a.pdf", "filePath": "/tmp/a.pdf"},
            {"documentId": "doc1", "workspaceId": "", "fileName": "a.pdf", "filePath": "/tmp/a.pdf"},
            {"documentId": "doc1", "workspaceId": "ws1", "fileName": "   ", "filePath": "/tmp/a.pdf"},
        ):
            with self.assertRaises(ValidationError):
                IngestRequest(**bad_kwargs)


class TestExtractorAndDownload(unittest.TestCase):
    def setUp(self):
        self.sample_pdf = WORKSPACE_ROOT / "docs" / "Refund_and_Cancellation_Policy_2026.pdf"

    def test_extract_pdf_from_bytes_matches_disk_extraction(self):
        disk_result = extract_pdf(self.sample_pdf, self.sample_pdf.name, "doc1", "ws1")
        bytes_result = extract_pdf_from_bytes(
            self.sample_pdf.read_bytes(), self.sample_pdf.name, "doc1", "ws1"
        )
        self.assertEqual(bytes_result["workspace_id"], "ws1")
        self.assertEqual(bytes_result["document_id"], "doc1")
        self.assertEqual(len(bytes_result["pages"]), len(disk_result["pages"]))
        self.assertGreater(len(bytes_result["pages"]), 0)
        self.assertEqual(bytes_result["pages"][0]["text"], disk_result["pages"][0]["text"])

    def test_extract_pdf_from_bytes_rejects_invalid_pdf(self):
        with self.assertRaises(ValueError):
            extract_pdf_from_bytes(b"not-a-pdf", "bad.pdf", "doc1", "ws1")

        with self.assertRaises(ValueError):
            extract_pdf_from_bytes(b"%PDF-1.4\ncorrupt-body", "corrupt.pdf", "doc1", "ws1")

    def test_extract_pdf_accepts_leading_bom_and_rejects_non_pdf_on_disk(self):
        pdf_bytes = self.sample_pdf.read_bytes()
        bom_result = extract_pdf_from_bytes(
            b"\xef\xbb\xbf\n" + pdf_bytes, self.sample_pdf.name, "doc1", "ws1"
        )
        self.assertGreater(len(bom_result["pages"]), 0)

        with tempfile.TemporaryDirectory() as tmpdir:
            fake_pdf = Path(tmpdir) / "fake.pdf"
            fake_pdf.write_bytes(b"<html><body>not a pdf</body></html>")
            with self.assertRaises(ValueError):
                extract_pdf(fake_pdf, "fake.pdf", "doc1", "ws1")


class TestAsyncIngestionPipeline(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.sample_pdf = WORKSPACE_ROOT / "docs" / "Refund_and_Cancellation_Policy_2026.pdf"

    async def test_download_pdf_bytes_validates_response(self):
        pdf_bytes = self.sample_pdf.read_bytes()

        def handler(request: httpx.Request) -> httpx.Response:
            if "ok" in str(request.url):
                return httpx.Response(200, content=pdf_bytes)
            if "notpdf" in str(request.url):
                return httpx.Response(200, content=b"<html>oops</html>")
            if "huge" in str(request.url):
                return httpx.Response(
                    200,
                    content=pdf_bytes,
                    headers={"content-length": str(99999999)},
                )
            return httpx.Response(403, text="Forbidden")

        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport) as client:
            fetched = await download_pdf_bytes("https://r2.example/ok.pdf", client=client)
            self.assertEqual(fetched, pdf_bytes)

            with self.assertRaises(ValueError):
                await download_pdf_bytes("https://r2.example/notpdf.pdf", client=client)

            with self.assertRaises(ValueError):
                await download_pdf_bytes(
                    "https://r2.example/huge.pdf", max_bytes=1024, client=client
                )

            with self.assertRaises(httpx.HTTPStatusError):
                await download_pdf_bytes("https://r2.example/expired.pdf", client=client)

    async def test_download_pdf_bytes_enforces_streaming_limit_without_content_length(self):
        class _ChunkStream(httpx.AsyncByteStream):
            async def __aiter__(self):
                yield b"%PDF-1.4\n"
                yield b"x" * 1024

        def handler(_request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, stream=_ChunkStream())

        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport) as client:
            with self.assertRaises(ValueError):
                await download_pdf_bytes(
                    "https://r2.example/streamed.pdf", max_bytes=256, client=client
                )

    async def test_chunk_and_embedding_metadata_consistency(self):
        pdf_bytes = self.sample_pdf.read_bytes()
        captured_chunks = []

        async def fake_embed(chunks):
            for chunk in chunks:
                chunk["embedding"] = [0.25, 0.5, 0.75]
            return chunks

        async def fake_upsert(workspace_id, document_id, chunks):
            captured_chunks.extend(chunks)
            return len(chunks)

        with (
            patch("app.services.ingest_services.download_pdf_bytes", new=AsyncMock(return_value=pdf_bytes)),
            patch("app.services.ingest_services.generate_embeddings", new=fake_embed),
            patch("app.services.ingest_services.upsert_document_chunks_async", new=fake_upsert),
        ):
            count = await run_ingestion_pipeline(
                IngestRequest(
                    documentId="doc_meta",
                    workspaceId="ws_meta",
                    fileName=self.sample_pdf.name,
                    fileUrl="https://r2.example/workspaces/ws_meta/doc_meta.pdf?sig=1",
                )
            )
            self.assertGreater(count, 0)
            self.assertEqual(len(captured_chunks), count)
            for idx, chunk in enumerate(captured_chunks):
                self.assertEqual(chunk["workspace_id"], "ws_meta")
                self.assertEqual(chunk["document_id"], "doc_meta")
                self.assertEqual(chunk["file_name"], self.sample_pdf.name)
                self.assertIsInstance(chunk["page_number"], int)
                self.assertGreaterEqual(chunk["page_number"], 1)
                self.assertEqual(chunk["chunk_index"], idx)
                self.assertTrue(chunk["text"].strip())
                self.assertEqual(len(chunk["embedding"]), 3)

        bad_client = SimpleNamespace(
            aio=SimpleNamespace(
                models=SimpleNamespace(
                    embed_content=AsyncMock(
                        return_value=SimpleNamespace(embeddings=[])
                    )
                )
            )
        )
        with patch("app.vectorstore.embedding.get_gemini_client", return_value=bad_client):
            with self.assertRaises(RuntimeError):
                await generate_embeddings([{"text": "Refund within 30 days"}])

    async def test_run_ingestion_pipeline_with_url_and_local_fallback(self):
        pdf_bytes = self.sample_pdf.read_bytes()

        async def fake_embed(chunks):
            for chunk in chunks:
                chunk["embedding"] = [0.1, 0.2, 0.3]
            return chunks

        upsert_mock = AsyncMock(side_effect=lambda workspace_id, document_id, chunks: len(chunks))

        with (
            patch("app.services.ingest_services.download_pdf_bytes", new=AsyncMock(return_value=pdf_bytes)),
            patch("app.services.ingest_services.generate_embeddings", new=fake_embed),
            patch("app.services.ingest_services.upsert_document_chunks_async", new=upsert_mock),
        ):
            count_url = await run_ingestion_pipeline(
                IngestRequest(
                    documentId="doc_r2",
                    workspaceId="ws_r2",
                    fileName=self.sample_pdf.name,
                    fileUrl="https://r2.example/workspaces/ws_r2/docs/doc_r2.pdf",
                )
            )
            self.assertGreater(count_url, 0)

            count_local = await run_ingestion_pipeline(
                IngestRequest(
                    documentId="doc_local",
                    workspaceId="ws_local",
                    fileName=self.sample_pdf.name,
                    filePath=str(self.sample_pdf),
                )
            )
            self.assertEqual(count_local, count_url)

        with self.assertRaises(FileNotFoundError):
            await run_ingestion_pipeline(
                IngestRequest(
                    documentId="missing",
                    workspaceId="ws_local",
                    fileName="missing.pdf",
                    filePath=str(WORKSPACE_ROOT / "docs" / "does_not_exist.pdf"),
                )
            )


class TestIngestRoute(unittest.TestCase):
    def setUp(self):
        test_app = FastAPI()
        test_app.include_router(ingest_router, prefix="/internal/v1")
        self.client = TestClient(test_app)

    def test_ingest_endpoint_handles_url_success_and_upstream_errors(self):
        with patch.object(
            ingest_module,
            "run_ingestion_pipeline",
            new=AsyncMock(return_value=9),
        ):
            res = self.client.post(
                "/internal/v1/ingest",
                json={
                    "documentId": "doc1",
                    "workspaceId": "ws1",
                    "fileName": "policy.pdf",
                    "fileUrl": "https://r2.example/workspaces/ws1/docs/doc1.pdf?sig=1",
                },
            )
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["chunksIndexed"], 9)

        req = httpx.Request("GET", "https://r2.example/expired.pdf")
        err_res = httpx.Response(403, request=req)
        with patch.object(
            ingest_module,
            "run_ingestion_pipeline",
            new=AsyncMock(
                side_effect=httpx.HTTPStatusError("Forbidden", request=req, response=err_res)
            ),
        ):
            res = self.client.post(
                "/internal/v1/ingest",
                json={
                    "documentId": "doc1",
                    "workspaceId": "ws1",
                    "fileName": "policy.pdf",
                    "fileUrl": "https://r2.example/expired.pdf",
                },
            )
            self.assertEqual(res.status_code, 502)
            self.assertIn("HTTP 403", res.json()["detail"])

    def test_app_main_imports_and_routes_ingest_with_sanitized_errors(self):
        client = TestClient(fastapi_app)
        signed_url = "https://r2.example/workspaces/ws1/doc1.pdf?X-Amz-Signature=secret123"

        with patch(
            "app.api.v1.ingest.run_ingestion_pipeline",
            new=AsyncMock(return_value=4),
        ):
            res = client.post(
                "/internal/v1/ingest",
                json={
                    "documentId": "doc1",
                    "workspaceId": "ws1",
                    "fileName": "policy.pdf",
                    "fileUrl": signed_url,
                },
            )
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["chunksIndexed"], 4)

        req = httpx.Request("GET", signed_url)
        with patch(
            "app.api.v1.ingest.run_ingestion_pipeline",
            new=AsyncMock(side_effect=httpx.ConnectError(f"Failed connecting to {signed_url}", request=req)),
        ):
            res = client.post(
                "/internal/v1/ingest",
                json={
                    "documentId": "doc1",
                    "workspaceId": "ws1",
                    "fileName": "policy.pdf",
                    "fileUrl": signed_url,
                },
            )
            self.assertEqual(res.status_code, 502)
            self.assertNotIn("secret123", res.json()["detail"])
            self.assertNotIn("X-Amz-Signature", res.json()["detail"])

        with patch(
            "app.api.v1.ingest.run_ingestion_pipeline",
            new=AsyncMock(side_effect=httpx.ReadTimeout("Timed out", request=req)),
        ):
            res = client.post(
                "/internal/v1/ingest",
                json={
                    "documentId": "doc1",
                    "workspaceId": "ws1",
                    "fileName": "policy.pdf",
                    "fileUrl": signed_url,
                },
            )
            self.assertEqual(res.status_code, 504)
            self.assertNotIn("secret123", res.json()["detail"])

        with patch(
            "app.api.v1.ingest.run_ingestion_pipeline",
            new=AsyncMock(side_effect=RuntimeError("GEMINI_API_KEY is not configured")),
        ):
            res = client.post(
                "/internal/v1/ingest",
                json={
                    "documentId": "doc1",
                    "workspaceId": "ws1",
                    "fileName": "policy.pdf",
                    "fileUrl": signed_url,
                },
            )
            self.assertEqual(res.status_code, 500)


class TestVectorStoreAndRetrievalMetadataConsistency(unittest.IsolatedAsyncioTestCase):
    async def test_vector_search_projects_document_and_workspace_metadata(self):
        captured = {}

        class _FakeCollection:
            def aggregate(self, pipeline):
                captured["pipeline"] = pipeline
                return [
                    {
                        "workspace_id": "ws1",
                        "document_id": "doc1",
                        "file_name": "Policy.pdf",
                        "page_number": 1,
                        "chunk_index": 0,
                        "text": "Refunds are eligible within 30 days.",
                        "score": 0.91,
                    }
                ]

        with (
            patch("app.vectorstore.db_client.embed_query", new=AsyncMock(return_value=[0.1, 0.2])),
            patch("app.vectorstore.db_client.get_collection", return_value=_FakeCollection()),
        ):
            results = await vector_search("refund policy", workspace_id="ws1", limit=3)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["document_id"], "doc1")
        self.assertEqual(results[0]["workspace_id"], "ws1")
        project_stage = captured["pipeline"][1]["$project"]
        self.assertEqual(project_stage["workspace_id"], 1)
        self.assertEqual(project_stage["document_id"], 1)
        self.assertEqual(project_stage["file_name"], 1)
        self.assertEqual(project_stage["page_number"], 1)
        self.assertEqual(project_stage["chunk_index"], 1)

        with self.assertRaises(ValueError):
            await vector_search("refund policy", workspace_id="   ")

    async def test_crag_dedup_citations_and_triage_metadata_consistency(self):
        chunk_a = {
            "document_id": "doc_a",
            "file_name": "Policy.pdf",
            "page_number": 1,
            "chunk_index": 0,
            "text": "Section 1: Standard policy text.",
        }
        chunk_b = {
            "document_id": "doc_b",
            "file_name": "Policy.pdf",
            "page_number": 1,
            "chunk_index": 0,
            "text": "Section 1: Standard policy text.",
        }
        self.assertNotEqual(_chunk_key(chunk_a), _chunk_key(chunk_b))

        formatted = format_citations(
            {
                "generated_answer": "Eligible under policy [Ref-1].",
                "relevant_documents": [
                    {
                        "file_name": None,
                        "page_number": None,
                        "chunk_index": None,
                        "text": "Refunds within 30 days.",
                    }
                ],
            }
        )
        citation = Citation(**formatted["citations"][0])
        self.assertEqual(citation.ref_tag, "[Ref-1]")
        self.assertEqual(citation.file_name, "Unknown")
        self.assertEqual(citation.page_number, 1)
        self.assertEqual(citation.chunk_index, 0)

        captured_prompts = []

        async def fake_generate_content(**kwargs):
            captured_prompts.append(kwargs["contents"])
            return SimpleNamespace(
                text='{"determination": "eligible", "rule_cited": "Section 1", "reasoning": "Matches policy."}'
            )

        fake_client = SimpleNamespace(
            aio=SimpleNamespace(
                models=SimpleNamespace(generate_content=fake_generate_content)
            )
        )
        crag_mock = ReadResponse(
            status="success",
            answer="Eligible [Ref-1]",
            citations=[citation],
            retrieval_quality="sufficient",
            retry_count=0,
        )
        with (
            patch("app.graphs.triage.nodes.evaluate_policy.run_crag_pipeline", new=AsyncMock(return_value=crag_mock)),
            patch("app.graphs.triage.nodes.evaluate_policy.get_gemini_client", return_value=fake_client),
        ):
            eval_out = await evaluate_policy(
                {
                    "workspace_id": "ws1",
                    "ticket_category": "billing",
                    "priority": "high",
                    "extracted_plan": "Annual Pro",
                    "issue_summary": "Requesting refund",
                }
            )

        self.assertEqual(eval_out["policy_determination"], "eligible")
        self.assertEqual(len(eval_out["policy_evidence"]), 1)
        self.assertIn("[Ref-1] Unknown (Page 1):", captured_prompts[0])
        self.assertNotIn("[[Ref-1]]", captured_prompts[0])


if __name__ == "__main__":
    unittest.main()
