"""
    .. module:: raising
        :platform: Darwin, Linux, Unix, Windows
        :synopsis: Module with functions for formatting and raising exceptions.

    .. moduleauthor:: Myron Walker <myron.walker@gmail.com>
"""

__author__ = "Myron Walker"
__copyright__ = "Copyright 2025, Code Craft AI LLC"
__credits__ = []

from typing import Any, Mapping, Optional

import math
import os

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from http.client import HTTPException

from ccai.errors import exceptions


STATUS_TO_EXCEPTION_TABLE = {
    300: exceptions.HttpRedirectMultipleChoicesError,
    301: exceptions.HttpRedirectMovedPermanentlyError,
    302: exceptions.HttpRedirectMovedTemporarilyError,
    303: exceptions.HttpRedirectSeeOtherError,
    304: exceptions.HttpRedirectNotModifiedError,
    305: exceptions.HttpRedirectUseProxyError,
    306: exceptions.HttpRedirectSwitchProxyError,
    307: exceptions.HttpRedirectTemporaryError,
    308: exceptions.HttpRedirectPermanentError,
    400: exceptions.HttpBadRequestError,
    401: exceptions.HttpUnAuthorizedError,
    402: exceptions.HttpPaymentRequiredError,
    403: exceptions.HttpForbiddenError,
    404: exceptions.HttpNotFoundError,
    405: exceptions.HttpMethodNotAllowedError,
    406: exceptions.HttpNotAcceptableError,
    407: exceptions.HttpProxyAuthenticationRequiredError,
    408: exceptions.HttpRequestTimeoutError,
    409: exceptions.HttpConflictError,
    410: exceptions.HttpGoneError,
    411: exceptions.HttpLengthRequiredError,
    412: exceptions.HttpPreConditionFailedError,
    413: exceptions.HttpPayloadTooLargeError,
    414: exceptions.HttpUriTooLongError,
    415: exceptions.HttpUnSupportedMediaTypeError,
    416: exceptions.HttpRangeNotSatisfiableError,
    417: exceptions.HttpExpectationFailedError,
    418: exceptions.HttpImATeapotError,
    421: exceptions.HttpMisdirectedRequestError,
    422: exceptions.HttpUnprocessableContentError,
    423: exceptions.HttpLockedError,
    424: exceptions.HttpFailedDependencyError,
    425: exceptions.HttpTooEarlyError,
    426: exceptions.HttpUpgradeRequiredError,
    428: exceptions.HttpPreconditionRequiredError,
    429: exceptions.HttpTooManyRequestsError,
    431: exceptions.HttpHeaderFieldsTooLargeError,
    451: exceptions.HttpUnavailableForLegalReasonsError,
    500: exceptions.HttpInternalServerError,
    501: exceptions.HttpNotImplementedError,
    502: exceptions.HttpBadGatewayError,
    503: exceptions.HttpServiceUnavailableError,
    504: exceptions.HttpGatewayTimeoutError,
    505: exceptions.HttpVersionNotSupportedError,
    506: exceptions.HttpCircularReferenceError,
    507: exceptions.HttpInsufficientStorageError,
    508: exceptions.HttpLoopDetectedError,
    510: exceptions.HttpNotExtendedError,
    511: exceptions.HttpNetworkAuthenticationRequiredError
}


def format_http_error_message(resp_code: int, resp_msg: str, url: Optional[str] = None, context: Optional[str] = None) -> str:
    """
        Builds a formatted HTTP error message from the response data.

        :param resp_code: The HTTP status code returned by a request.
        :param resp_msg: The text message that accompanied the status code.
        :param url: The URL the request was sent to, if available.
        :param context: Additional context about the request.

        :returns: The assembled error message string.
    """

    err_msg_lines = [
        f"HTTP Error: code={resp_code} message={resp_msg}."
    ]

    if url is not None:
        err_msg_lines.append(f"URL: {url}")

    if context is not None:
        err_msg_lines.append(f"CONTEXT: {context}")

    err_msg = os.linesep.join(err_msg_lines)

    return err_msg


