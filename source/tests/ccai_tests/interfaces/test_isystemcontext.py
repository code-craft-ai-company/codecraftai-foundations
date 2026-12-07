"""
    Unit tests for the :mod:`ccai.interfaces.isystemcontext` module.

    Pins the :class:`ISystemContext` protocol that moved here from
    ``ccai.interop.interfaces.isystemcontext``: its members, their default behaviour and the
    :class:`AspectsCmd` type its methods accept.
"""

import typing
import unittest

from ccai.aspects.aspectscmd import AspectsCmd
from ccai.errors.exceptions import AbstractMethodError
from ccai.interfaces.isystemcontext import ISystemContext


class ExplicitContext(ISystemContext):
    """
        A context that derives from the protocol without overriding anything.
    """


class StructuralContext:
    """
        A context that matches the protocol structurally without deriving from it.
    """

    def run_cmd(self, command: str, exp_status: int = 0, aspects: typing.Optional[AspectsCmd] = None) -> typing.Tuple[int, str, str]:
        rtnval = (0, command, "")
        return rtnval


class TestISystemContext(unittest.TestCase):
    """
        Verify the members and default behaviour of :class:`ISystemContext`.
    """

    def test_is_a_protocol(self) -> None:
        self.assertTrue(getattr(ISystemContext, "_is_protocol", False))
        return

    def test_members(self) -> None:
        found = sorted(name for name in vars(ISystemContext) if not name.startswith("_"))
        self.assertEqual(found, ["close", "directory", "directory_exists", "directory_tree", "file_exists",
                                 "file_pull", "file_push", "open_session", "reboot", "run_cmd",
                                 "verify_connectivity"])
        return

    def test_close_is_a_noop(self) -> None:
        self.assertIsNone(ExplicitContext().close())
        return

    def test_unimplemented_members_raise(self) -> None:
        context = ExplicitContext()
        calls = [
            lambda: context.directory("/"),
            lambda: context.directory_exists("/"),
            lambda: context.directory_tree("/"),
            lambda: context.file_exists("/f"),
            lambda: context.file_pull("/r", "/l"),
            lambda: context.file_push("/l", "/r"),
            lambda: context.open_session(),
            lambda: context.reboot(),
            lambda: context.run_cmd("true"),
            lambda: context.verify_connectivity(),
        ]
        for call in calls:
            with self.assertRaises(AbstractMethodError):
                call()
        return

    def test_methods_accept_the_foundations_aspects_cmd(self) -> None:
        for name in ("open_session", "reboot", "run_cmd"):
            hints = typing.get_type_hints(getattr(ISystemContext, name))
            self.assertEqual(hints["aspects"], typing.Optional[AspectsCmd], name)
        return

    def test_structural_context_satisfies_the_annotation(self) -> None:
        context: ISystemContext = StructuralContext()
        status, stdout, _ = context.run_cmd("echo", aspects=AspectsCmd())
        self.assertEqual((status, stdout), (0, "echo"))
        return

    def test_public_surface(self) -> None:
        import ccai.interfaces.isystemcontext as isystemcontext_module
        self.assertEqual(isystemcontext_module.__all__, ["ISystemContext"])
        return


if __name__ == "__main__":
    unittest.main()
