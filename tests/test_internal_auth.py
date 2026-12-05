import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.api.health import router as health_router
from app.api.v1.router import router as v1_router, verify_internal_secret
from app.core.config import settings
from app.main import app as fastapi_app


class TestInternalAuthSecurity(unittest.TestCase):
    def test_v1_router_attaches_internal_secret_dependency_while_health_stays_public(self):
        dep_calls = [dep.dependency for dep in v1_router.dependencies]
        self.assertIn(verify_internal_secret, dep_calls)

        openapi_paths = set(fastapi_app.openapi().get("paths", {}).keys())
        self.assertIn("/health", openapi_paths)
        self.assertIn("/internal/v1/ingest", openapi_paths)
        self.assertIn("/internal/v1/chat/triage", openapi_paths)
        self.assertIn("/api/v1/ingest", openapi_paths)

        self.assertFalse(health_router.dependencies)
        health_route = next(r for r in health_router.routes if r.path == "/health")
        self.assertFalse(getattr(health_route, "dependencies", []))

    def test_verify_internal_secret_enforces_header_and_fails_closed_in_prod(self):
        with (
            patch.object(settings, "APP_ENV", "production"),
            patch.object(settings, "INTERNAL_API_SECRET", "super-secret-token"),
        ):
            with self.assertRaises(HTTPException) as missing_ctx:
                verify_internal_secret(None)
            self.assertEqual(missing_ctx.exception.status_code, 401)

            with self.assertRaises(HTTPException) as wrong_ctx:
                verify_internal_secret("wrong-secret")
            self.assertEqual(wrong_ctx.exception.status_code, 403)

            # Matching secret passes cleanly
            self.assertIsNone(verify_internal_secret("super-secret-token"))

        with (
            patch.object(settings, "APP_ENV", "production"),
            patch.object(settings, "INTERNAL_API_SECRET", ""),
        ):
            with self.assertRaises(HTTPException) as unset_ctx:
                verify_internal_secret("anything")
            self.assertEqual(unset_ctx.exception.status_code, 503)

        with (
            patch.object(settings, "APP_ENV", "development"),
            patch.object(settings, "INTERNAL_API_SECRET", ""),
        ):
            # Local dev/test with no secret configured passes cleanly
            self.assertIsNone(verify_internal_secret(None))


if __name__ == "__main__":
    unittest.main()
