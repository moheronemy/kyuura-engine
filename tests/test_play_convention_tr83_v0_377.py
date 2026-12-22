"""v0.377（docs/play-convention-tr83-v0.377.md）: 「バトル場をはなれられない」効果を受けたポケモンも、残りHPがなくなればきぜつする（AL1）プレイ用の続行規約
PC-LEAVE-LOCKED-POKEMON-KNOCKED-OUT@1（開発用の集合 CS-KYUURA-PLAY-TR83@1）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K6 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import IllegalActionError, Phase, ResolveDecision, Retreat, UseAttack, apply_command
from kyuura_engine import conventions as C
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

AL1, HD, G, W = "UNRESOLVED_LEAVE_LOCK_KNOCKOUT", H.CoinSide.HEADS, H.GRASS, H.WATER
GLOOM, ODDISH, CATERPIE, CROCONAW = "neo1-008", "neo1-001", "ES1-002", "neo1-030"  # クサイハナ（1: ねばるみつ）・キャタピー（1: からまるいと）・アリゲイツ（1: くいつく。例外を書く）
NIDORAN = "PMCG6-003"  # サカキのニドラン♀（HP 50。1: すてみタックル。自分にも 20）


def locked(key, damage=40, card=GLOOM):
    """プレイヤー 1 がワザで、プレイヤー 0 の対戦ポケモンをはなれられなくしたあとの、プレイヤー 0 の番。"""
    attackers = {GLOOM: {"evolved_from": ODDISH, "energy": [G, G, G]}, CROCONAW: {"evolved_from": "PF1-007", "energy": [W, W, W]}}
    state = H.build_test_state([{"active": {"card": NIDORAN, "energy": [W, W], "damage": 0}, "bench": [H.CHANSEY]}, {"active": {"card": card, **attackers[card]}, "bench": [H.RATTATA]}],
                               current_player=1, turn_number=6)
    state = apply_command(H.with_coin_results(state, HD), UseAttack(1, 1))
    state.players[0].active.damage = damage
    return under(state, key)


def finish(state):
    while state.decision is not None:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:max(1, d.min_choices)]))
    return state


class LeaveLockedKnockOutTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 83, "0.377.0", "PC-LEAVE-LOCKED-POKEMON-KNOCKED-OUT", (AL1,)
    DOC, SHEET, CARDS = "play-convention-tr83-v0.377", "play-stop-decision-sheet-v0.370.md", (GLOOM, CATERPIE, NIDORAN)

    def stops(self):
        return [("take_down", locked, UseAttack(0, 1), AL1)]

    def test_knocked_out_by_its_own_attack(self):
        state = locked(tr(83))
        pid = state.players[0].active.pokemon_id
        done = finish(apply_command(state, UseAttack(0, 1)))
        at = position(done.log, convention=self.CONV)
        self.assertEqual((done.log[at]["player"], done.log[at]["pokemon_id"], done.log[at + 1]["kind"], done.log[at + 1]["player"]), (0, pid, "knock_out", 0))
        self.assertIsNone(done.find_pokemon(pid))
        self.assertIn("take_prize", [e["kind"] for e in done.log])
        self.audited(done)

    def test_other_boards_are_unchanged(self):
        """残りHPがある・例外を書いている効果なら、記録はなく、1 つ前の集合と同じログ。"""
        for options in ({"damage": 0}, {"card": CROCONAW}):
            with self.subTest(options=options):
                results = [finish(apply_command(locked(tr(n), **options), UseAttack(0, 1))) for n in (82, 83)]
                self.assertEqual(*[[dict(e) for e in done.log] for done in results])
                self.assertEqual(records(results[1], self.CONV), [])

    def test_retreat_is_still_impossible(self):
        state = locked(tr(83))
        with self.assertRaises(IllegalActionError):
            apply_command(state, Retreat(0, tuple(state.players[0].active.energy[:1]), state.players[0].bench[0].card))

    def test_pokemon_check(self):
        """「ねばるみつ」を受けたどくのポケモンが、その番の終わりのポケモンチェックで残りHPがなくなる。"""
        for key in (C.DEFAULT_SET, tr(82), tr(83)):
            state = H.build_test_state([{"active": {"card": NIDORAN, "energy": [W, W], "damage": 10, "poison": 10}, "bench": [H.CHANSEY]},
                                        {"active": {"card": GLOOM, "evolved_from": ODDISH, "energy": [G, G, G]}, "bench": [H.RATTATA]}], current_player=1, turn_number=6)
            done = apply_command(under(H.with_coin_results(state, HD), key), UseAttack(1, 1))
            if key == tr(83):
                done = finish(done)
                self.assertEqual(len(records(done, self.CONV)), 1)
                self.assertEqual([e["timing"] for e in done.log if e["kind"] == "knock_out"], ["pokemon_check"])
                self.audited(done)
            else:
                self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, AL1))

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局: 「からまるいと」（「おもて」）を受けたニドラン♀が、「すてみタックル」の自分へのダメージできぜつする（相手のキャタピーも同時にきぜつする）。"""
        g = Game((deck({CATERPIE: 4, H.RATTATA: 4, G: 12}), deck({NIDORAN: 4, H.CHANSEY: 4})), ((CATERPIE, H.RATTATA, G), (NIDORAN, H.CHANSEY, W, W)), conventions="CS-KYUURA-PLAY-TR83@1")

        def thread():
            g.state = H.with_coin_results(g.state, HD)
            return g.do(UseAttack(0, 1))

        g.place(0, CATERPIE, (H.RATTATA,)).place(1, NIDORAN, (H.CHANSEY,)).start().attach(0, G)
        thread()
        g.attach(1).end().end().attach(1).do(UseAttack(1, 1))
        thread()
        g.do(UseAttack(1, 1)).answer_all()
        self.assertEqual((len(records(g.state, self.CONV)), sum(e["kind"] == "knock_out" for e in g.state.log)), (1, 2))
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))
        self.assertTrue(log_problems(rewritten(g.state, lambda log: log.pop(position(log, convention=self.CONV)))))

    def test_audit_detects_tampering(self):
        done = finish(apply_command(locked(tr(83)), UseAttack(0, 1)))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=99)),
                              ("no_knock_out", lambda log: log.pop(at(log) + 1)), ("no_lock", lambda log: log.pop(position(log, kind="persistent_effect_added")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
