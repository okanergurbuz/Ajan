"""Bütçe bekçisi: her model çağrısından ÖNCE en kötü durum maliyetini tavanlara karşı kontrol eder."""
from __future__ import annotations

from datetime import datetime

from app.config import Settings
from app.db.repo import iso


def period_starts(now: datetime | None = None) -> tuple[str, str]:
    """Yerel saate göre bugünün ve bu ayın başlangıcı (UTC ISO olarak)."""
    now = now or datetime.now().astimezone()
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    month = day.replace(day=1)
    return iso(day), iso(month)


class BudgetGuard:
    def __init__(self, settings: Settings, spent_today: float, spent_month: float):
        self.s = settings
        self.spent_today = spent_today
        self.spent_month = spent_month
        self.run_spent = 0.0

    def check(self, next_worst_cost: float) -> str | None:
        """Sıradaki çağrı bir tavanı aşabilecekse nedeni döndürür; aşmayacaksa None."""
        if self.run_spent + next_worst_cost > self.s.run_budget_usd:
            return (f"Koşu tavanı: {self.run_spent:.4f} $ harcandı, sıradaki çağrı en fazla "
                    f"{next_worst_cost:.4f} $; tavan {self.s.run_budget_usd:.2f} $")
        if self.spent_today + next_worst_cost > self.s.daily_budget_usd:
            return (f"Günlük tavan: bugün {self.spent_today:.4f} $ harcandı; "
                    f"tavan {self.s.daily_budget_usd:.2f} $")
        if self.spent_month + next_worst_cost > self.s.monthly_budget_usd:
            return (f"Aylık tavan: bu ay {self.spent_month:.4f} $ harcandı; "
                    f"tavan {self.s.monthly_budget_usd:.2f} $")
        return None

    def add(self, cost: float) -> None:
        self.run_spent += cost
        self.spent_today += cost
        self.spent_month += cost
