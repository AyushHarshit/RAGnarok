from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address


def _key_func(request: Request) -> str:
    """Rate-limit by user_id when present, else fall back to client IP.

    For /upload the user_id arrives as form field; for /ask it arrives as a
    JSON body. The limiter sees the request before parsing, so we just look
    at query string + headers, falling back to IP.
    """
    qs_user = request.query_params.get("user_id")
    if qs_user:
        return f"user:{qs_user}"
    hdr_user = request.headers.get("x-user-id")
    if hdr_user:
        return f"user:{hdr_user}"
    return f"ip:{get_remote_address(request)}"


limiter = Limiter(key_func=_key_func)
