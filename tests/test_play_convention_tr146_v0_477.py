"""v0.477（docs/play-convention-tr146-v0.477.md）: ダメージも効果も受けない相手への、ダメージと効果・ワザの成否を決めるコインを、説明どおり投げる（HC3）プレイ用の続行規約
PC-PREVENTED-DAMAGE-AND-EFFECT-COIN-FLIPPED@1（開発用の集合 CS-KYUURA-PLAY-TR146@1。v0.461 の規約と入れかえ）。

利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.476.md の Y2 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import itertools
import unittest

from kyuura_engine import EndTurn, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests import test_play_convention_tr138_v0_461 as T138
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import log_problems, observation_problems, s2a_problems

HC3, HD, TL, W, P = T138.HC3, T138.HD, T138.TL, H.WATER, "PMCG1-101"
SHIELD, CLOYSTER, SHELLDER = "PR1-012", "PMCG3-018", T138.below("PMCG3-018")[0]
CLAMP, MACHOKE, AMPHAROS, CROBAT = (CLOYSTER, 0), ("PMCG6-059", "じごくがため"), ("neo3-028", "ギガボルト"), ("neo3-006", "クロスアタック")
# (カードの版, ワザの名前) → (枚数, 「うら」で失敗するか, 効果が起こる「おもて」の数の条件)
ATTACKS = {
    (CLOYSTER, "からではさむ"): (1, True, lambda heads: heads == 1), ("neo2-051", "ヘッドプレス"): (1, True, lambda heads: heads == 1),
    ("neo2-035", "しめあげる"): (1, False, lambda heads: heads == 1), ("neo1-008", "ねばるみつ"): (1, False, lambda heads: heads == 1),
    MACHOKE: (1, False, lambda heads: heads == 1), ("neo1-049", "マッドインパクト"): (1, False, lambda heads: heads == 1),
    AMPHAROS: (1, False, lambda heads: heads == 0), CROBAT: (4, False, lambda heads: heads >= 2), ("neo4-043", "サンダーニードル"): (3, False, lambda heads: heads >= 2),
}
MEW = {"card": SHIELD, "energy": [P]}


def index_of(card, name):
    return next(i for i, a in enumerate(T138.POOL.get(card).attacks) if a.name_ja == name)


def board(key, card, index, *sides, defender=None):
    return T138.board(key, (card, index), *sides, defender=defender or MEW)


class ProtectedDamageAndEffectCoinTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 146, "0.477.0", "PC-PREVENTED-DAMAGE-AND-EFFECT-COIN-FLIPPED", (HC3,), T138.ProtectedEffectCoinTest.CONV
    PATHS = (*T138.ProtectedEffectCoinTest.PATHS[:4], "whole_attack_protected_damage_and_effect_coin", T138.ProtectedEffectCoinTest.PATHS[4])
    DOC, SHEET, CARDS = "play-convention-tr146-v0.477", "play-stop-decision-sheet-v0.476.md", (SHIELD, CLOYSTER)

    def stops(self):
        return [(name, lambda key, card=card, i=index_of(card, name), n=ATTACKS[(card, name)][0]: board(key, card, i, *(HD,) * n), UseAttack(0, index_of(card, name)), HC3)
                for card, name in ((CLOYSTER, "からではさむ"), MACHOKE, AMPHAROS, CROBAT)]

    def test_all_nine_attacks(self):
        """どの面の組でも、守られたミュウはダメージも効果も受けない。失敗するワザの「うら」は失敗。番は終わる。"""
        for (card, name), (count, fails, occurs) in ATTACKS.items():
            for sides in itertools.product((HD, TL), repeat=count):
                with self.subTest(name=name, sides=[s.value for s in sides]):
                    index, heads = index_of(card, name), sides.count(HD)
                    state = board(tr(146), card, index, *sides)
                    done = apply_command(state, UseAttack(0, index))
                    events = [dict(e) for e in done.log[len(state.log):]]
                    kinds = [e["kind"] for e in events]
                    failed = fails and heads < count
                    self.assertEqual([e["result"] for e in events if e["kind"] == "coin_flip"], [s.value for s in sides])
                    self.assertEqual(("attack_failed" in kinds, "damage_prevented" in kinds, "effect_prevented" in kinds), (failed, not failed, occurs(heads)))
                    before, after = state.players[1].active, done.players[1].active
                    self.assertEqual((after.pokemon_id, after.damage, after.conditions.exclusive, after.conditions.poison, after.persistent_effects), (before.pokemon_id, 0, None, None, before.persistent_effects))
                    self.assertEqual((done.current_player, done.decision, len(records(done, self.CONV))), (1, None, 1))
                    self.audited(done)

    def test_unprotected_targets_are_unchanged(self):
        for name, defender in (("plain", {"card": H.CHANSEY}), ("asleep", {**MEW, "sleep": True})):
            for (card, attack), (count, _, _) in ATTACKS.items():
                for side in (HD, TL):
                    with self.subTest(name=name, attack=attack, side=side):
                        index = index_of(card, attack)
                        done = [apply_command(board(tr(n), card, index, *(side,) * count, defender=defender), UseAttack(0, index)) for n in (145, 146)]
                        self.assertEqual(*([dict(e) for e in s.log] for s in done))
                        self.assertEqual(records(done[1], self.CONV), [])

    def test_coins_that_also_decide_other_things_still_stop(self):
        """控えのエネルギーカード（スーパーデストロイ・やきつくす）もいっしょに決めるコイン。"""
        for attack in (("PMCG5-032", 1), ("neo3-023", 1)):
            with self.subTest(attack=attack), self.assertRaises(UnsupportedError) as raised:
                apply_command(T138.board(tr(146), attack, HD), UseAttack(0, 1))
            self.assertEqual(raised.exception.code, HC3)

    def test_earlier_sites_are_the_same(self):
        for attack in (T138.CYCLE, T138.SURROUND, ("neo4-039", 0), T138.TWO[0], T138.BOTH[2]):
            for side in (HD, TL):
                for defender in (None, {"card": T138.MEW, "energy": [P]}):
                    with self.subTest(attack=attack, side=side, defender=defender):
                        sides = (side,) * (2 if attack == T138.TWO[0] else 1)
                        done = [apply_command(T138.board(tr(n), attack, *sides, defender=defender), UseAttack(0, attack[1])) for n in (145, 146)]
                        self.assertEqual(*([{k: v for k, v in e.items() if k != "convention"} for e in s.log] for s in done))
                        self.assertEqual((len(records(done[1], self.CONV)), s2a_problems(done[1])), (1, []))

    def game(self, side):
        """正式な対戦開始からの局: パルシェンが、［ニュートラルシールド］のミュウに「からではさむ」を使う。"""
        g = Game((deck({SHELLDER: 4, CLOYSTER: 4, W: 30}), deck({SHIELD: 4, H.RATTATA: 4})), ((SHELLDER, CLOYSTER, W, W), (SHIELD, H.RATTATA, W)), conventions="CS-KYUURA-PLAY-TR146@1")
        g.place(0, SHELLDER).place(1, SHIELD, (H.RATTATA,)).start().attach(0, W).end().attach(1).end().evolve(0, CLOYSTER).attach(0, W)
        g.state = H.with_coin_results(g.state, side)
        return g.do(UseAttack(0, 0)).do(EndTurn(1)).state

    def test_log_audit_from_the_start(self):
        for side in (HD, TL):
            with self.subTest(side=side):
                done = self.game(side)
                self.assertEqual(len(records(done, self.CONV)), 1)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        heads, tails = (apply_command(board(tr(146), CLOYSTER, 0, side), UseAttack(0, 0)) for side in (HD, TL))
        self.assertEqual((s2a_problems(heads), s2a_problems(tails)), ([], []))
        pid, source = heads.players[1].active.pokemon_id, f"{CLOYSTER}#0"
        edit = lambda **fields: lambda log: log[position(log, convention=self.CONV)].update(fields)
        coin = lambda **fields: lambda log: log[position(log, kind="coin_flip")].update(fields)
        drop = lambda kind: lambda log: log.pop(position(log, kind=kind))
        status = lambda log: log.insert(position(log, kind="effect_prevented") + 1, {"kind": "special_condition", "turn": log[position(log, kind="effect_prevented")]["turn"], "player": 1, "effect": source, "pokemon_id": pid})
        damage = lambda log: log.insert(position(log, kind="damage_prevented") + 1, {"kind": "damage", "turn": log[position(log, kind="damage_prevented")]["turn"], "player": 1, "pokemon": 1, "amount": 30})
        for label, done, change in (("damage", heads, damage), ("player", heads, edit(player=1)), ("owner", heads, edit(target_owner=0)), ("source", heads, edit(source="neo2-051#0")), ("pokemon", heads, edit(pokemon_id=99)),
                                    ("no_coin", heads, drop("coin_flip")), ("tails", heads, coin(result="tails")), ("not_voided", heads, drop("effect_prevented")), ("damaged", heads, drop("damage_prevented")),
                                    ("status", heads, status), ("heads", tails, coin(result="heads")), ("not_failed", tails, drop("attack_failed"))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
