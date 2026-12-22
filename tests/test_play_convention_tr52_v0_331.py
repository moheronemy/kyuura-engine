"""v0.331（docs/play-convention-tr52-v0.331.md）: オニスズメの「オウムがえし」で、受けたどく・「にげる」の禁止・ワザを使うときのコインの効果も、1 度だけ与える（OM1）プレイ用の続行規約
PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED@1（開発用の集合 CS-KYUURA-PLAY-TR52@1。v0.278 の規約と入れかえ）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.322.md の H4 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, UnsupportedError, UseAttack, apply_command
from kyuura_engine.persistent import attack_coin_checks
from kyuura_engine.state import CannotRetreat
from tests import helpers as H
from tests import test_play_convention_tr31_v0_278 as T31
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import s2a_problems

OM1 = T31.OM1
W = H.WATER
HEADS, TAILS = T31.HEADS, T31.TAILS
AURORA = ("PMCG5-023", (W, W), 0)  # カスミのパウワウの「アイスバーン」: ダメージと、次の相手の番の「にげる」の禁止
SMOKE = ("GD2-008", (W, W), 1)  # カスミのタッツーの「えんまく」: ダメージと、次の相手の番のコイン
INK = ("PMCG5-024", (W, W), 0)  # カスミのタッツーの「スミをかける」: コインが「おもて」なら、それ以後のコイン
TOXIC = ("neo3-040", (H.GRASS, H.GRASS), 0)  # ツボツボの「どくどくエキス」: コインが「おもて」なら、ダメージカウンターの数が 2 倍のどく
GROWL = ("PMCG2-029", (W,), 0)  # カラカラの「なきつく」: 次の番の、このカードへのダメージを減らす


def poisoned(state, player=1):
    return state.players[player].active.conditions.poison


class ReflectOnceTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 52, "0.331.0", "PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED", (OM1,), T31.ONCE_ID
    PATHS, DOC = ("poison", "retreat_lock", "attack_check"), "play-convention-tr52-v0.331"
    CARDS = (H.SPEAROW, *(c for c, _, _ in (AURORA, SMOKE, INK, TOXIC)))

    def stops(self):
        return [("poison", lambda key: T31.received(key, T31.POISON_STING, HEADS), T31.USE, OM1), ("retreat", lambda key: T31.received(key, AURORA), T31.USE, OM1),
                ("smoke", lambda key: T31.received(key, SMOKE), T31.USE, OM1)]

    def reflect(self, opponent, *sides):
        state = T31.received(tr(52), opponent, *sides)
        done = apply_command(H.with_coin_results(state, HEADS), T31.USE)  # オニスズメが受けたコインの効果（手順 4）は「おもて」
        (record,) = records(done, self.CONV)
        self.audited(done)
        return state, done, record["element"]

    def test_poison_has_the_same_amount(self):
        """どくの量（ツボツボの「どくどくエキス」は 2 倍の 20）は、受けたワザの説明どおり。次からのポケモンチェックでも続く。"""
        for opponent, amount in ((T31.POISON_STING, 10), (TOXIC, 20)):
            with self.subTest(card=opponent[0]):
                state, done, element = self.reflect(opponent, HEADS)
                self.assertEqual(element, "poison")
                checks = [e["amount"] for e in done.log[len(state.log):] if e["kind"] == "poison_damage" and e["player"] == 1]
                self.assertEqual(checks, [amount])
                self.assertTrue(poisoned(done))
                later = apply_command(done, EndTurn(1))
                self.assertEqual([e["amount"] for e in later.log[len(done.log):] if e["kind"] == "poison_damage" and e["player"] == 1], [amount])

    def test_the_retreat_lock_lasts_for_the_next_turn(self):
        state, done, element = self.reflect(AURORA)
        self.assertEqual(element, "retreat_lock")
        (lock,) = [e for e in done.players[1].active.persistent_effects if isinstance(e, CannotRetreat)]
        self.assertEqual((lock.source_player, lock.created_turn, lock.active_turn), (0, state.turn_number, state.turn_number + 1))
        self.assertFalse([e for e in apply_command(done, EndTurn(1)).players[1].active.persistent_effects if isinstance(e, CannotRetreat)])

    def test_the_coin_effect_keeps_its_terms(self):
        """「えんまく」は次の番だけ、「すなかけ」は 1 回で消え、「スミをかける」はそれ以後ずっと。「オウムがえし」では、もとのワザのコインを投げない。"""
        for opponent, sides, single, lasting in ((SMOKE, (), False, False), (T31.SAND_ATTACK, (), True, False), (INK, (HEADS,), False, True)):
            with self.subTest(card=opponent[0]):
                state, done, element = self.reflect(opponent, *sides)
                self.assertEqual(element, "attack_check")
                self.assertFalse([e for e in done.log[len(state.log):] if e["kind"] == "coin_flip" and e["source"] == "attack"])
                (check,) = attack_coin_checks(done, done.players[1].active)
                self.assertEqual((check.single_use, check.lasting, check.source_player), (single, lasting, 0))
                failed = apply_command(H.with_coin_results(done, TAILS), UseAttack(1, opponent[2]))
                self.assertIn("attack_failed", [e["kind"] for e in failed.log[len(done.log):]])
                self.audited(failed)

    def test_received_damage_comes_first(self):
        state, done, _ = self.reflect(AURORA)
        kinds = [e["kind"] for e in done.log[len(state.log):]]
        self.assertEqual(kinds[:5], ["attack", "convention_applied", "reflect_received", "damage", "persistent_effect_added"])

    def test_sleep_and_confusion_are_the_same_as_before(self):
        for opponent in (T31.SING, T31.SUPERSONIC, T31.CONFUSE_RAY):
            with self.subTest(card=opponent[0]):
                logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(T31.received(tr(n), opponent, HEADS), T31.USE).log] for n in (51, 52)]
                self.assertEqual(*logs)
                self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_nothing_lasting_is_unchanged(self):
        logs = [[dict(e) for e in apply_command(T31.received(tr(n), T31.TONGUE_WRAP, HEADS), T31.USE).log] for n in (51, 52)]
        self.assertEqual(*logs)

    def test_other_lasting_effects_still_stop(self):
        """ほかの続く効果（ワザの禁止など）は、この集合でも止まる。"""
        from kyuura_engine import conventions as C
        for path in ("attack_lock", "reduced_damage", "power_lock"):
            self.assertIsNone(C.continuation_for_path(T31.received(tr(52), SMOKE), OM1, path))
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(T31.received(tr(52), GROWL), T31.USE)
        self.assertEqual(caught.exception.code, OM1)

    def test_audit_detects_tampering(self):
        _, done, _ = self.reflect(SMOKE)
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_element", lambda log: log[at(log)].update(element="poison")), ("other_player", lambda log: log[at(log)].update(player=1)),
                              ("dropped", lambda log: log.pop(at(log))), ("old_convention", lambda log: log[at(log)].update(convention=T31.ONCE_ID)),
                              ("not_received", lambda log: log[position(log, kind="reflect_received")].update(effects=()))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
