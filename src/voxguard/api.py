"""HTTP API (Starlette + Pydantic) and static hosting for the dashboard."""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
from pathlib import Path

from pydantic import ValidationError
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse, PlainTextResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from . import __version__, pii, reports
from .models import CallIn, Status
from .pipeline import Auditor
from .repository import DuplicateConflict, Repository

log = logging.getLogger("voxguard")
MAX_BODY = 2_000_000
MAX_BATCH = 100
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


def _error(status: int, message: str, details: list | None = None) -> JSONResponse:
    return JSONResponse({"error": message, "details": details or []}, status_code=status)


class ApiError(Exception):
    def __init__(self, status: int, message: str, details: list | None = None) -> None:
        super().__init__(message)
        self.status, self.message, self.details = status, message, details


async def _json_body(request: Request):
    expected = request.app.state.api_key
    if expected and not hmac.compare_digest(request.headers.get("x-api-key", "").encode(), expected.encode()):
        raise ApiError(401, "missing or invalid API key")
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BODY:
            raise ApiError(413, "request body too large")
    try:
        return json.loads(body)
    except (ValueError, RecursionError):
        raise ApiError(400, "body must be valid JSON") from None


def _parse(data) -> CallIn:
    try:
        call = CallIn.model_validate(data)
    except ValidationError as error:
        # Never echo input values back: they may contain PII.
        raise ApiError(422, "invalid call", [
            {"field": ".".join(map(str, e["loc"])), "message": e["msg"]}
            for e in error.errors(include_input=False, include_url=False)]) from None
    if pii.detect(call.call_id) or pii.detect(call.agent_id):
        raise ApiError(422, "call_id and agent_id must not contain personal data")
    return call


def _ingest(app: Starlette, call: CallIn) -> tuple[dict, bool]:
    # Keyed hash: detects changed resubmissions without allowing PII to be guessed from the database.
    digest = hmac.new(app.state.hash_key, call.model_dump_json().encode(), hashlib.sha256).hexdigest()
    existing = app.state.repo.find(call.call_id)
    if existing:
        if existing[0] != digest:
            raise DuplicateConflict(call.call_id)
        return existing[1], False
    audit, created = app.state.repo.save(app.state.auditor.audit(call), digest)
    if created and audit["alert"]:
        log.warning("ALERT call=%s risk=%s violations=%d",
                    audit["call_id"], audit["risk_level"], len(audit["violations"]))
    return audit, created


async def create_call(request: Request):
    call = _parse(await _json_body(request))
    audit, created = await run_in_threadpool(_ingest, request.app, call)
    return JSONResponse(audit, status_code=201 if created else 200)


async def create_batch(request: Request):
    data = await _json_body(request)
    if not isinstance(data, list) or not 1 <= len(data) <= MAX_BATCH:
        raise ApiError(422, f"body must be a list of 1 to {MAX_BATCH} calls")

    def run() -> list[dict]:
        results = []
        for index, item in enumerate(data):
            try:
                audit, created = _ingest(request.app, _parse(item))
                results.append({"index": index, "call_id": audit["call_id"], "created": created,
                                "compliance_status": audit["compliance_status"]})
            except ApiError as error:
                results.append({"index": index, "error": error.message})
            except DuplicateConflict:
                results.append({"index": index, "error": "call_id already used with different content"})
        return results

    return JSONResponse({"results": await run_in_threadpool(run)})


def _int_param(request: Request, name: str, default: int, low: int, high: int) -> int:
    try:
        value = int(request.query_params.get(name, default))
    except ValueError:
        raise ApiError(422, f"{name} must be an integer") from None
    if not low <= value <= high:
        raise ApiError(422, f"{name} must be between {low} and {high}")
    return value


