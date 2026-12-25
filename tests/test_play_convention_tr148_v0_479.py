"""v0.479（docs/play-convention-tr148-v0.479.md）: 「サイコデュープ」などで「ゆびをふる」を選んだら、自分のワザとして使い、相手のワザを 1 つ選ぶ（HC9）プレイ用の続行規約
PC-COPIED-ATTACK-CHOOSES-COPYING@1（開発用の集合 CS-KYUURA-PLAY-TR148@1。v0.454 の規約と入れかえ）。

利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.476.md の Y3 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine.decisions import SELECT_ATTACK
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests import test_play_convention_tr91_v0_385 as T91
from tests import test_play_convention_tr95_v0_391 as T95
from tests import test_play_convention_tr137_v0_454 as T137
from tests import test_play_convention_tr138_v0_461 as T138
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, snap, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

HC9, W, P, HD, TL = T137.HC9, H.WATER, H.PSYCHIC, H.CoinSide.HEADS, H.CoinSide.TAILS
CLEFABLE, CLEFAIRY, TOGEPI, TOGETIC, MEW, PSYDUCK = "PMCG2-044", "PMCG1-067", "PR1-065", "neo1-071", "PR1-021", "PMCG5-021"
FREE = {CLEFABLE: 0, CLEFAIRY: 1, TOGEPI: 1, TOGETIC: 0, PSYDUCK: 0}  # 必要なエネルギーを問わない写すワザの位置
COPIERS = {**FREE, MEW: 1}
COINS = {CLEFABLE: 0, CLEFAIRY: 0, TOGEPI: 1, TOGETIC: 1, PSYDUCK: 3, MEW: 0}  # 写すまでのコイン（すべて「おもて」のとき写す）
PATH = "copying_attack_chosen"


def mon(card, count=6):
    return {**T138.mon(card, 0), "energy": [P] * count}


def board(key, user, *sides, active=H.RATTATA, bench=(CLEFABLE,), energy=6):
    state = H.build_test_state([{"active": mon(user, energy), "bench": [H.CHANSEY], "deck": [W] * 9}, {"active": mon(active, 0) if active in COPIERS else T138.mon(active, 0),
                               "bench": [mon(card, 0) if card in COPIERS else card for card in bench], "deck": [W] * 9}], turn_number=7)
    return under(H.with_coin_results(state, *sides) if sides else state, key)


def choose(state, key):
    """写すワザを選ぶ決定で、ワザ ``key``（(カードの版, 位置)）を選ぶ。"""
    d = state.decision
    keys = d.context_value("copy_attacks")
    option = next(o for o in d.options if (tuple(keys[o]) if keys else (d.context_value("copy_from"), o)) == key)
    return apply_command(state, ResolveDecision(d.player, d.id, (option,)))


def mew(key):
    """対戦で止まった形: ミュウのエネルギーは 2 枚で、払えるワザは控えのピクシーの「ゆびをふる」だけ。"""
    return board(key, MEW, active="PMCG5-032", bench=(CLEFABLE,), energy=2)


class CopyingChosenTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 148, "0.479.0", "PC-COPIED-ATTACK-CHOOSES-COPYING", (HC9,), T137.PsychicPowerRepeatTest.CONV
    PATHS = (*T137.PsychicPowerRepeatTest.PATHS, PATH)
    DOC, SHEET, CARDS = "play-convention-tr148-v0.479", "play-stop-decision-sheet-v0.476.md", tuple(COPIERS)

    def stops(self):
        return [("mew", mew, UseAttack(0, 1), HC9), ("metronome", lambda key: board(key, CLEFABLE, *(HD,) * 3, active=PSYDUCK), UseAttack(0, 0), HC9)]

    def test_every_pair(self):
        """6 つの写すワザで 5 つの写すワザを選ぶ。2 段めは、写したワザのコインと範囲。2 段めの写すワザは、選ぶと止まる（「ちょうのうりょく」どうしは v0.454 のくり返し）。"""
        for user, index in COPIERS.items():
            for chosen, at in FREE.items():
                if user == chosen == PSYDUCK:
                    continue
                with self.subTest(user=user, chosen=chosen):
                    state = board(tr(148), user, *(HD,) * (COINS[user] + COINS[chosen]), active=chosen, bench=(H.RATTATA,))
                    asked = apply_command(state, UseAttack(0, index))
                    self.audited(asked)
                    again = choose(asked, (chosen, at))
                    self.assertEqual((again.decision.kind, again.decision.player), (SELECT_ATTACK, 0))
                    self.audited(again)
                    (record,) = records(again, self.CONV)
                    self.assertEqual((record["player"], record["source"], record["copied"], record["element"]), (0, f"{user}#{index}", f"{chosen}#{at}", PATH))
                    self.assertEqual(sum(e["kind"] == "coin_flip" for e in again.log[len(state.log):]), COINS[user] + COINS[chosen])
                    if chosen == PSYDUCK:
                        self.assertIsNone(again.decision.context_value("unresolved_choices"))
                        continue
                    self.assertEqual(len(again.decision.context_value("unresolved_choices")), 1)
                    with self.assertRaises(UnsupportedError) as raised:
                        choose(again, (chosen, at))
                    self.assertEqual(raised.exception.code, HC9)
                    other = next((chosen, i) for i in range(2) if i != at)
                    done = choose(again, other)
                    self.assertEqual([e["copied"] for e in done.log if e["kind"] == "copy_attack"], [f"{chosen}#{at}", f"{chosen}#{other[1]}"])
                    self.audited(done)

    def test_mew_uses_an_attack_it_cannot_pay_for(self):
        """「ゆびをふる」を通すと、2 段めのワザに必要なエネルギーは要らない。"""
        golduck = "PMCG5-032"
        asked = apply_command(mew(tr(148)), UseAttack(0, 1))
        self.assertEqual(len(asked.decision.options), 1)
        again = choose(asked, (CLEFABLE, 0))
        self.assertEqual(again.decision.options, tuple(range(len(again.definitions[golduck].attacks))))
        self.audited(again)

    def test_tails_and_the_ranges(self):
        for chosen in (TOGEPI, TOGETIC):
            state = board(tr(148), MEW, TL, active=H.RATTATA, bench=(chosen,))
            done = choose(apply_command(state, UseAttack(0, 1)), (chosen, FREE[chosen]))
            self.assertEqual((done.decision, done.current_player, done.players[1].active.damage), (None, 1, 0))
            self.audited(done)
        # 「おおきくゆびをふる」は相手の場のポケモン、「ゆびをふる」は相手の対戦ポケモンのワザから選ぶ
        wide = choose(apply_command(board(tr(148), MEW, HD, bench=(TOGETIC,)), UseAttack(0, 1)), (TOGETIC, 0))
        self.assertEqual({k[0] for k in wide.decision.context_value("copy_attacks")}, {H.RATTATA, TOGETIC})
        narrow = choose(apply_command(board(tr(148), MEW, active=H.CHARMANDER), UseAttack(0, 1)), (CLEFABLE, 0))
        self.assertEqual(narrow.decision.context_value("copy_from"), H.CHARMANDER)
        hit = choose(narrow, (H.CHARMANDER, 0))
        self.assertEqual(hit.players[1].active.damage, T138.POOL.get(H.CHARMANDER).attacks[0].damage)
        self.audited(hit)

    def test_psychic_power_is_repeated_at_the_second_step(self):
        state = board(tr(148), CLEFABLE, *(HD,) * 3, HD, HD, TL, active=PSYDUCK)
        asked = choose(apply_command(state, UseAttack(0, 0)), (PSYDUCK, 0))
        done = choose(asked, (PSYDUCK, 0))
        self.assertEqual((done.players[1].active.damage, done.decision), (20, None))
        self.assertEqual([r.get("element") for r in records(done, self.CONV)], [PATH, None])
        self.audited(done)

    def test_psycho_duplicate_and_the_strict_choice_still_stop(self):
        asked = apply_command(board(tr(148), CLEFABLE, active=MEW), UseAttack(0, 0))
        with self.assertRaises(UnsupportedError) as raised:
            choose(asked, (MEW, 1))
        self.assertEqual(raised.exception.code, HC9)
        asked = apply_command(board(tr(147), CLEFABLE, active=CLEFAIRY), UseAttack(0, 0))
        with self.assertRaises(UnsupportedError) as raised:
            choose(asked, (CLEFAIRY, 1))
        self.assertEqual(raised.exception.code, HC9)

    def test_every_preflight_mode_agrees(self):
        results = set()
        for mode in PREFLIGHT_MODES:
            state = H.apply_kernel(mew(tr(148)), UseAttack(0, 1), preflight=mode)
            while state.decision is not None:
                state = H.apply_kernel(state, ResolveDecision(state.decision.player, state.decision.id, state.decision.options[:1]), preflight=mode)
            results.add(repr(snap(state)))
        self.assertEqual(len(results), 1)

    def test_without_copying_attacks_is_unchanged(self):
        for user, index in COPIERS.items():
            logs = [[dict(e) for e in T137.finish(apply_command(board(tr(n), user, *(HD,) * COINS[user], bench=(H.CHANSEY,)), UseAttack(0, index))).log] for n in (147, 148)]
            self.assertEqual(*logs)
            self.assertIn("copy_attack", [e["kind"] for e in logs[1]])

    def test_earlier_sites_are_the_same(self):
        plain = lambda state: [{k: v for k, v in e.items() if k != "convention"} for e in state.log]
        self.assertEqual(*(plain(T95.use(T95.board(tr(n), (T95.R, T95.W, T95.L)))) for n in (147, 148)))
        done = [T137.finish(apply_command(T137.board(tr(n), *T137.ALL, *T137.ENDS[2]), T137.POWER)) for n in (147, 148)]
        self.assertEqual(*map(plain, done))
        self.assertEqual((len(records(done[1], self.CONV)), s2a_problems(done[1])), (1, []))

    def game(self):
        """正式な対戦開始からの局: ピッピが、相手のピッピの「ゆびをふる」を選び、「うたう」を使う。"""
        g = Game((deck({CLEFAIRY: 4, W: 30}), deck({CLEFAIRY: 4})), ((CLEFAIRY, W, W, W), (CLEFAIRY,)), conventions="CS-KYUURA-PLAY-TR148@1")
        g.place(0, CLEFAIRY).place(1, CLEFAIRY).start().attach(0, W).end().end().attach(0, W).end().end().attach(0, W)
        g.do(UseAttack(0, 1))
        g.state = choose(choose(g.state, (CLEFAIRY, 1)), (CLEFAIRY, 0))
        return g.answer_all().end().state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = choose(choose(apply_command(board(tr(148), MEW), UseAttack(0, 1)), (CLEFABLE, 0)), (H.RATTATA, 0))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        edit = lambda **fields: lambda log: log[at(log)].update(fields)
        for label, change in (("player", edit(player=1)), ("source", edit(source=f"{H.RATTATA}#0")), ("copied", edit(copied=f"{H.RATTATA}#0")), ("pokemon", edit(pokemon_id=99)), ("element", edit(element="other")),
                              ("no_element", lambda log: log[at(log)].pop("element")), ("no_record", lambda log: log.pop(at(log))), ("no_copy", lambda log: log.pop(at(log) - 1)),
                              ("third_step", lambda log: log[at(log) + 1].update(copied=f"{CLEFABLE}#0"))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
