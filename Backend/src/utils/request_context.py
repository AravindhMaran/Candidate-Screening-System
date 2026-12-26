import time
import uuid

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from src.utils.logger.logger import get_logger, request_id_var

logger = get_logger("request")


class RequestContextMiddleware:
    """Gives every request an id and logs its path, status and duration."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = str(uuid.uuid4())
        # The scope copy is for the unexpected-error handler, which runs outside this middleware.
        scope.setdefault("state", {})["request_id"] = request_id
        token = request_id_var.set(request_id)
        started = time.perf_counter()
        status_code = 500

        async def send_and_note_status(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_and_note_status)
        finally:
            duration_ms = (time.perf_counter() - started) * 1000
            logger.info("%s %s %s %.0fms", scope["method"], scope["path"], status_code, duration_ms)
            request_id_var.reset(token)
