"""Global FastAPI exception handlers returning clear, user-friendly error messages."""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DataError, IntegrityError


def _format_validation_errors(exc: RequestValidationError) -> list[str]:
    """Convert Pydantic validation errors into concise human-readable messages."""
    messages: list[str] = []
    for err in exc.errors():
        loc_parts = [str(part) for part in err.get("loc", []) if part != "body"]
        field = ".".join(loc_parts) or "input"
        msg = err.get("msg", "Invalid value")
        messages.append(f"{field}: {msg}")
    return messages


def register_exception_handlers(app: FastAPI) -> None:
    """Attach consistent JSON error handlers for validation, DB, and unexpected errors."""

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        readable = _format_validation_errors(exc)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={
                "detail": "Invalid input: " + "; ".join(readable),
                "errors": readable,
            },
        )

    @app.exception_handler(IntegrityError)
    async def integrity_exception_handler(
        _request: Request, exc: IntegrityError
    ) -> JSONResponse:
        raw = str(exc.orig).lower() if exc.orig else ""
        if "unique" in raw or "duplicate" in raw:
            message = "A record with this unique value already exists."
            code = status.HTTP_409_CONFLICT
        elif "foreign key" in raw:
            message = "Referenced record does not exist or is still in use."
            code = status.HTTP_400_BAD_REQUEST
        else:
            message = "Database constraint violation. Please check your input."
            code = status.HTTP_400_BAD_REQUEST
        return JSONResponse(status_code=code, content={"detail": message})

    @app.exception_handler(DataError)
    async def data_error_handler(_request: Request, _exc: DataError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "detail": "Input value is too large, too long, or in an invalid format."
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        _request: Request, _exc: Exception
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "detail": "An unexpected server error occurred. Please check your input and try again."
            },
        )
