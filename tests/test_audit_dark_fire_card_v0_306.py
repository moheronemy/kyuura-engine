"""v0.306（docs/audit-dark-fire-card-v0.306.md）: ログの監査（``tests/log_audit.log_problems``）の、ワザでトラッシュしたカードのタイプの確かめで、わるいヘルガー（neo4-229）の
「じごくのほのお」（自分に「悪」エネルギーカードがついていれば、それを 1 枚トラッシュし、20 ダメージを追加する）は、エンジンの v0.121 と同じく、カードとしての種類・タイプで読む
（基本エネルギーカードは印刷のタイプ、特殊エネルギーカードは出すエネルギーがどれもその 1 色のもの。悪エネルギー）。

0.296.0 の 297 局の全体のやり直しで、監査が「ワザでトラッシュしたカード … が、登録のタイプ {悪} の基本エネルギーカードでない」を、悪エネルギー（neo1-094）をトラッシュした
4 件・4 局に出した（docs/play-stop-rerun-v0.296.md 3 章）。エンジンの動作は変えない（テストの側の直し）。

正式な対戦開始（``new_game``。集合 CS-KYUURA-PLAY-TR45@1。DK1 の続行規約 PC-DISCARDED-ENERGY-BONUS-APPLIES をふくむ）から: 1 番にデルビルに「炎」エネルギーをつけ、3 番に
わるいヘルガーに進化させて悪エネルギーをつけ、「じごくのほのお」を使う。
"""

from __future__ import annotations

import functools
import pathlib
import unittest
from types import MappingProxyType

from kyuura_engine import AttachEnergy, EndTurn, EvolvePokemon, PlaceStartingPokemon, ResolveDecision, UseAttack, apply_command, new_game
from tests import helpers as H
from tests.log_audit import log_problems, s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR45 = "CS-KYUURA-PLAY-TR45@1"
HOUNDOUR, HOUNDOOM, DARK = "neo2-039", "neo4-229", H.DARKNESS_ENERGY_NEO1  # デルビル・わるいヘルガー（じごくのほのおは位置 1）・悪エネルギー
DECK0 = [HOUNDOUR] * 4 + [HOUNDOOM] * 4 + [DARK] * 4 + [H.FIRE] * 48
DECK1 = [H.CHANSEY] * 4 + [H.WATER] * 56
NEEDLE = "じごくのほのおでトラッシュしたカード"


def opening(state):
    hand = [state.cards[u].card_id for u in state.players[0].hand]
    return state.mulligan_rounds == () and all(card in hand for card in (HOUNDOUR, HOUNDOOM, DARK, H.FIRE))


@functools.lru_cache(maxsize=None)
def seed():
    return H.find_seed(DECK0, DECK1, opening)


def dark_fire():
    """3 番に「じごくのほのお」で悪エネルギーをトラッシュしたあと。"""
    state = new_game(DECK0, DECK1, seed(), conventions=TR45)
    state = apply_command(state, PlaceStartingPokemon(0, H.uids(state, 0, "hand", HOUNDOUR)[0], ()))
    state = apply_command(state, PlaceStartingPokemon(1, H.uids(state, 1, "hand", H.CHANSEY)[0], ()))
    state = H.finish_setup(state, janken_winner=0)
    pid = state.players[0].active.pokemon_id
    state = apply_command(state, AttachEnergy(0, H.uids(state, 0, "hand", H.FIRE)[0], state.players[0].active.card))
    state = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
    state = apply_command(state, EvolvePokemon(0, H.uids(state, 0, "hand", HOUNDOOM)[0], pid))
    state = apply_command(state, AttachEnergy(0, H.uids(state, 0, "hand", DARK)[0], state.players[0].active.card))
    state = apply_command(state, UseAttack(0, 1))
    return apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))  # トラッシュする悪エネルギー（1 枚でも決定を出す。v0.121）


def discard_index(state):
    return next(i for i, e in enumerate(state.log) if e["kind"] == "discard_energy")


def rewritten(state, energy):
    """トラッシュしたカードを ``energy`` の uid に書きかえる（規約の記録の card も合わせる）。"""
    bad = state.clone()
    log = [dict(e) for e in bad.log]
    i = discard_index(state)
    old = log[i]["energy"]
    log[i]["energy"] = energy
    for e in log:
        if e.get("card") == old and e["kind"] == "convention_applied":
            e["card"] = energy
    bad.log = tuple(MappingProxyType(e) for e in log)
    return bad


class DarkFireCardAuditTest(unittest.TestCase):
    def test_engine_discards_the_dark_energy(self):
        """前提（エンジンの動作。v0.121・v0.277 から変えていない）: 悪エネルギー（特殊エネルギーカード）をトラッシュする。"""
        done = dark_fire()
        discarded = done.log[discard_index(done)]
        self.assertEqual(done.cards[discarded["energy"]].card_id, DARK)
        self.assertFalse(done.printed_def(discarded["energy"]).is_basic_energy)

    def test_audit_accepts_the_dark_energy(self):
        done = dark_fire()
        self.assertEqual(log_problems(done), [])
        self.assertEqual(s2a_problems(done), [])

    def test_audit_detects_a_card_of_another_type(self):
        """トラッシュしたカードを、ついている「炎」の基本エネルギーカードに書きかえると見つける。"""
        done = dark_fire()
        fire = next(u for u in done.players[0].active.energy if done.cards[u].card_id == H.FIRE)
        self.assertTrue([p for p in log_problems(rewritten(done, fire)) if NEEDLE in p])

    def test_audit_reads_the_card_type(self):
        audit = (ROOT / "tests" / "log_audit.py").read_text(encoding="utf-8")
        self.assertIn("elif isinstance(effect, E.DiscardTypeEnergyCardForBonus):", audit)

    def test_document(self):
        doc = (ROOT / "docs" / "audit-dark-fire-card-v0.306.md").read_text(encoding="utf-8")
        for word in ("neo4-229", "neo1-094", "4 件", "play-stop-rerun-v0.296.md", "v0.121"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-dark-fire-card-v0.306.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
