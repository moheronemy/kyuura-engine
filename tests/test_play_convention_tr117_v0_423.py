"""v0.423（docs/play-convention-tr117-v0.423.md）: ブラッキーの「だましうち」は、だれの効果も計算せず、書いてあるとおり 30 ダメージを与える（FA1）プレイ用の続行規約
PC-FEINT-ATTACK-NO-EFFECTS@1（開発用の集合 CS-KYUURA-PLAY-TR117@1）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O6 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests import test_selected_target_damage_v0_89 as T89
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

FA1, UMBREON, DARK, W = T89.FA1, H.UMBREON_NEO2, T89.DARK, T89.W
USE = UseAttack(0, 1)


def alone(key, **kw):
    """悪エネルギーを 2 枚つけたブラッキーと、控えのいない相手のラッキー。"""
    return under(T89.board(T89.umbreon(), opponent=T89.mon(H.CHANSEY), opponent_bench=(), **kw), key)


def wall(key):
    """相手（プレイヤー 0）が「見えない壁」を出した次の番の、プレイヤー 1 のブラッキー。"""
    theirs = T89.mon(UMBREON, (DARK, DARK, W), played_turn=2, evolved_from=H.EEVEE, evolved_turn=4)
    state = under(T89.board(T89.mon(H.CHANSEY), opponent=theirs, hand=(H.INVISIBLE_WALL,)), key)
    return apply_command(apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", H.INVISIBLE_WALL)[0])), EndTurn(0))


def choose(state, pokemon_id):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, (pokemon_id,)))


def hits(state):
    return [(e.get("pokemon_id"), e["amount"]) for e in state.log if e["kind"] == "damage"]


class FeintAttackTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 117, "0.423.0", "PC-FEINT-ATTACK-NO-EFFECTS", (FA1,)
    PATHS, DOC, SHEET = ("all_effects_ignored",), "play-convention-tr117-v0.423", "play-stop-decision-sheet-v0.417.md"
    CARDS = (UMBREON,)

    def stops(self):
        return [("active", alone, USE, FA1), ("wall", wall, UseAttack(1, 1), FA1)]

    def attack(self, state, target, player=0):
        return choose(apply_command(state, UseAttack(player, 1)), target)

    def test_darkness_energy_is_not_added(self):
        for hand in ((), (H.PLUSPOWER,)):
            with self.subTest(hand=hand):
                state = alone(tr(117), hand=hand)
                for card in hand:
                    state = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", card)[0]))
                target = state.players[1].active.pokemon_id
                done = self.attack(state, target)
                self.assertEqual((done.players[1].active.damage, hits(done)[-1][1], done.current_player), (30, 30, 1))
                (record,) = records(done, self.CONV)
                self.assertEqual([record[k] for k in ("player", "source", "pokemon_id", "target_owner")], [0, f"{UMBREON}#1", target, 1])
                self.audited(done)

    def test_damage_prevention_is_not_applied(self):
        state = wall(tr(117))
        for side in (state.players[0].active, state.players[0].bench[0]):
            with self.subTest(pokemon=state.cards[side.card].card_id):
                done = self.attack(state, side.pokemon_id, player=1)
                self.assertEqual(hits(done)[-1][1], 30)
                self.assertEqual(len(records(done, self.CONV)), 1)
                self.audited(done)

    def test_same_result_in_every_reading_is_unchanged(self):
        """控えのゴースト（［とうめい］）・ディフェンダーのついたヒトカゲ: どの読み方でも 30 なので、記録もなく、TR116 と同じログ。"""
        for index in (0, 1):
            logs = []
            for n in (116, 117):
                bench = (T89.mon(H.CHARMANDER, trainers=[(H.DEFENDER, T89.TURN)]), T89.mon(H.HAUNTER, played_turn=2, evolved_from=H.GASTLY, evolved_turn=4))
                state = under(T89.board(T89.umbreon(), opponent=T89.mon(H.CHANSEY), opponent_bench=bench), tr(n))
                done = self.attack(state, state.players[1].bench[index].pokemon_id)
                logs.append([dict(e) for e in done.log])
            self.assertEqual(*logs)
            self.assertEqual(records(done, self.CONV), [])

    def test_bench_guard_still_stops(self):
        rhydon = T89.mon(H.BROCKS_RHYDON, played_turn=2, evolved_from="PMCG5-049", evolved_turn=4)
        state = apply_command(under(T89.board(T89.umbreon(), opponent=T89.mon(H.CHANSEY), opponent_bench=(T89.mon(H.RATTATA), rhydon)), tr(117)), USE)
        active, rattata, guard = [p.pokemon_id for p in state.players[1].in_play()]
        self.assertEqual(state.decision.context_value("unresolved_choices"), (rattata,))
        with self.assertRaises(UnsupportedError) as caught:
            choose(state, rattata)
        self.assertEqual(caught.exception.code, FA1)
        for target in (active, guard):
            done = choose(state, target)
            self.assertEqual(hits(done)[-1][1], 30)
            self.audited(done)

    def test_other_feint_attack_is_unchanged(self):
        """ヤミカラスの「だましうち」（「そのポケモンの持っている」）は別の文面。悪エネルギーの「+10」は、今までどおり足す。"""
        logs = []
        for n in (116, 117):
            state = under(T89.board(T89.mon("neo1-055", (DARK, DARK, DARK)), opponent=T89.mon(H.CHANSEY)), tr(n))
            done = self.attack(state, state.players[1].active.pokemon_id)
            logs.append([dict(e) for e in done.log])
        self.assertEqual(*logs)
        self.assertEqual(done.players[1].active.damage, 50)

    def game(self):
        """正式な対戦開始からの局: 悪エネルギーをつけたブラッキーが、相手の対戦ポケモンに「だましうち」を使う。"""
        g = Game((deck({H.EEVEE: 4, UMBREON: 4, DARK: 4, W: 8}), deck({H.CHANSEY: 4, H.RATTATA: 4})), ((H.EEVEE, UMBREON, DARK, DARK, W), (H.CHANSEY, H.RATTATA)),
                 conventions="CS-KYUURA-PLAY-TR117@1")
        g.place(0, H.EEVEE).place(1, H.CHANSEY, (H.RATTATA,)).start().attach(0, DARK).end(2).evolve(0, UMBREON).attach(0, DARK).end(2).attach(0, W)
        return g.do(USE).answer((g.active(1).pokemon_id,)).state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual((done.players[1].active.damage, len(records(done, self.CONV))), (30, 1))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = self.game()
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("attack", lambda log: log[at(log)].update(source=f"{UMBREON}#0")), ("pokemon", lambda log: log[at(log)].update(pokemon_id=99)),
                              ("owner", lambda log: log[at(log)].update(target_owner=0)), ("amount", lambda log: log[position(log, kind="damage")].update(amount=50)),
                              ("twice", lambda log: log.insert(at(log), dict(log[at(log)]))), ("no_attack", lambda log: log.pop(position(log, kind="attack")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
