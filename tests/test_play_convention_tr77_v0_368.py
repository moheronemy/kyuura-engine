"""v0.368（docs/play-convention-tr77-v0.368.md）: 返すダメージで 2 つ以上の「ダメージを受けたとき」の効果がはたらくときも、持ち主が順番を選ぶ（C34・C35）プレイ用の続行規約
PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED@1（開発用の集合 CS-KYUURA-PLAY-TR77@1。v0.285 の規約と入れかえ）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J18 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import itertools
import unittest
from dataclasses import replace

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine import snapshot as S
from kyuura_engine.decisions import DEFERRED_ORDER, ENERGY_DRAIN_DISCARD
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests.test_heal_counter_status_v0_41 import MEOWTH
from tests import test_play_convention_tr31_v0_278 as T31
from tests import test_play_convention_tr36_v0_285 as T36
from tests import test_play_convention_tr65_v0_356 as T65
from tests import test_play_convention_tr68_v0_359 as T68
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, snap, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

C34, HD, TL = T36.C34, T36.HD, T36.TL
KAKUNA, WEEDLE, KANGASKHAN = T68.KAKUNA, T68.WEEDLE, T68.KANGASKHAN
MUK = {"card": H.KOGAS_MUK, "evolved_from": H.KOGAS_GRIMER}
WEAK = (HD, TL, TL, TL)  # 「れんぞくパンチ」の 20 ダメージ
SECRETE = f"{KAKUNA}#0"
STINGER, _, STING = T31.POISON_STING  # 「どくばり」（ダメージのあとに、コインの「おもて」ならどく）


def punched(key, *sides, bench=(MUK, MUK), attacker=KANGASKHAN):
    """「どくをだす」を使ったコクーンに、ガルーラが「れんぞくパンチ」。控えのポケモン全員が 10 ダメージを受ける。"""
    state = H.build_test_state([{"active": {"card": attacker, "energy": [H.GRASS] * 4}, "bench": [dict(b) if isinstance(b, dict) else b for b in bench]},
                                {"active": {"card": KAKUNA, "evolved_from": WEEDLE, "energy": [H.GRASS] * 3}, "bench": [H.CHANSEY]}], current_player=1, turn_number=6)
    return under(H.with_coin_results(apply_command(state, UseAttack(1, 0)), *(sides or (*WEAK, HD, HD))), key)


def three(key):
    """「どくばり」で、控えのベトベトン 3 匹。"""
    return punched(key, HD, HD, HD, TL, bench=(MUK, MUK, MUK), attacker=STINGER)


def bench_ids(state):
    return [p.pokemon_id for p in state.players[0].bench]


def play(state, order=(), command=UseAttack(0, 1), mode=None):
    """順番の決定に ``order`` で答え、ほかの決定には最初の選べるもので答える（きぜつのあとの決定も含む）。"""
    from tests.helpers import apply_kernel

    run = apply_command if mode is None else lambda s, c: apply_kernel(s, c, preflight=mode)
    plan, state = list(order), run(state, command)
    while state.decision is not None:
        d = state.decision
        pick = next((p for p in plan if p in d.options), d.options[0]) if d.kind == DEFERRED_ORDER else d.options[0]
        state = run(state, ResolveDecision(d.player, d.id, (pick,)))
    return state


def checks(state):
    return [(e["pokemon_id"], e["result"]) for e in state.log if e["kind"] == "energy_drain_check"]


class ReturnedDamageOrderTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 77, "0.368.0", "PC-DAMAGE-TRIGGERS-OWNER-ORDER-RETURNED", (C34,), T36.CONV_ID
    PATHS, DOC, SHEET, CARDS = ("returned_damage",), "play-convention-tr77-v0.368", "play-stop-decision-sheet-v0.349.md", (H.KOGAS_MUK, KAKUNA, KANGASKHAN)

    def stops(self):
        return [("two", punched, UseAttack(0, 1), C34), ("three", three, UseAttack(0, STING), C34)]

    def test_every_order_and_coin(self):
        for sides in itertools.product((HD, TL), repeat=2):
            for order in ((0, 1), (1, 0)):
                with self.subTest(sides=sides, order=order):
                    state = punched(tr(77), *WEAK, *sides)
                    ids = bench_ids(state)
                    chosen = [ids[i] for i in order]
                    done = play(state, chosen)
                    (record,) = records(done, self.CONV)
                    self.assertEqual((record["player"], record["source"], list(record["pokemon_ids"])), (0, SECRETE, ids))
                    self.assertEqual(checks(done), [(chosen[i], sides[i].value) for i in (0, 1)])
                    self.assertEqual(len(done.players[1].active.energy), 3 - sum(side is HD for side in sides))
                    self.assertEqual([p.damage for p in done.players[0].bench], [10, 10])  # 返すダメージは 1 回だけ
                    self.assertEqual(done.players[1].active.damage, 20)
                    self.audited(done)

    def test_every_wait_is_audited_and_restored(self):
        """決定で止まるたびに、状態の確かめ・保存と復元が通り、復元した局も同じに終わる。"""
        state = three(tr(77))
        ids, kinds = bench_ids(state), []
        final = snap(play(state, (ids[2], ids[0]), UseAttack(0, STING)))
        state, plan = apply_command(state, UseAttack(0, STING)), [ids[2], ids[0]]
        while state.decision is not None:
            d = state.decision
            kinds.append(d.kind)
            self.audited(state)
            state = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(state))).state
            state = apply_command(state, ResolveDecision(d.player, d.id, (plan.pop(0) if d.kind == DEFERRED_ORDER else d.options[0],)))
        self.assertEqual(kinds, [DEFERRED_ORDER, ENERGY_DRAIN_DISCARD, DEFERRED_ORDER, ENERGY_DRAIN_DISCARD, ENERGY_DRAIN_DISCARD])
        self.assertEqual(snap(state), final)

    def test_every_preflight_mode_gives_the_same_result(self):
        results = {repr(snap(play(punched(tr(77)), (bench_ids(punched(tr(77)))[1],), mode=mode))) for mode in PREFLIGHT_MODES}
        self.assertEqual(len(results), 1)

    def test_knocked_out_source(self):
        """「れんぞくパンチ」の 80 でコクーンの残りHPがなくなっても、2 つの効果を処理してからきぜつする（v0.359 の規約といっしょ）。"""
        state = punched(tr(77), HD, HD, HD, HD, HD, HD)
        done = play(state, bench_ids(state)[::-1])
        self.assertEqual((len(records(done, self.CONV)), len(records(done, T68.DrainKnockedOutTest.CONV)), len(checks(done))), (1, 2, 2))
        kinds = [e["kind"] for e in done.log]
        self.assertLess(max(i for i, k in enumerate(kinds) if k == "energy_drain_discard"), kinds.index("knock_out"))
        self.audited(done)

    def test_holder_knocked_out_by_the_returned_damage(self):
        """返すダメージで残りHPがなくなった控えの効果も、1 匹のときと同じに処理する。きぜつはワザのあと。"""
        state = punched(tr(77), *WEAK, HD, HD, bench=({**MUK, "damage": 70}, MUK))
        first = bench_ids(state)[0]
        done = play(state, (first,))
        self.assertEqual([pid for pid, _ in checks(done)][0], first)
        self.assertEqual([e["player"] for e in done.log if e["kind"] == "knock_out"], [0])
        self.audited(done)

    def test_other_kinds_of_effects(self):
        """［どくのたいえき］（決定なし）と［だつりょくえき］。返すダメージの窓のあと、番が終わる。"""
        for order in ((0, 1), (1, 0)):
            with self.subTest(order=order):
                state = punched(tr(77), *WEAK, HD, bench=({"card": T36.KAKUNA, "evolved_from": T36.WEEDLE}, MUK))
                ids = bench_ids(state)
                done = play(state, [ids[i] for i in order])
                seen = [e["pokemon_id"] for e in done.log if e["kind"] in ("poison_fluid", "energy_drain_check")]
                self.assertEqual(seen, [ids[i] for i in order])
                self.assertEqual(sum(e["kind"] == "turn_end" for e in done.log), 2)
                self.audited(done)

    def test_the_rest_of_the_attack_follows(self):
        """返すダメージの窓の効果（決定をはさむ）をすべて処理してから、ワザの残り（「どくばり」のコインと、どく）にもどる。"""
        for side in (HD, TL):
            with self.subTest(side=side):
                state = punched(tr(77), HD, HD, side, attacker=STINGER)
                ids = bench_ids(state)
                done = play(state, ids[::-1], UseAttack(0, STING))
                self.assertEqual([pid for pid, _ in checks(done)], ids[::-1])
                kinds = [(e["kind"], e.get("player")) for e in done.log]
                self.assertEqual(("special_condition", 1) in kinds, side is HD)
                last = max(i for i, k in enumerate(kinds) if k[0] == "energy_drain_discard")
                coins = [i for i, e in enumerate(done.log) if e["kind"] == "coin_flip" and e.get("source") == "attack"]
                self.assertGreater(coins[-1], last)
                self.audited(done)

    def test_an_attack_coin_after_the_window(self):
        """ダメージのあとの効果だけを決めるワザ全体のコイン（「ねこにこばん」）の前の窓でも、決定のあとに残りを続けてから、コインにもどる。"""
        state = punched(tr(77), HD, HD, HD, attacker=MEOWTH)
        done = play(state, bench_ids(state)[::-1], UseAttack(0, 0))
        self.assertEqual([pid for pid, _ in checks(done)], bench_ids(state)[::-1])
        self.assertEqual([e["source"] for e in done.log if e["kind"] == "coin_flip"], ["power", "power", "attack"])
        self.audited(done)

    def test_one_effect_is_unchanged(self):
        logs = [[dict(e) for e in play(punched(tr(n), bench=(MUK, H.CHANSEY))).log] for n in (76, 77)]
        self.assertEqual(*logs)
        self.assertEqual(records(play(punched(tr(77), bench=(MUK, H.CHANSEY))), self.CONV), [])

    def test_the_attack_window_is_the_same_as_before(self):
        """v0.285 の 2 つの場面は、規約の名前のほかは TR76 と同じログ。"""
        for build in (T36.blizzard_board, lambda key: T36.sparks_board(key, HD, TL)):
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in T36.play(build(tr(n)), T36.holders(build(tr(n)))[::-1]).log] for n in (76, 77)]
            self.assertEqual(*logs)
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_the_same_effect_twice_still_stops(self):
        """「どくをだす」が 2 回はたらく場面（HR1 の規約）では、2 回目を続きの情報で運べないので、今までどおり止まる（状態は変わらない）。"""
        for key in (tr(76), tr(77)):
            state = H.build_test_state([{"active": {"card": T65.ELECTABUZZ, "energy": [T65.L, T65.L]}, "bench": [dict(MUK), dict(MUK)]},
                                        {"active": {"card": KAKUNA, "evolved_from": WEEDLE, "energy": [H.GRASS, H.GRASS], "markers": [T65.ROD]}, "bench": [H.RATTATA]}],
                                       current_player=1, turn_number=6)
            state = under(apply_command(state, UseAttack(1, 0)), key)
            before = snap(state)
            with self.assertRaises(UnsupportedError) as caught:
                apply_command(state, UseAttack(0, 1))
            self.assertEqual((caught.exception.code, snap(state)), (C34, before))

    def test_waiting_decision_is_checked(self):
        """運んだ返すダメージの枠を書きかえると、状態の確かめが見つける。"""
        mid = apply_command(punched(tr(77)), UseAttack(0, 1))
        self.assertEqual(check_invariants(mid), [])
        good = dict(mid.decision.context_value("frame"))["returned"]
        owner, pid, card, index, fired, entries = good
        old = mid.clone()
        old.conventions = C.registered_identity(tr(76))
        self.assertNotEqual(check_invariants(old), [])
        for label, value in (("owner", (0, pid, card, index, fired, entries)), ("pokemon", (owner, 99, card, index, fired, entries)), ("attack", (owner, pid, card, 1, fired, entries)),
                             ("fired", (owner, pid, card, index, -1, entries)), ("shape", good[:5]), ("empty", (owner, pid, card, index, fired, ())),
                             ("one", (owner, pid, card, index, fired, entries[:1])), ("amount", (owner, pid, card, index, fired, ((*entries[0][:3], 30), entries[1]))),
                             ("holder", (owner, pid, card, index, fired, ((1, *entries[0][1:]), entries[1])))):
            with self.subTest(label=label):
                bad = mid.clone()
                frame = tuple((k, value if k == "returned" else v) for k, v in bad.decision.context_value("frame"))
                bad.decision = replace(bad.decision, context=tuple((k, frame if k == "frame" else v) for k, v in bad.decision.context))
                self.assertNotEqual(check_invariants(bad), [])

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局でも、ログ・規約の記録・観測の監査が通る（控えのドガース 2 匹の［ぶんれつ］）。"""
        G = H.GRASS
        g = Game((deck({T36.KOFFING: 4, KANGASKHAN: 4, G: 12}), deck({WEEDLE: 4, KAKUNA: 4, G: 12})),
                 ((KANGASKHAN, T36.KOFFING, T36.KOFFING), (WEEDLE, KAKUNA, G, G)), conventions="CS-KYUURA-PLAY-TR77@1")
        g.place(0, KANGASKHAN, (T36.KOFFING, T36.KOFFING)).place(1, WEEDLE).start()
        self.prepare(g)
        g.state = H.with_coin_results(g.state, *WEAK)
        done = play(g.state, bench_ids(g.state)[::-1])
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def prepare(self, g):
        """コクーンに進化し、ガルーラに 4 枚つけて、コクーンが「どくをだす」を使ったあとの自分の番まで進める。"""
        for turn in range(4):
            self.energy(g, 0)
            if turn == 3:
                return
            g.end()
            if turn == 1:
                g.evolve(1, KAKUNA)
            self.energy(g, 1)
            g.do(UseAttack(1, 0)) if turn == 2 else g.end()

    @staticmethod
    def energy(g, player):
        g.attach(player, next(card for card in (H.GRASS, H.WATER) if H.uids(g.state, player, "hand", card)))

    def test_audit_detects_tampering(self):
        done = play(punched(tr(77), *WEAK, TL, TL))
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_source", lambda log: log[at(log)].update(source=f"{KANGASKHAN}#0")),
                              ("wrong_ids", lambda log: log[at(log)].update(pokemon_ids=(98, 99))), ("one_id", lambda log: log[at(log)].update(pokemon_ids=log[at(log)]["pokemon_ids"][:1])),
                              ("old_convention", lambda log: log[at(log)].update(convention=self.REPLACES)), ("twice", lambda log: log.insert(at(log), dict(log[at(log)]))),
                              ("no_returned", lambda log: log.pop(position(log, kind="secrete_poison"))), ("no_damage", lambda log: log.pop(at(log) - 1))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
