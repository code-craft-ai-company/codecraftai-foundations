"""
    Unit tests for the :mod:`ccai.interfaces.icommandrunner` module.
"""

import dataclasses
import inspect
import pickle
import shlex
import subprocess
import sys
import unittest
from typing import Callable, Dict, List, Optional
from unittest.mock import MagicMock

from ccai.interfaces.icommandrunner import (
    ICommandRunner,
    RunnerCapabilities,
    RunResult,
    SecretArg,
    redact_argv,
    runner_capabilities,
)


class TestRunResultDataclass(unittest.TestCase):
    """
        Verify the shape and defaults of the :class:`RunResult` dataclass.
    """

    def test_runresult_is_dataclass(self) -> None:
        """
            Confirm `RunResult` is a dataclass.
        """
        is_dc = dataclasses.is_dataclass(RunResult)
        self.assertTrue(is_dc)
        return

    def test_runresult_required_field_names(self) -> None:
        """
            Confirm the dataclass declares the expected field names in order.
        """
        fields = dataclasses.fields(RunResult)
        names = [f.name for f in fields]
        expected = ["exit_code", "stdout", "stderr", "timed_out", "stdout_bytes"]
        self.assertEqual(names, expected)
        return

    def test_runresult_field_types(self) -> None:
        """
            Confirm declared type annotations on the fields.
        """
        annotations = RunResult.__annotations__
        self.assertEqual(annotations["exit_code"], Optional[int])
        self.assertEqual(annotations["stdout"], str)
        self.assertEqual(annotations["stderr"], str)
        self.assertEqual(annotations["timed_out"], bool)
        return

    def test_runresult_timed_out_default_false(self) -> None:
        """
            `timed_out` should default to ``False``.
        """
        result = RunResult(exit_code=0, stdout="", stderr="")
        self.assertEqual(result.timed_out, False)
        return

    def test_runresult_instantiation_full(self) -> None:
        """
            All four fields can be populated explicitly.
        """
        result = RunResult(
            exit_code=2,
            stdout="hello",
            stderr="oops",
            timed_out=True,
        )
        self.assertEqual(result.exit_code, 2)
        self.assertEqual(result.stdout, "hello")
        self.assertEqual(result.stderr, "oops")
        self.assertEqual(result.timed_out, True)
        return

    def test_runresult_replace(self) -> None:
        """
            :func:`dataclasses.replace` produces a new instance with the override applied.
        """
        original = RunResult(exit_code=0, stdout="a", stderr="b")
        replaced = dataclasses.replace(original, stdout="c")
        self.assertEqual(original.stdout, "a")
        self.assertEqual(replaced.stdout, "c")
        self.assertEqual(replaced.exit_code, 0)
        return


