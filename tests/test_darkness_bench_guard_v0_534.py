"""v0.534（docs/darkness-bench-guard-v0.534.md）: ポケモンチェックの悪エネルギーのダメージを控えのポケモンが受けるとき、控えのタケシのサイドンの［ベンチガード］を使うかを聞く（エンジンの未対応の直し。
どの規約集合でも同じ動作）。"""

from __future__ import annotations

import unittest
from dataclasses import replace

from kyuura_engine import AttachEnergy, EndTurn, EvolvePokemon, Phase, UnsupportedError, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from kyuura_engine.decisions import BENCH_GUARD
from kyuura_engine.legal_actions import ActionHost
from kyuura_engine.state import MARKER_CHAR
from tests import helpers as H
from tests import test_bench_guard_entry_v0_371 as T371
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import snap, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

W, DK, DC = H.WATER, H.DARKNESS_ENERGY_NEO1, "NIP2X-010"
RHYDON, pick, damages, since = T371.RHYDON, T371.pick, T371.damages, T371.since
KABUTO = {"card": H.KABUTO, "evolved_from": H.MYSTERIOUS_FOSSIL, "played_turn": 1, "evolved_turn": 3}
THEIR_RHYDON = {**RHYDON, "evolved_turn": 4}
SIDE = {"deck": [W] * 12, "prizes": [W] * 3}


def dark(card=H.RATTATA, energy=(DK,), **extra):
    return {"card": card, "energy": list(energy), **extra}


def board(bench=(dark(), RHYDON), *, active=H.CHANSEY, key=C.DEFAULT_SET, theirs=(), their_active=H.CHANSEY, seed=1):
    return under(H.build_test_state([{**SIDE, "active": active, "bench": list(bench)}, {**SIDE, "active": their_active, "bench": list(theirs)}], turn_number=7, seed=seed), key)


