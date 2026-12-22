"""v0.329（docs/play-convention-tr50-v0.329.md）: ワザを使うときにコインを投げる効果（p.309 の手順 4）を 2 つ以上受けていたら、効果ごとに 1 枚ずつ、受けた順に投げる（AC13）
プレイ用の続行規約 PC-ATTACK-CHECKS-ONE-COIN-EACH@1（開発用の集合 CS-KYUURA-PLAY-TR50@1）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H8 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision, UseAttack, apply_command
from kyuura_engine.coins import CoinSide
from kyuura_engine.persistent import attack_coin_checks
from tests import helpers as H
from tests import test_reactive_powers_trainer_damage_v0_61 as T61
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

CODE = "UNRESOLVED_MULTIPLE_ATTACK_CHECKS"
HORSEA, SANDSHREW, SWITCH = "PMCG5-024", "PMCG1-051", "PMCG1-073"  # カスミのタッツー（0: スミをかける。期限なし）・サンド（0: すなかけ。次の番だけ・1 回で消える）・ポケモンいれかえ
HD, TL = CoinSide.HEADS, CoinSide.TAILS


def one_turn(state, *, switch=False):
    """プレイヤー 0 が（``switch`` なら先に控えと入れ替えて）コインの効果を与えるワザを使い（「おもて」）、プレイヤー 1 の番にする。"""
    if switch:
        card = next(u for u in state.players[0].hand if state.cards[u].card_id == SWITCH)
        state = apply_command(state, PlayTrainer(0, card))
        if state.decision is not None:
            state = apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[:1]))
    return apply_command(H.with_coin_results(state, HD), UseAttack(0, 0))


def board(key, *sides, second=HORSEA, **extra):
    """プレイヤー 1 のエビワラーが、2 つの効果を受けた番。``second`` がサンドなら、2 つめは「すなかけ」。"""
    state = under(T61.table(T61.mon(HORSEA, (H.WATER, H.WATER)), bench=(T61.mon(SANDSHREW, (H.FIGHTING,)),), opponent_active=T61.mon(H.HITMONCHAN, (H.FIGHTING,), **extra), hand=(SWITCH,)), key)
    state = apply_command(one_turn(state), EndTurn(1))
    state = one_turn(state, switch=second == SANDSHREW)
    return H.with_coin_results(state, *sides) if sides else state


def checks(before, after):
    return [(e["result"], e["created_turn"]) for e in after.log[len(before.log):] if e["kind"] == "attack_check"]


class SeveralChecksTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 50, "0.329.0", "PC-ATTACK-CHECKS-ONE-COIN-EACH", (CODE,)
    DOC = "play-convention-tr50-v0.329"
    CARDS = (HORSEA, SANDSHREW)

    def stops(self):
        return [("same", board, UseAttack(1, 0), CODE), ("sand", lambda key: board(key, second=SANDSHREW), UseAttack(1, 0), CODE)]

    def test_one_coin_each_in_the_order_received(self):
        for sides, count, succeeds in (((HD, HD), 2, True), ((HD, TL), 2, False), ((TL, HD), 1, False)):
            with self.subTest(sides=sides):
                state = board(tr(50), *sides)
                self.assertEqual(len(attack_coin_checks(state, state.players[1].active)), 2)
                done = apply_command(state, UseAttack(1, 0))
                got = checks(state, done)
                self.assertEqual([r for r, _ in got], [s.value for s in sides[:count]])
                self.assertEqual([t for _, t in got], sorted(t for _, t in got))
                (record,) = records(done, self.CONV)
                self.assertEqual((record["player"], record["source"], record["available"]), (1, f"{H.HITMONCHAN}#0", 2))
                kinds = [e["kind"] for e in done.log[len(state.log):]]
                self.assertEqual(kinds[:3], ["attack", "convention_applied", "coin_flip"])
                self.assertEqual(("attack_failed" in kinds, done.players[0].active.damage > 0), (not succeeds, succeeds))
                self.audited(done)

    def test_an_effect_whose_coin_was_not_flipped_stays(self):
        """「1回できえる」と書く「すなかけ」は、コインを投げたら消える。1 つめの「うら」で投げなかったときは、使ったことにしない。"""
        for sides, used in (((HD, HD), 1), ((HD, TL), 1), ((TL, HD), 0)):
            with self.subTest(sides=sides):
                state = board(tr(50), *sides, second=SANDSHREW)
                done = apply_command(state, UseAttack(1, 0))
                removed = [e for e in done.log[len(state.log):] if e["kind"] == "persistent_effect_removed" and e["reason"] == "used"]
                self.assertEqual(len(removed), used)
                self.audited(done)

    def test_confusion_coin_comes_after_all_of_them(self):
        """こんらんのコイン（手順 5）は、すべて「おもて」のときだけ。手順 4 で失敗したら投げない（v0.289 の規約）。"""
        for sides, confusion in (((HD, HD, HD), 1), ((HD, TL, HD), 0)):
            with self.subTest(sides=sides):
                state = board(tr(50), *sides, confusion=True)
                self.assertTrue(state.players[1].active.conditions.confused)
                done = apply_command(state, UseAttack(1, 0))
                self.assertEqual(sum(e["kind"] == "coin_flip" and e["source"] == "confusion" for e in done.log[len(state.log):]), confusion)
                self.audited(done)

    def test_one_effect_is_unchanged(self):
        logs = []
        for n in (49, 50):
            state = under(T61.table(T61.mon(HORSEA, (H.WATER, H.WATER)), opponent_active=T61.mon(H.HITMONCHAN, (H.FIGHTING,))), tr(n))
            logs.append([dict(e) for e in apply_command(H.with_coin_results(one_turn(state), HD), UseAttack(1, 0)).log])
        self.assertEqual(*logs)

    def game(self, *sides):
        """正式な対戦開始からの局で、2 つの効果を受けてワザを使ったあと。"""
        g = Game((deck({HORSEA: 4}), deck({H.HITMONCHAN: 4, H.FIGHTING: 20})), ((HORSEA, H.WATER, H.WATER), (H.HITMONCHAN, H.FIGHTING)), conventions="CS-KYUURA-PLAY-TR50@1")
        g.place(0, HORSEA).place(1, H.HITMONCHAN).start().attach(0).end().attach(1, H.FIGHTING).end().attach(0)
        for waits in (True, False):
            g.state = H.with_coin_results(g.state, HD)
            g.do(UseAttack(0, 0))
            if waits:
                g.end()
        g.state = H.with_coin_results(g.state, *sides)
        return g.do(UseAttack(1, 0)).end().state

    def test_log_audit_from_the_start(self):
        for sides in ((HD, HD), (HD, TL), (TL, HD)):
            with self.subTest(sides=sides):
                done = self.game(*sides)
                self.assertEqual(len(records(done, self.CONV)), 1)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        dropped = rewritten(self.game(HD, HD), lambda log: log.pop(position(log, convention=self.CONV)))
        self.assertTrue([p for p in log_problems(dropped) if "2 つ以上ある" in p])

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(50), HD, HD), UseAttack(1, 0))
        failed = apply_command(board(tr(50), TL, HD), UseAttack(1, 0))
        at = lambda log: position(log, convention=self.CONV)
        for label, state, change in (("other_player", done, lambda log: log[at(log)].update(player=0)), ("other_count", done, lambda log: log[at(log)].update(available=3)),
                                     ("one_missing", done, lambda log: [log.pop(position(log, kind="attack_check")), log.pop(position(log, kind="coin_flip", source="attack_check"))]),
                                     ("after_tails", done, lambda log: log[at(log) + 2].update(succeeded=False)),
                                     ("no_coin", failed, lambda log: log.pop(at(log) + 1)), ("other_pokemon", failed, lambda log: log[at(log)].update(pokemon_id=99))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(state, change)))


if __name__ == "__main__":
    unittest.main()
