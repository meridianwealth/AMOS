from dataclasses import dataclass

@dataclass
class FeatureEngineConfig:
    entropy_refresh_seconds: int = 30
    vol_window: int = 50
    spread_window: int = 50
    min_history: int = 10