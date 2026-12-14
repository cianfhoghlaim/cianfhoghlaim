"""
Training module for Irish OCR fine-tuning.

Provides:
- UnslothConfig: Hyperparameter configuration
- UnslothTrainer: Training orchestration
- MLflowCallbacks: Visual artifact logging
- ModalJob: Cloud GPU training
"""

from .langfuse_callbacks import (
    LangfuseGenerationCallback,
    LangfuseTrainingCallback,
    TrainingCostEstimate,
)
from .mlflow_callbacks import GaelicOCRMLflowCallback
from .unsloth_config import (
    LoRAConfig,
    TrainingConfig,
    UnslothConfig,
    VisionConfig,
)
from .unsloth_trainer import UnslothTrainer

__all__ = [
    "GaelicOCRMLflowCallback",
    "LangfuseGenerationCallback",
    "LangfuseTrainingCallback",
    "LoRAConfig",
    "TrainingConfig",
    "TrainingCostEstimate",
    "UnslothConfig",
    "UnslothTrainer",
    "VisionConfig",
]
