"""v0.394（docs/play-convention-tr98-v0.394.md）: 1 つのワザで 2 匹の［ずらかる］が同時にはたらくなら、2 匹とも山札にもどしてから、まとめて 1 回切る（SC1）プレイ用の続行規約
PC-SCRAM-TOGETHER@1（開発用の集合 CS-KYUURA-PLAY-TR98@1。v0.326 の規約と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.389.md の L3 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EvolvePokemon, ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine import conventions as C
from tests import helpers as H
from tests import test_play_convention_tr48_v0_326 as T48
from tests import test_reactive_powers_trainer_damage_v0_61 as T61
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

SC1, HD, G, L = T48.SC1, H.CoinSide.HEADS, H.GRASS, H.LIGHTNING
PICHU, YANMA = "neo1-042", "neo2-011"  # ピチュー（パチパチ: 特殊能力を持つ全員に 20）・ヤンヤンマ（しょうげきは: 相手の全員に 10、そのあと入れ替え）


def board(name, key):
    """crackle: 相手のベンチに残りHP30 のオコリザル 2 匹。wave: 相手のバトル場とベンチに残りHP20 の 2 匹。both: おたがいのベンチに残りHP30 の 1 匹ずつ。"""
    if name == "wave":
        state = T61.table(T61.mon(YANMA, (G,)), opponent_active=T61.primeape(damage=50), opponent_bench=(T61.primeape(damage=50), H.CHANSEY))
    else:
        own = (T61.primeape(damage=40),) if name == "both" else (H.RATTATA,)
        state = T61.table(T61.mon(PICHU, (L,)), bench=own, opponent_active=T61.mon(H.CHANSEY), opponent_bench=(T61.primeape(damage=40), *(() if name == "both" else (T61.primeape(damage=40),)), H.RATTATA))
    return under(H.with_coin_results(state, *[HD] * 4), key)


def finish(state):
    while state.decision is not None:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:max(1, d.min_choices)]))
    return state


class TogetherTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 98, "0.394.0", "PC-SCRAM-TOGETHER", (SC1 + "#command",), T48.ScramTest.CONV
    PATHS, DOC, SHEET = ("together",), "play-convention-tr98-v0.394", "play-stop-decision-sheet-v0.389.md"
    CARDS = (T61.BROCKS_PRIMEAPE, PICHU, YANMA)

    def stops(self):
        return [(name, lambda key, name=name: board(name, key), UseAttack(0, 0), SC1) for name in ("crackle", "wave", "both")]

    def test_both_return_and_the_deck_is_shuffled_once(self):
        state = board("crackle", tr(98))
        apes = state.players[1].bench[:2]
        after = apply_command(state, UseAttack(0, 0))
        got = T48.kinds(state, after)
        i = got.index("convention_applied")
        self.assertEqual(got[i:i + 7], ["convention_applied", "scram", "return_in_play_to_deck"] * 2 + ["shuffle"])
        self.assertEqual(got.count("shuffle"), 1)
        self.assertLess(max(k for k, kind in enumerate(got) if kind == "damage"), i)  # 全員へのダメージのあと
        self.assertEqual([r["pokemon_id"] for r in records(after, self.CONV)], [p.pokemon_id for p in apes])
        self.assertEqual(len(after.players[1].deck), 10 + 2 * 5 - 1)  # 1 匹はポケモン 2 枚とエネルギー 3 枚。次の番に 1 枚引いた
        self.assertEqual(len(after.players[0].prizes), len(state.players[0].prizes))
        self.audited(after)

    def test_the_rest_of_the_attack_has_no_target(self):
        """「しょうげきは」の入れ替えはしない。相手が、かわりの対戦ポケモンを出す。"""
        state = board("wave", tr(98))
        after = apply_command(state, UseAttack(0, 0))
        got = T48.kinds(state, after)
        self.assertNotIn("forced_switch", got)
        self.assertEqual((got.count("scram"), got.count("shuffle")), (2, 1))
        self.assertEqual((after.decision.kind, after.decision.player), ("promote_active", 1))
        self.audited(after)
        self.audited(finish(after))

    def test_each_owner_shuffles(self):
        state = board("both", tr(98))
        after = apply_command(state, UseAttack(0, 0))
        self.assertEqual([e["player"] for e in after.log[len(state.log):] if e["kind"] == "shuffle"], [0, 1])
        self.assertEqual([r["player"] for r in records(after, self.CONV)], [0, 1])
        self.audited(after)

    def test_one_pokemon_is_the_same(self):
        name = lambda log: [{k: v for k, v in e.items() if k != "convention"} for e in log]
        for card, index in ((T48.VENONAT, 0), (T48.VENONAT, 1), (T48.PIDGEY, 0)):
            done = [apply_command(T48.board(tr(n), card), UseAttack(0, index)) for n in (97, 98)]
            self.assertEqual(name(done[0].log), name(done[1].log))
            self.assertEqual(len(records(done[1], self.CONV)), 1)
            self.audited(done[1])

    def test_passing_ten_still_stops(self):
        machamp = T61.mon(T61.MACHAMP, (), evolved_from=[T61.MACHOP, T61.MACHOKE])
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(under(T61.table(T61.primeape(damage=40), opponent_active=machamp), tr(98)), UseAttack(0, 0))
        self.assertEqual(caught.exception.code, SC1)
        self.assertIsNone(C.continuation_for(board("both", tr(98)), SC1, "pokemon-check"))

    def test_from_the_start(self):
        """はじめからの局: 「パチパチ」を 3 回使い、ベンチのオコリザル 2 匹（HP70）の残りHPが、3 回目に同時に「10」になる。"""
        g = Game((deck({PICHU: 4, H.CHANSEY: 4, L: 8}), deck({T61.BROCKS_MANKEY: 4, T61.BROCKS_PRIMEAPE: 4, H.CHANSEY: 4})),
                 ((PICHU, L), (H.CHANSEY, T61.BROCKS_MANKEY, T61.BROCKS_MANKEY, T61.BROCKS_PRIMEAPE, T61.BROCKS_PRIMEAPE)), conventions="CS-KYUURA-PLAY-TR98@1")
        g.place(0, PICHU).place(1, H.CHANSEY, (T61.BROCKS_MANKEY, T61.BROCKS_MANKEY)).start().attach(0, L).end(3)
        apes = [p.pokemon_id for p in g.state.players[1].bench]
        for pid in apes:
            g.do(EvolvePokemon(1, g.uid(1, T61.BROCKS_PRIMEAPE), pid))
        g.end()
        for _ in range(2):
            g.do(UseAttack(0, 0)).end()
        self.assertEqual([p.damage for p in g.state.players[1].bench], [40, 40])
        g.do(UseAttack(0, 0)).end(2)
        self.assertEqual([r["pokemon_id"] for r in records(g.state, self.CONV)], apes)
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = apply_command(board("crackle", tr(98)), UseAttack(0, 0))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=0)), ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=99)),
                              ("no_scram", lambda log: log.pop(position(log, kind="scram"))), ("no_shuffle", lambda log: log.pop(position(log, kind="shuffle"))),
                              ("no_record", lambda log: log.pop(at(log)))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
