"""v0.570（docs/play-convention-tr168-v0.570.md）: 1 匹のポケモンに、違う「ダメージを受けたとき」の効果が 2 つあるときも、持ち主が順番を選ぶ（C34・C35）プレイ用の続行規約
PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON@1（開発用の集合 CS-KYUURA-PLAY-TR168@1。v0.368 の規約と入れかえ）。

利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE5 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import dataclasses
import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import legal_actions as L
from kyuura_engine.decisions import DEFERRED_EFFECT, DEFERRED_ORDER
from kyuura_engine.observation import observe
from tests import helpers as H
from tests import test_play_convention_tr36_v0_285 as T36
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

C34, HD, TL, W, F = T36.C34, H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER, H.FIGHTING
CLAW, ELECTRODE, SNORLAX, ENTEI, WARTORTLE = "neo4-103", "GD3-009", "PMCG6-073", "PF2-008", "PMCG4-021"
HIT = UseAttack(0, 0)  # ワンリキーの「けたぐり」（20）
FOES = {"shock": {"card": ELECTRODE, "evolved_from": ["GD3-007"]}, "sleep": {"card": SNORLAX, "sleep": True}, "bolt": {"card": ENTEI}, "shell": {"card": WARTORTLE, "evolved_from": [H.SQUIRTLE], "energy": [W, W]}}
NAMES = {"shock": "ショックボム", "sleep": "わるいねぞう", "bolt": "はしりさる", "shell": "こうらがえし"}


def board(key, foe, *sides, claws=1):
    """プレイヤー 0 の番。相手の対戦ポケモンに「はんげきのツメ」がついている（``claws`` が 0 なら、ついていない）。"""
    shell = foe == "shell"
    state = H.build_test_state([{"active": {"card": H.MACHOP, "energy": [F, F]}, "bench": [H.CHANSEY], "deck": [W] * 6},
                                {"active": {**FOES[foe], "trainers": [(CLAW, None)] * claws}, "bench": [H.CHANSEY], "deck": [W] * 6}], turn_number=6 if shell else 7, current_player=int(shell))
    state = under(state, key)
    if shell:
        state = apply_command(state, UseAttack(1, 1))
    return H.with_coin_results(state, *sides)


def answer(state, *choices):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, choices))


class OnePokemonOrderTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 168, "0.570.0", "PC-DAMAGE-TRIGGERS-OWNER-ORDER-ONE-POKEMON", (C34,), "PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED"
    PATHS, DOC, SHEET = ("returned_damage", "same_pokemon_effects"), "play-convention-tr168-v0.570", "play-stop-decision-sheet-v0.562.md"
    CARDS = (CLAW, ELECTRODE, SNORLAX, ENTEI, WARTORTLE)

    def stops(self):
        for foe in FOES:
            yield foe, (lambda key, foe=foe: board(key, foe)), HIT, C34

    def asked(self, foe, *sides):
        before = board(tr(168), foe, *sides)
        state = apply_command(before, HIT)
        pid = before.players[1].active.pokemon_id
        d = state.decision
        self.assertEqual((d.kind, d.player, d.options, d.min_choices, d.max_choices, d.context_value("holder"), d.context_value("names")),
                         (DEFERRED_EFFECT, 1, (0, 1), 1, 1, pid, (NAMES[foe], "はんげきのツメ")))
        self.assertEqual([(r["player"], tuple(r["pokemon_ids"])) for r in records(state, self.CONV)], [(1, (pid, pid))])
        self.audited(state)
        self.assertEqual([o["name"] for o in observe(state, 1)["decision"]["options"]], [NAMES[foe], "はんげきのツメ"])
        self.assertEqual([observe(state, viewer)["decision"]["kind"] for viewer in (0, None)], [DEFERRED_EFFECT] * 2)
        return state

    def coins(self, state, done):
        return [(e["effect"], e["result"]) for e in done.log[len(state.log):] if e["kind"] == "coin_flip" and e.get("source") in ("power", "trainer")]

    def test_both_orders(self):
        """先に選んだ効果のコインから投げる。結果は、どちらの順でも同じ（どちらかのポケモンが場をはなれないかぎり）。"""
        for foe, first in (("shock", "power"), ("sleep", None), ("shell", None)):
            for pick in (0, 1):
                with self.subTest(foe=foe, pick=pick):
                    state = self.asked(foe, HD, HD)
                    done = answer(state, pick)
                    self.assertIsNone(done.decision)
                    self.audited(done)
                    me = done.players[0].active
                    self.assertEqual(me.damage, {"shock": 20, "sleep": 40, "shell": 40}[foe])  # ツメの 20 と、わるいねぞうの 20・こうらがえしの 20
                    self.assertEqual(done.players[1].active.trainers, [])
                    if first:
                        sources = [e["source"] for e in done.log[len(state.log):] if e["kind"] == "coin_flip"][:2]
                        self.assertEqual(sources, ["power", "trainer"] if pick == 0 else ["trainer", "power"])

    def test_shock_blast_tails(self):
        for pick in (0, 1):
            done = answer(self.asked("shock", TL, TL), pick)
            self.assertEqual((done.players[0].active.damage, done.players[1].active.damage), (20, 60))  # 弱点で 40 と、ショックボムの 20。ツメは「うら」でついたまま
            self.assertEqual(len(done.players[1].active.trainers), 1)
            self.audited(done)

    def test_running_away_first_loses_the_claw(self):
        state = self.asked("bolt", HD, HD)
        pid, claw = state.players[1].active.pokemon_id, state.players[1].active.trainers[0].card
        done = answer(state, 0)
        self.assertEqual(len(self.coins(state, done)), 1)
        self.assertEqual((done.decision.kind, done.players[0].active.damage, claw in done.players[1].deck, done.find_pokemon(pid)), ("promote_active", 0, True, None))
        self.audited(done)
        done = answer(self.asked("bolt", HD, HD), 1)  # ツメを先に: ツメの 2 個のあとに、山札にもどる
        self.assertEqual((done.decision.kind, done.players[0].active.damage, claw in done.players[1].discard, done.find_pokemon(pid)), ("promote_active", 20, True, None))
        self.audited(done)
        done = answer(self.asked("bolt", TL, HD), 0)  # 「うら」なら残るので、ツメもはたらく
        self.assertEqual((done.decision, done.players[0].active.damage), (None, 20))

    def test_waiting_decision_is_checked(self):
        state = self.asked("sleep", HD)
        self.assertEqual(check_invariants(state), [])
        for name, value in (("names", ("はんげきのツメ", "わるいねぞう")), ("holder", state.players[1].bench[0].pokemon_id)):
            bad = state.clone()
            bad.decision = dataclasses.replace(bad.decision, context=tuple((k, value if k == name else v) for k, v in bad.decision.context))
            self.assertTrue(check_invariants(bad), name)
        self.assertIn(DEFERRED_EFFECT, L.DISCLOSURE_CONFIRMED_KINDS)

    def test_one_effect_is_the_same(self):
        for foe in ("shock", "sleep", "bolt"):
            self.assertEqual(*[[dict(e) for e in apply_command(board(tr(n), foe, HD, claws=0), HIT).log] for n in (167, 168)])

    def test_earlier_scenes_are_the_same(self):
        name = lambda state: [{k: v for k, v in e.items() if k != "convention"} for e in state.log]
        order = lambda state: T36.holders(state)[::-1]
        done = [T36.play(state, order(state)) for state in (T36.blizzard_board(tr(n)) for n in (167, 168))]
        self.assertEqual(name(done[0]), name(done[1]))
        self.assertEqual(len(records(done[1], self.CONV)), 1)
        self.assertEqual(apply_command(T36.blizzard_board(tr(168)), HIT).decision.kind, DEFERRED_ORDER)

    def test_audit_finds_tampering(self):
        state = self.asked("sleep", HD)
        pid = state.players[1].active.pokemon_id
        done = answer(state, 0)
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=0)), ("one", lambda log: log[at(log)].update(pokemon_ids=(pid,))),
                              ("no_effect", lambda log: log.pop(position(log, kind="counterattack")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
