"""
    .. module:: aspectscmd
        :platform: Darwin, Linux, Unix, Windows
        :synopsis: Module that contains the command :class:`Aspects` and :class:`AspectsCmd` classes, the
                   :class:`ActionPattern` and :class:`LoggingPattern` vocabularies and the constants used
                   to provide aspect behaviors to command runners.

    These types moved here unchanged from ``ccai.interop.aspects`` (``codecraftai-interop``), so
    packages such as ``codecraftai-protocol-ssh`` can accept command aspects without depending on
    interop. ``ccai.interop.aspects`` re-exports the same class objects under the same names, so
    ``isinstance`` and ``issubclass`` give the same answer through either import path.

    The :class:`Aspects` class in this module is the command-tier aspects class. It derives from
    :class:`ccai.aspects.aspects.Aspects`, the root of the aspects hierarchy, and keeps the class
    name it had in interop so its ``repr`` is unchanged.

    **The default logger.** An aspects object built without a ``logger`` gets the process-wide default
    logger, which :func:`create_default_logger` returns. Foundations has no dependencies, so the
    default is the root :class:`logging.Logger` until a higher package installs a factory with
    :func:`set_default_logger_factory`. ``codecraftai-interop`` installs
    ``ccai.xmodules.xlogging.enhancedloggers.getEnhancedLogger`` when it is imported, which is the
    default interop always used. Installing a factory also gives :data:`DEFAULT_ASPECTS` and
    :data:`DEFAULT_CMD_ASPECTS` a logger from the new factory, so the module defaults always carry
    the current process-wide default logger.

    .. moduleauthor:: Myron Walker <myron.walker@gmail.com>
"""

__author__ = "Myron Walker"
__copyright__ = "Copyright 2025, Code Craft AI LLC"
__credits__ = []


from typing import Any, Callable, Tuple, Type, Optional, Union

from enum import IntEnum

import logging
import threading

from ccai.aspects.aspects import Aspects as AspectsBase


__all__ = [
    "ActionPattern",
    "LoggingPattern",
    "DEFAULT_COMPLETION_TIMEOUT",
    "DEFAULT_COMPLETION_INTERVAL",
    "DEFAULT_CONNECTION_TIMEOUT",
    "DEFAULT_CONNECTION_INTERVAL",
    "DEFAULT_ALLOWED_CONNECTION_EXCEPTIONS",
    "DEFAULT_INACTIVITY_TIMEOUT",
    "DEFAULT_INACTIVITY_INTERVAL",
    "DEFAULT_MONITOR_DELAY",
    "DEFAULT_RETRY_LOGGING_INTERVAL",
    "DEFAULT_LOGGING_PATTERN",
    "DEFAULT_MUST_CONNECT",
    "DEFAULT_ALLOWED_ERROR_CODES",
    "DEFAULT_DECODE_ERRORS",
    "Aspects",
    "AspectsCmd",
    "DEFAULT_ASPECTS",
    "DEFAULT_CMD_ASPECTS",
    "create_default_logger",
    "get_default_logger_factory",
    "set_default_logger_factory",
]


class ActionPattern(IntEnum):
    """
        An action pattern to use when using aspects to change the behavior of an API.
    """
    SINGLE_CALL = 0
    SINGLE_CONNECTED_CALL = 1
    DO_UNTIL_SUCCESS = 2
    DO_WHILE_SUCCESS = 3
    DO_UNTIL_CONNECTION_FAILURE = 4

class LoggingPattern:
    """
        A logging pattern to use when logging commands.
    """
    ALL_RESULTS = 0
    FAILURE_ONLY = 1
    SUCCESS_ONLY = 2


DEFAULT_COMPLETION_TIMEOUT = 600
DEFAULT_COMPLETION_INTERVAL = 10

DEFAULT_CONNECTION_TIMEOUT = 16
DEFAULT_CONNECTION_INTERVAL = 2
DEFAULT_ALLOWED_CONNECTION_EXCEPTIONS: Tuple[Type[BaseException], ...] = ()

DEFAULT_INACTIVITY_TIMEOUT = 600
DEFAULT_INACTIVITY_INTERVAL = .5

