"""Koşu raporu ve harcama kaydı: tüm aşamalar (sınıflayıcı, ajan, yazar) aynı biçimde kaydeder."""
from __future__ import annotations

from dataclasses import dataclass, field

from app.budget import BudgetGuard
from app.db.repo import Repo


@dataclass
class RunReport:
    run_id: int
    status: str = "tamam"
    produced: int = 0
    rejected: int = 0
    llm_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    est_cost_usd: float = 0.0
    stop_reason: str | None = None
    error: str | None = None
    post_ids: list[int] = field(default_factory=list)


def charge(*, rep: RunReport, repo: Repo, guard: BudgetGuard, cost: float,
           input_tokens: int, output_tokens: int, dry: bool) -> None:
    """Bir model çağrısının harcamasını bekçiye, rapora ve veritabanına işle.

    Her çağrıdan hemen sonra kaydedilir: koşu yarıda çökse bile harcama kayıtlı kalır.
    """
    guard.add(cost)
    rep.llm_calls += 1
    rep.input_tokens += input_tokens
    rep.output_tokens += output_tokens
    if dry:
        rep.est_cost_usd += cost
    else:
        rep.cost_usd += cost
    repo.update_run(rep.run_id, llm_calls=rep.llm_calls, input_tokens=rep.input_tokens,
                    output_tokens=rep.output_tokens, cost_usd=rep.cost_usd,
                    est_cost_usd=rep.est_cost_usd)


def new_guard(settings, repo: Repo) -> BudgetGuard:
    from app.budget import period_starts

    day_start, month_start = period_starts()
    return BudgetGuard(settings, spent_today=repo.spent_since(day_start),
                       spent_month=repo.spent_since(month_start))
