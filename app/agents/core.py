"""Elle yazılmış ajan döngüsü (framework yok).

Ajan = model + araçlar + döngü. Model her adımda ya bir araç çağırır ya da bitirir.
Döngünün sınırları kodda, modelin elinde değil:
  - adım sınırı (max_steps)
  - her model çağrısından ÖNCE bütçe kontrolü (BudgetGuard)
  - araçlar yalnız okur; bilinmeyen araç ya da araç hatası modele hata olarak döner, döngüyü çökertmez
  - final yanıt doğrulanır; geçersizse düzeltme istenir (sınırlı sayıda)
  - her adım (model ve araç) agent_steps tablosuna kaydedilir
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable

from app.budget import BudgetGuard
from app.db.repo import Repo
from app.llm import ToolLLMClient
from app.runlog import RunReport, charge
from app.schemas import short_error

SON_ADIM_UYARISI = "Sıradaki yanıtın son adımın: araç çağırma, final JSON'u döndür."


@dataclass
class Arac:
    ad: str
    aciklama: str
    sema: dict
    fonk: Callable[..., dict]

    def tanim(self) -> dict:
        return {"name": self.ad, "description": self.aciklama, "input_schema": self.sema}


@dataclass
class AjanSonucu:
    durum: str              # 'tamam' | 'adim_siniri' | 'tavan' | 'kesildi' | 'gecersiz'
    metin: str
    adim: int
    messages: list
    deger: Any = None       # doğrulanmış final çıktı
    neden: str | None = None


def run_agent(*, client: ToolLLMClient, system: str, messages: list, araclar: list[Arac],
              max_steps: int, max_tokens: int, cost_fn: Callable[[int, int], float],
              guard: BudgetGuard, repo: Repo, rep: RunReport, news_id: int | None, dry: bool,
              dogrula: Callable[[str], Any] | None = None, max_duzeltme: int = 1,
              log: Callable[[str], None] = print) -> AjanSonucu:
    arac_map = {a.ad: a for a in araclar}
    tanimlar = [a.tanim() for a in araclar]
    # Bağlam büyüklüğünü karakterle izle (bütçe ön kontrolündeki girdi tahmini için).
    ctx = len(system) + len(json.dumps(tanimlar, ensure_ascii=False)) + len(json.dumps(messages, ensure_ascii=False, default=str))
    duzeltme = 0

    for adim in range(1, max_steps + 1):
        stop = guard.check(cost_fn(ctx // 3, max_tokens))
        if stop:
            return AjanSonucu("tavan", "", adim - 1, messages, neden=stop)

        res = client.complete_tools(system=system, messages=messages, tools=tanimlar, max_tokens=max_tokens)
        cost = cost_fn(res.input_tokens, res.output_tokens)
        charge(rep=rep, repo=repo, guard=guard, cost=cost, input_tokens=res.input_tokens,
               output_tokens=res.output_tokens, dry=dry)
        repo.add_agent_step(run_id=rep.run_id, news_id=news_id, step=adim, kind="model", ok=True,
                            result_excerpt=(res.text or "")[:300], input_tokens=res.input_tokens,
                            output_tokens=res.output_tokens, cost_usd=cost, stop_reason=res.stop_reason)
        messages.append({"role": "assistant", "content": res.content})
        ctx += len(res.text) + sum(len(json.dumps(c.input, ensure_ascii=False)) for c in res.tool_calls)

        if res.stop_reason == "max_tokens":
            return AjanSonucu("kesildi", res.text, adim, messages, neden="yanıt max_tokens sınırında kesildi")

        if not res.tool_calls:  # model bitirdi
            if dogrula is None:
                return AjanSonucu("tamam", res.text, adim, messages)
            try:
                return AjanSonucu("tamam", res.text, adim, messages, deger=dogrula(res.text))
            except ValueError as e:
                err = short_error(e)
                log(f"      ↻ final çıktı uymadı: {err}")
                if duzeltme >= max_duzeltme or adim == max_steps:
                    return AjanSonucu("gecersiz", res.text, adim, messages, neden=err)
                duzeltme += 1
                messages.append({"role": "user", "content":
                                 f"Final çıktın şemaya ya da kurallara uymadı: {err}\n"
                                 "Araç çağırmadan yalnız düzeltilmiş JSON'u döndür."})
                ctx += 200
                continue

        sonuclar: list[dict] = []
        for c in res.tool_calls:
            arac = arac_map.get(c.name)
            if arac is None:
                icerik, ok = {"hata": f"bilinmeyen araç: {c.name}"}, False
            else:
                try:
                    icerik = arac.fonk(**c.input)
                    ok = "hata" not in icerik
                except Exception as e:  # araç hatası döngüyü çökertmez, modele bildirilir
                    icerik, ok = {"hata": f"{type(e).__name__}: {str(e)[:200]}"}, False
            metin = json.dumps(icerik, ensure_ascii=False)
            blok = {"type": "tool_result", "tool_use_id": c.id, "content": metin}
            if not ok:
                blok["is_error"] = True
            sonuclar.append(blok)
            girdi = json.dumps(c.input, ensure_ascii=False)
            repo.add_agent_step(run_id=rep.run_id, news_id=news_id, step=adim, kind="arac", ok=ok,
                                tool=c.name, tool_input=girdi[:500], result_excerpt=metin[:300])
            log(f"      🔧 {c.name}({girdi[:90]}) → {'ok' if ok else 'HATA: ' + icerik.get('hata', '')[:80]}")
            ctx += len(metin)

        if adim == max_steps - 1:
            sonuclar.append({"type": "text", "text": SON_ADIM_UYARISI})
        messages.append({"role": "user", "content": sonuclar})

    return AjanSonucu("adim_siniri", "", max_steps, messages, neden=f"{max_steps} adım sınırı aşıldı")
