"""
    .. module:: test_raising
        :platform: Darwin, Linux, Unix, Windows
        :synopsis: Unit tests covering the helpers in :mod:`ccai.errors.raising`.

    .. moduleauthor:: Code Craft AI
"""

import os
import pickle
import unittest

from datetime import datetime, timezone
from http.client import HTTPException

from ccai.errors import exceptions
from ccai.errors import raising


class TestFormatHttpErrorMessage(unittest.TestCase):
    """
        Verifies :func:`format_http_error_message` builds the right
        multi-line message based on the inputs.
    """

    def test_format_minimal(self) -> None:
        """
            Verifies the message format when neither ``url`` nor ``context``
            are supplied.

            :returns: ``None``
        """
        msg = raising.format_http_error_message(resp_code=404, resp_msg="Not Found")
        expected = "HTTP Error: code=404 message=Not Found."
        self.assertEqual(msg, expected)
        return

    def test_format_with_url(self) -> None:
        """
            Verifies the message format when only ``url`` is supplied.

            :returns: ``None``
        """
        msg = raising.format_http_error_message(
            resp_code=500,
            resp_msg="Internal Server Error",
            url="http://example.com/api"
        )
        expected_lines = [
            "HTTP Error: code=500 message=Internal Server Error.",
            "URL: http://example.com/api"
        ]
        expected = os.linesep.join(expected_lines)
        self.assertEqual(msg, expected)
        return

    def test_format_with_context(self) -> None:
        """
            Verifies the message format when only ``context`` is supplied.

            :returns: ``None``
        """
        msg = raising.format_http_error_message(
            resp_code=403,
            resp_msg="Forbidden",
            context="bad creds"
        )
        expected_lines = [
            "HTTP Error: code=403 message=Forbidden.",
            "CONTEXT: bad creds"
        ]
        expected = os.linesep.join(expected_lines)
        self.assertEqual(msg, expected)
        return

    def test_format_with_url_and_context(self) -> None:
        """
            Verifies the message format when both ``url`` and ``context`` are
            supplied.

            :returns: ``None``
        """
        msg = raising.format_http_error_message(
            resp_code=400,
            resp_msg="Bad Request",
            url="http://example.com/x",
            context="malformed body"
        )
        expected_lines = [
            "HTTP Error: code=400 message=Bad Request.",
            "URL: http://example.com/x",
            "CONTEXT: malformed body"
        ]
        expected = os.linesep.join(expected_lines)
        self.assertEqual(msg, expected)
        return

    def test_format_empty_message(self) -> None:
        """
            Verifies the message format gracefully handles an empty ``resp_msg``.

            :returns: ``None``
        """
        msg = raising.format_http_error_message(resp_code=204, resp_msg="")
        expected = "HTTP Error: code=204 message=."
        self.assertEqual(msg, expected)
        return

    def test_format_long_message(self) -> None:
        """
            Verifies the helper handles a very long ``resp_msg``.

            :returns: ``None``
        """
        long_msg = "A" * 5000
        msg = raising.format_http_error_message(resp_code=500, resp_msg=long_msg)
        contains_msg = long_msg in msg
        self.assertTrue(contains_msg)
        return


