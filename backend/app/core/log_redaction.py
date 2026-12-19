"""Keep personal data out of the server logs (COMPLIANCE: SEC-06).

uvicorn writes the full request path, query string included, to its access log,
and the full text of every unhandled exception to its error log. Both can carry
personal data (for example a submitted URL that contains an email address), so
the filters here remove it before a record reaches any handler. What is needed
for debugging stays: method, path and status for requests, and the type, file,
line and function for exceptions.
"""
import logging
import traceback


class RedactAccessLog(logging.Filter):
    """Replace the query string of the logged request path with a marker."""

    def filter(self, record: logging.LogRecord) -> bool:
        # uvicorn's args: (client address, method, full path, HTTP version, status)
        args = record.args
        if isinstance(args, tuple) and len(args) == 5 and isinstance(args[2], str):
            path, separator, _ = args[2].partition("?")
            if separator:
                record.args = (*args[:2], f"{path}?[redacted]", *args[3:])
        return True


class RedactExceptions(logging.Filter):
    """Log an exception's type and location, but never its message."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.exc_info, tuple) and record.exc_info[1] is not None:
            record.exc_text = _describe(record.exc_info[1])
            record.exc_info = None      # so no formatter can rebuild the message
        return True


def _describe(exc: BaseException, seen: set[int] | None = None) -> str:
    """Format a traceback without messages, following causes and groups."""
    seen = set() if seen is None else seen
    seen.add(id(exc))
    parts = []

    previous = exc.__cause__ or (None if exc.__suppress_context__ else exc.__context__)
    if previous is not None and id(previous) not in seen:
        parts.append(_describe(previous, seen))
        parts.append("The exception above led to this one:")

    parts.append("Traceback (most recent call last):")
    parts.append("".join(traceback.format_tb(exc.__traceback__)).rstrip())
    parts.append(f"{type(exc).__module__}.{type(exc).__qualname__}: [message redacted]")

    if isinstance(exc, BaseExceptionGroup):
        for inner in exc.exceptions:
            if id(inner) not in seen:
                parts.append("Exception inside the group:")
                parts.append(_describe(inner, seen))
    return "\n".join(part for part in parts if part)


_access_filter = RedactAccessLog()
_exception_filter = RedactExceptions()


def install_log_redaction() -> None:
    """Attach the filters to uvicorn's loggers. Safe to call more than once."""
    logging.getLogger("uvicorn.access").addFilter(_access_filter)
    logging.getLogger("uvicorn.error").addFilter(_exception_filter)
