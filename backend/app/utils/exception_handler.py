import logging

from fastapi.requests import Request
from fastapi.responses import JSONResponse

logger = logging.getLogger("trustchain.errors")


# =========================
# GLOBAL EXCEPTION HANDLER
# =========================

async def global_exception_handler(request: Request, exc: Exception):
    logger.exception(
        "Unhandled exception on %s %s",
        request.method,
        request.url.path,
    )
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": "Internal Server Error",
        },
    )