class TestICommandRunnerProtocol(unittest.TestCase):
    """
        Verify the contract shape of the :class:`ICommandRunner` protocol.
    """

    def test_protocol_has_run_method(self) -> None:
        """
            ``ICommandRunner`` exposes a ``run`` callable.
        """
        has_run = hasattr(ICommandRunner, "run")
        self.assertTrue(has_run)
        is_callable = callable(getattr(ICommandRunner, "run"))
        self.assertTrue(is_callable)
        return

    def test_run_signature_parameters(self) -> None:
        """
            ``run`` declares the documented parameter names.
        """
        sig = inspect.signature(ICommandRunner.run)
        param_names = list(sig.parameters.keys())
        expected = [
            "self",
            "args",
            "elevated",
            "cwd",
            "env",
            "stdin",
            "timeout",
            "on_output",
            "on_error",
            "capture_output",
        ]
        self.assertEqual(param_names, expected)
        return

    def test_run_signature_defaults(self) -> None:
        """
            ``run`` keyword-only parameters have the documented defaults.
        """
        sig = inspect.signature(ICommandRunner.run)
        params = sig.parameters
        self.assertEqual(params["elevated"].default, False)
        self.assertEqual(params["cwd"].default, None)
        self.assertEqual(params["env"].default, None)
        self.assertEqual(params["stdin"].default, None)
        self.assertEqual(params["timeout"].default, None)
        self.assertEqual(params["on_output"].default, None)
        self.assertEqual(params["on_error"].default, None)
        self.assertEqual(params["capture_output"].default, True)
        return

    def test_run_signature_return_annotation(self) -> None:
        """
            ``run`` returns a :class:`RunResult`.
        """
        sig = inspect.signature(ICommandRunner.run)
        self.assertEqual(sig.return_annotation, RunResult)
        return

    def test_run_signature_param_annotations(self) -> None:
        """
            Validate the parameter type annotations on ``run``.
        """
        sig = inspect.signature(ICommandRunner.run)
        params = sig.parameters
        self.assertEqual(params["args"].annotation, List[str])
        self.assertEqual(params["elevated"].annotation, bool)
        self.assertEqual(params["cwd"].annotation, Optional[str])
        self.assertEqual(params["env"].annotation, Optional[Dict[str, str]])
        self.assertEqual(params["stdin"].annotation, Optional[str])
        self.assertEqual(params["timeout"].annotation, Optional[float])
        self.assertEqual(params["on_output"].annotation, Optional[Callable[[str], None]])
        self.assertEqual(params["on_error"].annotation, Optional[Callable[[str], None]])
        self.assertEqual(params["capture_output"].annotation, bool)
        return

    def test_mock_implementation_satisfies_shape(self) -> None:
        """
            A mock with a ``run`` attribute is callable like the protocol.
        """
        mock_runner = MagicMock(spec=ICommandRunner)
        mock_runner.run.return_value = RunResult(exit_code=0, stdout="ok", stderr="")
        result = mock_runner.run(["/bin/true"])
        self.assertEqual(result.exit_code, 0)
        mock_runner.run.assert_called_once_with(["/bin/true"])
        return


class TestRunResultStdoutBytes(unittest.TestCase):
    """
        Verify the trailing ``stdout_bytes`` field added in foundations 1.4.0.
    """

    def test_stdout_bytes_defaults_to_none(self) -> None:
        """
            A result built the pre-1.4.0 way has ``stdout_bytes`` of ``None``.
        """
        result = RunResult(0, "out", "err", False)
        self.assertIsNone(result.stdout_bytes)
        return

    def test_stdout_bytes_can_be_set(self) -> None:
        """
            ``stdout_bytes`` holds raw bytes when given.
        """
        result = RunResult(exit_code=0, stdout="", stderr="", stdout_bytes=b"\x00\xff")
        self.assertEqual(result.stdout_bytes, b"\x00\xff")
        return