DEFAULT_MONITOR_DELAY = 30

DEFAULT_RETRY_LOGGING_INTERVAL = 5

DEFAULT_LOGGING_PATTERN = LoggingPattern.ALL_RESULTS

DEFAULT_MUST_CONNECT = False

DEFAULT_ALLOWED_ERROR_CODES: Tuple[int, ...] = ()

# How command output bytes that are not valid UTF-8 are decoded.  'surrogateescape' keeps the
# original bytes recoverable with ``text.encode("utf-8", "surrogateescape")``; 'replace' substitutes
# U+FFFD; 'strict' raises :class:`UnicodeDecodeError` (the behaviour before this setting existed).
DEFAULT_DECODE_ERRORS = "surrogateescape"


# The process-wide default logger factory.  ``None`` means the root :class:`logging.Logger`.  It is
# changed only through :func:`set_default_logger_factory`, which holds the lock while it also gives
# the module defaults a logger from the new factory.
_default_logger_factory: Optional[Callable[[], Any]] = None
_default_logger_lock = threading.Lock()


def create_default_logger() -> Any:
    """
        Creates the logger that an aspects object built without a ``logger`` uses.

        The factory installed with :func:`set_default_logger_factory` is called with no arguments and
        its result is returned. When no factory is installed the root :class:`logging.Logger` is
        returned, which is the logger ``getEnhancedLogger()`` wraps, so records reach the same
        handlers.

        :returns: The process-wide default logger.
    """
    factory = _default_logger_factory

    if factory is None:
        rtnval = logging.getLogger()
    else:
        rtnval = factory()

    return rtnval


def get_default_logger_factory() -> Optional[Callable[[], Any]]:
    """
        Returns the installed process-wide default logger factory.

        :returns: The factory installed with :func:`set_default_logger_factory`, or ``None`` when the
                  root :class:`logging.Logger` is the default.
    """
    rtnval = _default_logger_factory
    return rtnval


def set_default_logger_factory(factory: Optional[Callable[[], Any]]) -> Optional[Callable[[], Any]]:
    """
        Installs the process-wide factory that creates the logger of every aspects object built without
        a ``logger``.

        A higher package with a richer logger installs it once at import, for example
        ``codecraftai-interop`` installs ``getEnhancedLogger``. Aspects objects created after the call
        get a logger from the new factory; aspects objects created before it keep the logger they
        were given. :data:`DEFAULT_ASPECTS` and :data:`DEFAULT_CMD_ASPECTS` are module-owned and are
        given a logger from the new factory, so they always carry the current default logger.
        Installing the factory that is already installed changes nothing.

        :param factory: A callable that takes no arguments and returns a logger, or ``None`` to make
                        the root :class:`logging.Logger` the default again.

        :returns: The factory that was installed before the call, or ``None``, so a caller can restore it.

        :raises TypeError: If ``factory`` is neither ``None`` nor callable.
    """
    global _default_logger_factory

    if factory is not None and not callable(factory):
        errmsg = "The default logger factory must be callable or None. factory={!r}".format(factory)
        raise TypeError(errmsg)

    with _default_logger_lock:
        rtnval = _default_logger_factory

        if factory is not rtnval:
            _default_logger_factory = factory

            # The module defaults are frozen for callers; this module owns them and keeps their
            # logger in step with the process-wide default, so it bypasses the freeze on purpose.
            for default_aspects in (DEFAULT_ASPECTS, DEFAULT_CMD_ASPECTS):
                default_logger = create_default_logger()
                object.__setattr__(default_aspects, "logger", default_logger)

    return rtnval


