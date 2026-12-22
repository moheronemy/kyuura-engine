"""v0.367（docs/play-convention-tr76-v0.367.md）: オニスズメの「オウムがえし」で、受けた「いやなおと」の「+20」の効果も、1 度だけ与える（OM1）プレイ用の続行規約
PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN@1（開発用の集合 CS-KYUURA-PLAY-TR76@1。v0.331 の規約と入れかえ）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J17 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, UnsupportedError, UseAttack, apply_command
from kyuura_engine.state import ReceivedAttackDamageBonus
from tests import helpers as H
from tests import test_play_convention_tr31_v0_278 as T31
from tests import test_play_convention_tr52_v0_331 as T52
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import log_problems, observation_problems, s2a_problems

OM1 = T31.OM1
SCREECH = ("neo1-050", (H.GRASS,), 0)  # イワークの「いやなおと」: 次の相手の番と、次の自分の番、受けるワザのダメージが「+20」


def bonuses(state, player=1):
    return [e for e in state.players[player].active.persistent_effects if isinstance(e, ReceivedAttackDamageBonus)]


def damages(new, old):
    return [e["amount"] for e in new.log[len(old.log):] if e["kind"] == "damage"]


class ReflectDamageTakenTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 76, "0.367.0", "PC-MIRROR-MOVE-REFLECT-ONCE-DAMAGE-TAKEN", (OM1,), "PC-MIRROR-MOVE-REFLECT-ONCE-EXTENDED"
    PATHS, DOC, SHEET = ("poison", "retreat_lock", "attack_check", "damage_taken"), "play-convention-tr76-v0.367", "play-stop-decision-sheet-v0.349.md"
    CARDS = (H.SPEAROW, SCREECH[0])

    def stops(self):
        return [("screech", lambda key: T31.received(key, SCREECH), T31.USE, OM1)]

    def reflected(self, key=None):
        state = T31.received(key or tr(76), SCREECH)
        return state, apply_command(state, T31.USE)

    def test_the_bonus_is_given_with_its_own_length(self):
        state, done = self.reflected()
        (record,) = records(done, self.CONV)
        self.assertEqual(record["element"], "damage_taken")
        (given,) = bonuses(done)
        self.assertEqual((given.amount, given.source_player, given.created_turn, given.active_turn, given.end_turn),
                         (20, 0, state.turn_number, state.turn_number + 1, state.turn_number + 2))
        self.assertEqual(damages(done, state), [])  # 「いやなおと」はダメージを与えないので、与えるダメージもない
        self.audited(done)

    def test_the_next_attack_does_twenty_more(self):
        """次の自分の番の「つつく」が「+20」される。その次の自分の番には、効果は残っていない。"""
        _, done = self.reflected()
        own = apply_command(done, EndTurn(1))
        plain = apply_command(T31.received(tr(76), SCREECH), EndTurn(0))
        base = apply_command(apply_command(plain, EndTurn(1)), UseAttack(0, 0))
        hit = apply_command(own, UseAttack(0, 0))
        self.assertEqual(damages(hit, own)[0] - [e["amount"] for e in base.log if e["kind"] == "damage"][-1], 20)
        self.audited(hit)
        later = own
        for player in (0, 1):
            later = apply_command(later, EndTurn(player))
        self.assertEqual(bonuses(later), [])

    def test_earlier_effects_are_the_same_as_before(self):
        for opponent in (T31.SING, T31.POISON_STING, T52.AURORA, T52.SMOKE):
            with self.subTest(card=opponent[0]):
                logs = [[{k: v for k, v in e.items() if k != "convention"} for e in apply_command(H.with_coin_results(T31.received(tr(n), opponent, T31.HEADS), T31.HEADS), T31.USE).log] for n in (75, 76)]
                self.assertEqual(*logs)
                self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_other_lasting_effects_still_stop(self):
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(T31.received(tr(76), T52.GROWL), T31.USE)
        self.assertEqual(caught.exception.code, OM1)

    def test_log_audit_from_the_start(self):
        """正式な対戦開始からの局で、与えた効果の期間・量を、受けたワザの登録と照らす監査も通る。書きかえると見つける。"""
        G = H.GRASS
        g = Game((deck({H.SPEAROW: 4, G: 8}), deck({SCREECH[0]: 4, G: 8})), ((H.SPEAROW, G, G, G), (SCREECH[0], G, G, G)), conventions="CS-KYUURA-PLAY-TR76@1")
        g.place(0, H.SPEAROW).place(1, SCREECH[0]).start()
        for _ in range(3):
            g.attach(0, G).end().attach(1, G).do(UseAttack(1, 0))
        done = g.do(UseAttack(0, 1)).state
        self.assertEqual(records(done, self.CONV)[-1]["element"], "damage_taken")
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        at = max(i for i, e in enumerate(done.log) if e["kind"] == "persistent_effect_added")
        self.assertTrue(log_problems(rewritten(done, lambda log: log[at].update(amount=30))))

    def test_audit_detects_tampering(self):
        _, done = self.reflected()
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_element", lambda log: log[at(log)].update(element="poison")), ("other_player", lambda log: log[at(log)].update(player=1)),
                              ("dropped", lambda log: log.pop(at(log))), ("old_convention", lambda log: log[at(log)].update(convention=self.REPLACES)),
                              ("not_received", lambda log: log[position(log, kind="reflect_received")].update(effects=()))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
