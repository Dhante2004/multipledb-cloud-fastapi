from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse


def ok(data: Any) -> dict:
    """Success response wrapper."""
    return {"ok": True, "data": data, "error": None}


def fail(message: str) -> dict:
    """Error response wrapper."""
    return {"ok": False, "data": None, "error": {"message": message}}


def install_exception_handlers(app: FastAPI) -> None:
    """Install global exception handlers to force the response format."""

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
        msg = str(exc.detail) if exc.detail else "Request error"
        return JSONResponse(status_code=exc.status_code, content=fail(msg))

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
     
        return JSONResponse(status_code=500, content=fail(f"Server error: {exc}"))