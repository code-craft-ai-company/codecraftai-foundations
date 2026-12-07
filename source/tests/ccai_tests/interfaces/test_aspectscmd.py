"""
    Unit tests for the :mod:`ccai.aspects.aspectscmd` module.

    Pins the defaults, fields, hierarchy, identity and freezing semantics of the command
    :class:`Aspects` and :class:`AspectsCmd` classes that moved here from ``ccai.interop.aspects``,
    and the process-wide default logger factory hook that replaces interop's direct use of
    ``getEnhancedLogger``.
"""

import logging
import unittest

from ccai.aspects import aspectscmd
from ccai.aspects.aspects import Aspects as AspectsBase
from ccai.aspects.aspectscmd import (
    ActionPattern,
    Aspects,
    AspectsCmd,
    DEFAULT_ASPECTS,
    DEFAULT_CMD_ASPECTS,
    LoggingPattern,
    create_default_logger,
    get_default_logger_factory,
    set_default_logger_factory,
)
from ccai.bases.freezable import Freezable


class RestoreLoggerFactoryTestCase(unittest.TestCase):
    """
        Base test case that restores the process-wide default logger factory after every test, so a
        test that installs a factory cannot leak it into other tests.
    """

    def setUp(self) -> None:
        self._saved_factory = get_default_logger_factory()
        return

    def tearDown(self) -> None:
        set_default_logger_factory(self._saved_factory)
        return


class TestAspectsHierarchy(unittest.TestCase):
    """
        Ported from interop's ``test_aspects_hierarchy``: the command aspects classes sit on the
        suite-wide aspects hierarchy and keep their identity, hashing and freezing semantics.
    """

    def test_aspects_derive_from_the_foundations_base(self) -> None:
        self.assertTrue(issubclass(Aspects, AspectsBase))
        self.assertTrue(issubclass(AspectsCmd, Aspects))
        self.assertIsInstance(DEFAULT_CMD_ASPECTS, AspectsBase)
        return

    def test_aspects_are_freezable_and_frozen_by_default(self) -> None:
        self.assertIsInstance(DEFAULT_ASPECTS, Freezable)
        with self.assertRaises(AttributeError):
            DEFAULT_ASPECTS.completion_timeout = 1
        with self.assertRaises(AttributeError):
            DEFAULT_CMD_ASPECTS.expected_status = 1
        return

    def test_aspects_compare_by_identity_and_hash(self) -> None:
        first = Aspects()
        second = Aspects()
        self.assertNotEqual(first, second)
        self.assertEqual(len({first, second}), 2)
        return

    def test_base_fields_flow_through_the_constructor(self) -> None:
        aspects = AspectsCmd(expected_status=(0, 1), completion_timeout=42, max_attempts=3, logger_name="ccai.test")
        self.assertEqual(aspects.completion_timeout, 42)
        self.assertEqual(aspects.max_attempts, 3)
        self.assertEqual(aspects.logger_name, "ccai.test")
        self.assertEqual(aspects.expected_status, (0, 1))
        return


class TestAspectsDefaults(unittest.TestCase):
    """
        The defaults are exactly the ones interop shipped.
    """

    def test_constants(self) -> None:
        found = (aspectscmd.DEFAULT_COMPLETION_TIMEOUT, aspectscmd.DEFAULT_COMPLETION_INTERVAL,
                 aspectscmd.DEFAULT_CONNECTION_TIMEOUT, aspectscmd.DEFAULT_CONNECTION_INTERVAL,
                 aspectscmd.DEFAULT_ALLOWED_CONNECTION_EXCEPTIONS, aspectscmd.DEFAULT_INACTIVITY_TIMEOUT,
                 aspectscmd.DEFAULT_INACTIVITY_INTERVAL, aspectscmd.DEFAULT_MONITOR_DELAY,
                 aspectscmd.DEFAULT_RETRY_LOGGING_INTERVAL, aspectscmd.DEFAULT_LOGGING_PATTERN,
                 aspectscmd.DEFAULT_MUST_CONNECT, aspectscmd.DEFAULT_ALLOWED_ERROR_CODES,
                 aspectscmd.DEFAULT_DECODE_ERRORS)
        self.assertEqual(found, (600, 10, 16, 2, (), 600, .5, 30, 5, 0, False, (), "surrogateescape"))
        return

    def test_action_pattern_members(self) -> None:
        found = [(member.name, int(member)) for member in ActionPattern]
        self.assertEqual(found, [("SINGLE_CALL", 0), ("SINGLE_CONNECTED_CALL", 1), ("DO_UNTIL_SUCCESS", 2),
                                 ("DO_WHILE_SUCCESS", 3), ("DO_UNTIL_CONNECTION_FAILURE", 4)])
        return

    def test_logging_pattern_values(self) -> None:
        found = (LoggingPattern.ALL_RESULTS, LoggingPattern.FAILURE_ONLY, LoggingPattern.SUCCESS_ONLY)
        self.assertEqual(found, (0, 1, 2))
        return

    def test_aspects_default_fields(self) -> None:
        aspects = Aspects(logger=logging.getLogger("ccai.tests.aspectscmd"))
        fields = dict(vars(aspects))
        del fields["logger"]
        expected = {
            "__frozen__": True,
            "completion_interval": 10, "completion_timeout": 600, "connection_timeout": 16,
            "max_attempts": 1, "logger_name": None,
            "action_pattern": ActionPattern.SINGLE_CALL, "connection_interval": 2,
            "inactivity_timeout": 600, "inactivity_interval": .5, "monitor_delay": 30,
            "logging_pattern": LoggingPattern.ALL_RESULTS, "retry_logging_interval": 5,
            "allowed_error_codes": (), "allowed_connection_exceptions": (), "must_connect": False,
        }
        self.assertEqual(fields, expected)
        return

    def test_aspects_cmd_default_fields(self) -> None:
        aspects = AspectsCmd()
        self.assertEqual((aspects.expected_status, aspects.user, aspects.pty_params, aspects.decode_errors),
                         (0, None, None, "surrogateescape"))
        self.assertEqual(aspects.action_pattern, ActionPattern.SINGLE_CALL)
        self.assertEqual(aspects.inactivity_timeout, 600)
        return

    def test_sequences_are_stored_as_tuples(self) -> None:
        aspects = AspectsCmd(allowed_error_codes=[1, 2], allowed_connection_exceptions=[ConnectionError])
        self.assertEqual(aspects.allowed_error_codes, (1, 2))
        self.assertEqual(aspects.allowed_connection_exceptions, (ConnectionError,))
        return

    def test_repr_shows_the_base_fields_under_the_class_name(self) -> None:
        self.assertEqual(repr(Aspects()), "Aspects(completion_interval=10, completion_timeout=600, "
                                          "connection_timeout=16, max_attempts=1, logger_name=None)")
        self.assertEqual(repr(AspectsCmd(max_attempts=2)), "AspectsCmd(completion_interval=10, completion_timeout=600, "
                                                           "connection_timeout=16, max_attempts=2, logger_name=None)")
        return

    def test_cmd_fields_are_frozen(self) -> None:
        aspects = AspectsCmd(user="root", decode_errors="replace")
        self.assertEqual((aspects.user, aspects.decode_errors), ("root", "replace"))
        with self.assertRaises(AttributeError):
            aspects.user = "guest"
        return

    def test_public_surface(self) -> None:
        missing = [name for name in aspectscmd.__all__ if not hasattr(aspectscmd, name)]
        self.assertEqual(missing, [])
        self.assertEqual(Aspects.__qualname__, "Aspects")
        self.assertEqual(Aspects.__module__, "ccai.aspects.aspectscmd")
        return


