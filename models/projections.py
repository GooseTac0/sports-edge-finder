"""
Player & Team Projection Engine (v0.2)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
import math


@dataclass
class PlayerBaseline:
    player_id: str
    name: str
    team: str
    sport: str = "nba"
    season_avg: Dict[str, float] = field(default_factory=dict)
    last_5_avg: Dict[str, float] = field(default_factory=dict)
    last_10_avg: Dict[str, float] = field(default_factory=dict)
    minutes_avg: float = 30.0
    games_played: int = 0


@dataclass
class ProjectionResult:
    player_id: str
    name: str
    game_id: str
    projected: Dict[str, float]
    confidence: float
    adjustments: List[str]
    generated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())


class ProjectionEngine:
    def __init__(self, shrinkage: float = 0.30, home_boost: float = 0.02):
        self.shrinkage = shrinkage
        self.home_boost = home_boost

    def _blend(self, recent: float, season: float) -> float:
        return (1 - self.shrinkage) * recent + self.shrinkage * season

    def project_player(
        self,
        baseline: PlayerBaseline,
        game_id: str,
        is_home: bool = True,
        opponent_def_factor: float = 1.0,
        availability: str = "active",
        expected_minutes: Optional[float] = None,
        rest_days: int = 2,
    ) -> Optional[ProjectionResult]:
        if availability.lower() in {"out", "injured"}:
            return None

        minutes = expected_minutes or baseline.minutes_avg
        if availability.lower() == "questionable":
            minutes *= 0.85
            adj = ["questionable -> minutes reduced 15%"]
        elif availability.lower() == "doubtful":
            minutes *= 0.55
            adj = ["doubtful -> minutes heavily reduced"]
        else:
            adj = []

        if rest_days <= 1:
            minutes *= 0.95
            adj.append("short rest -> slight minutes cut")

        projected = {}
        for stat in ["points", "rebounds", "assists", "steals", "blocks", "threes"]:
            recent = baseline.last_5_avg.get(stat) or baseline.last_10_avg.get(stat) or baseline.season_avg.get(stat, 0.0)
            season = baseline.season_avg.get(stat, recent)
            blended = self._blend(recent, season)
            blended *= opponent_def_factor
            if is_home and stat in {"points", "rebounds", "assists"}:
                blended *= (1 + self.home_boost)
            if baseline.minutes_avg > 0:
                blended *= (minutes / baseline.minutes_avg)
            projected[stat] = round(max(0.0, blended), 2)

        conf = 0.55
        if baseline.games_played >= 15:
            conf += 0.15
        if availability.lower() == "active":
            conf += 0.10
        elif availability.lower() == "probable":
            conf += 0.05
        conf = min(0.90, conf)

        return ProjectionResult(
            player_id=baseline.player_id,
            name=baseline.name,
            game_id=game_id,
            projected=projected,
            confidence=round(conf, 2),
            adjustments=adj,
        )

    def estimate_over_probability(self, projected_mean: float, line: float, std: float = 6.0) -> float:
        if std <= 0:
            return 0.5
        z = (line - projected_mean) / std
        return 1.0 - 0.5 * (1 + math.erf(z / math.sqrt(2)))