class TestRaiseForHttpStatus(unittest.TestCase):
    """
        Verifies :func:`raise_for_http_status` raises the right exception type
        for a wide range of status codes.
    """

    def test_success_status_does_not_raise(self) -> None:
        """
            Verifies a 2xx status code does not raise.

            :returns: ``None``
        """
        result = raising.raise_for_http_status(
            resp_code=200,
            resp_msg="OK",
            call_url="http://x",
            context=None
        )
        self.assertIsNone(result)
        return

    def test_status_below_300_does_not_raise(self) -> None:
        """
            Verifies a status of 299 does not raise.

            :returns: ``None``
        """
        result = raising.raise_for_http_status(
            resp_code=299,
            resp_msg="OK",
            call_url="http://x"
        )
        self.assertIsNone(result)
        return

    def test_known_3xx_status_raises_specific(self) -> None:
        """
            Verifies a known 3xx status raises the mapped exception type.

            :returns: ``None``
        """
        with self.assertRaises(exceptions.HttpRedirectMovedPermanentlyError):
            raising.raise_for_http_status(
                resp_code=301,
                resp_msg="Moved",
                call_url="http://x"
            )
        return

    def test_known_4xx_status_raises_specific(self) -> None:
        """
            Verifies a known 4xx status raises the mapped exception type.

            :returns: ``None``
        """
        with self.assertRaises(exceptions.HttpNotFoundError):
            raising.raise_for_http_status(
                resp_code=404,
                resp_msg="Not Found",
                call_url="http://x"
            )
        return

    def test_status_412_maps_to_precondition_failed(self) -> None:
        """
            Verifies 412 maps to :class:`HttpPreConditionFailedError` (the 412
            type), not :class:`HttpPreconditionRequiredError` (the 428 type).
            Regression guard for the prior mis-mapping.

            :returns: ``None``
        """
        with self.assertRaises(exceptions.HttpPreConditionFailedError):
            raising.raise_for_http_status(
                resp_code=412,
                resp_msg="Precondition Failed",
                call_url="http://x"
            )
        return

    def test_status_428_maps_to_precondition_required(self) -> None:
        """
            Verifies 428 still maps to :class:`HttpPreconditionRequiredError`
            (ensures the 412 fix did not disturb the 428 mapping).

            :returns: ``None``
        """
        with self.assertRaises(exceptions.HttpPreconditionRequiredError):
            raising.raise_for_http_status(
                resp_code=428,
                resp_msg="Precondition Required",
                call_url="http://x"
            )
        return

    def test_known_5xx_status_raises_specific(self) -> None:
        """
            Verifies a known 5xx status raises the mapped exception type.

            :returns: ``None``
        """
        with self.assertRaises(exceptions.HttpInternalServerError):
            raising.raise_for_http_status(
                resp_code=500,
                resp_msg="Internal Server Error",
                call_url="http://x"
            )
        return

    def test_unknown_3xx_status_raises_base(self) -> None:
        """
            Verifies an unknown 3xx status raises the 3xx base type.

            :returns: ``None``
        """
        captured = None
        try:
            raising.raise_for_http_status(
                resp_code=399,
                resp_msg="Strange",
                call_url="http://x"
            )
        except exceptions.HttpResponse3xxError as ex:
            captured = ex
        self.assertIsNotNone(captured)
        return

    def test_unknown_4xx_status_raises_base(self) -> None:
        """
            Verifies an unknown 4xx status raises the 4xx base type.

            :returns: ``None``
        """
        captured = None
        try:
            raising.raise_for_http_status(
                resp_code=499,
                resp_msg="Strange",
                call_url="http://x"
            )
        except exceptions.HttpResponse4xxError as ex:
            captured = ex
        self.assertIsNotNone(captured)
        return

    def test_unknown_5xx_status_raises_base(self) -> None:
        """
            Verifies an unknown 5xx status raises the 5xx base type.

            :returns: ``None``
        """
        captured = None
        try:
            raising.raise_for_http_status(
                resp_code=599,
                resp_msg="Strange",
                call_url="http://x"
            )
        except exceptions.HttpResponse5xxError as ex:
            captured = ex
        self.assertIsNotNone(captured)
        return

    def test_out_of_range_status_raises_http_exception(self) -> None:
        """
            Verifies a status code outside the documented ranges raises a
            :class:`HTTPException`.

            :returns: ``None``
        """
        captured = None
        try:
            raising.raise_for_http_status(
                resp_code=600,
                resp_msg="Out of range",
                call_url="http://x"
            )
        except HTTPException as ex:
            captured = ex
        self.assertIsNotNone(captured)
        return

    def test_raised_message_includes_url_and_context(self) -> None:
        """
            Verifies the raised exception message includes the URL and the
            supplied context.

            :returns: ``None``
        """
        captured = None
        try:
            raising.raise_for_http_status(
                resp_code=404,
                resp_msg="Not Found",
                call_url="http://example.com/missing",
                context="lookup failed"
            )
        except exceptions.HttpNotFoundError as ex:
            captured = ex
        self.assertIsNotNone(captured)
        msg = str(captured)
        self.assertIn("404", msg)
        self.assertIn("Not Found", msg)
        self.assertIn("http://example.com/missing", msg)
        self.assertIn("lookup failed", msg)
        return

    def test_raised_with_explicit_cause(self) -> None:
        """
            Verifies that the helper preserves an outer ``raise from`` chain
            when wrapped.

            :returns: ``None``
        """
        original = ValueError("root")
        captured = None
        try:
            try:
                raise original
            except ValueError as ve:
                try:
                    raising.raise_for_http_status(
                        resp_code=503,
                        resp_msg="Down",
                        call_url="http://x"
                    )
                except exceptions.HttpServiceUnavailableError as inner:
                    raise inner from ve
        except exceptions.HttpServiceUnavailableError as outer:
            captured = outer
        self.assertIsNotNone(captured)
        self.assertIs(captured.__cause__, original)
        return


