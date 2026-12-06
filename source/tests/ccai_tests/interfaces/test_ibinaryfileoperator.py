"""
    Unit tests for the :mod:`ccai.interfaces.ibinaryfileoperator` module.
"""

import inspect
import unittest

from ccai.interfaces.ibinaryfileoperator import IBinaryFileOperator
from ccai.interfaces.ifileoperator import IFileOperator


class _TextOnlyOperator:
    """
        A third-party file operator written against IFileOperator only.
    """

    def write_text(self, path: str, content: str, elevated: bool = False) -> None:
        return

    def delete(self, path: str, elevated: bool = False) -> None:
        return

    def read_text(self, path: str, elevated: bool = False) -> str:
        return ""

    def list_dir(self, path: str, elevated: bool = False):
        return []

    def exists(self, path: str, elevated: bool = False) -> bool:
        return False


class _MemoryBinaryOperator(_TextOnlyOperator):
    """
        An in-memory operator that also implements IBinaryFileOperator.
    """

    def __init__(self):
        self.files = {}

    def write_bytes(self, path: str, content: bytes, elevated: bool = False) -> None:
        self.files[path] = (content, elevated)
        return

    def read_bytes(self, path: str, elevated: bool = False) -> bytes:
        rtnval = self.files[path][0]
        return rtnval


class TestIBinaryFileOperatorProtocol(unittest.TestCase):
    """
        Verify the shape of :class:`IBinaryFileOperator`.
    """

    def test_write_bytes_signature(self) -> None:
        """
            ``write_bytes(path, content, elevated=False) -> None``.
        """
        sig = inspect.signature(IBinaryFileOperator.write_bytes)
        params = sig.parameters
        self.assertEqual(list(params.keys()), ["self", "path", "content", "elevated"])
        self.assertEqual(params["path"].annotation, str)
        self.assertEqual(params["content"].annotation, bytes)
        self.assertEqual(params["elevated"].annotation, bool)
        self.assertEqual(params["elevated"].default, False)
        self.assertEqual(sig.return_annotation, None)
        return

    def test_read_bytes_signature(self) -> None:
        """
            ``read_bytes(path, elevated=False) -> bytes``.
        """
        sig = inspect.signature(IBinaryFileOperator.read_bytes)
        params = sig.parameters
        self.assertEqual(list(params.keys()), ["self", "path", "elevated"])
        self.assertEqual(params["elevated"].default, False)
        self.assertEqual(sig.return_annotation, bytes)
        return

    def test_ifileoperator_is_unchanged(self) -> None:
        """
            ``IFileOperator`` does not gain the byte methods.
        """
        self.assertFalse(hasattr(IFileOperator, "read_bytes"))
        self.assertFalse(hasattr(IFileOperator, "write_bytes"))
        return

    def test_text_only_operator_is_not_binary(self) -> None:
        """
            An operator without the byte methods fails the runtime check, so callers keep the text path.
        """
        self.assertNotIsInstance(_TextOnlyOperator(), IBinaryFileOperator)
        return

    def test_binary_operator_passes_runtime_check(self) -> None:
        """
            An operator with both byte methods passes the runtime check.
        """
        self.assertIsInstance(_MemoryBinaryOperator(), IBinaryFileOperator)
        return

    def test_binary_round_trip_through_protocol(self) -> None:
        """
            Bytes written through the protocol read back unchanged, and ``elevated`` is passed through.
        """
        operator: IBinaryFileOperator = _MemoryBinaryOperator()
        operator.write_bytes("/tmp/x.bin", b"\x00\xffdata", elevated=True)
        self.assertEqual(operator.read_bytes("/tmp/x.bin"), b"\x00\xffdata")
        self.assertEqual(operator.files["/tmp/x.bin"][1], True)
        return


if __name__ == "__main__":
    unittest.main()
