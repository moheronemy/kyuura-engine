"""v0.524（docs/secrete-poison-bench-guard-v0.524.md）: コクーンの「どくをだす」が返す、控えポケモン全員への 10 ダメージでも、控えのタケシのサイドンの［ベンチガード］を使うかを聞く
（v0.523 までは内部エラーで、相手がワザを使えなかった）。"""

import itertools
import unittest

from kyuura_engine import ResolveDecision, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as SN
from tests import helpers as H
from tests.audit_games import Game, deck
from tests.log_audit import log_problems, observation_problems, s2a_problems, serialization_problems

KAKUNA, WEEDLE, RHYDON, RHYHORN = "neo2-007", "ES1-004", "GD1-013", "GD1-012"
SETS = (None, "CS-KYUURA-PLAY-TR150")
GUARD = {"card": RHYDON, "evolved_from": [RHYHORN]}


def attacked(key, bench, *, last=0):
    """「どくをだす」を使ったコクーンに、相手（プレイヤー 1）のエビワラーが「ジャブ」（20）を使った。"""
    side = {"deck": [H.WATER] * 6, "prizes": [H.WATER] * 3}
    state = H.build_test_state([
        {**side, "active": {"card": KAKUNA, "evolved_from": [WEEDLE], "energy": [H.GRASS, H.GRASS]}, "bench": [H.CHANSEY]},
        {**side, "active": {"card": H.HITMONCHAN, "energy": [H.FIGHTING]}, "bench": bench}], turn_number=7, seed=1)
    if key is not None:
        state.conventions = C.registered_identity((key, 1))
    return apply_command(apply_command(state, UseAttack(0, 0)), UseAttack(1, 0))


class SecretePoisonBenchGuardTest(unittest.TestCase):
    def finish(self, state, answers):
        asked = []
        for take in answers:
            d = state.decision
            self.assertEqual((d.kind, d.player), ("bench_guard", 1))
            asked.append(d.context_value("secrete")[3][0])
            self.assertEqual((check_invariants(state), observation_problems(state), serialization_problems(state)), ([], [], []))
            state = SN.restore_snapshot(SN.dumps_snapshot(SN.save_snapshot(state))).state
            state = apply_command(state, ResolveDecision(1, d.id, d.options[:1] if take else ()))
        self.assertIsNone(state.decision)
        return state, asked

    def test_asked_for_each_benched_pokemon(self):
        for key in SETS:
            for answers in itertools.product((True, False), repeat=2):
                with self.subTest(key=key, answers=answers):
                    state = attacked(key, [H.CHANSEY, GUARD, H.RATTATA])
                    done, asked = self.finish(state, answers)
                    first, guard, last = done.players[1].bench
                    self.assertEqual(asked, [first.pokemon_id, last.pokemon_id])
                    self.assertEqual((first.damage, guard.damage, last.damage), (0 if answers[0] else 10, 10 + 10 * sum(answers), 0 if answers[1] else 10))
                    self.assertEqual([done.players[1].active.conditions.poison_damage if hasattr(done.players[1].active.conditions, "poison_damage") else 10], [10])
                    self.assertEqual(len([e for e in done.log if e["kind"] == "secrete_poison"]), 1)
                    self.assertEqual((s2a_problems(done), check_invariants(done), done.current_player), ([], [], 0))

    def test_without_a_receiver_it_is_not_asked(self):
        """サイドンだけなら、自分のダメージには使えないので聞かない。"""
        done = attacked("CS-KYUURA-PLAY-TR150", [GUARD])
        self.assertIsNone(done.decision)
        self.assertEqual(done.players[1].bench[0].damage, 10)

    def test_guard_falls_with_the_attack(self):
        """かわりに受けて HP がなくなったサイドンは、ワザのあとにきぜつする。"""
        state = attacked("CS-KYUURA-PLAY-TR150", [H.CHANSEY, {**GUARD, "damage": self.hp() - 20}])
        state = apply_command(state, ResolveDecision(1, state.decision.id, state.decision.options[:1]))
        self.assertEqual([e["player"] for e in state.log if e["kind"] == "knock_out"], [1])
        self.assertEqual((state.decision.kind, state.decision.player, check_invariants(state)), ("take_prize", 0, []))

    @staticmethod
    def hp():
        from kyuura_engine.cards import load_card_pool
        return load_card_pool().definitions[RHYDON].hp

    def test_log_audit_from_the_start(self):
        g = Game((deck({WEEDLE: 4, KAKUNA: 4, H.GRASS: 30}), deck({H.HITMONCHAN: 4, RHYHORN: 4, RHYDON: 4, H.CHANSEY: 4, H.FIGHTING: 30})),
                 ((WEEDLE, KAKUNA, H.GRASS, H.GRASS), (H.HITMONCHAN, RHYHORN, RHYDON, H.FIGHTING)), conventions="CS-KYUURA-PLAY-TR150@1")
        from kyuura_engine import EvolvePokemon, PlayBasicToBench

        g.place(0, WEEDLE).place(1, H.HITMONCHAN, (RHYHORN,)).start().attach(0, H.GRASS).end().attach(1, H.FIGHTING).end().evolve(0, KAKUNA).attach(0, H.GRASS).end()
        g.do(EvolvePokemon(1, g.uid(1, RHYDON), g.state.players[1].bench[0].pokemon_id))
        while not H.uids(g.state, 1, "hand", H.CHANSEY):
            g.end(2)
        g.do(PlayBasicToBench(1, g.uid(1, H.CHANSEY))).end()
        g.do(UseAttack(0, 0)).do(UseAttack(1, 0))
        self.assertEqual(g.state.decision.kind, "bench_guard")
        g.answer().end()
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))


if __name__ == "__main__":
    unittest.main()