class TestStatusToExceptionTable(unittest.TestCase):
    """
        Verifies that the documented status-to-exception mapping is consistent.
    """

    def test_table_only_contains_documented_codes(self) -> None:
        """
            Verifies every key in the table is an int in [300, 599].

            :returns: ``None``
        """
        for code in raising.STATUS_TO_EXCEPTION_TABLE.keys():
            is_int = isinstance(code, int)
            self.assertTrue(is_int)
            in_range = 300 <= code <= 599
            self.assertTrue(in_range, f"Code {code} out of expected range")
        return

    def test_table_values_are_http_exception_subclasses(self) -> None:
        """
            Verifies every mapped class is an :class:`HTTPException` subclass.

            :returns: ``None``
        """
        for code, klass in raising.STATUS_TO_EXCEPTION_TABLE.items():
            is_http = issubclass(klass, HTTPException)
            self.assertTrue(is_http, f"Code {code} maps to non-HTTPException")
        return


_SECRET_HEADERS = {"Retry-After": "60", "Authorization": "Bearer tok-SECRET-123", "X-RateLimit-Remaining": "0"}
_SECRET_BODY = b'{"message": "rate limited", "token": "body-SECRET-456"}'


def _raise_with_response(resp_code: int, headers=_SECRET_HEADERS, body=_SECRET_BODY) -> BaseException:
    """
        Calls :func:`raising.raise_for_http_status` with response headers and body and returns the error.
    """
    rtnval = None
    try:
        raising.raise_for_http_status(resp_code, "Forbidden", "https://api.example.test/x",
                                      context="ctx", headers=headers, body=body)
    except HTTPException as err:
        rtnval = err
    return rtnval


class TestRaiseForHttpStatusResponse(unittest.TestCase):
    """
        Verifies the raised error carries ``status_code``, ``headers`` and ``body`` (MYT-784), and
        that neither headers nor body leak into the message, ``str()`` or ``repr()``.
    """

    def test_error_carries_status_code(self) -> None:
        """
            Verifies ``status_code`` is the response code.

            :returns: ``None``
        """
        err = _raise_with_response(403)
        self.assertIsInstance(err, exceptions.HttpForbiddenError)
        self.assertEqual(err.status_code, 403)
        return

    def test_error_carries_headers_as_passed(self) -> None:
        """
            Verifies ``headers`` is the mapping passed, keys unchanged.

            :returns: ``None``
        """
        err = _raise_with_response(429)
        self.assertIs(err.headers, _SECRET_HEADERS)
        self.assertEqual(err.headers["Retry-After"], "60")
        return

    def test_error_carries_body_as_passed(self) -> None:
        """
            Verifies ``body`` is the body passed.

            :returns: ``None``
        """
        err = _raise_with_response(500)
        self.assertIs(err.body, _SECRET_BODY)
        return

    def test_attributes_set_for_every_error_class(self) -> None:
        """
            Verifies mapped, range-fallback and out-of-range errors all carry the attributes.

            :returns: ``None``
        """
        for code in (301, 404, 499, 503, 599, 600):
            err = _raise_with_response(code)
            self.assertIsNotNone(err, code)
            self.assertEqual(err.status_code, code)
            self.assertIs(err.headers, _SECRET_HEADERS)
            self.assertIs(err.body, _SECRET_BODY)
        return

    def test_attributes_default_to_none_when_not_given(self) -> None:
        """
            Verifies a call without headers and body still sets the attributes, to ``None``.

            :returns: ``None``
        """
        with self.assertRaises(exceptions.HttpNotFoundError) as caught:
            raising.raise_for_http_status(404, "Not Found", "http://x")
        self.assertEqual(caught.exception.status_code, 404)
        self.assertIsNone(caught.exception.headers)
        self.assertIsNone(caught.exception.body)
        return

    def test_headers_and_body_not_in_str(self) -> None:
        """
            Verifies ``str()`` of the error contains neither header nor body content.

            :returns: ``None``
        """
        text = str(_raise_with_response(403))
        self.assertNotIn("SECRET", text)
        self.assertNotIn("Authorization", text)
        return

    def test_headers_and_body_not_in_repr(self) -> None:
        """
            Verifies ``repr()`` of the error contains neither header nor body content.

            :returns: ``None``
        """
        text = repr(_raise_with_response(403))
        self.assertNotIn("SECRET", text)
        return

    def test_message_unchanged_by_headers_and_body(self) -> None:
        """
            Verifies the message is exactly what it was before headers and body were added.

            :returns: ``None``
        """
        err = _raise_with_response(403)
        expected = raising.format_http_error_message(403, "Forbidden", "https://api.example.test/x", "ctx")
        self.assertEqual(err.args, (expected,))
        return

    def test_attributes_survive_pickle(self) -> None:
        """
            Verifies the attributes survive a pickle round trip (errors cross process boundaries).

            :returns: ``None``
        """
        err = _raise_with_response(429, headers={"Retry-After": "5"}, body=b"x")
        restored = pickle.loads(pickle.dumps(err))
        self.assertEqual(restored.status_code, 429)
        self.assertEqual(restored.headers, {"Retry-After": "5"})
        self.assertEqual(restored.body, b"x")
        self.assertEqual(str(restored), str(err))
        return

    def test_direct_construction_unchanged(self) -> None:
        """
            Verifies the HTTP error classes construct exactly as before, with ``None`` attributes.

            :returns: ``None``
        """
        err = exceptions.HttpForbiddenError("plain message")
        self.assertEqual(err.args, ("plain message",))
        self.assertIsNone(err.status_code)
        self.assertIsNone(err.headers)
        self.assertIsNone(err.body)
        self.assertIsNone(exceptions.HttpOtherCodeError("m").status_code)
        return


