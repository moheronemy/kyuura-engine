"""v0.466（docs/play-convention-tr140-v0.466.md）: ［カブトアーマー］を、「どく」・レインボーエネルギー・悪エネルギー・「ロケット団の爆発ジム」のダメージにも当てはめる（KA1・RB4・DE1・EX1）プレイ用の
続行規約 PC-RECEIVED-DAMAGE-POWERS-APPLY-TO-CHECK-AND-CARD-DAMAGE@1（開発用の集合 CS-KYUURA-PLAY-TR140@1）。

利用者の決定（2026-12-25。決定用の一覧 docs/play-stop-decision-sheet-v0.465.md の U1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import AttachEnergy, EndTurn, EvolvePokemon, Phase, PlayTrainer, Retreat, UseAttack, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import effects as E
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, snap, tr, under
from tests.helpers import apply_kernel
from tests.log_audit import log_problems, observation_problems, s2a_problems

KA1, RB4, EX1, DE1 = (f"UNRESOLVED_{x}_DAMAGE_RECEIVED_POWER" for x in ("POISON", "RAINBOW", "MINEFIELD", "DARKNESS"))
KABUTO, RAINBOW, DARK, METAL, MINEFIELD, WEEDLE, G = H.KABUTO, H.RAINBOW_ENERGY, "neo1-094", "NIP1X-010", "PMCG6-092", "ES1-004", H.GRASS
DAMAGE = ("darkness_energy_damage", "poison_damage", "energy_damage")


def kabuto(**extra):
    return {"card": KABUTO, "evolved_from": H.MYSTERIOUS_FOSSIL, **extra}


def board(key, active, *, hand=(), bench=(H.RATTATA,)):
    """プレイヤー 1 の番。プレイヤー 1 の対戦ポケモンが ``active``。"""
    state = H.build_test_state([{"active": H.HITMONCHAN, "bench": [H.RATTATA], "deck": [H.WATER] * 9}, {"active": active, "bench": list(bench), "hand": list(hand), "deck": [H.WATER] * 9}],
                               current_player=1, turn_number=8)
    return under(state, key)


def attach(state, card=RAINBOW):
    return AttachEnergy(1, H.uids(state, 1, "hand", card)[0], state.players[1].active.card)


def hits(before, after):
    return [(e["kind"], e["amount"]) for e in after.log[len(before.log):] if e["kind"] in DAMAGE]


class ReceivedDamagePowersTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 140, "0.466.0", "PC-RECEIVED-DAMAGE-POWERS-APPLY-TO-CHECK-AND-CARD-DAMAGE", (KA1, RB4, EX1, DE1)
    DOC, SHEET, CARDS = "play-convention-tr140-v0.466", "play-stop-decision-sheet-v0.465.md", (KABUTO, RAINBOW, DARK, MINEFIELD)

    def stops(self):
        return [("rainbow", lambda key: board(key, kabuto(), hand=(RAINBOW,)), attach(board(tr(140), kabuto(), hand=(RAINBOW,))), RB4)]

    def test_pokemon_check(self):
        """(カブトの盤面, 停止コード, ダメージの記録)。既定の集合と TR139 では、ダメージの前に対戦が止まる。"""
        cases = (({"poison": 10}, KA1, [("poison_damage", 0)]), ({"poison": 20}, KA1, [("poison_damage", 10)]), ({"poison": 20, "energy": [METAL]}, KA1, [("poison_damage", 0)]),
                 ({"energy": [DARK]}, DE1, [("darkness_energy_damage", 0)]), ({"energy": [DARK, DARK], "poison": 20}, DE1, [("darkness_energy_damage", 0)] * 2 + [("poison_damage", 10)]))
        for options, code, expected in cases:
            for key in (C.DEFAULT_SET, tr(139)):
                with self.subTest(options=options, key=key):
                    state = board(key, kabuto(**options))
                    after = apply_command(state, EndTurn(1))
                    self.assertEqual((after.phase, after.halt.code, hits(state, after)), (Phase.HALTED, code, []))
            with self.subTest(options=options):
                state = board(tr(140), kabuto(**options))
                results = [apply_kernel(state, EndTurn(1), preflight=mode) for mode in PREFLIGHT_MODES]
                self.assertEqual(len({repr(snap(x)) for x in results}), 1)
                done = results[0]
                me = done.players[1].active
                self.assertEqual((done.phase, hits(state, done), me.damage), (Phase.MAIN, expected, sum(n for _, n in expected)))
                self.assertEqual(me.conditions.poison is not None, "poison" in options)
                self.assertEqual([(r["player"], r["pokemon_id"], r["amount"]) for r in records(done, self.CONV)], [(1, me.pokemon_id, n) for _, n in expected])
                self.audited(done)

    def test_knock_out_boundary(self):
        """HP 30 のカブト。半分にしたあとの量で、きぜつを決める。"""
        for damage, poison, knocked in ((20, 20, True), (10, 20, False), (20, 10, False)):
            with self.subTest(damage=damage, poison=poison):
                done = apply_command(board(tr(140), kabuto(damage=damage, poison=poison)), EndTurn(1))
                self.assertEqual("knock_out" in [e["kind"] for e in done.log], knocked)
                self.audited(done)

    def test_benched_kabuto_with_darkness(self):
        state = board(tr(140), H.RATTATA, bench=(kabuto(energy=[DARK]),))
        done = apply_command(state, EndTurn(1))
        self.assertEqual((hits(state, done), done.players[1].bench[0].damage), ([("darkness_energy_damage", 0)], 0))
        self.audited(done)

    def test_rainbow_energy(self):
        state = board(tr(140), kabuto(damage=20), hand=(RAINBOW,))
        done = apply_command(state, attach(state))
        me = done.players[1].active
        self.assertEqual((hits(state, done), me.damage, len(me.energy), len(records(done, self.CONV))), ([("energy_damage", 0)], 20, 1, 1))
        self.audited(done)

    def test_minefield_gym(self):
        """登録済みのカードでは起こらない（カブトは手札からベンチに出さない）ので、ダメージの処理を直接呼ぶ。"""
        for key, amount in ((tr(140), 10), (tr(139), None)):
            state = board(key, H.RATTATA, bench=(kabuto(),), hand=(MINEFIELD,))
            state = apply_command(state, PlayTrainer(1, H.uids(state, 1, "hand", MINEFIELD)[0]))
            target = state.players[1].bench[0]
            self.assertEqual(E.minefield_received_power_problem(state, 1, target, 20) is None, amount is not None)
            if amount is not None:
                E.apply_bench_entry_damage(state, 1, target)
                self.assertEqual((target.damage, [r["code"] for r in records(state, self.CONV)], s2a_problems(state)), (amount, [EX1], []))

    def test_other_cases_are_unchanged(self):
        """［カブトアーマー］がはたらかないカブト・ほかのポケモン・どの読み方でも 0 の場面は、1 つ前の集合と同じログ。"""
        cases = [(kabuto(poison=10, sleep=True), EndTurn(1), [("poison_damage", 10)]), (kabuto(energy=[DARK], confusion=True), EndTurn(1), [("darkness_energy_damage", 10)]),
                 (kabuto(poison=10, energy=[METAL]), EndTurn(1), [("poison_damage", 0)]), ({"card": H.RATTATA, "poison": 20, "energy": [DARK]}, EndTurn(1), [("darkness_energy_damage", 10), ("poison_damage", 20)]),
                 (H.RATTATA, None, [("energy_damage", 10)])]
        for active, command, expected in cases:
            with self.subTest(active=active):
                logs = []
                for n in (139, 140):
                    state = board(tr(n), active, hand=(RAINBOW,))
                    done = apply_command(H.with_coin_results(state, H.CoinSide.TAILS, H.CoinSide.TAILS), command or attach(state))
                    self.assertEqual((hits(state, done), records(done, self.CONV)), (expected, []))
                    logs.append([dict(e) for e in done.log])
                self.assertEqual(*logs)
                self.audited(done)

    def game(self):
        """正式な対戦開始からの局: 悪エネルギーのついたカブトが「どく」になり、そのあとレインボーエネルギーをつける。"""
        fossil = H.MYSTERIOUS_FOSSIL
        g = Game((deck({WEEDLE: 4, G: 8}), deck({H.RATTATA: 4, fossil: 4, KABUTO: 4, DARK: 4, RAINBOW: 4})), ((WEEDLE, G), (H.RATTATA, fossil, KABUTO, DARK, RAINBOW)), conventions="CS-KYUURA-PLAY-TR140@1")
        g.place(0, WEEDLE).place(1, H.RATTATA).start().end().trainer(1, fossil).end().attach(0, G).end()
        g.do(EvolvePokemon(1, g.uid(1, KABUTO), g.state.players[1].bench[0].pokemon_id)).do(AttachEnergy(1, g.uid(1, DARK), g.state.players[1].bench[0].card))
        g.do(Retreat(1, (), g.state.players[1].bench[0].card)).end().do(UseAttack(0, 1)).attach(1, RAINBOW).end()
        return g.state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual([r["code"] for r in records(done, self.CONV)], [DE1, DE1, KA1, RB4, DE1, KA1])
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = self.game()
        for code, kind in ((DE1, "darkness_energy_damage"), (KA1, "poison_damage"), (RB4, "energy_damage")):
            record = lambda log: position(log, convention=self.CONV, code=code)
            hit = lambda log: position(log, kind=kind)
            for label, change in (("player", lambda log: log[record(log)].update(player=0)), ("pokemon", lambda log: log[record(log)].update(pokemon_id=99)), ("amount", lambda log: log[record(log)].update(amount=10)),
                                  ("no_record", lambda log: log.pop(record(log))), ("damage", lambda log: log[hit(log)].update(amount=10)), ("no_damage", lambda log: log.pop(hit(log)))):
                with self.subTest(kind=kind, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))
            for label, fields in (("modifier", {"received_modifiers": ((1, "halve_down", None, 2),)}), ("before", {"amount_before": 20})):
                with self.subTest(kind=kind, label=label):
                    self.assertTrue(log_problems(rewritten(done, lambda log: log[hit(log)].update(fields))))

            def plain(log):
                """規約の記録も、当てはめた特殊能力の記録もないまま、印刷の量のダメージを受けたことにする。"""
                at = hit(log)
                log[at] = {k: v for k, v in log[at].items() if k not in ("received_modifiers", "amount_before")} | {"amount": 10}
                log.pop(record(log))

            with self.subTest(kind=kind, label="not_applied"):
                self.assertTrue([p for p in log_problems(rewritten(done, plain)) if "当てはめた記録も停止もない" in p])


if __name__ == "__main__":
    unittest.main()
