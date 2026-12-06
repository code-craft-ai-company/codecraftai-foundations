"""
    .. module:: icommandrunner
        :platform: Darwin, Linux, Unix, Windows
        :synopsis: Protocol for running commands, the result container they return, the optional
                   capabilities a runner can declare and the secret argv element type.
"""

from typing import Any, Protocol, Callable, Optional, Dict, Iterable, List
from dataclasses import dataclass, fields

__all__ = [
    "RunResult",
    "ICommandRunner",
    "RunnerCapabilities",
    "runner_capabilities",
    "SecretArg",
    "redact_argv",
    "DEFAULT_REDACTION_PLACEHOLDER",
]


DEFAULT_REDACTION_PLACEHOLDER = "***"


@dataclass
class RunResult:
    """
        Result of a command executed through an ICommandRunner.

        :ivar exit_code: The exit code of the command, or ``None`` when it did not finish.
        :ivar stdout: The standard output of the command as text.
        :ivar stderr: The standard error of the command as text.
        :ivar timed_out: ``True`` when the command was stopped because it ran past its timeout.
        :ivar stdout_bytes: The raw standard output, set only by a runner that declares
                            ``binary_stdin`` and was called with ``capture_bytes=True``; otherwise ``None``.
    """
    exit_code: Optional[int]
    stdout: str
    stderr: str
    timed_out: bool = False
    stdout_bytes: Optional[bytes] = None


@dataclass(frozen=True)
class RunnerCapabilities:
    """
        The optional features a command runner declares through a ``capabilities`` attribute or
        property.  Every flag defaults to ``False``, which is what a runner that declares nothing
        gets from :func:`runner_capabilities`.  See :class:`ICommandRunner` for what each flag
        promises.

        :ivar private_stdin: ``stdin`` reaches the command's standard input and never appears in
                             argv, a process list or a log.
        :ivar binary_stdin: ``stdin`` may be ``bytes`` and the ``capture_bytes=True`` keyword fills
                            :attr:`RunResult.stdout_bytes`.
        :ivar streaming_output: The ``stream_output=True`` keyword makes ``on_output``/``on_error``
                                receive chunks as they arrive.
        :ivar secret_args: :class:`SecretArg` argv elements are redacted in every log line.
    """
    private_stdin: bool = False
    binary_stdin: bool = False
    streaming_output: bool = False
    secret_args: bool = False

    def __post_init__(self):
        """
            Checks that every flag is a ``bool``.

            :raises TypeError: When a flag is not a ``bool``.
        """
        for nxt_field in fields(self):
            flag_value = getattr(self, nxt_field.name)
            if not isinstance(flag_value, bool):
                errmsg = "RunnerCapabilities.{} must be a bool, got {}.".format(
                    nxt_field.name, type(flag_value).__name__)
                raise TypeError(errmsg)
        return


def runner_capabilities(runner: Any) -> RunnerCapabilities:
    """
        Returns the capabilities a command runner declares.

        The runner declares them through an optional ``capabilities`` attribute or property that
        holds a :class:`RunnerCapabilities`.  When the runner has no such member, or it holds
        anything else (``None``, a dict, a method, a mock), every flag is ``False`` and the caller
        must use only the plain :meth:`ICommandRunner.run` contract.  An exception raised by the
        runner's own ``capabilities`` property is not caught.

        :param runner: The command runner to inspect.

        :returns: The declared :class:`RunnerCapabilities`, or one with every flag ``False``.
    """
    rtnval = RunnerCapabilities()

    declared = getattr(runner, "capabilities", None)
    if isinstance(declared, RunnerCapabilities):
        rtnval = declared

    return rtnval


class SecretArg(str):
    """
        An argv element that holds a secret (a password, a token).  Runners that declare
        ``secret_args`` replace it with a placeholder in every log line (see :func:`redact_argv`).

        A ``SecretArg`` compares, hashes and passes to :mod:`subprocess` exactly like its ``str``
        value, so a runner that does not know the type still runs the command correctly; it just
        logs the value as it logs any other argument.  ``repr()`` never shows the value, so an argv
        list logged with ``%r`` or ``!r`` is masked.  ``str()``, ``format()`` and f-strings DO return
        the value, because :mod:`subprocess` and :func:`shlex.quote` need it: never build a log line
        with them.  String operations (``+``, ``join``, slicing, ``shlex.join``) return a plain
        ``str`` that is no longer marked as secret, so put the whole element in the ``SecretArg``
        (``SecretArg("--password=" + pw)``) rather than concatenating one in.
    """

    __slots__ = ()

    def __repr__(self) -> str:
        """
            Returns a representation that does not contain the secret value.
        """
        rtnval = "SecretArg('{}')".format(DEFAULT_REDACTION_PLACEHOLDER)
        return rtnval


