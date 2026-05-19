from __future__ import annotations

from abc import ABC, abstractmethod

from adaptive_apex.alpha.types import AlphaForecast
from adaptive_apex.features.combine import FeatureBundle


class BaseAlphaModel(ABC):
    @abstractmethod
    def forecast(self, features: FeatureBundle) -> AlphaForecast:
        raise NotImplementedError