"""v0.471（docs/play-convention-tr143-v0.471.md）: アンノーンの［DARK df］などが 2 匹以上ではたらきうるとき、1 つだけはたらく（DF1）プレイ用の続行規約
PC-SELF-EXCLUDING-DAMAGE-POWERS-ONE-WORKS@1（開発用の集合 CS-KYUURA-PLAY-TR143@1。v0.272 の規約と入れかえ）。

利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.470.md の V2 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests import test_play_convention_tr25_v0_272 as T25
from tests import test_unown_idfnj_powers_v0_97 as S97
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

DF1, W, HD, TL = S97.DF1, H.WATER, H.CoinSide.HEADS, H.CoinSide.TAILS
UI, UD, UN, UM = S97.UI, S97.UD, S97.UN, "neo2-027"
mon, umbreon = S97.mon, S97.umbreon
DARK = H.DARKNESS_ENERGY_NEO1
SKARMORY, SNEASEL, TYRANITAR = "NIP1X-005", "PF3-003", "neo2-042"  # エアームド（0: つつく）・ニューラ（1: でんこうせっか。「おもて」で 30）・バンギラス（0: たたきつける・1: なぎたおす）


def attacker(kind):
    return {UD: umbreon(), UN: mon(H.RATTATA, (W,)), UM: mon(SKARMORY, (W, W, W))}[kind]


def board(key, me, opponent=None, theirs=(), mine=(), sides=()):
    state = S97.board(me, bench=mine, opponent=mon(H.CHANSEY) if opponent is None else opponent, opponent_bench=theirs)
    return under(H.with_coin_results(state, *sides) if sides else state, key)


def tyranitar(key, *sides, mine=(UD, UD)):
    """バンギラスの「なぎたおす」。自分の控えにアンノーンD が 2 匹（対戦で出た場面）。"""
    me = {"card": TYRANITAR, "energy": [DARK, DARK, W, W], "evolved_from": ["neo2-034", "neo2-036"], "played_turn": 1}
    return board(key, me, mine=tuple(mon(c) for c in mine), sides=sides)


class OneWorksTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 143, "0.471.0", "PC-SELF-EXCLUDING-DAMAGE-POWERS-ONE-WORKS", (DF1,), "PC-SELF-EXCLUDING-POWER-ONE-WORKS"
    PATHS = ("dark_pulse", "damage_modifier")
    DOC, SHEET, CARDS = "play-convention-tr143-v0.471", "play-stop-decision-sheet-v0.470.md", (UD, UN, UM, TYRANITAR)

    def stops(self):
        found = [(kind, lambda key, kind=kind: board(key, attacker(kind), mon(kind), (mon(kind),)), UseAttack(0, 0), DF1) for kind in (UD, UN, UM)]
        return found + [("own_bench", lambda key: tyranitar(key, HD, HD, HD), UseAttack(0, 1), DF1)]

    def test_the_damage_is_reduced_once(self):
        for kind in (UD, UN, UM):
            plain = board(tr(143), attacker(kind), mon(UI))
            printed = apply_command(plain, UseAttack(0, 0)).players[1].active.damage
            for name, opponent, theirs in (("self", mon(kind), (mon(kind),)), ("other", mon(UI), (mon(kind), mon(kind))), ("three", mon(kind), (mon(kind), mon(kind)))):
                with self.subTest(kind=kind, name=name):
                    state = board(tr(143), attacker(kind), opponent, theirs)
                    done = apply_command(state, UseAttack(0, 0))
                    self.assertEqual(done.players[1].active.damage, max(0, printed - 30))
                    candidates = [p.pokemon_id for p in state.players[1].in_play() if state.cards[p.card].card_id == kind]
                    (record,) = records(done, self.CONV)
                    self.assertEqual((record["player"], record["target"], record["element"], sorted(record["pokemon_ids"])), (0, state.players[1].active.pokemon_id, "damage_modifier", sorted(candidates)))
                    self.assertIn(record["pokemon_id"], candidates)
                    self.audited(done)

    def test_more_damage_than_the_reduction(self):
        """「-30」のあとにダメージが残る場面。バンギラスの「たたきつける」（「おもて」2 枚）は、控えのアンノーンが 1 匹でも 3 匹でも同じダメージ。"""
        me = {"card": TYRANITAR, "energy": [W] * 4 + [DARK] * 4, "evolved_from": ["neo2-034", "neo2-036"], "played_turn": 1}
        results = []
        for bench in ((mon(UD),), (mon(UD), mon(UD)), (mon(UD), mon(UD), mon(UD))):
            done = apply_command(board(tr(143), me, mon(UI), bench, sides=(HD, HD)), UseAttack(0, 0))
            results.append([e["amount"] for e in done.log if e["kind"] == "damage"])
            self.assertEqual(len(records(done, self.CONV)), len(bench) > 1)
            self.audited(done)
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[1], results[2])
        self.assertGreater(results[0][0], 0)

    def test_own_bench(self):
        """対戦で出た場面。「おもて」のアンノーンD だけがダメージの対象で、どちらも 0。「うら」なら記録もない。"""
        for sides, count in (((HD, HD), 2), ((HD, TL), 1), ((TL, TL), 0)):
            with self.subTest(sides=sides):
                state = tyranitar(tr(143), *sides)
                done = apply_command(state, UseAttack(0, 1))
                self.assertEqual([p.damage for p in done.players[0].bench], [0, 0])
                self.assertEqual(len(records(done, self.CONV)), count)
                self.audited(done)

    def test_which_one_matters_still_stops(self):
        """どれがはたらくかで結果が変わる場面: 受けるポケモン自身の効果だけを除くワザ（ヤミカラスの「だましうち」）を、力を持つアンノーンD が受ける。"""
        for bench, blocked in (((mon(UI), mon(UD), mon(UD)), 2),):
            state = board(tr(143), mon(S97.MURKROW, (S97.DK, W)), mon(H.RATTATA), bench)
            choosing = apply_command(state, UseAttack(0, 1))
            ui, *uds = [p.pokemon_id for p in state.players[1].bench]
            self.assertEqual((set(choosing.decision.context_value("unresolved_choices")), choosing.decision.context_value("unresolved_code")), (set(uds), DF1))
            done = apply_command(choosing, ResolveDecision(0, choosing.decision.id, (ui,)))  # 力を持たないアンノーンは、どちらがはたらいても 0
            self.assertEqual((done.players[1].bench[0].damage, len(records(done, self.CONV))), (0, 1))
            self.audited(done)
            with self.assertRaises(UnsupportedError) as caught:
                apply_command(choosing, ResolveDecision(0, choosing.decision.id, (uds[0],)))
            self.assertEqual(caught.exception.code, DF1)

    def test_other_cases_are_unchanged(self):
        cases = {"one": (attacker(UD), mon(UI), (mon(UD),)), "other_type": (attacker(UN), mon(UD), (mon(UD),)), "other_pokemon": (attacker(UD), mon(H.RATTATA), (mon(UD), mon(UD))),
                 "each_side": (attacker(UD), mon(UD), ()), "zero_either_way": (attacker(UN), mon(UI, trainers=[(H.DEFENDER, S97.TURN)]), (mon(UN), mon(UN)))}
        for name, (me, opponent, theirs) in cases.items():
            with self.subTest(name=name):
                mine = (mon(UD),) if name == "each_side" else ()
                done = [apply_command(board(tr(n), me, opponent, theirs, mine), UseAttack(0, 0)) for n in (142, 143)]
                strip = lambda log: [{k: v for k, v in e.items() if k not in ("steps", "modifiers")} for e in log]
                self.assertEqual(strip(done[0].log), strip(done[1].log))
                self.assertEqual(records(done[1], self.CONV), [])
                self.audited(done[1])

    def test_dark_pulse_is_the_same(self):
        for count in (2, 3):
            for sides, damage in T25.COINS:
                with self.subTest(count=count, sides=sides):
                    done = [T25.declare(T25.holders(tr(n), count), T25.KICK, *sides) for n in (142, 143)]
                    self.assertEqual(*[[{k: v for k, v in e.items() if k != "convention"} for e in state.log] for state in done])
                    self.assertEqual(done[1].players[1].active.damage, damage)
                    self.audited(done[1])

    def game(self):
        """正式な対戦開始からの局: ニューラのワザを、控えに 1 匹、バトル場に 1 匹のアンノーンD が受ける。"""
        g = Game((deck({SNEASEL: 4, DARK: 4}), deck({UD: 4})), ((SNEASEL, W, W), (UD, UD)), conventions="CS-KYUURA-PLAY-TR143@1")
        g.place(0, SNEASEL).place(1, UD, (UD,)).start().attach(0).end(2).attach(0).end(2).attach(0)
        g.state = H.with_coin_results(g.state, HD, HD, HD, HD, HD)
        return g.do(UseAttack(0, 1)).state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertGreaterEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = self.game()
        at = lambda log: position(log, convention=self.CONV)
        edit = lambda **fields: lambda log: log[at(log)].update(fields)
        for label, change in (("player", edit(player=1)), ("one", edit(pokemon_ids=(2,))), ("stranger", edit(pokemon_id=99)), ("target", edit(target=99)), ("element", edit(element="dark_pulse")),
                              ("no_damage", lambda log: log.pop(position(log, kind="damage")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))
        for label, change in (("no_record", lambda log: log.pop(at(log))), ("candidates", edit(pokemon_ids=(98, 99)))):
            with self.subTest(label=label):
                self.assertTrue(log_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