class DarknessGuardTest(unittest.TestCase):
    def audited(self, state):
        self.assertEqual((check_invariants(state), s2a_problems(state), observation_problems(state)), ([], [], []))
        self.assertEqual(snap(S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state))).state), snap(state))

    def asked(self, state, player=0):
        mid = apply_command(state, EndTurn(0))
        self.assertEqual((mid.phase, mid.decision.kind, mid.decision.player, mid.decision.min_choices, mid.decision.max_choices), (Phase.DECISION, BENCH_GUARD, player, 0, 1))
        self.audited(mid)
        return mid

    def test_use_or_not(self):
        for key in (C.DEFAULT_SET, tr(150)):
            for use, expected in ((False, [10, 0]), (True, [0, 10])):
                with self.subTest(key=key[0], use=use):
                    mid = self.asked(board(key=key))
                    self.assertEqual(mid.decision.options, (mid.players[0].bench[1].pokemon_id,))
                    self.assertEqual(damages(mid), [0, 0])
                    done = pick(mid, *(mid.decision.options if use else ()))
                    self.assertEqual((damages(done), done.phase, done.current_player, done.turn_number), (expected, Phase.MAIN, 1, 8))
                    self.assertEqual(sum(e["kind"] == "pokemon_check" for e in done.log), 1)
                    self.audited(done)

    def test_attack_history_in_the_game(self):
        """前の番に受けたワザを読むカード（ピジョンの「オウムがえし」）がある対戦でも、答えて次の番へ進む。ポケモンチェックのダメージは「ワザ以外で受けたこと」に数えない。"""
        for player in (0, 1):
            state = H.build_test_state([{**SIDE, "active": H.CHANSEY, "bench": [dark(), RHYDON] if player == 0 else []},
                                        {**SIDE, "active": H.CHANSEY, "bench": [dark(), THEIR_RHYDON] if player == 1 else [], "deck": ["PMCG1-066"] + [W] * 11}], turn_number=7, seed=1)
            for use, expected in ((False, [10, 0]), (True, [0, 10])):
                with self.subTest(player=player, use=use):
                    mid = self.asked(state, player=player)
                    done = pick(mid, *(mid.decision.options if use else ()))
                    self.assertEqual(([p.damage for p in done.players[player].bench], done.phase, done.current_player, done.turn_number), (expected, Phase.MAIN, 1, 8))
                    self.assertEqual([p.history for p in done.players[player].bench], [(), ()])
                    self.audited(done)

    def test_face_up_deck_top_after_the_check(self):
        """番を終える同じ操作で山札のおもてのカードを引いていると、公開のログ（``face_up_deck_top``）が ``pokemon_check`` のあとに付く。待っている決定は正しい状態。"""
        state = board(active={"card": "PMCG4-019", "energy": [H.PSYCHIC]})
        state.face_up_deck = (state.players[0].deck[0],)
        mid = apply_command(state, UseAttack(0, 0))
        self.assertEqual((mid.phase, mid.decision.kind, [e["kind"] for e in mid.log[-2:]]), (Phase.DECISION, BENCH_GUARD, ["pokemon_check", "face_up_deck_top"]))
        self.audited(mid)
        done = pick(mid, *mid.decision.options)
        self.assertEqual((damages(done), done.phase, done.current_player), ([0, 10], Phase.MAIN, 1))
        self.audited(done)
        bad = mid.clone()
        bad.add_event("darkness_energy_damage", player=0)
        self.assertNotEqual(check_invariants(bad), [])

    def test_owner_decides_in_the_other_turn(self):
        """番を終えたのが相手でも、控えの持ち主が決める。"""
        state = board((), theirs=(dark(), THEIR_RHYDON))
        mid = self.asked(state, player=1)
        done = pick(mid, *mid.decision.options)
        self.assertEqual([p.damage for p in done.players[1].bench], [0, 10])
        self.audited(done)

    def test_each_card_is_asked(self):
        """悪エネルギー 1 枚ごと・受けるポケモンごとに聞く。"""
        for bench in ((dark(energy=(DK, DK)), RHYDON), (dark(), dark(), RHYDON)):
            state = board(bench)
            for uses, total in (((1, 1), 20), ((1, 0), 10), ((0, 1), 10), ((0, 0), 0)):
                with self.subTest(bench=len(bench), uses=uses):
                    mid = self.asked(state)
                    for use in uses:
                        self.assertIs(mid.phase, Phase.DECISION)
                        self.audited(mid)
                        mid = pick(mid, *(mid.decision.options if use else ()))
                    self.assertEqual((mid.phase, damages(mid)[-1], sum(damages(mid))), (Phase.MAIN, total, 20))
                    self.audited(mid)

    def test_two_rhydon(self):
        mid = self.asked(board((dark(), RHYDON, RHYDON)))
        self.assertEqual(len(mid.decision.options), 2)
        self.assertEqual(damages(pick(mid, mid.decision.options[1])), [0, 0, 10])
        mid = self.asked(board(({**RHYDON, "energy": [DK]}, RHYDON)))  # サイドン自身が受けるなら、もう 1 匹だけ
        self.assertEqual(mid.decision.options, (mid.players[0].bench[1].pokemon_id,))

    def test_nothing_is_asked(self):
        """対戦ポケモン・ダメージカウンターをのせる悪エネルギー（NIP2X-010）・0 になるダメージ・使えるサイドンがいない場面では、聞かない。"""
        muk = {"card": H.MUK, "evolved_from": H.GRIMER, "played_turn": 2, "evolved_turn": 4}
        for name, state, expected in (("active", board((RHYDON,), active=dark(H.CHANSEY)), [0]), ("counter", board((dark(energy=(DC,)), RHYDON)), [10, 0]),
                                      ("no_guard", board((dark(),)), [10]), ("own_only", board(({**RHYDON, "energy": [DK]},)), [10]),
                                      ("suppressed", board(their_active=muk), [10, 0]), ("zero", board(({**KABUTO, "energy": [DK]}, RHYDON), key=tr(150)), [0, 0])):
            with self.subTest(name=name):
                done = apply_command(state, EndTurn(0))
                self.assertEqual((done.phase, damages(done)), (Phase.MAIN, expected))
                self.audited(done)

    def test_guard_can_save_or_knock_out(self):
        mid = self.asked(board((dark(damage=20), RHYDON)))
        self.assertEqual(damages(pick(mid, *mid.decision.options)), [20, 10])
        self.assertEqual(since(mid, pick(mid), "knock_out"), ["knock_out"])
        mid = self.asked(board((dark(), {**RHYDON, "damage": 70})))
        done = pick(mid, *mid.decision.options)
        self.assertEqual(since(mid, done, "darkness_energy_damage", "bench_guard", "knock_out"), ["darkness_energy_damage", "bench_guard", "knock_out"])
        self.audited(done)

    def test_choice_that_would_stop(self):
        """選ぶと対戦が止まる答えだけを断る。2 枚めのダメージの前に HP に届いたサイドンは選べない（KD1）。"""
        mid = self.asked(board((dark(energy=(DK, DK)), {**RHYDON, "damage": 70})))
        mid = pick(mid, *mid.decision.options)
        self.assertEqual((mid.phase, mid.decision.context_value("unresolved_choices")), (Phase.DECISION, mid.decision.options))
        with self.assertRaises(UnsupportedError) as caught:
            pick(mid, *mid.decision.options)
        self.assertEqual(caught.exception.code, "UNRESOLVED_REACTION_BY_KNOCKED_OUT_POKEMON")
        self.audited(pick(mid))

    def test_both_knocked_out_is_avoided_by_the_answer(self):
        """使わないと両方のプレイヤーのポケモンがきぜつして止まる場面（既定の集合）: 止まる答えだけを断り、対戦は続けられる。"""
        state = board((dark(damage=20), RHYDON), their_active={"card": H.CHANSEY, "damage": 110, "poison": 10}, theirs=(H.RATTATA,))
        mid = self.asked(state)
        with self.assertRaises(UnsupportedError) as caught:
            pick(mid)
        self.assertEqual(caught.exception.code, "UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT")
        self.audited(pick(mid, *mid.decision.options))

    def test_asked_before_coins(self):
        """くろこげマーカーのコインの前に聞くので、答えるときにコインの結果は分からない。答えを受け付けるかも、コインの結果で変わらない。"""
        for seed in range(6):
            mid = self.asked(board(active={"card": H.CHANSEY, "markers": [MARKER_CHAR]}, seed=seed))
            self.assertNotIn("coin_flip", [e["kind"] for e in mid.log])
            done = pick(mid, *mid.decision.options)
            self.assertEqual((damages(done), since(mid, done, "coin_flip")), ([0, 10], ["coin_flip"]))
            self.audited(done)

    def test_action_host(self):
        """合法手 API の候補・入力から答えられる。"""
        host = ActionHost.from_state(board(key=tr(150)))
        for kind, choose in (("end_turn", lambda stages: []), ("answer_decision", lambda stages: [stages[0]["options"][0]["id"]])):
            actor = host.session(0)
            resp = actor.candidates()
            c = next(c for c in resp["candidates"] if c["kind"] == kind)
            actor.submit(resp["game"], resp["revision"], c["id"], choose(actor.inputs(resp["game"], resp["revision"], c["id"])["stages"]))
        self.assertEqual(damages(host.game.state), [0, 10])

    def test_waiting_decision_is_checked(self):
        mid = self.asked(board())
        item = mid.decision.context_value("reaction")
        for label, change in (("options", {"options": (99,)}), ("max", {"max_choices": 2}), ("player", {"player": 1}),
                              ("answers", {"context": (("reaction", (item[0], item[1], (("guard", item[1][1], ()),))),)}), ("form", {"context": (("reaction", item[:2]),)})):
            with self.subTest(label=label):
                bad = mid.clone()
                bad.decision = replace(bad.decision, **change)
                self.assertNotEqual(check_invariants(bad), [])

    def game(self, use):
        """正式な対戦開始からの局: 控えのコラッタに悪エネルギーをつけ、控えのサイドンがいる番を終える。"""
        g = Game((deck({H.CHANSEY: 4, H.BROCKS_RHYHORN: 4, H.BROCKS_RHYDON: 4, H.RATTATA: 4, DK: 4}), deck({H.CHANSEY: 4})),
                 ((H.CHANSEY, H.BROCKS_RHYHORN, H.BROCKS_RHYDON, H.RATTATA, DK), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR150@1")
        g.place(0, H.CHANSEY, (H.RATTATA, H.BROCKS_RHYHORN)).place(1, H.CHANSEY).start().end(2)
        g.do(EvolvePokemon(0, g.uid(0, H.BROCKS_RHYDON), g.state.players[0].bench[1].pokemon_id)).do(AttachEnergy(0, g.uid(0, DK), g.state.players[0].bench[0].card)).end()
        return g.answer(g.state.decision.options if use else ()).state

    def test_log_audit_from_the_start(self):
        for use, expected in ((True, [0, 10]), (False, [10, 0])):
            with self.subTest(use=use):
                done = self.game(use)
                self.assertEqual(damages(done), expected)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        done = self.game(True)
        at = lambda log, kind: position(log, kind=kind)
        for label, change in (("amount", lambda log: log[at(log, "darkness_energy_damage")].update(amount=10, total_damage=10)), ("no_guard", lambda log: log.pop(at(log, "bench_guard"))),
                              ("other_guard", lambda log: log[at(log, "darkness_energy_damage")].update(bench_guard=((99, 10),))),
                              ("not_written", lambda log: log[at(log, "darkness_energy_damage")].pop("bench_guard"))):
            with self.subTest(label=label):
                self.assertTrue(log_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
