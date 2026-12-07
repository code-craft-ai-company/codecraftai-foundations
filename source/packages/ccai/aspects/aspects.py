"""
    .. module:: aspects
        :platform: Darwin, Linux, Unix, Windows
        :synopsis: Module that contains the :class:`Aspects` placeholder used by
                   contract-layer protocols across the ``codecraftai-*`` suite.

    The Aspects pattern packages behaviour-modifying parameters (retry counts,
    completion intervals, completion timeouts, logging hooks) into a single
    parameter so behaviour is controlled by callers rather than by decorators.

    This module declares the minimal :class:`Aspects` carrier required by the
    contract-layer protocols (``IVPNClient``, ``IVPNControlPlane``,
    ``ITaskHandle``). Concrete enrichments — ``AspectsRest``, ``AspectsUPnP`` and
    similar — live in their respective implementation-tier packages and subclass
    :class:`Aspects`. The command aspects (``AspectsCmd`` and its parent, the command
    ``Aspects``) live in :mod:`ccai.aspects.aspectscmd` so protocol packages can
    accept them without depending on interop.

    .. moduleauthor:: Myron Walker <myron.walker@gmail.com>
"""

__author__ = "Myron Walker"
__copyright__ = "Copyright 2025, Code Craft AI LLC"
__credits__ = []


from dataclasses import dataclass
from typing import Optional

from ccai.bases.freezable import Freezable


@dataclass(eq=False)
class Aspects(Freezable):
    """
        Minimal carrier for behaviour-modifying parameters.

        Every aspects class in the suite derives from this one. Instances compare by
        identity and are hashable (``eq=False``), because aspects objects are behaviour
        carriers checked against shared defaults rather than values.

        The class inherits :class:`Freezable` but does not freeze itself: freezing must
        happen after the most-derived class has set its last field. A leaf aspects class
        calls ``freeze()`` at the end of its ``__init__`` and module-level defaults are
        always frozen, for example ``DEFAULT_ASPECTS = Aspects().freeze()``.

        :param completion_interval: Seconds between completion-poll iterations
            for callers that drive a synchronous wait loop.
        :param completion_timeout: Maximum seconds to wait for completion before
            the caller raises :class:`TimeoutError`.
        :param connection_timeout: Maximum seconds to wait for a single network
            attempt before reclassifying.
        :param max_attempts: Maximum number of attempts a caller is allowed to
            perform when reconciling against a remote system.
        :param logger_name: Optional logger name a caller can route logs into.
    """
    completion_interval: float = 10.0
    completion_timeout: float = 600.0
    connection_timeout: float = 60.0
    max_attempts: int = 1
    logger_name: Optional[str] = None


__all__ = ["Aspects"]