class TestRunnerCapabilities(unittest.TestCase):
    """
        Verify :class:`RunnerCapabilities` and :func:`runner_capabilities`.
    """

    def test_all_flags_default_false(self) -> None:
        """
            Every flag defaults to ``False``.
        """
        caps = RunnerCapabilities()
        self.assertEqual(
            dataclasses.astuple(caps), (False, False, False, False))
        return

    def test_flag_names(self) -> None:
        """
            The dataclass declares the four documented flags in order.
        """
        names = [f.name for f in dataclasses.fields(RunnerCapabilities)]
        self.assertEqual(names, ["private_stdin", "binary_stdin", "streaming_output", "secret_args"])
        return

    def test_is_frozen(self) -> None:
        """
            A declared capability set cannot be changed after construction.
        """
        caps = RunnerCapabilities(private_stdin=True)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            caps.private_stdin = False  # type: ignore[misc]
        return

    def test_non_bool_flag_is_rejected(self) -> None:
        """
            A flag that is not a ``bool`` raises ``TypeError``.
        """
        with self.assertRaises(TypeError):
            RunnerCapabilities(private_stdin="yes")  # type: ignore[arg-type]
        return

    def test_runner_without_capabilities_gets_all_false(self) -> None:
        """
            A third-party runner that declares nothing gets every flag ``False``.
        """
        class _PlainRunner:
            def run(self, args, **kwargs):
                return RunResult(exit_code=0, stdout="", stderr="")

        caps = runner_capabilities(_PlainRunner())
        self.assertEqual(caps, RunnerCapabilities())
        return

    def test_runner_with_capabilities_attribute(self) -> None:
        """
            A ``capabilities`` class attribute is returned as declared.
        """
        declared = RunnerCapabilities(private_stdin=True, secret_args=True)

        class _DeclaringRunner:
            capabilities = declared

        caps = runner_capabilities(_DeclaringRunner())
        self.assertIs(caps, declared)
        return

    def test_runner_with_capabilities_property(self) -> None:
        """
            A ``capabilities`` property is read like an attribute.
        """
        class _PropertyRunner:
            @property
            def capabilities(self) -> RunnerCapabilities:
                return RunnerCapabilities(binary_stdin=True)

        caps = runner_capabilities(_PropertyRunner())
        self.assertTrue(caps.binary_stdin)
        self.assertFalse(caps.private_stdin)
        return

    def test_wrong_type_capabilities_gets_all_false(self) -> None:
        """
            ``capabilities`` of any other type (dict, ``True``, a method, ``None``) gives all ``False``.
        """
        class _DictRunner:
            capabilities = {"private_stdin": True}

        class _BoolRunner:
            capabilities = True

        class _MethodRunner:
            def capabilities(self):
                return RunnerCapabilities(private_stdin=True)

        class _NoneRunner:
            capabilities = None

        for runner_type in (_DictRunner, _BoolRunner, _MethodRunner, _NoneRunner):
            caps = runner_capabilities(runner_type())
            self.assertEqual(caps, RunnerCapabilities(), runner_type.__name__)
        return

    def test_mock_runner_gets_all_false(self) -> None:
        """
            A ``MagicMock`` runner (spec'd or not) gets every flag ``False``.
        """
        self.assertEqual(runner_capabilities(MagicMock()), RunnerCapabilities())
        self.assertEqual(runner_capabilities(MagicMock(spec=ICommandRunner)), RunnerCapabilities())
        return

    def test_protocol_run_has_no_new_keywords(self) -> None:
        """
            The capability keywords are not on the Protocol, so old runners still conform.
        """
        params = inspect.signature(ICommandRunner.run).parameters
        self.assertNotIn("capture_bytes", params)
        self.assertNotIn("stream_output", params)
        self.assertFalse(hasattr(ICommandRunner, "capabilities"))
        return

    def test_caller_passes_capture_bytes_only_when_declared(self) -> None:
        """
            The documented keyword rule: a caller adds ``capture_bytes`` only for a runner that
            declares ``binary_stdin``, so a runner without the keyword is never sent it.
        """
        class _OldRunner:
            def __init__(self):
                self.calls = []

            def run(self, args, *, stdin=None):
                self.calls.append({"args": args, "stdin": stdin})
                return RunResult(exit_code=0, stdout="out", stderr="")

        class _BinaryRunner:
            capabilities = RunnerCapabilities(private_stdin=True, binary_stdin=True)

            def __init__(self):
                self.calls = []

            def run(self, args, *, stdin=None, capture_bytes=False):
                self.calls.append({"args": args, "stdin": stdin, "capture_bytes": capture_bytes})
                return RunResult(exit_code=0, stdout="", stderr="", stdout_bytes=b"\x01" if capture_bytes else None)

        def _caller(runner):
            run_kwargs = {}
            if runner_capabilities(runner).binary_stdin:
                run_kwargs["capture_bytes"] = True
                run_kwargs["stdin"] = b"\x00payload"
            else:
                run_kwargs["stdin"] = "cGF5bG9hZA=="
            return runner.run(["cat"], **run_kwargs)

        old_runner = _OldRunner()
        _caller(old_runner)
        self.assertEqual(old_runner.calls, [{"args": ["cat"], "stdin": "cGF5bG9hZA=="}])

        binary_runner = _BinaryRunner()
        result = _caller(binary_runner)
        self.assertEqual(binary_runner.calls,
                         [{"args": ["cat"], "stdin": b"\x00payload", "capture_bytes": True}])
        self.assertEqual(result.stdout_bytes, b"\x01")
        return


