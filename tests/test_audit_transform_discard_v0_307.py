"""v0.307（docs/audit-transform-discard-v0.307.md）: ログの監査（``tests/log_audit.log_problems``）の、ワザでトラッシュしたカードのタイプの確かめで、続行規約
PC-TRANSFORM-ENERGY-ANY-COLOR@1（v0.275。TR28 からの集合。［へんしん］のメタモンについている基本エネルギーカードを、トラッシュするときもどの色としても扱う）の記録を読む。

0.296.0 の 297 局の全体のやり直しで、監査が「ワザでトラッシュしたカード … が、登録のタイプ {炎} の基本エネルギーカードでない」を、［へんしん］でヒトカゲになったメタモンが
「ひのこ」で「超」の基本エネルギーカードをトラッシュした 4 件・1 局に出した（docs/play-stop-rerun-v0.296.md 3 章）。どれも、すぐ前にこの規約の記録がある場面。
エンジンの動作は変えない（テストの側の直し）。

正式な対戦開始（``new_game``。集合 CS-KYUURA-PLAY-TR45@1）から: 相手のバトル場はヒトカゲ（PMCG1-014）。メタモン（PMCG3-042）に 1 番・3 番に「水」エネルギーをつけ、3 番に
「ひのこ」（自分の「炎」エネルギーカードを 1 枚はがしてすてる）を使い、「水」エネルギーをトラッシュする。
"""

from __future__ import annotations

import functools
import pathlib
import unittest
from types import MappingProxyType

from kyuura_engine import AttachEnergy, EndTurn, PlaceStartingPokemon, ResolveDecision, UseAttack, apply_command, new_game
from tests import helpers as H
from tests.log_audit import log_problems, s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR45 = "CS-KYUURA-PLAY-TR45@1"
CONV = "PC-TRANSFORM-ENERGY-ANY-COLOR"
DITTO, CHARMANDER = "PMCG3-042", "PMCG1-014"
DECK0 = [DITTO] * 4 + [H.WATER] * 56
DECK1 = [CHARMANDER] * 4 + [H.FIRE] * 56
NEEDLE = "ワザでトラッシュしたカード"


def opening(state):
    return (state.mulligan_rounds == () and DITTO in [state.cards[u].card_id for u in state.players[0].hand]
            and CHARMANDER in [state.cards[u].card_id for u in state.players[1].hand])


@functools.lru_cache(maxsize=None)
def seed():
    return H.find_seed(DECK0, DECK1, opening)


def ember():
    """3 番にメタモンの「ひのこ」で「水」エネルギーをトラッシュしたあと。"""
    state = new_game(DECK0, DECK1, seed(), conventions=TR45)
    state = apply_command(state, PlaceStartingPokemon(0, H.uids(state, 0, "hand", DITTO)[0], ()))
    state = apply_command(state, PlaceStartingPokemon(1, H.uids(state, 1, "hand", CHARMANDER)[0], ()))
    state = H.finish_setup(state, janken_winner=0)
    state = apply_command(state, AttachEnergy(0, H.uids(state, 0, "hand", H.WATER)[0], state.players[0].active.card))
    state = apply_command(apply_command(state, EndTurn(0)), EndTurn(1))
    state = apply_command(state, AttachEnergy(0, H.uids(state, 0, "hand", H.WATER)[0], state.players[0].active.card))
    state = apply_command(state, UseAttack(0, 1))
    return apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))  # トラッシュする「水」エネルギー


def rewritten(state, change):
    bad = state.clone()
    log = [dict(e) for e in bad.log]
    change(log, next(i for i, e in enumerate(log) if e.get("convention") == CONV))
    bad.log = tuple(MappingProxyType(e) for e in log)
    return bad


class TransformDiscardAuditTest(unittest.TestCase):
    def test_engine_discards_a_water_energy_after_the_record(self):
        """前提（エンジンの動作。v0.275 から変えていない）: 規約の記録のあと、「水」の基本エネルギーカードをトラッシュする。"""
        done = ember()
        i = next(i for i, e in enumerate(done.log) if e.get("convention") == CONV)
        self.assertEqual((done.log[i]["element"], done.log[i]["energy_type"]), ("discard_own_energy", "fire"))
        self.assertEqual(done.log[i + 1]["kind"], "discard_energy")
        self.assertEqual(done.cards[done.log[i + 1]["energy"]].card_id, H.WATER)

    def test_audit_accepts_the_record(self):
        done = ember()
        self.assertEqual(log_problems(done), [])
        self.assertEqual(s2a_problems(done), [])

    def test_audit_detects_tampering(self):
        def edit(**fields):
            return lambda log, i: log[i].update(fields)

        def after(log, i):
            log.insert(i + 1, log.pop(i))  # 記録をトラッシュのあとに動かす

        for label, change in (("record_dropped", lambda log, i: log.pop(i)), ("record_after_discard", after),
                              ("other_pokemon", edit(pokemon_id=99)), ("other_player", edit(player=1, target_owner=1)),
                              ("other_source", edit(source=f"{CHARMANDER}#0")), ("other_element", edit(element="extra_energy_damage")),
                              ("other_color", edit(energy_type="water"))):
            with self.subTest(label=label):
                self.assertTrue([p for p in log_problems(rewritten(ember(), change)) if NEEDLE in p], label)

    def test_audit_reads_the_record(self):
        audit = (ROOT / "tests" / "log_audit.py").read_text(encoding="utf-8")
        self.assertIn("not _transform_any_color(attack_events, e, types)", audit)

    def test_document(self):
        doc = (ROOT / "docs" / "audit-transform-discard-v0.307.md").read_text(encoding="utf-8")
        for word in (CONV, DITTO, "4 件", "play-stop-rerun-v0.296.md", "play-convention-tr28-v0.275.md"):
            self.assertIn(word, doc)
        for path in ("README.md", "docs/implementation-status.md"):
            self.assertIn("audit-transform-discard-v0.307.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
