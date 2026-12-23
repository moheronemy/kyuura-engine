"""v0.418（docs/play-convention-tr112-v0.418.md）: バトル場をはなれて「きょだいか」の効果が消え、最大HP がのっているダメージ以下に下がったポケモンを、すぐあとに「きぜつ」させる（MH1）プレイ用の
続行規約 PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT@1（開発用の集合 CS-KYUURA-PLAY-TR112@1。v0.407 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.417.md の O1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest
from dataclasses import replace

from kyuura_engine import AttachEnergy, EndTurn, PlayTrainer, ResolveDecision, Retreat, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from kyuura_engine.effects import max_hp
from kyuura_engine.state import CONFUSED, Phase
from tests import helpers as H
from tests import test_play_convention_tr61_v0_352 as T61
from tests import test_play_convention_tr106_v0_407 as T106
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

MH1, DITTO, HD, TL = "UNRESOLVED_MAX_HP_DROP", H.KOGAS_DITTO, H.CoinSide.HEADS, H.CoinSide.TAILS
SWITCH, GUST, WARP = H.SWITCH, H.GUST, H.WARP_POINT
SPIKER, TRAP = {"card": H.FORRETRESS_NEO2, "evolved_from": H.PINECO_NEO4}, {"card": H.DARK_DUGTRIO, "evolved_from": "PMCG4-038"}
VICTREEBEL = {"card": H.ERIKAS_VICTREEBEL, "evolved_from": [H.ERIKAS_BELLSPROUT, H.ERIKAS_WEEPINBELL]}
LIGHTNING_BURST = "neo3-029"  # ライコウ［いなびかり］
knocked, finish = T61.knocked, T61.finish


def grown(key, damage=60, me=0, hands=((), ()), other=H.CHANSEY, both=False, bench=H.RATTATA, bench_damage=0, other_bench=(H.RATTATA,)):
    """プレイヤー 0 のキョウのメタモンが「きょだいか」（おもて）を使い、番を進めてプレイヤー ``me`` の番にした盤面（最大HP 80。ダメージ ``damage``）。``both`` なら相手も同じ。"""
    ditto = {"card": DITTO, "energy": [H.WATER, H.WATER]}
    state = under(H.build_test_state([{"active": ditto, "bench": [bench], "hand": list(hands[0]), "deck": [H.WATER] * 10},
                                      {"active": ditto if both else other, "bench": list(other_bench), "hand": list(hands[1]), "deck": [H.WATER] * 10}], turn_number=7), key)
    state = apply_command(H.with_coin_results(state, HD), UseAttack(0, 0))
    state = apply_command(H.with_coin_results(state, HD), UseAttack(1, 0)) if both else apply_command(state, EndTurn(1))
    if me == 1:
        state = apply_command(state, EndTurn(0))
    state.players[0].active.damage = damage
    state.players[0].bench[0].damage = bench_damage
    if both:
        state.players[1].active.damage = damage
    return state


def retreat(state):
    p = state.players[0]
    return Retreat(0, tuple(p.active.energy[:1]), p.bench[0].card)


def play(state, card, player=0):
    return PlayTrainer(player, H.uids(state, player, "hand", card)[0])


def lure(key, damage=60):
    """エリカのウツボットの［かおりのわな］（おもて）を使う相手の番。"""
    return H.with_coin_results(grown(key, damage, me=1, other=VICTREEBEL), HD)


class LeftActiveKnockoutTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 112, "0.418.0", "PC-LEFT-ACTIVE-MAX-HP-KNOCKOUT", (MH1,), T106.StadiumReplacedTest.CONV
    PATHS = ("stadium_replaced", "left_active")
    DOC, SHEET, CARDS = "play-convention-tr112-v0.418", "play-stop-decision-sheet-v0.417.md", (DITTO, SWITCH, GUST, WARP)

    def boards(self):
        return {"retreat": (grown, retreat), "switch": (lambda k: grown(k, hands=((SWITCH,), ())), lambda s: play(s, SWITCH)),
                "gust": (lambda k: grown(k, me=1, hands=((), (GUST,))), lambda s: play(s, GUST, 1)),
                "lure": (lure, lambda s: UsePokemonPower(1, s.players[1].active.pokemon_id, 0))}

    def stops(self):
        return [(name, build, command(build(tr(112))), MH1) for name, (build, command) in self.boards().items()]

    def test_each_way_of_leaving(self):
        for name, (build, command) in self.boards().items():
            with self.subTest(name=name):
                state = build(tr(112))
                user, ditto = state.current_player, state.players[0].active
                self.assertEqual((ditto.damage, max_hp(state, ditto)), (60, 80))
                done = apply_command(state, command(state))
                while done.decision is not None and done.decision.kind == "select_pokemon":
                    self.audited(done)
                    done = apply_command(done, ResolveDecision(done.decision.player, done.decision.id, done.decision.options[:1]))
                self.assertEqual(knocked(done), [(0, DITTO, {"retreat": "retreat", "lure": "power"}.get(name, "trainer"), False)])
                (record,) = records(done, self.CONV)
                self.assertEqual((record["player"], record["pokemon_id"], record["target_owner"], record["element"]), (user, ditto.pokemon_id, 0, "left_active"))
                self.assertNotIn("card", record)
                self.assertEqual((done.decision.kind, done.decision.player), ("take_prize", 1))
                self.audited(done)
                after = finish(done)
                self.assertEqual((after.phase, after.current_player, len(after.players[1].prizes), after.cards[after.players[0].active.card].card_id), (Phase.MAIN, user, 5, H.RATTATA))
                self.assertEqual(after.players[0].bench, [])
                self.audited(after)

    def test_warp_point_with_both(self):
        """2 つの入れ替えが終わってから、同時にきぜつする。あいだの決定を待つあいだは、控えに残っている。"""
        state = grown(tr(112), both=True, hands=((WARP,), ()))
        ids = [p.active.pokemon_id for p in state.players]
        state = apply_command(state, play(state, WARP))
        first = apply_command(state, ResolveDecision(state.decision.player, state.decision.id, state.decision.options[:1]))
        self.assertEqual((first.decision.kind, knocked(first), len(records(first, self.CONV))), ("select_pokemon", [], 1))
        self.audited(first)
        done = apply_command(first, ResolveDecision(first.decision.player, first.decision.id, first.decision.options[:1]))
        self.assertEqual(sorted(k[:3] for k in knocked(done)), [(0, DITTO, "trainer"), (1, DITTO, "trainer")])
        self.assertEqual(sorted(r["pokemon_id"] for r in records(done, self.CONV)), sorted(ids))
        self.audited(done)
        after = finish(done)
        self.assertEqual((after.phase, after.current_player, [len(p.prizes) for p in after.players]), (Phase.MAIN, 0, [5, 5]))
        self.audited(after)

    def test_last_prize(self):
        state = grown(tr(112))
        p = state.players[1]
        p.discard += p.prizes[1:]
        p.prizes = p.prizes[:1]
        won = finish(apply_command(state, retreat(state)))
        self.assertEqual((won.phase, won.result.winner), (Phase.GAME_OVER, 1))

    def test_confused_retreat(self):
        """こんらんのコインが「うら」なら、はなれないので、きぜつも記録もない。「おもて」なら同じ。"""
        for side, count in ((TL, 0), (HD, 1)):
            with self.subTest(side=side):
                state = grown(tr(112))
                state.players[0].active.conditions = replace(state.players[0].active.conditions, exclusive=CONFUSED)
                done = apply_command(H.with_coin_results(state, side), retreat(state))
                self.assertEqual((len(knocked(done)), len(records(done, self.CONV))), (count, count))

    def test_reactions(self):
        """出たポケモンが［まきびし］できぜつしなければ続け、きぜつするなら止める。［おとしあな］も止める。"""
        state = grown(tr(112), other=SPIKER)
        done = apply_command(state, retreat(state))
        self.assertEqual(([k[1] for k in knocked(done)], done.players[0].active.damage), ([DITTO], 10))
        self.audited(done)
        for name, other, damage in (("spikes", SPIKER, 20), ("trap", TRAP, 0)):
            with self.subTest(name=name):
                state = grown(tr(112), other=other, bench_damage=damage)
                with self.assertRaises(UnsupportedError) as caught:
                    apply_command(state, retreat(state))
                self.assertEqual(caught.exception.code, MH1)

    def test_other_cases_are_unchanged(self):
        """ダメージが小さい・ワザで控えにもどる場面は、TR111 と同じログ。"""
        for name, (build, command) in self.boards().items():
            with self.subTest(name=name):
                logs = []
                for n in (111, 112):
                    state = build(tr(n))
                    state.players[0].active.damage = 30
                    done = finish(apply_command(state, command(state)))
                    self.assertEqual(knocked(done), [])
                    logs.append([dict(e) for e in done.log])
                self.assertEqual(*logs)

    def test_an_attack_is_processed_as_before(self):
        """ワザで控えにもどる場面（マチスのオニスズメの「ふきとばし」）は、前から、ワザのあとのきぜつの判定で処理する。TR111 と同じログで、規約の記録はない。"""
        logs = []
        for n in (111, 112):
            state = grown(tr(n), me=1, other={"card": H.LT_SURGES_SPEAROW, "energy": [H.WATER]})
            done = finish(apply_command(state, UseAttack(1, 0)))
            self.assertEqual(([k[1] for k in knocked(done)], records(done, self.CONV)), ([DITTO], []))
            logs.append([dict(e) for e in done.log])
        self.assertEqual(*logs)

    def test_a_reaction_still_stops(self):
        """［いなびかり］（エネルギーをつけたときの反応）の入れ替えは止まる（v0.417 までは、停止コードではなく状態の確かめのエラーだった）。"""
        for n in (111, 112):
            state = grown(tr(n), me=1, other=LIGHTNING_BURST, hands=((), (H.LIGHTNING,)))
            energy = H.uids(state, 1, "hand", H.LIGHTNING)[0]
            with self.assertRaises(UnsupportedError) as caught:
                apply_command(state, AttachEnergy(1, energy, state.players[1].active.card))
            self.assertEqual(caught.exception.code, MH1)

    def test_earlier_path_is_the_same(self):
        logs = []
        for n in (111, 112):
            state = T106.ready(tr(n), theirs=50)
            done = apply_command(state, T106.play(state))
            self.assertEqual(s2a_problems(done), [])
            logs.append([{k: v for k, v in e.items() if k != "convention"} for e in done.log])
        self.assertEqual(*logs)
        self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 2)

    def game(self):
        """正式な対戦開始からの局: 「きょだいか」のあとに 60 ダメージを受けたキョウのメタモンが「にげる」。"""
        g = Game((deck({DITTO: 4, H.RATTATA: 4}), deck({H.RATTATA: 4, H.CHANSEY: 4})), ((DITTO, H.RATTATA, H.WATER), (H.RATTATA,)), conventions="CS-KYUURA-PLAY-TR112@1")
        g.place(0, DITTO, (H.RATTATA,)).place(1, H.RATTATA).start().attach(0)
        while not g.active(0).persistent_effects:
            g.do(UseAttack(0, 0)).end()
        if not g.active(1).energy:
            g.end().attach(1).end()
        while g.active(0).damage < 40:
            g.end().do(UseAttack(1, 0))
        return g.do(retreat(g.state)).answer_all().end().state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual(([k[:3] for k in knocked(done)], len(records(done, self.CONV))), ([(0, DITTO, "retreat")], 1))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        def run(name):
            build, command = self.boards()[name]
            state = build(tr(112))
            return finish(apply_command(state, command(state)))
        edit = lambda **fields: lambda log: log[position(log, convention=self.CONV)].update(fields)
        for name in ("retreat", "gust", "lure"):
            done = run(name)
            self.assertEqual(s2a_problems(done), [])
            for label, change in (("player", edit(player=1 - done.current_player)), ("owner", edit(target_owner=1)), ("pokemon", edit(pokemon_id=9999)), ("element", edit(element="retreat")),
                                  ("card", edit(card=1)), ("not_knocked", lambda log: log.pop(position(log, kind="knock_out"))), ("timing", lambda log: log[position(log, kind="knock_out")].update(timing="entry")),
                                  ("effect_kept", lambda log: log.pop(position(log, kind="persistent_effect_removed", persistent_effect="max_hp_set"))),
                                  ("not_moved", lambda log: log.pop(position(log, kind="retreat" if name == "retreat" else "switch"))),
                                  ("twice", lambda log: log.insert(position(log, convention=self.CONV), dict(log[position(log, convention=self.CONV)])))):
                with self.subTest(name=name, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
