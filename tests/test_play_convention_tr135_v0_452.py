"""v0.452（docs/play-convention-tr135-v0.452.md）: ベイビィポケモンに「いかく」を使うとき、ベイビィポケモンは「たねポケモン」に入らない（NB1）プレイ用の続行規約
PC-NEO-TEXT-BABY-NOT-BASIC-ATTACK-LOCK@1（開発用の集合 CS-KYUURA-PLAY-TR135@1）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.450.md の R1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, PlayTrainer, ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine.cards import load_card_pool
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

NB1, HD, TL, W, F = "UNRESOLVED_NEO_TEXT_BASIC_BABY", H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER, "PMCG1-102"
STANTLER, TYROGUE, PICHU, COUPLE = "neo3-049", "neo2-033", "neo1-042", "neo3-056"
KEY, LOCK = f"{STANTLER}#0", UseAttack(0, 0)


def grown():
    """場のベイビィポケモンのバルキーから進化した、たねポケモンのエビワラーなど（カードの id）。"""
    pool = load_card_pool().definitions
    return next(i for i, d in sorted(pool.items()) if d.category == "pokemon" and d.supported and d.is_basic_pokemon and d.name_ja in ("エビワラー", "サワムラー", "カポエラー") and not d.powers)


def board(key, *sides, defender=TYROGUE, hand=()):
    """プレイヤー 0 のオドシシの前に、ベイビィポケモンのバルキー。コインの既定は「おもて」（ベイビィポケモンのルール）。"""
    state = H.build_test_state([{"active": {"card": STANTLER, "energy": [W]}, "bench": [PICHU], "hand": list(hand), "deck": [W] * 8},
                                {"active": defender, "bench": [H.RATTATA], "deck": [W] * 8}], current_player=0, turn_number=7)
    return under(H.with_coin_results(state, *(sides or (HD,))), key)


class IntimidateBabyTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, PATHS = 135, "0.452.0", "PC-NEO-TEXT-BABY-NOT-BASIC-ATTACK-LOCK", (NB1,), ("attack_lock_if_basic",)
    DOC, SHEET, CARDS = "play-convention-tr135-v0.452", "play-stop-decision-sheet-v0.450.md", (STANTLER, TYROGUE, PICHU)

    def stops(self):
        return [("tyrogue", board, LOCK, NB1), ("pichu", lambda key: board(key, defender=PICHU), LOCK, NB1)]

    def test_no_choice_and_no_effect(self):
        state = board(tr(135))
        done = apply_command(state, LOCK)
        target = done.players[1].active
        self.assertIsNone(done.decision)
        self.assertEqual((done.turn_number, target.persistent_effects, target.damage), (8, (), 0))
        (record,) = records(done, self.CONV)
        self.assertEqual((record["player"], record["source"], record["target_owner"], record["pokemon_id"]), (0, KEY, 1, target.pokemon_id))
        self.assertEqual(sum(e["kind"] == "coin_flip" for e in done.log), 1)  # ベイビィポケモンのルールのコインだけ
        self.audited(done)

    def test_failed_by_the_baby_rule(self):
        done = apply_command(board(tr(135), TL), LOCK)
        self.assertEqual((records(done, self.CONV), sum(e["kind"] == "attack_failed" for e in done.log)), ([], 1))
        self.audited(done)

    def test_other_targets_are_unchanged(self):
        """たねポケモン（ワザを選んで使えなくする）・進化ポケモン・ベイビィから進化したたねポケモン（当たらない）は、前の集合と同じログ。"""
        for name, defender, locks in (("basic", H.RATTATA, 1), ("evolved", {"card": H.HAUNTER, "evolved_from": H.GASTLY}, 0), ("grown", {"card": grown(), "evolved_from": TYROGUE}, 0)):
            with self.subTest(name=name):
                logs = []
                for n in (134, 135):
                    done = apply_command(board(tr(n), defender=defender), LOCK)
                    self.assertEqual(done.decision is not None, bool(locks))
                    if locks:
                        done = apply_command(done, ResolveDecision(0, done.decision.id, done.decision.options[:1]))
                    logs.append([dict(e) for e in done.log])
                    self.assertEqual(sum(e["kind"] == "persistent_effect_added" for e in done.log), locks)
                self.assertEqual(*logs)

    def test_other_scenes_of_the_question_still_stop(self):
        state = board(tr(135), hand=[COUPLE])
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", COUPLE)[0]))
            state = apply_command(state, PlayTrainer(0, H.uids(state, 0, "hand", COUPLE)[0]))
            apply_command(state, ResolveDecision(0, state.decision.id, (state.players[0].bench[0].pokemon_id,)))
        self.assertEqual(caught.exception.code, NB1)

    def game(self, side):
        """正式な対戦開始からの局: オドシシが、バルキーに「いかく」。次の番に、バルキーのワザを使える。"""
        g = Game((deck({STANTLER: 4}), deck({TYROGUE: 4, F: 20})), ((STANTLER, W), (TYROGUE, F)), conventions="CS-KYUURA-PLAY-TR135@1")
        g.place(0, STANTLER).place(1, TYROGUE).start().attach(0, W)
        g.state = H.with_coin_results(g.state, side)
        return g.do(LOCK).answer_all()

    def test_log_audit_from_the_start(self):
        for side, count in ((HD, 1), (TL, 0)):
            with self.subTest(side=side.value):
                g = self.game(side)
                self.assertEqual(len(records(g.state, self.CONV)), count)
                done = g.do(EndTurn(1)).state
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
                if count:  # 記録がなければ見つける
                    self.assertTrue(log_problems(rewritten(done, lambda log: log.pop(position(log, convention=self.CONV)))))

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(135)), LOCK)
        self.assertEqual(s2a_problems(done), [])
        edit = lambda **fields: lambda log: log[position(log, convention=self.CONV)].update(fields)
        target = done.players[1].active
        locked = {"kind": "persistent_effect_added", "player": 1, "pokemon": target.card, "pokemon_id": target.pokemon_id, "persistent_effect": "cannot_use_attack", "effect": KEY, "turn": 7}
        for label, change in (("player", edit(player=1)), ("owner", edit(target_owner=0)), ("source", edit(source=f"{STANTLER}#1")), ("pokemon", edit(pokemon_id=None)),
                              ("no_attack", lambda log: log.pop(position(log, kind="attack"))), ("locked", lambda log: log.insert(position(log, convention=self.CONV) + 1, locked))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
