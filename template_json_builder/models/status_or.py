"""
StatusOr dataclass for operation results.
"""
from dataclasses import dataclass

@dataclass
class StatusOr:
    response: any
    status: bool = True
    message: str = ""

