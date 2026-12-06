"""
    .. module:: ibinaryfileoperator
        :platform: Darwin, Linux, Unix, Windows
        :synopsis: Protocol for reading and writing files as bytes.
"""

from typing import Protocol, runtime_checkable

__all__ = ["IBinaryFileOperator"]


@runtime_checkable
class IBinaryFileOperator(Protocol):
    """
        Protocol for file operators that can read and write files as raw bytes.

        It is separate from :class:`ccai.interfaces.ifileoperator.IFileOperator`, which is unchanged,
        so existing file operators keep conforming.  A file operator that implements both declares
        both.  Callers check for it with ``isinstance(operator, IBinaryFileOperator)``, which only
        confirms the two methods exist, and otherwise keep their text path.
    """

    def write_bytes(self, path: str, content: bytes, elevated: bool = False) -> None:
        """
            Write bytes to a file, replacing it if it exists.

            :param path: The path of the file.
            :param content: The bytes to write, unchanged.
            :param elevated: When ``True`` the file is written with elevated privileges.
        """

    def read_bytes(self, path: str, elevated: bool = False) -> bytes:
        """
            Read the contents of a file as bytes.

            :param path: The path of the file.
            :param elevated: When ``True`` the file is read with elevated privileges.

            :returns: The contents of the file, unchanged.
        """
