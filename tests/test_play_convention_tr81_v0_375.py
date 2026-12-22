"""v0.375（docs/play-convention-tr81-v0.375.md）: ［アレルギーほうし］で効果を受けないトラッシュのカードを動かすことだけを決めるコインも、説明どおり投げる（AP1）プレイ用の続行規約
PC-DISCARD-PROTECTED-COIN-FLIPPED@1（開発用の集合 CS-KYUURA-PLAY-TR81@1）。

利用者の決定（2026-12-23。決定用の一覧 docs/play-stop-decision-sheet-v0.370.md の K3 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EvolvePokemon, ResolveDecision, Retreat, UseAttack, apply_command
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

AP1, HD, TL, F = "UNRESOLVED_DISCARD_PROTECTED_COIN", H.CoinSide.HEADS, H.CoinSide.TAILS, H.FIRE
VULPIX, MANKEY, PARASECT = "GD5-003", "PMCG6-056", "neo3-005"  # カツラのロコン（1: おにびあつめ）・カツラのマンキー（0: わるいいたずら）・パラセクト（［アレルギーほうし］）
CASES = {"wisp": (VULPIX, 1, 3), "mischief": (MANKEY, 0, 1)}  # 場面 → (カード, ワザの位置, コインの枚数)


def board(name, key, *sides, holder=True, discard=(F, F, F)):
    card, _, count = CASES[name]
    spores = {"card": PARASECT, "evolved_from": "neo3-002"}
    state = H.build_test_state([{"active": {"card": card, "energy": [F]}, "bench": [H.RATTATA], "discard": list(discard)},
                                {"active": H.CHANSEY, "bench": [spores] if holder else [H.RATTATA], "discard": list(discard)}], turn_number=7)
    return under(H.with_coin_results(state, *(sides or (HD,) * count)), key)


def use(state, name):
    done = apply_command(state, UseAttack(0, CASES[name][1]))
    while done.decision is not None:
        done = apply_command(done, ResolveDecision(done.decision.player, done.decision.id, tuple(done.decision.options[:max(1, done.decision.min_choices)])))
    return done


class DiscardCoinTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 81, "0.375.0", "PC-DISCARD-PROTECTED-COIN-FLIPPED", (AP1,)
    DOC, SHEET, CARDS = "play-convention-tr81-v0.375", "play-stop-decision-sheet-v0.370.md", (VULPIX, MANKEY, PARASECT)

    def stops(self):
        return [(name, lambda key, name=name: board(name, key), UseAttack(0, spec[1]), AP1) for name, spec in CASES.items()]

    def test_coins_are_flipped_and_nothing_moves(self):
        for name, (card, index, count) in CASES.items():
            for heads in range(count + 1):
                with self.subTest(name=name, heads=heads):
                    sides = (HD,) * heads + (TL,) * (count - heads)
                    state = board(name, tr(81), *sides)
                    done = use(state, name)
                    log = [e for e in done.log[len(state.log):] if e["turn"] == state.turn_number]
                    self.assertEqual([e["result"] for e in log if e["kind"] == "coin_flip"], [side.value for side in sides])
                    self.assertEqual(sum(e["kind"] == "discard_protected" for e in log), int(heads > 0))
                    self.assertEqual([p.discard for p in done.players], [p.discard for p in state.players])
                    (record,) = records(done, self.CONV)
                    self.assertEqual((record["player"], record["source"], record["pokemon_ids"]), (0, f"{card}#{index}", (state.players[1].bench[0].pokemon_id,)))
                    self.audited(done)

    def test_without_the_power_or_the_cards_is_unchanged(self):
        for name in CASES:
            for options in ({"holder": False}, {"discard": ()}):
                with self.subTest(name=name, options=options):
                    logs = [[dict(e) for e in use(board(name, tr(n), **options), name).log] for n in (80, 81)]
                    self.assertEqual(*logs)

    def test_log_audit_with_two_holders_after_a_retreat(self):
        """正式な対戦開始からの局: 入れ替えたあとのパラセクト 2 匹（バトル場のほうが場の番号が大きい）。効果を受けなかった記録は場の並びなので、監査は並びによらず照らす。"""
        paras = "neo3-002"
        g = Game((deck({MANKEY: 4, F: 12}), deck({paras: 4, PARASECT: 4, F: 12})), ((MANKEY, F), (paras, paras, PARASECT, PARASECT, F)), conventions="CS-KYUURA-PLAY-TR81@1")
        g.place(0, MANKEY).place(1, paras, (paras,)).start().attach(0, F).end().attach(1, F)
        g.do(Retreat(1, tuple(g.active(1).energy), g.state.players[1].bench[0].card)).end(2).evolve(1, PARASECT)
        g.do(EvolvePokemon(1, g.uid(1, PARASECT), g.state.players[1].bench[0].pokemon_id)).end()
        g.state = H.with_coin_results(g.state, HD)
        g.do(UseAttack(0, 0))
        (blocked,) = [e for e in g.state.log if e["kind"] == "discard_protected"]
        pids = [pid for pid, _ in blocked["protected_by"]]
        self.assertGreater(pids[0], pids[1])
        self.assertEqual((log_problems(g.state), s2a_problems(g.state), observation_problems(g.state)), ([], [], []))

    def test_audit_detects_tampering(self):
        for name in CASES:
            done = use(board(name, tr(81)), name)
            self.assertEqual(s2a_problems(done), [])
            at = lambda log: position(log, convention=self.CONV)
            for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_attack", lambda log: log[at(log)].update(source=f"{PARASECT}#0")),
                                  ("other_pokemon", lambda log: log[at(log)].update(pokemon_ids=(99,))), ("no_coin", lambda log: log.pop(at(log) + 1)),
                                  ("not_protected", lambda log: log.pop(position(log, kind="discard_protected")))):
                with self.subTest(name=name, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