class TestDefaultLogger(RestoreLoggerFactoryTestCase):
    """
        The process-wide default logger factory hook.
    """

    def test_explicit_logger_is_kept(self) -> None:
        custom_logger = logging.getLogger("ccai.tests.aspectscmd.explicit")
        calls = []

        def factory() -> object:
            calls.append(1)
            return object()

        set_default_logger_factory(factory)
        calls.clear()
        aspects = AspectsCmd(logger=custom_logger)
        self.assertIs(aspects.logger, custom_logger)
        self.assertEqual(calls, [])
        return

    def test_root_logger_without_a_factory(self) -> None:
        set_default_logger_factory(None)
        self.assertIsNone(get_default_logger_factory())
        self.assertIs(create_default_logger(), logging.getLogger())
        self.assertIs(Aspects().logger, logging.getLogger())
        self.assertIs(DEFAULT_ASPECTS.logger, logging.getLogger())
        self.assertIs(DEFAULT_CMD_ASPECTS.logger, logging.getLogger())
        return

    def test_installed_factory_is_used_for_new_aspects(self) -> None:
        sentinel = object()
        calls = []

        def factory() -> object:
            calls.append(1)
            return sentinel

        set_default_logger_factory(None)
        before = AspectsCmd()
        previous = set_default_logger_factory(factory)
        self.assertIsNone(previous)
        self.assertIs(get_default_logger_factory(), factory)

        after = AspectsCmd()
        self.assertIs(after.logger, sentinel)
        self.assertIs(Aspects().logger, sentinel)
        self.assertIs(before.logger, logging.getLogger())
        self.assertGreaterEqual(len(calls), 2)
        return

    def test_installing_a_factory_refreshes_the_module_defaults(self) -> None:
        set_default_logger_factory(None)
        set_default_logger_factory(lambda: ["default-logger"])
        self.assertEqual(DEFAULT_ASPECTS.logger, ["default-logger"])
        self.assertEqual(DEFAULT_CMD_ASPECTS.logger, ["default-logger"])
        self.assertIsNot(DEFAULT_ASPECTS.logger, DEFAULT_CMD_ASPECTS.logger)
        with self.assertRaises(AttributeError):
            DEFAULT_ASPECTS.logger = None
        return

    def test_reinstalling_the_same_factory_changes_nothing(self) -> None:

        def factory() -> list:
            return ["logger"]

        set_default_logger_factory(factory)
        first = DEFAULT_CMD_ASPECTS.logger
        previous = set_default_logger_factory(factory)
        self.assertIs(previous, factory)
        self.assertIs(DEFAULT_CMD_ASPECTS.logger, first)
        return

    def test_none_restores_the_root_logger(self) -> None:
        set_default_logger_factory(lambda: "other")
        set_default_logger_factory(None)
        self.assertIs(AspectsCmd().logger, logging.getLogger())
        self.assertIs(DEFAULT_CMD_ASPECTS.logger, logging.getLogger())
        return

    def test_non_callable_factory_is_rejected(self) -> None:
        before = get_default_logger_factory()
        with self.assertRaises(TypeError):
            set_default_logger_factory("getEnhancedLogger")
        self.assertIs(get_default_logger_factory(), before)
        return


if __name__ == "__main__":
    unittest.main()