def list_calls(request: Request):
    params = request.query_params
    status = params.get("status", "")
    if status and status not in Status.__members__:
        raise ApiError(422, "unknown status")
    level = params.get("risk", "")
    if level and level not in {"NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"}:
        raise ApiError(422, "unknown risk level")
    total, items = request.app.state.repo.search(
        params.get("q", "")[:64], status, level,
        _int_param(request, "limit", 50, 1, 200), _int_param(request, "offset", 0, 0, 10_000_000))
    return JSONResponse({"total": total, "items": items})


def _require(request: Request) -> dict:
    found = request.app.state.repo.find(request.path_params["call_id"])
    if not found:
        raise ApiError(404, "call not found")
    return found[1]


def get_call(request: Request):
    return JSONResponse(_require(request))


def get_report(request: Request):
    audit = _require(request)
    return PlainTextResponse(reports.markdown(audit), media_type="text/markdown; charset=utf-8",
                             headers={"Content-Disposition": f'attachment; filename="{audit["call_id"]}.md"'})


def analytics(request: Request):
    return JSONResponse(request.app.state.repo.analytics())


def health(request: Request):
    try:
        request.app.state.repo.ping()
    except Exception:
        return _error(503, "database unavailable")
    return JSONResponse({"status": "ok", "version": __version__})


def openapi(request: Request):
    paths = {
        "/api/calls": {"get": "List and search audits (q, status, risk, limit, offset)", "post": "Audit one call"},
        "/api/calls/batch": {"post": "Audit up to 100 calls"},
        "/api/calls/{call_id}": {"get": "Fetch one audit"},
        "/api/calls/{call_id}/report": {"get": "Download Markdown report"},
        "/api/analytics": {"get": "Compliance statistics"},
        "/health": {"get": "Health check"},
    }
    document = {"openapi": "3.1.0", "info": {"title": "VoxGuard API", "version": __version__},
                "components": {"schemas": {}}, "paths": {}}
    schema = CallIn.model_json_schema(ref_template="#/components/schemas/{model}")
    document["components"]["schemas"] = {**schema.pop("$defs", {}), "CallIn": schema}
    for path, methods in paths.items():
        entry = document["paths"][path] = {}
        for method, summary in methods.items():
            entry[method] = {"summary": summary, "responses": {"200": {"description": "OK"}}}
        if "{call_id}" in path:
            entry["parameters"] = [{"name": "call_id", "in": "path", "required": True, "schema": {"type": "string"}}]
    document["paths"]["/api/calls"]["post"]["requestBody"] = {
        "required": True, "content": {"application/json": {"schema": {"$ref": "#/components/schemas/CallIn"}}}}
    return JSONResponse(document)


async def _on_api_error(request, error: ApiError):
    return _error(error.status, error.message, error.details)


async def _on_conflict(request, error):
    return _error(409, "call_id already used with different content")


async def _on_unexpected(request, error):
    log.error("unhandled %s on %s", type(error).__name__, request.url.path)
    return _error(500, "internal error")


def create_app(database_url: str | None = None, auditor: Auditor | None = None) -> Starlette:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    routes = [
        Route("/api/calls", create_call, methods=["POST"]),
        Route("/api/calls", list_calls, methods=["GET"]),
        Route("/api/calls/batch", create_batch, methods=["POST"]),
        Route("/api/calls/{call_id}", get_call),
        Route("/api/calls/{call_id}/report", get_report),
        Route("/api/analytics", analytics),
        Route("/health", health),
        Route("/openapi.json", openapi),
    ]
    if DIST.is_dir():
        routes.append(Mount("/", StaticFiles(directory=DIST, html=True)))
    app = Starlette(routes=routes, exception_handlers={
        ApiError: _on_api_error, DuplicateConflict: _on_conflict, Exception: _on_unexpected})
    app.state.repo = Repository(database_url or os.getenv("DATABASE_URL", "sqlite:///voxguard.db"))
    app.state.auditor = auditor or Auditor()
    app.state.api_key = os.getenv("VOXGUARD_API_KEY", "")
    app.state.hash_key = os.getenv("VOXGUARD_HASH_KEY", "local-development-key").encode()
    return app
