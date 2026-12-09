"""MBCT backend for multimodal brain network characterization."""

__version__ = "1.1.0"
__author__ = "Benjamin Klugah-Brown"

from .application import NCTApplication
from .config import NCTConfig, DataConfig, AnalysisConfig

__all__ = [
    'NCTApplication',
    'NCTConfig',
    'DataConfig',
    'AnalysisConfig',
]
