"""
    .. module:: test_vpnoverlayprofile
        :platform: Darwin, Linux, Unix, Windows
        :synopsis: Unit tests covering the ``tags`` validation of
                   :class:`ccai.interfaces.vpnoverlayprofile.VPNOverlayProfile`.

    .. moduleauthor:: Code Craft AI
"""

import unittest

from ccai.errors.exceptions import ConfigurationError
from ccai.interfaces.vpnoverlayprofile import VPNOverlayProfile


_PROFILE_BASE = {"name": "ci", "provider": "tailscale", "network": "acme.ts.net"}


class TestVPNOverlayProfileTags(unittest.TestCase):
    """
        Verifies ``tags`` must be a collection: a single string or ``None`` is a
        configuration error rather than a tuple of characters or a ``TypeError`` (MYT-720).
    """

    def test_from_dict_scalar_tags_rejected(self) -> None:
        """
            Verifies :meth:`from_dict` rejects a single string for ``tags``.

            :returns: ``None``
        """
        data = dict(_PROFILE_BASE, tags="tag:ci")
        with self.assertRaises(ConfigurationError):
            VPNOverlayProfile.from_dict(data=data)
        return

    def test_from_dict_null_tags_rejected(self) -> None:
        """
            Verifies :meth:`from_dict` rejects ``None`` for ``tags`` with a
            :class:`ConfigurationError`.

            :returns: ``None``
        """
        data = dict(_PROFILE_BASE, tags=None)
        with self.assertRaises(ConfigurationError):
            VPNOverlayProfile.from_dict(data=data)
        return

    def test_constructor_scalar_tags_rejected(self) -> None:
        """
            Verifies the constructor rejects a single string for ``tags``.

            :returns: ``None``
        """
        with self.assertRaises(ConfigurationError):
            VPNOverlayProfile(name="ci", provider="tailscale", network="acme.ts.net", tags="tag:ci")
        return

    def test_from_dict_list_tags_accepted(self) -> None:
        """
            Verifies a list of tags is accepted and normalised to a tuple.

            :returns: ``None``
        """
        prof = VPNOverlayProfile.from_dict(data=dict(_PROFILE_BASE, tags=["tag:ci"]))
        self.assertEqual(prof.tags, ("tag:ci",))
        return

    def test_from_dict_missing_tags_defaults_empty(self) -> None:
        """
            Verifies a profile without ``tags`` has an empty tuple.

            :returns: ``None``
        """
        prof = VPNOverlayProfile.from_dict(data=dict(_PROFILE_BASE))
        self.assertEqual(prof.tags, ())
        return


if __name__ == "__main__":
    unittest.main()
