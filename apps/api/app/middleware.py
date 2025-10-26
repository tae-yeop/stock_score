from __future__ import annotations

import time
import uuid
from typing import Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse


async def logging_middleware(request: Request, call_next: Callable) -> Response:
    start = time.time()
    trace_id = request.headers.get("x-trace-id", str(uuid.uuid4()))
    try:
        response = await call_next(request)
        duration_ms = int((time.time() - start) * 1000)
        # Minimal structured log (stdout)
        print(
            {
                "trace_id": trace_id,
                "path": request.url.path,
                "method": request.method,
                "status": response.status_code,
                "duration_ms": duration_ms,
            }
        )
        response.headers["x-trace-id"] = trace_id
        return response
    except Exception as e:
        duration_ms = int((time.time() - start) * 1000)
        # Error log
        print(
            {
                "trace_id": trace_id,
                "path": request.url.path,
                "method": request.method,
                "error": str(e),
                "duration_ms": duration_ms,
            }
        )
        # Standard error format
        return JSONResponse(
            status_code=500,
            content={
                "schema_version": "1.0",
                "error": {
                    "trace_id": trace_id,
                    "message": "Internal Server Error",
                },
            },
        )




