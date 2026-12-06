"""
    .. module:: test_vpnjoinspec
        :platform: Darwin, Linux, Unix, Windows
        :synopsis: Unit tests for the Twingate fields of :class:`ccai.interfaces.vpnjoinspec.VPNJoinSpec`.

    .. moduleauthor:: Code Craft AI
"""

import unittest

from ccai.interfaces.schemavalidationerror import SchemaValidationError
from ccai.interfaces.vpnjoinspec import VPNJoinSpec


def _twingate(**kwargs) -> VPNJoinSpec:
    rtnval = VPNJoinSpec(provider="twingate", control_plane_credential="tg-svc",
                         hostname_template="conn-{index}", connector_only=True, **kwargs)
    return rtnval


def _tailscale(**kwargs) -> VPNJoinSpec:
    rtnval = VPNJoinSpec(provider="tailscale", control_plane_credential="ts-oauth",
                         hostname_template="node-{index}", **kwargs)
    return rtnval


class TestVPNJoinSpecTwingateFields(unittest.TestCase):
    """
        Verifies ``network`` and ``connector_token_credential`` (MYT-076/588).
    """

    def test_twingate_carries_network_and_token_credential(self) -> None:
        """
            Verifies both fields are kept on a Twingate spec.

            :returns: ``None``
        """
        spec = _twingate(network="lab-net", connector_token_credential="tg-connector")
        self.assertEqual(spec.network, "lab-net")
        self.assertEqual(spec.connector_token_credential, "tg-connector")
        return

    def test_twingate_still_validates_without_the_fields(self) -> None:
        """
            Verifies a Twingate spec without the new fields still constructs (existing consumers
            and their tests build it that way; requiring them is an open decision).

            :returns: ``None``
        """
        spec = _twingate()
        self.assertIsNone(spec.network)
        self.assertIsNone(spec.connector_token_credential)
        return

    def test_twingate_rejects_empty_network(self) -> None:
        """
            Verifies an empty ``network`` is rejected.

            :returns: ``None``
        """
        with self.assertRaises(SchemaValidationError):
            _twingate(network="", connector_token_credential="tg-connector")
        return

    def test_twingate_rejects_non_string_token_credential(self) -> None:
        """
            Verifies a non-string ``connector_token_credential`` is rejected.

            :returns: ``None``
        """
        with self.assertRaises(SchemaValidationError):
            _twingate(network="lab-net", connector_token_credential=42)
        return

    def test_tailscale_rejects_network(self) -> None:
        """
            Verifies ``network`` is an error for Tailscale.

            :returns: ``None``
        """
        with self.assertRaises(SchemaValidationError) as caught:
            _tailscale(network="lab-net")
        self.assertIn("network", str(caught.exception))
        return

    def test_tailscale_rejects_connector_token_credential(self) -> None:
        """
            Verifies ``connector_token_credential`` is an error for Tailscale.

            :returns: ``None``
        """
        with self.assertRaises(SchemaValidationError) as caught:
            _tailscale(connector_token_credential="tg-connector")
        self.assertIn("connector_token_credential", str(caught.exception))
        return

    def test_tailscale_without_fields_unchanged(self) -> None:
        """
            Verifies a Tailscale spec serialises exactly as before (no new keys).

            :returns: ``None``
        """
        emitted = _tailscale().to_dict()
        self.assertNotIn("network", emitted)
        self.assertNotIn("connector_token_credential", emitted)
        return

    def test_round_trip_through_dict(self) -> None:
        """
            Verifies the fields survive ``to_dict``/``from_dict``.

            :returns: ``None``
        """
        spec = _twingate(network="lab-net", connector_token_credential="tg-connector")
        restored = VPNJoinSpec.from_dict(spec.to_dict())
        self.assertEqual(restored, spec)
        self.assertEqual(restored.network, "lab-net")
        return


if __name__ == "__main__":
    unittest.main()
