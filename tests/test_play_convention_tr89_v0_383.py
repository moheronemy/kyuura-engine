"""v0.383（docs/play-convention-tr89-v0.383.md）: ［こんじょう］を残りHPがなくなった時点で使い、「おもて」なら同じワザの残りの効果を受ける（G37）プレイ用の続行規約 PC-GUTS-AT-HP-ZERO@1
（開発用の集合 CS-KYUURA-PLAY-TR89@1）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K5 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine import snapshot as S
from kyuura_engine.engine import check_invariants
from kyuura_engine.resolution import PREFLIGHT_MODES
from tests import helpers as H
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, snap, tr, under
from tests.helpers import apply_kernel
from tests.log_audit import s2a_problems

G37, HD, TL, F, W, G = "UNRESOLVED_KO_PREVENTION_ATTACK_EFFECT", H.CoinSide.HEADS, H.CoinSide.TAILS, H.FIGHTING, H.WATER, H.GRASS
MILTANK, BAND = "neo1-069", "neo1-088"  # ミルタンク（2: のしかかり。20。「おもて」ならマヒ）・きあいのハチマキ


def board(key, *, attacker=MILTANK, energy=(W, W, W), damage=90, bench=(H.RATTATA,), tools=(), **machamp):
    """プレイヤー 0 が、プレイヤー 1 のサカキのカイリキー（HP 100。［こんじょう］）にワザを使う番。"""
    target = {"card": H.GIOVANNIS_MACHAMP, "energy": [F], "damage": damage, "evolved_from": [H.GIOVANNIS_MACHOP, H.GIOVANNIS_MACHOKE], "trainers": list(tools), **machamp}
    return under(H.build_test_state([{"active": {"card": attacker, "energy": list(energy)}, "bench": [H.RATTATA]}, {"active": target, "bench": list(bench)}], current_player=0, turn_number=7), key)


def answer(state, use, *coins):
    d = state.decision
    return apply_command(H.with_coin_results(state, *coins) if coins else state, ResolveDecision(d.player, d.id, d.options if use else ()))


def kinds(before, after):
    return [e["kind"] if e["kind"] != "coin_flip" else f"{e['source']}:{e['result']}" for e in after.log[len(before.log):]]


class GutsAtHpZeroTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, PATHS = 89, "0.383.0", "PC-GUTS-AT-HP-ZERO", (G37,), ("attack_element_target",)
    DOC, SHEET, CARDS = "play-convention-tr89-v0.383", "play-stop-decision-sheet-v0.370.md", (MILTANK, H.GIOVANNIS_MACHAMP)

    def stops(self):
        return [("body_slam", board, UseAttack(0, 1), G37), ("poison_sting", lambda key: board(key, attacker=H.WEEDLE, energy=(G,)), UseAttack(0, 0), G37),
                ("gust", lambda key: board(key, attacker=H.PIDGEY, energy=(W, W)), UseAttack(0, 0), G37)]

    def waiting(self, **options):
        """ダメージのあと、マヒのコインの前に、持ち主が［こんじょう］を使うかを決める。"""
        state = board(tr(89), **options)
        found = apply_command(state, UseAttack(0, 1 if options.get("attacker", MILTANK) == MILTANK else 0))
        d = found.decision
        self.assertEqual((d.player, d.kind, d.resume, d.options, d.min_choices, d.max_choices), (1, "ko_prevention", "attack", (state.players[1].active.pokemon_id,), 0, 1))
        self.assertEqual(check_invariants(found), [])
        report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(found)))
        self.assertEqual((report.status, snap(report.state)), ("restored", snap(found)))
        return found

    def test_heads_leaves_ten_hp_and_receives_the_effect(self):
        for coin, paralyzed in ((HD, True), (TL, False)):
            with self.subTest(coin=coin):
                state = self.waiting()
                done = answer(state, True, HD, coin)
                machamp = done.players[1].active
                self.assertEqual((machamp.damage, machamp.conditions.paralyzed), (90, paralyzed))
                self.assertEqual(kinds(state, done)[:5], ["convention_applied", "ko_prevention_declared", "power:heads", "ko_prevented", f"attack:{coin.value}"])
                self.assertEqual([(e["player"], e["pokemon_id"], e["source"]) for e in records(done, self.CONV)], [(1, machamp.pokemon_id, f"{MILTANK}#1")])
                self.audited(done)

    def test_tails_or_not_used_is_knocked_out_without_the_effect_coin(self):
        for use, coins, expected in ((True, (TL,), ["convention_applied", "ko_prevention_declared", "power:tails", "ko_prevention_failed"]), (False, (), ["convention_applied", "ko_prevention_declined"])):
            with self.subTest(use=use):
                state = self.waiting()
                done = answer(state, use, *coins)
                found = kinds(state, done)
                self.assertEqual(found[:len(expected)], expected)
                self.assertEqual([k for k in found if k.startswith("attack:")], [])
                self.assertEqual((found.count("knock_out"), done.decision.kind), (1, "take_prize"))  # 聞き直さない
                self.audited(done)

    def test_poison_and_switch(self):
        done = answer(self.waiting(attacker=H.WEEDLE, energy=(G,)), True, HD, HD)
        self.assertIsNone(done.find_pokemon(records(done, self.CONV)[0]["pokemon_id"]))  # どくになり、ポケモンチェックの 10 できぜつする
        self.audited(done)
        blown = answer(self.waiting(attacker=H.PIDGEY, energy=(W, W)), True, HD)
        while blown.decision is not None:
            blown = answer(blown, True)
        self.assertEqual([p.damage for p in blown.players[1].bench], [90])
        self.audited(blown)

    def test_other_boards_are_unchanged(self):
        """ダメージだけのワザ・残りHPが残る・ねむりなら、記録はなく、1 つ前の集合と同じログ。"""
        for options in ({"attacker": H.RATTATA, "energy": (W,)}, {"damage": 0}, {"sleep": True}):
            with self.subTest(options=options):
                index = 1 if "attacker" not in options else 0
                results = [apply_command(H.with_coin_results(board(tr(n), **options), TL), UseAttack(0, index)) for n in (88, 89)]
                self.assertEqual(*[[dict(e) for e in done.log] for done in results])
                if results[1].decision is not None and results[1].decision.kind == "ko_prevention":
                    self.assertEqual(results[1].decision.resume, "knock_out")
                self.assertEqual(records(results[1], self.CONV), [])

    def test_every_preflight_mode_gives_the_same_result(self):
        state = self.waiting()
        command = ResolveDecision(1, state.decision.id, state.decision.options)
        self.assertEqual(len({repr(snap(apply_kernel(H.with_coin_results(state, HD, HD), command, preflight=mode))) for mode in PREFLIGHT_MODES}), 1)

    def test_another_effect_in_the_same_judgement_still_stops(self):
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(board(tr(89), tools=[(BAND, 1)]), UseAttack(0, 1))
        self.assertIn(caught.exception.code, (G37, "UNRESOLVED_KO_PREVENTION_ORDER", "UNRESOLVED_FOCUS_BAND_TIMING"))

    def test_audit_detects_tampering(self):
        done = answer(self.waiting(), True, HD, HD)
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=0)), ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=99)),
                              ("other_attack", lambda log: log[at(log)].update(source="x#0")), ("no_answer", lambda log: log.pop(at(log) + 1)), ("no_damage", lambda log: log.pop(position(log, kind="damage")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