class _ErrorWithHeaders:
    """
        A stand-in for an HTTP error carrying response headers.
    """

    def __init__(self, headers):
        self.headers = headers


class TestRetryAfterSeconds(unittest.TestCase):
    """
        Verifies :func:`raising.retry_after_seconds`.
    """

    def test_delay_seconds(self) -> None:
        """
            Verifies a delay in seconds is returned as a float.

            :returns: ``None``
        """
        self.assertEqual(raising.retry_after_seconds(_ErrorWithHeaders({"Retry-After": "120"})), 120.0)
        return

    def test_from_raised_error(self) -> None:
        """
            Verifies it reads the headers of an error raised by :func:`raise_for_http_status`.

            :returns: ``None``
        """
        self.assertEqual(raising.retry_after_seconds(_raise_with_response(429)), 60.0)
        return

    def test_header_name_case_insensitive(self) -> None:
        """
            Verifies the header is found whatever its case.

            :returns: ``None``
        """
        self.assertEqual(raising.retry_after_seconds(_ErrorWithHeaders({"retry-after": " 7 "})), 7.0)
        return

    def test_http_date(self) -> None:
        """
            Verifies an HTTP-date is turned into seconds from ``now``.

            :returns: ``None``
        """
        now = datetime(2026, 12, 6, 12, 0, 0, tzinfo=timezone.utc)
        err = _ErrorWithHeaders({"Retry-After": "Sun, 06 Dec 2026 12:01:30 GMT"})
        self.assertEqual(raising.retry_after_seconds(err, now=now), 90.0)
        return

    def test_http_date_in_past_is_zero(self) -> None:
        """
            Verifies an HTTP-date in the past gives ``0.0``.

            :returns: ``None``
        """
        now = datetime(2026, 12, 6, 12, 0, 0, tzinfo=timezone.utc)
        err = _ErrorWithHeaders({"Retry-After": "Sun, 06 Dec 2026 11:00:00 GMT"})
        self.assertEqual(raising.retry_after_seconds(err, now=now), 0.0)
        return

    def test_naive_now_is_treated_as_utc(self) -> None:
        """
            Verifies a naive ``now`` is read as UTC.

            :returns: ``None``
        """
        err = _ErrorWithHeaders({"Retry-After": "Sun, 06 Dec 2026 12:00:10 GMT"})
        self.assertEqual(raising.retry_after_seconds(err, now=datetime(2026, 12, 6, 12, 0, 0)), 10.0)
        return

    def test_missing_or_invalid_gives_none(self) -> None:
        """
            Verifies no headers, no header, a negative, non-finite or unparseable value gives ``None``.

            :returns: ``None``
        """
        cases = [
            _ErrorWithHeaders(None),
            _ErrorWithHeaders({}),
            _ErrorWithHeaders({"X-Other": "5"}),
            _ErrorWithHeaders({"Retry-After": "-5"}),
            _ErrorWithHeaders({"Retry-After": "inf"}),
            _ErrorWithHeaders({"Retry-After": "nan"}),
            _ErrorWithHeaders({"Retry-After": "soon"}),
            _ErrorWithHeaders({"Retry-After": ""}),
            exceptions.HttpForbiddenError("no headers attribute set"),
            object(),
        ]
        for nxt_case in cases:
            self.assertIsNone(raising.retry_after_seconds(nxt_case), repr(getattr(nxt_case, "headers", None)))
        return


if __name__ == "__main__":
    unittest.main()
