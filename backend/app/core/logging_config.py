"""Configuração de logging estruturado com Correlation-ID."""

import logging
import sys

def setup_logging(level: str = "INFO"):
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] [%(name)s] [ReqID: %(correlation_id)s] %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )

class CorrelationFilter(logging.Filter):
    def __init__(self, correlation_id: str = "SYSTEM"):
        super().__init__()
        self.correlation_id = correlation_id

    def filter(self, record):
        if not hasattr(record, "correlation_id"):
            record.correlation_id = self.correlation_id
        return True