class TestSecretArg(unittest.TestCase):
    """
        Verify :class:`SecretArg` behaves as its value everywhere except ``repr``.
    """

    def test_is_str(self) -> None:
        """
            A ``SecretArg`` is a ``str``.
        """
        self.assertIsInstance(SecretArg("pw"), str)
        return

    def test_equals_and_hashes_like_value(self) -> None:
        """
            Equality and hash match the plain value.
        """
        secret = SecretArg("hunter2")
        self.assertEqual(secret, "hunter2")
        self.assertEqual(hash(secret), hash("hunter2"))
        self.assertIn(secret, {"hunter2"})
        return

    def test_str_returns_value(self) -> None:
        """
            ``str()`` and f-strings return the value (subprocess and shlex need it).
        """
        secret = SecretArg("hunter2")
        self.assertEqual(str(secret), "hunter2")
        self.assertEqual(f"{secret}", "hunter2")
        return

    def test_repr_hides_value(self) -> None:
        """
            ``repr()`` of the element, and of an argv list holding it, never shows the value.
        """
        secret = SecretArg("hunter2")
        self.assertNotIn("hunter2", repr(secret))
        self.assertNotIn("hunter2", repr(["vmrun", "-gp", secret]))
        self.assertNotIn("hunter2", "%r" % (secret,))
        return

    def test_shlex_quote_uses_value(self) -> None:
        """
            :func:`shlex.quote` quotes the value.
        """
        self.assertEqual(shlex.quote(SecretArg("a b")), "'a b'")
        return

    def test_subprocess_receives_value(self) -> None:
        """
            :mod:`subprocess` passes the value to the child process unchanged.
        """
        secret = SecretArg("hunter2 'x'")
        completed = subprocess.run(
            [sys.executable, "-c", "import sys; sys.stdout.write(sys.argv[1])", secret],
            capture_output=True, text=True, timeout=60, check=True)
        self.assertEqual(completed.stdout, "hunter2 'x'")
        return

    def test_pickle_round_trip(self) -> None:
        """
            A pickled ``SecretArg`` comes back as a ``SecretArg`` with the same value.
        """
        restored = pickle.loads(pickle.dumps(SecretArg("pw")))
        self.assertIsInstance(restored, SecretArg)
        self.assertEqual(restored, "pw")
        return


class TestRedactArgv(unittest.TestCase):
    """
        Verify :func:`redact_argv`.
    """

    def test_replaces_only_secret_elements(self) -> None:
        """
            Secret elements become the placeholder, others are kept.
        """
        args = ["vmrun", "-gu", "admin", "-gp", SecretArg("hunter2"), "list"]
        redacted = redact_argv(args)
        self.assertEqual(redacted, ["vmrun", "-gu", "admin", "-gp", "***", "list"])
        return

    def test_custom_placeholder(self) -> None:
        """
            The placeholder can be chosen.
        """
        redacted = redact_argv(["x", SecretArg("pw")], placeholder="<redacted>")
        self.assertEqual(redacted, ["x", "<redacted>"])
        return

    def test_does_not_change_input(self) -> None:
        """
            The argv list given is left as it was.
        """
        secret = SecretArg("pw")
        args = ["x", secret]
        redact_argv(args)
        self.assertIs(args[1], secret)
        return

    def test_joined_log_line_has_no_secret(self) -> None:
        """
            A log line built from the redacted list does not contain the value.
        """
        line = shlex.join(redact_argv(["login", SecretArg("--password=hunter2")]))
        self.assertNotIn("hunter2", line)
        return


if __name__ == "__main__":
    unittest.main()
