"""v0.478（docs/play-convention-tr147-v0.478.md）: きあいのハチマキをつけた 2 匹以上が残りHPをなくしたとき、バトル場 → ベンチの順に 1 匹ずつコインを投げる（G40・G16）プレイ用の続行規約
PC-FOCUS-BANDS-IN-BOARD-ORDER@1（開発用の集合 CS-KYUURA-PLAY-TR147@1。v0.337 の規約と入れかえ）。

利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.476.md の Y1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import itertools
import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine import effects as E
from kyuura_engine.decisions import EXP_ALL_ENERGY
from tests import helpers as H
from tests import test_play_convention_tr58_v0_337 as T58
from tests import test_play_convention_tr138_v0_461 as T138
from tests import test_pokemon_tools_stadiums_v0_81 as T81
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

G40, HD, TL, W, BAND, EXP = T81.G40, T81.HD, T81.TL, T81.W, T81.FOCUS_BAND, T81.EXP_ALL
GYARADOS, MACHAMP = "PMCG6-040", "PMCG6-061"
MAGIKARP = T138.below(GYARADOS)[0]
STORM = UseAttack(0, 0)  # あらしをよぶ: コイン 2 枚がすべて「おもて」なら、自分以外の全員に 20 ダメージ
PATH = "focus_bands_in_order"


def rattata(tool=BAND, energy=(), damage=20):
    return {"card": H.RATTATA, "energy": list(energy), "damage": damage, "trainers": [T81.tool(tool)] if tool else []}


def board(key, *sides, active=None, bench=None):
    state = H.build_test_state([
        {"active": T138.mon(GYARADOS, 0), "bench": [H.CHANSEY], "deck": [W] * 10, "prizes": 6},
        {"active": active or H.CHANSEY, "bench": bench if bench is not None else [rattata(), H.CHANSEY, rattata()], "deck": [W] * 10, "prizes": 6}], turn_number=7)
    return under(H.with_coin_results(state, HD, HD, *sides), key)


def three(key, *sides):
    return board(key, *sides, active=rattata(), bench=[rattata(), H.CHANSEY, rattata()])


def with_exp(key, *sides):
    return board(key, *sides, active=rattata(energy=(W, W)), bench=[rattata(), {"card": H.CHANSEY, "trainers": [T81.tool(EXP)]}])


class FocusBandsInOrderTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 147, "0.478.0", "PC-FOCUS-BANDS-IN-BOARD-ORDER", (G40,), T58.BandThenExpAllTest.CONV
    PATHS, DOC, SHEET = ("focus_band_then_exp_all", PATH), "play-convention-tr147-v0.478", "play-stop-decision-sheet-v0.476.md"
    CARDS = (GYARADOS, BAND, EXP)

    def stops(self):
        return [("bench", lambda key: board(key, HD, TL), STORM, G40), ("three", lambda key: three(key, TL, HD, TL), STORM, G40), ("with_exp", lambda key: with_exp(key, TL, TL), STORM, G40)]

    def test_every_side(self):
        """並びの順に 1 匹ずつ投げ、「おもて」のポケモンだけが残りHP「10」で残る。「うら」は、全員ぶんのあとにきぜつする。"""
        for build, count in ((board, 2), (three, 3)):
            for sides in itertools.product((HD, TL), repeat=count):
                with self.subTest(count=count, sides=[s.value for s in sides]):
                    state = build(tr(147), *sides)
                    owners = [p.pokemon_id for p in state.players[1].in_play() if E.attached_tools(state, p)]
                    done = apply_command(state, STORM)
                    log = [dict(e) for e in done.log[len(state.log):]]
                    self.assertEqual([(e["pokemon_id"], e["result"], e["survived"]) for e in log if e["kind"] == "focus_band"], [(pid, s.value, s is HD) for pid, s in zip(owners, sides, strict=True)])
                    self.assertEqual([(e["player"], e["pokemon_id"], e["element"]) for e in records(done, self.CONV)], [(1, pid, PATH) for pid in owners])
                    fallen = [next(p.pokemon_id for p in state.players[1].in_play() if p.card == e["pokemon"]) for e in log if e["kind"] == "knock_out"]
                    self.assertEqual(sorted(fallen), sorted(pid for pid, s in zip(owners, sides, strict=True) if s is TL))
                    if fallen:
                        self.assertLess(max(i for i, e in enumerate(log) if e["kind"] == "focus_band"), min(i for i, e in enumerate(log) if e["kind"] == "knock_out"))
                    for pid, side in zip(owners, sides, strict=True):
                        if side is HD:
                            kept = done.find_pokemon(pid)[1]
                            self.assertEqual((kept.damage, E.attached_tools(done, kept)), (E.max_hp(done, kept) - 10, ()))
                    self.audited(done)

    def test_exp_all_is_asked_after_every_coin(self):
        for first, second in itertools.product((HD, TL), repeat=2):
            with self.subTest(first=first, second=second):
                state = with_exp(tr(147), first, second)
                asked = apply_command(state, STORM)
                self.assertEqual(sum(e["kind"] == "focus_band" for e in asked.log), 2)
                self.audited(asked)
                if first is HD:
                    self.assertFalse(any(e["kind"].startswith("exp_all") for e in asked.log))
                    self.assertNotEqual(asked.decision and asked.decision.kind, EXP_ALL_ENERGY)
                    continue
                self.assertEqual((asked.decision.kind, asked.decision.player, asked.decision.options), (EXP_ALL_ENERGY, 1, tuple(state.players[1].active.energy)))
                holder = asked.players[1].bench[1].pokemon_id
                for choice in ((), asked.decision.options[:1]):
                    done = apply_command(asked, ResolveDecision(1, asked.decision.id, choice))
                    self.assertEqual(tuple(done.find_pokemon(holder)[1].energy), choice)
                    self.assertEqual((sum(e["kind"] == "knock_out" for e in done.log), sum(e["kind"] == "focus_band" for e in done.log)), (1 + (second is TL), 2))
                    self.audited(done)

    def test_other_scenes_still_stop(self):
        """［こんじょう］が並ぶ場面、控えのハチマキ 1 つと、ハチマキのない対戦ポケモンの学習装置。"""
        machamp = {**T138.mon(MACHAMP, 0), "damage": T138.POOL.get(MACHAMP).hp - 10}
        exp = {"card": H.CHANSEY, "trainers": [T81.tool(EXP)]}
        for name, options in (("guts", {"bench": [rattata(), rattata(), machamp]}), ("exp_all_of_another", {"active": rattata(None, (W,)), "bench": [rattata(), exp]})):
            with self.subTest(name=name), self.assertRaises(UnsupportedError) as raised:
                apply_command(board(tr(147), HD, HD, **options), STORM)
            self.assertEqual(raised.exception.code, G40)

    def test_one_band_or_none_is_unchanged(self):
        for name, options in (("one", {"bench": [rattata(), H.CHANSEY]}), ("none", {"bench": [rattata(None), rattata(None), H.CHANSEY]}), ("not_knocked", {"bench": [rattata(damage=0), rattata(), H.CHANSEY]})):
            for side in (HD, TL):
                with self.subTest(name=name, side=side):
                    logs = [[dict(e) for e in apply_command(board(tr(n), side, **options), STORM).log] for n in (146, 147)]
                    self.assertEqual(*logs)

    def test_earlier_scene_is_the_same(self):
        for side, holders in itertools.product((HD, TL), (1, 2)):
            with self.subTest(side=side, holders=holders):
                done = [apply_command(T58.board(tr(n), side, holders=holders), UseAttack(0, 1)) for n in (146, 147)]
                self.assertEqual(*([{k: v for k, v in e.items() if k != "convention"} for e in s.log] for s in done))
                self.assertEqual((len(records(done[1], self.CONV)), s2a_problems(done[1])), (1, []))

    def game(self, first, second):
        """正式な対戦開始からの局: 「あらしをよぶ」を 2 回使い、2 回目に、ハチマキをつけた控えの 2 匹が残りHPをなくす。"""
        g = Game((deck({MAGIKARP: 4, GYARADOS: 4, W: 30}), deck({H.CHANSEY: 4, H.RATTATA: 4, BAND: 4})),
                 ((MAGIKARP, GYARADOS, W), (H.CHANSEY, H.RATTATA, H.RATTATA, BAND, BAND)), conventions="CS-KYUURA-PLAY-TR147@1")
        g.place(0, MAGIKARP).place(1, H.CHANSEY, (H.RATTATA, H.RATTATA)).start().attach(0, W).end()
        for pokemon in [p.pokemon_id for p in g.state.players[1].bench]:
            g.trainer(1, BAND).answer((pokemon,))
        g.end().evolve(0, GYARADOS)
        g.state = H.with_coin_results(g.state, HD, HD)
        g.do(STORM).end()
        g.state = H.with_coin_results(g.state, HD, HD, first, second)
        return g.do(STORM).answer_all().end().state

    def test_log_audit_from_the_start(self):
        for sides in itertools.product((HD, TL), repeat=2):
            with self.subTest(sides=sides):
                done = self.game(*sides)
                self.assertEqual(len(records(done, self.CONV)), 2)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(147), HD, TL), STORM)
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=0)), ("pokemon", lambda log: log[at(log)].update(pokemon_id=99)), ("element", lambda log: log[at(log)].update(element="other")),
                              ("no_element", lambda log: log[at(log)].pop("element")), ("no_coin", lambda log: log.pop(at(log) + 1)), ("no_record", lambda log: log.pop(at(log))),
                              ("side", lambda log: log[at(log) + 1].update(result="tails" if log[at(log) + 1]["result"] == "heads" else "heads")), ("no_attack", lambda log: log.pop(position(log, kind="attack"))),
                              ("not_fallen", lambda log: log.pop(position(log, kind="knock_out")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