def raise_for_http_status(resp_code: int, resp_msg: str, call_url: str, context: Optional[str] = None, *,
                          headers: Optional[Mapping[str, str]] = None, body: Optional[Any] = None) -> None:
    """
        Raises an HTTP related exception if ``resp_code`` indicates an error.

        The raised error carries the response on three attributes: ``status_code`` (``resp_code``),
        ``headers`` and ``body`` (exactly as passed, ``None`` when not given).  ``headers`` and
        ``body`` can hold tokens, so neither goes into the error message, ``str()`` or ``repr()``.

        :param resp_code: The numeric status code returned by the server.
        :param resp_msg: The accompanying message for the status code.  It goes into the error message.
        :param call_url: The url associated with the call.
        :param context: Additional context for the request being checked.
        :param headers: The response headers, kept on the raised error as ``headers``.
        :param body: The response body, kept on the raised error as ``body``.

        :returns: ``None``

        :raises HTTPException: The typed HTTP error for a ``resp_code`` of 300 or above.
    """

    if resp_code >= 300:
        if resp_code in STATUS_TO_EXCEPTION_TABLE:
            error_type = STATUS_TO_EXCEPTION_TABLE[resp_code]
        elif resp_code >= 300 and resp_code <= 399:
            error_type = exceptions.HttpResponse3xxError
        elif resp_code >= 400 and resp_code <= 499:
            error_type = exceptions.HttpResponse4xxError
        elif resp_code >= 500 and resp_code <= 599:
            error_type = exceptions.HttpResponse5xxError
        else:
            error_type = HTTPException

        msg = format_http_error_message(resp_code, resp_msg, call_url, context)

        http_error = error_type(msg)
        http_error.status_code = resp_code
        http_error.headers = headers
        http_error.body = body

        raise http_error

    return


def retry_after_seconds(error: Any, *, now: Optional[datetime] = None) -> Optional[float]:
    """
        Reads the ``Retry-After`` header from the ``headers`` attribute of an HTTP error (as set by
        :func:`raise_for_http_status`).  The header is looked up without regard to case and may be a
        number of seconds or an HTTP-date.  This only reads the value; whether and when to send again
        is the caller's decision.

        :param error: The error, or any object with a ``headers`` mapping.
        :param now: The current time used to turn an HTTP-date into seconds; defaults to the current
                    UTC time.

        :returns: The seconds to wait (``0.0`` for an HTTP-date in the past), or ``None`` when there
                  are no headers, no ``Retry-After`` header, or its value is neither a non-negative
                  number nor an HTTP-date.
    """
    rtnval: Optional[float] = None

    headers = getattr(error, "headers", None)

    header_value = None
    if headers is not None and hasattr(headers, "items"):
        for header_name, nxt_value in headers.items():
            if isinstance(header_name, str) and header_name.lower() == "retry-after":
                header_value = nxt_value
                break

    if isinstance(header_value, bytes):
        header_value = header_value.decode("latin-1")

    if isinstance(header_value, str):
        header_text = header_value.strip()

        delay_seconds = _parse_retry_after_delay(header_text)
        if delay_seconds is not None:
            rtnval = delay_seconds
        else:
            retry_at = _parse_retry_after_date(header_text)
            if retry_at is not None:
                if now is None:
                    now = datetime.now(timezone.utc)
                elif now.tzinfo is None:
                    now = now.replace(tzinfo=timezone.utc)
                rtnval = max(0.0, (retry_at - now).total_seconds())

    return rtnval


def _parse_retry_after_delay(header_text: str) -> Optional[float]:
    """
        Parses a ``Retry-After`` value given as a number of seconds.

        :param header_text: The stripped header value.

        :returns: The seconds, or ``None`` when the value is not a finite, non-negative number.
    """
    rtnval: Optional[float] = None

    try:
        delay_seconds = float(header_text)
    except ValueError:
        delay_seconds = None

    if delay_seconds is not None and math.isfinite(delay_seconds) and delay_seconds >= 0:
        rtnval = delay_seconds

    return rtnval


def _parse_retry_after_date(header_text: str) -> Optional[datetime]:
    """
        Parses a ``Retry-After`` value given as an HTTP-date.

        :param header_text: The stripped header value.

        :returns: The time as an aware UTC-based datetime, or ``None`` when the value is not a date.
    """
    rtnval: Optional[datetime] = None

    try:
        retry_at = parsedate_to_datetime(header_text)
    except (TypeError, ValueError, IndexError):
        retry_at = None

    if retry_at is not None:
        if retry_at.tzinfo is None:
            retry_at = retry_at.replace(tzinfo=timezone.utc)
        rtnval = retry_at

    return rtnval