class Aspects(AspectsBase):
    """
        Aspects are utilized with the interop APIs and agents such as the :class:`SSHAgent` class in order
        to modify the behavior of APIs with respect to retry parameter such as timeout, interval, looping patterns
        logging, etc.  The aspects object provides a way to package this common criteria into a single parameter
        or constant you can  pass to multiple APIs

        This class derives from :class:`ccai.aspects.aspects.Aspects`, the root of the aspects hierarchy,
        so any interop aspects object is accepted wherever the contract-layer base is expected. Instances
        compare by identity, are hashable and are frozen at the end of ``__init__``; a subclass that adds
        fields sets them before calling ``super().__init__``.
    """

    def __init__(self, action_pattern: ActionPattern = ActionPattern.SINGLE_CALL,
                       completion_timeout: float = DEFAULT_COMPLETION_TIMEOUT,
                       completion_interval: float = DEFAULT_COMPLETION_INTERVAL,
                       connection_timeout: float = DEFAULT_CONNECTION_TIMEOUT,
                       connection_interval: float = DEFAULT_CONNECTION_INTERVAL,
                       inactivity_timeout: float = DEFAULT_INACTIVITY_TIMEOUT,
                       inactivity_interval: float = DEFAULT_INACTIVITY_INTERVAL,
                       monitor_delay: float = DEFAULT_MONITOR_DELAY,
                       logging_pattern: LoggingPattern = DEFAULT_LOGGING_PATTERN,
                       retry_logging_interval: int = DEFAULT_RETRY_LOGGING_INTERVAL,
                       allowed_error_codes: Tuple[int] = DEFAULT_ALLOWED_ERROR_CODES,
                       allowed_connection_exceptions: Tuple[BaseException] = DEFAULT_ALLOWED_CONNECTION_EXCEPTIONS,
                       must_connect: bool = DEFAULT_MUST_CONNECT,
                       max_attempts: int = 1,
                       logger_name: Optional[str] = None,
                       logger: Optional[logging.Logger]=None):
        """
            Creates an :class:`Aspects` instance package.

            :param action_pattern: The :class:`ActionPattern` that the API should exhibit such as
                                   SINGULAR, DO_UNTIL_SUCCESS, DO_WHILE_SUCCESS
            :param completion_timeout: The time in seconds as a float that is the max time before
                                       timeout for the activity to complete.
            :param completion_interval: The time in seconds as a float that is waited before reattempting
                                        an activity.
            :param connection_timeout: The time in seconds as a float that is the timeout for making a connection.
            :param connection_interval: The time in seconds as a float that is waited before reattempting
                                        to connect.
            :param inactivity_timeout: The time in seconds as a float that is the max time before timeout
                                       that is waited before a :class:`TimeoutError` is raised due to inactivity.
            :param inactivity_interval: The time in seconds as a float that is waited before reattempting an activity.
            :param monitor_delay: Delay in seconds before monitoring activity after startup.
            :param logging_pattern: Pattern controlling how command results are logged.
            :param retry_logging_interval: The logging interval for retry loops.
            :param allowed_error_codes: A list of error codes that allow retry
            :param allowed_connection_exceptions: List of exceptions that do not count as connection failures.
            :param must_connect: Used to indicate that connection failures should be raised.
            :param max_attempts: Maximum attempts for callers that reconcile against a remote system.
            :param logger_name: Optional logger name a caller can route logs into.
            :param logger: Optional logger for output.
        """
        super().__init__(completion_interval=completion_interval, completion_timeout=completion_timeout,
                         connection_timeout=connection_timeout, max_attempts=max_attempts, logger_name=logger_name)

        self.action_pattern = action_pattern
        self.connection_interval = connection_interval
        self.inactivity_timeout = inactivity_timeout
        self.inactivity_interval = inactivity_interval
        self.monitor_delay = monitor_delay
        self.logging_pattern = logging_pattern
        self.retry_logging_interval = retry_logging_interval
        self.allowed_error_codes = tuple(allowed_error_codes)
        self.allowed_connection_exceptions = tuple(allowed_connection_exceptions)
        self.must_connect=must_connect

        if logger is None:
            self.logger = create_default_logger()
        else:
            self.logger = logger

        self.freeze()
        return


