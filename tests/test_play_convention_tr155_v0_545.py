"""v0.545（docs/play-convention-tr155-v0.545.md）: ポケモンチェックの途中で残りHPが「10」になったら、その時点で［ずらかる］をはたらかせるプレイ用の続行規約 PC-SCRAM-DURING-POKEMON-CHECK@1
（開発用の集合 CS-KYUURA-PLAY-TR155@1）。

利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD4 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
同じ版で、［ずらかる］ときぜつで両方のバトル場が空くと番を終えられない不具合も直した（どの集合でも）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import AttachEnergy, EndTurn, Phase, ResolveDecision, UseAttack, apply_command
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine.coins import CoinSide
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.state import MARKER_CHAR
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, snap, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems
from tests.test_reactive_powers_trainer_damage_v0_61 import BROCKS_PRIMEAPE

SC1, MANKEY, PIKACHU = "UNRESOLVED_SCRAM_TIMING", "PMCG5-045", "PMCG1-035"
DK, GOLD, SIDE = H.DARKNESS_ENERGY_NEO1, "neo1-079", {"deck": [H.WATER] * 12, "prizes": [H.WATER] * 3}
DAMAGE, TOOL = 0, 1


def primeape(damage=50, energy=(DK, DK), **extra):
    """タケシのオコリザル（HP 70・［ずらかる］）。"""
    return {"card": BROCKS_PRIMEAPE, "evolved_from": MANKEY, "damage": damage, "energy": list(energy), **extra}


CASES = {"two_dark": primeape(), "dark_and_poison": primeape(energy=(DK,), poison=10), "char_and_dark": primeape(40, (DK, DK), markers=[MARKER_CHAR])}


def board(key, spec, *, owner=0, benched=False, current=0, other=H.CHANSEY, sides=()):
    mine = {**SIDE, "active": H.CHANSEY if benched else spec, "bench": [spec, H.RATTATA] if benched else [H.RATTATA]}
    theirs = {**SIDE, "active": other, "bench": [H.RATTATA]}
    state = H.build_test_state([mine, theirs] if owner == 0 else [theirs, mine], turn_number=7 + current, current_player=current)
    return under(H.with_coin_results(state, *sides) if sides else state, key)


def finish(state):
    while state.decision is not None:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:max(1, d.min_choices)]))
    return state


def names(state, player):
    return [state.cards[p.card].card_id for p in state.players[player].in_play()]


class ScramDuringCheckTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 155, "0.545.0", "PC-SCRAM-DURING-POKEMON-CHECK", (SC1 + "#pokemon-check",)
    DOC, SHEET, CARDS = "play-convention-tr155-v0.545", "play-stop-decision-sheet-v0.541.md", (BROCKS_PRIMEAPE,)

    def stops(self):
        return []

    def test_strict_and_previous_sets_still_halt(self):
        for name, spec in (("two_dark", CASES["two_dark"]), ("dark_and_poison", CASES["dark_and_poison"]), ("gold", primeape(energy=(DK,), trainers=[(GOLD, None)]))):
            for key in (C.DEFAULT_SET, tr(154)):
                with self.subTest(name=name, key=key[0]):
                    done = apply_command(board(key, spec), EndTurn(0))
                    self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, SC1))
                    self.assertNotIn("darkness_energy_damage", [e["kind"] for e in done.log])

    def test_returns_at_ten(self):
        for name, spec in (("two_dark", CASES["two_dark"]), ("dark_and_poison", CASES["dark_and_poison"])):
            for owner in (0, 1):
                for current in (0, 1):
                    for benched in (False, True):
                        if benched and "poison" in spec:
                            continue
                        with self.subTest(name=name, owner=owner, current=current, benched=benched):
                            state = board(tr(155), spec, owner=owner, benched=benched, current=current)
                            results = [H.apply_kernel(state, EndTurn(current), preflight=mode) for mode in PREFLIGHT_MODES]
                            self.assertEqual(len({repr(snap(s)) for s in results}), 1)
                            done = results[0]
                            kinds = [e["kind"] for e in done.log[len(state.log):]]
                            self.assertEqual([k for k in kinds if k.endswith("_damage") or k in ("convention_applied", "scram", "knock_out", "shuffle")],
                                             ["darkness_energy_damage", "convention_applied", "scram", "shuffle"])
                            self.assertEqual([(r["player"]) for r in records(done, self.CONV)], [owner])
                            self.audited(done)
                            after = finish(done)
                            self.assertEqual((after.phase, after.current_player, len(after.players[1 - owner].prizes)), (Phase.MAIN, 1 - current, 3))
                            self.assertNotIn(BROCKS_PRIMEAPE, names(after, owner))
                            self.audited(after)

    def test_char_marker(self):
        """残りHP 30: 悪エネルギー 2 枚で「10」になり、くろこげマーカーの「うら」の 20 は受けない。"""
        for side in CoinSide:
            done = apply_command(board(tr(155), CASES["char_and_dark"], sides=(side,)), EndTurn(0))
            kinds = [e["kind"] for e in done.log]
            self.assertEqual((kinds.count("darkness_energy_damage"), kinds.count("scram"), kinds.count("char_damage"), kinds.count("knock_out")), (2, 1, 0, 0))
            self.audited(done)

    def test_berry_order_is_asked(self):
        """おうごんのみ: ダメージが先なら「10」で山札にもどる。きのみが先なら 50 → 10 → 20 で残る。"""
        mid = apply_command(board(tr(155), primeape(energy=(DK,), trainers=[(GOLD, None)])), EndTurn(0))
        self.assertEqual((mid.decision.kind, mid.decision.player), ("reaction_order", 0))
        self.audited(mid)
        gone = apply_command(mid, ResolveDecision(0, mid.decision.id, (DAMAGE,)))
        self.assertEqual((len(records(gone, self.CONV)), "tool_heal" in [e["kind"] for e in gone.log]), (1, False))
        self.audited(gone)
        stays = apply_command(mid, ResolveDecision(0, mid.decision.id, (TOOL,)))
        self.assertEqual((records(stays, self.CONV), stays.players[0].active.damage), ([], 20))
        self.audited(stays)

    def test_ten_at_the_end(self):
        """最後に「10」になる場面: 1 つ前の集合と結果は同じで、規約の記録がつく。"""
        for spec in (primeape(energy=(DK,)), primeape(energy=(), poison=10)):
            old, new = (finish(apply_command(board(tr(n), spec), EndTurn(0))) for n in (154, 155))
            self.assertEqual(*[[dict(e) for e in s.log if e["kind"] != "convention_applied"] for s in (old, new)])
            self.assertEqual((len(records(new, self.CONV)), new.players[0].deck, new.rng_state if hasattr(new, "rng_state") else None),
                             (1, old.players[0].deck, old.rng_state if hasattr(old, "rng_state") else None))
            self.audited(new)

    def test_same_log_when_the_power_does_not_work(self):
        for spec in (primeape(sleep=True), primeape(confusion=True), primeape(30), primeape(60, (DK,), sleep=True)):
            logs = [[dict(e) for e in finish(apply_command(board(tr(n), spec, sides=(CoinSide.TAILS,) * 2), EndTurn(0))).log] for n in (154, 155)]
            self.assertEqual(*logs)

    def test_both_active_spots_are_empty(self):
        """片方が［ずらかる］でもどり、もう片方が「どく」できぜつする。どの集合でも、次の番のプレイヤーから順に出す（直す前は、番を終えられなかった）。"""
        fallen = {"card": H.CHANSEY, "damage": 110, "poison": 10}
        for key in (C.DEFAULT_SET, tr(154), tr(155)):
            for owner in (0, 1):
                with self.subTest(key=key[0], owner=owner):
                    state = apply_command(board(key, primeape(energy=(), poison=10), owner=owner, other=fallen), EndTurn(0))
                    self.audited(state)
                    promoted = []
                    while state.decision is not None:
                        d = state.decision
                        promoted += [d.player] if d.kind == "promote_active" else []
                        state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:1]))
                        self.audited(state)
                    self.assertEqual((promoted, state.phase, len(state.players[owner].prizes)), ([1, 0], Phase.MAIN, 2))

    def test_no_bench_loses(self):
        state = under(H.build_test_state([{**SIDE, "active": primeape()}, {**SIDE, "active": H.CHANSEY}], turn_number=7), tr(155))
        done = apply_command(state, EndTurn(0))
        self.assertEqual((done.phase, done.result.winner), (Phase.GAME_OVER, 1))

    def test_hosted_game(self):
        self.assertEqual(A.HostedGame(board(tr(155), primeape())).submit(EndTurn(0), submitter=0).outcome, D.ACCEPTED)

    def test_audit_from_the_start_and_tampering(self):
        """正式な対戦開始からの局: 悪エネルギーとピカチュウの「かじる」で 50 ダメージになったオコリザルに、2 枚めの悪エネルギーをつける。"""
        g = Game((deck({MANKEY: 4, BROCKS_PRIMEAPE: 4, H.CHANSEY: 4, DK: 4}), deck({PIKACHU: 4, H.CHANSEY: 4, H.LIGHTNING: 20})),
                 ((MANKEY, H.CHANSEY, BROCKS_PRIMEAPE, DK, DK), (PIKACHU, H.LIGHTNING)), conventions="CS-KYUURA-PLAY-TR155@1")
        dark = lambda: g.do(AttachEnergy(0, g.uid(0, DK), g.active(0).card))
        g.place(0, MANKEY, (H.CHANSEY,)).place(1, PIKACHU).start().end(2)
        dark().end().attach(1, H.LIGHTNING).do(UseAttack(1, 0))
        g.evolve(0, BROCKS_PRIMEAPE).end(2)
        self.assertEqual((g.active(0).damage, g.state.turn_number), (50, 7))
        done = dark().end().answer_all().state
        self.assertEqual((len(records(done, self.CONV)), names(done, 0)), (1, [H.CHANSEY]))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("other", lambda log: log[at(log)].update(pokemon_id=2)), ("late", lambda log: log.insert(at(log) + 1, log.pop(at(log)))),
                              ("no_damage", lambda log: log.pop(at(log) - 1)), ("not_returned", lambda log: log.pop(at(log) + 1))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