def redact_argv(args: Iterable[str], placeholder: str = DEFAULT_REDACTION_PLACEHOLDER) -> List[str]:
    """
        Returns a copy of an argv list that is safe for a log line: every :class:`SecretArg`
        element is replaced by ``placeholder`` and every other element is kept as it is.

        :param args: The command and its arguments as an argv list.
        :param placeholder: The text that replaces each secret element.

        :returns: The redacted argv list.  ``args`` is not changed.
    """
    rtnval: List[str] = []

    for arg in args:
        if isinstance(arg, SecretArg):
            rtnval.append(placeholder)
        else:
            rtnval.append(arg)

    return rtnval


class ICommandRunner(Protocol):
    """
        Protocol defining the standard interface for executing commands across
        different system management domains.

        **Optional capabilities.**  A runner MAY declare extra features through a ``capabilities``
        attribute or property holding a :class:`RunnerCapabilities`.  It is not a member of this
        Protocol, so a runner that declares nothing still conforms; read it with
        :func:`runner_capabilities`, which gives every flag ``False`` for such a runner.  Each flag
        that is ``True`` promises:

        - ``private_stdin``: ``stdin`` reaches the command's standard input and never appears in
          argv, a process list or a log.  Without it a runner may deliver ``stdin`` by other means
          (for example on a remote command line), so callers must not send secrets through it.
        - ``binary_stdin``: ``stdin`` may be ``bytes`` (sent unchanged), and the ``capture_bytes=True``
          keyword fills :attr:`RunResult.stdout_bytes` with the raw standard output.
        - ``streaming_output``: the ``stream_output=True`` keyword makes ``on_output``/``on_error``
          receive chunks as they arrive.  Without it they are called once, after completion.
        - ``secret_args``: :class:`SecretArg` elements of ``args`` are redacted in every log line.

        **Keyword rule.**  The ``capture_bytes`` and ``stream_output`` keywords are not part of the
        :meth:`run` signature.  A caller passes one ONLY when the runner declares the matching flag
        (``capture_bytes`` with ``binary_stdin``, ``stream_output`` with ``streaming_output``), and
        passes ``bytes`` stdin only with ``binary_stdin``.  Otherwise the caller uses its plain path.
        A runner that declares a flag MUST accept the matching keyword with a ``False`` default.
    """
    def run(
        self,
        args: List[str],
        *,
        elevated: bool = False,
        cwd: Optional[str] = None,
        env: Optional[Dict[str, str]] = None,
        stdin: Optional[str] = None,
        timeout: Optional[float] = None,
        on_output: Optional[Callable[[str], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
        capture_output: bool = True,
    ) -> RunResult:
        """
            Executes a command and returns a :class:`RunResult`.

            :param args: The command and its arguments as an argv list.  Elements may be
                         :class:`SecretArg`; a runner that declares ``secret_args`` redacts them from
                         its log lines.
            :param elevated: When ``True`` the command is run with elevated privileges.
            :param cwd: The working directory for the command, or ``None`` for the runner default.
            :param env: The environment variables for the command, or ``None`` for the runner default.
            :param stdin: Text to send to the command on standard input, or ``None``.  A runner that
                          declares ``private_stdin`` delivers it on standard input only, never in argv,
                          a process list or a log.  ``bytes`` only when the runner declares ``binary_stdin``.
            :param timeout: The maximum number of seconds to allow the command to run, or ``None``.
            :param on_output: Optional callback that receives standard output text.
            :param on_error: Optional callback that receives standard error text.
            :param capture_output: When ``True`` the output is captured into the returned result.

            :returns: The :class:`RunResult` with the exit code, output and timeout state of the command.
        """