class AspectsCmd(Aspects):
    """
        Extends :class:`Aspects` with command-specific parameters.
    """
    def __init__(self, expected_status: Union[int, Tuple[int]]=0,
                       user: Optional[str]=None,
                       pty_params: Optional[dict]=None,
                       action_pattern: ActionPattern = ActionPattern.SINGLE_CALL,
                       completion_timeout: float = DEFAULT_COMPLETION_TIMEOUT,
                       completion_interval: float = DEFAULT_COMPLETION_INTERVAL,
                       connection_timeout: float = DEFAULT_CONNECTION_TIMEOUT,
                       connection_interval: float = DEFAULT_CONNECTION_INTERVAL,
                       inactivity_timeout: float = DEFAULT_INACTIVITY_TIMEOUT,
                       inactivity_interval: float = DEFAULT_INACTIVITY_INTERVAL,
                       monitor_delay: float = DEFAULT_MONITOR_DELAY,
                       logging_pattern: LoggingPattern = DEFAULT_LOGGING_PATTERN,
                       retry_logging_interval: int = DEFAULT_RETRY_LOGGING_INTERVAL,
                       allowed_error_codes: Tuple[int] = DEFAULT_ALLOWED_ERROR_CODES,
                       allowed_connection_exceptions: Tuple[BaseException] = DEFAULT_ALLOWED_CONNECTION_EXCEPTIONS,
                       must_connect: bool = DEFAULT_MUST_CONNECT,
                       max_attempts: int = 1,
                       logger_name: Optional[str] = None,
                       logger: Optional[logging.Logger]=None,
                       decode_errors: str = DEFAULT_DECODE_ERRORS):
        """
            Creates an :class:`AspectsCmd` instance.

            :param expected_status: Status code or list of acceptable status codes.
            :param user: Optional user name to use for command execution.
            :param pty_params: Dictionary of pseudo-terminal parameters.
            :param action_pattern: The :class:`ActionPattern` that the API should exhibit such as
                                   SINGULAR, DO_UNTIL_SUCCESS, DO_WHILE_SUCCESS
            :param completion_timeout: The time in seconds as a float that is the max time before
                                       timeout for the activity to complete.
            :param completion_interval: The time in seconds as a float that is waited before reattempting
                                        an activity.
            :param connection_timeout: The time in seconds as a float that is the timeout for making a connection.
            :param connection_interval: The time in seconds as a float that is waited before reattempting
                                        to connect.
            :param inactivity_timeout: The time in seconds as a float that is the max time before timeout
                                       that is waited before a :class:`TimeoutError` is raised due to inactivity.
            :param inactivity_interval: The time in seconds as a float that is waited before reattempting an activity.
            :param monitor_delay: Delay in seconds before monitoring activity after startup.
            :param logging_pattern: Pattern controlling how command results are logged.
            :param retry_logging_interval: The logging interval for retry loops.
            :param allowed_error_codes: A list of error codes that allow retry
            :param allowed_connection_exceptions: List of exceptions that do not count as connection failures.
            :param must_connect: Used to indicate that connection failures should be raised.
            :param max_attempts: Maximum attempts for callers that reconcile against a remote system.
            :param logger_name: Optional logger name a caller can route logs into.
            :param logger: Optional logger for output.
            :param decode_errors: The error handler used to decode command output that is not valid
                                  UTF-8: 'surrogateescape' (default, the original bytes stay
                                  recoverable), 'replace' or 'strict'.
        """
        # Command fields are set first because the base initialiser freezes the instance.
        self.expected_status = expected_status
        self.user = user
        self.pty_params = pty_params
        self.decode_errors = decode_errors

        super().__init__(action_pattern=action_pattern,
                         completion_timeout=completion_timeout,
                         completion_interval=completion_interval,
                         connection_timeout=connection_timeout,
                         connection_interval=connection_interval,
                         inactivity_timeout=inactivity_timeout,
                         inactivity_interval=inactivity_interval,
                         monitor_delay=monitor_delay,
                         logging_pattern=logging_pattern,
                         retry_logging_interval=retry_logging_interval,
                         allowed_error_codes=allowed_error_codes,
                         allowed_connection_exceptions=allowed_connection_exceptions,
                         must_connect=must_connect,
                         max_attempts=max_attempts,
                         logger_name=logger_name,
                         logger=logger)

        return




DEFAULT_ASPECTS = Aspects()
DEFAULT_CMD_ASPECTS = AspectsCmd()
