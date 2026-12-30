"""v0.571（docs/play-convention-tr169-v0.571.md）: 同じポケモンが 1 つのワザで 2 回ダメージを受けたら、「ダメージを受けたとき」の効果は、受けるたびに 1 回ずつはたらく（C35・S7）プレイ用の
続行規約 PC-DAMAGE-TRIGGERS-EACH-DAMAGE@1（開発用の集合 CS-KYUURA-PLAY-TR169@1。v0.570 の規約と入れかえ）。

利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE6 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine.decisions import DEFERRED_EFFECT
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests import test_play_convention_tr168_v0_570 as T168
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, apply_kernel, records, snap, tr, under
from tests.log_audit import s2a_problems

C34, HD, TL, W, F = T168.C34, H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER, H.FIGHTING
GEODUDE, SNORLAX, WOBBUFFET, CLAW = "NIP1X-004", T168.SNORLAX, "neo2-031", T168.CLAW
SLIDE = UseAttack(0, 0)  # イシツブテの「いしなだれ」（目安 10 と、選んだポケモンに 10）
answer = T168.answer


def board(key, foe, *sides, claw=False):
    """イシツブテが「いしなだれ」を使える盤面。相手は、「ねむり」のR団のカビゴン・「カウンター」を使ったソーナンス・ラッキー。``claw`` なら「はんげきのツメ」がついている。"""
    counter = foe == "counter"
    spec = {"sleep": {"card": SNORLAX, "sleep": True}, "counter": {"card": WOBBUFFET, "energy": [H.PSYCHIC] * 3}, "plain": {"card": H.CHANSEY}}[foe]
    state = H.build_test_state([{"active": {"card": GEODUDE, "energy": [F, F]}, "bench": [H.CHANSEY], "deck": [W] * 6},
                                {"active": {**spec, "trainers": [(CLAW, None)] * claw}, "bench": [H.CHANSEY], "deck": [W] * 6}], turn_number=6 if counter else 7, current_player=int(counter))
    state = under(state, key)
    if counter:
        state = apply_command(state, UseAttack(1, 0))
    return H.with_coin_results(state, *sides)


class EachDamageTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 169, "0.571.0", "PC-DAMAGE-TRIGGERS-EACH-DAMAGE", (C34,), "PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON"
    PATHS, DOC, SHEET = ("returned_damage", "same_pokemon_effects", "each_damage"), "play-convention-tr169-v0.571", "play-stop-decision-sheet-v0.562.md"
    CARDS = (GEODUDE, SNORLAX, WOBBUFFET, CLAW)

    def stops(self):
        for foe, claw in (("sleep", False), ("counter", False), ("plain", True)):
            yield (foe, claw), (lambda key, foe=foe, claw=claw: board(key, foe, claw=claw)), SLIDE, C34

    def test_strict_and_previous_sets_still_stop(self):
        """1 つ前の集合では、ワザを使う前に C35 で止まる。既定の集合では、対戦ポケモンを選ぶところで、今までどおり SLD1 で止まる（この規約の場面に届かない）。"""
        for label, build, command, code in self.stops():
            for mode in PREFLIGHT_MODES:
                with self.subTest(label=label, mode=mode):
                    state = build(tr(168))
                    before = snap(state)
                    with self.assertRaises(UnsupportedError) as caught:
                        apply_kernel(state, command, preflight=mode)
                    self.assertEqual((caught.exception.code, snap(state)), (code, before))
                    waiting = apply_kernel(build(C.DEFAULT_SET), command, preflight=mode)
                    d, before = waiting.decision, snap(waiting)
                    with self.assertRaises(UnsupportedError) as caught:
                        apply_kernel(waiting, ResolveDecision(d.player, d.id, (waiting.players[1].active.pokemon_id,)), preflight=mode)
                    self.assertEqual((caught.exception.code, snap(waiting)), ("UNRESOLVED_CHOSEN_ACTIVE_EXTRA_DAMAGE", before))
            self.assertEqual(len({repr(snap(apply_kernel(build(tr(169)), command, preflight=mode))) for mode in PREFLIGHT_MODES}), 1, label)

    def slide(self, foe, *sides, claw=False, bench=False, n=169):
        """「いしなだれ」を使い、相手の対戦ポケモン（``bench`` なら控え）を選ぶ。(前の状態, あとの状態) を返す。"""
        before = board(tr(n), foe, *sides, claw=claw)
        me = before.players[1]
        after = answer(apply_command(before, SLIDE), (me.bench[0] if bench else me.active).pokemon_id)
        self.assertEqual(check_invariants(after), [])
        self.audited(after)
        return before, after

    def kinds(self, before, after, kind):
        return [e for e in after.log[len(before.log):] if e["kind"] == kind]

    def test_restless_sleep_twice(self):
        before, after = self.slide("sleep")
        pid = before.players[1].active.pokemon_id
        self.assertEqual((after.players[0].active.damage, after.players[1].active.damage), (40, 30))  # 弱点で 20 と、弱点に関係なく 10
        self.assertEqual(len(self.kinds(before, after, "counterattack")), 2)
        self.assertEqual([(r["player"], tuple(r["pokemon_ids"])) for r in records(after, self.CONV)], [(1, (pid, pid))])

    def test_counter_coin_for_each_damage(self):
        for sides, damage in (((HD, HD), 20), ((HD, TL), 10), ((TL, HD), 10), ((TL, TL), 0)):
            with self.subTest(sides=sides):
                before, after = self.slide("counter", *sides)
                self.assertEqual(after.players[0].active.damage, damage)
                self.assertEqual([e["result"] for e in self.kinds(before, after, "coin_flip")][:2], [s.value for s in sides])

    def test_claw_until_trashed(self):
        for sides, coins, damage in (((HD, HD), 1, 20), ((TL, HD), 2, 20), ((TL, TL), 2, 0)):
            with self.subTest(sides=sides):
                before, after = self.slide("plain", *sides, claw=True)
                self.assertEqual((len(self.kinds(before, after, "counter_claw")), after.players[0].active.damage), (coins, damage))
                self.assertEqual(len(after.players[1].active.trainers), int(HD not in sides))

    def test_with_another_effect(self):
        """［わるいねぞう］2 回と「はんげきのツメ」。残りの違う効果から、毎回、持ち主が選ぶ。"""
        before, state = self.slide("sleep", HD, claw=True)
        self.assertEqual((state.decision.kind, state.decision.player, state.decision.context_value("names")), (DEFERRED_EFFECT, 1, ("わるいねぞう", "はんげきのツメ")))
        mid = answer(state, 0)
        self.audited(mid)
        self.assertEqual((mid.decision.kind, mid.players[0].active.damage), (DEFERRED_EFFECT, 20))
        first = answer(state, 1)  # ツメが先に「おもて」: トラッシュして、あとは［わるいねぞう］2 回
        self.assertIsNone(first.decision and first.decision.context_value("names"))
        self.assertEqual(len(self.kinds(before, first, "counter_claw")), 1)
        self.assertEqual(len(self.kinds(before, first, "counterattack")), 2)
        self.audited(first)

    def test_bench_choice_is_one_time(self):
        before, after = self.slide("sleep", bench=True)
        self.assertEqual((after.players[0].active.damage, records(after, self.CONV)), (20, []))

    def test_v0570_scenes_are_the_same(self):
        strip = lambda state: [{k: v for k, v in e.items() if k != "convention"} for e in state.log]
        logs = [strip(answer(apply_command(T168.board(tr(n), "sleep", HD), T168.HIT), 0)) for n in (168, 169)]
        self.assertEqual(*logs)

    def test_audit_finds_tampering(self):
        _, after = self.slide("sleep")
        for label, change in (("player", lambda log: log[position(log, convention=self.CONV)].update(player=0)), ("once", lambda log: log.pop(position(log, kind="counterattack")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(after, change)))


if __name__ == "__main__":
    unittest.main()
