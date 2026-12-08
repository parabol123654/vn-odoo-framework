# -*- coding: utf-8 -*-
"""Base application service.

A Service validates input, resolves collaborators, calls the Domain and returns a
``ResultDTO``. It performs no accounting calculation and no SQL. It is also the
layer that turns framework exceptions into a failed ``ResultDTO``, which a
Wizard raises as a ``UserError``.
"""

import logging
import time

from ..core.exceptions import VNFrameworkException
from ..dto.result import ResultDTO

_logger = logging.getLogger(__name__)


class BaseService:

    #: Overridden by subclasses; used for audit logging.
    name = 'service'

    def __init__(self, env):
        self.env = env

    # ------------------------------------------------------------------
    def _execute(self, operation, **audit):
        """Run ``operation``, timing it and normalising every failure."""
        started = time.time()
        try:
            data = operation()
        except VNFrameworkException as error:
            elapsed = time.time() - started
            _logger.warning('%s failed after %.3fs: %s',
                            self.name, elapsed, error)
            return ResultDTO.fail(str(error), elapsed)
        elapsed = time.time() - started
        self._audit(elapsed, **audit)
        return ResultDTO.ok(data, elapsed)

    def _audit(self, elapsed, **context):
        """Audit log lives in the Service, never in the Engine."""
        _logger.info(
            'report=%s user=%s company=%s elapsed=%.3fs %s',
            self.name, self.env.uid, self.env.company.id, elapsed,
            ' '.join('%s=%s' % item for item in sorted(context.items())))
