"""v0.364（docs/play-convention-tr73-v0.364.md）: ピジョンの「オウムがえし」は、出すワザの「…の時だけ、使える」の条件をみたしていなくても、そのワザを出せる（MM2）プレイ用の続行規約
PC-MIRROR-MOVE-REQUIREMENTS-NOT-REQUIRED@1（開発用の集合 CS-KYUURA-PLAY-TR73@1。v0.266 の規約と入れかえ）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J6 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import UnsupportedError, UseAttack, apply_command
from tests import helpers as H
from tests import test_play_convention_tr19_v0_266 as T19
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import s2a_problems

MM2, USE, NIDORAN = T19.MM2, UseAttack(0, T19.MIRROR_MOVE), "PMCG6-004"  # サカキのニドラン♂（いかりのいちげき: ダメージカウンターが 2 つ以上のっているときだけ、使える）


def strike(key):
    """ダメージカウンターが 2 つのったサカキのニドラン♂の「いかりのいちげき」を受けた、ダメージカウンターが 2 つ未満かもしれないピジョンの番。"""
    from kyuura_engine.cards import load_card_pool

    definition = load_card_pool().definitions[NIDORAN]
    index = next(a.index for a in definition.attacks if "ときだけ、使える" in (a.text_ja or ""))
    cost = [H.FIGHTING if c.value == "fighting" else H.GRASS for c in definition.attacks[index].cost]
    return T19.received(key, T19.M.mon(NIDORAN, cost, damage=20), index)


class RequirementsTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 73, "0.364.0", "PC-MIRROR-MOVE-REQUIREMENTS-NOT-REQUIRED", (MM2,), T19.CONV_ID
    PATHS, DOC, SHEET = ("usage_condition",), "play-convention-tr73-v0.364", "play-stop-decision-sheet-v0.349.md"
    CARDS = ("PMCG1-066", "PMCG6-060", NIDORAN)

    def stops(self):
        return [("drill_hole", T19.condition_not_met, USE, MM2)]

    def test_drill_hole_deals_its_damage(self):
        state = T19.condition_not_met(tr(73))
        done = apply_command(state, USE)
        log = done.log[len(state.log):]
        self.assertEqual([e["copied_attack"] for e in log if e["kind"] == "copy_attack"], ["ドリルホール"])
        self.assertEqual([dict(e["steps"])["1 基本となる計算"] for e in log if e["kind"] == "damage"], [60])
        found = records(done, self.CONV)
        self.assertIn("usage_condition", [r.get("element") for r in found])
        self.audited(done)

    def test_counter_condition(self):
        """「ダメージカウンターが 2 つ以上のっているときだけ、使える」も同じ。みたしていれば、記録はない。"""
        state = strike(tr(73))
        met = state.players[0].active.damage >= 20
        done = apply_command(state, USE)
        self.assertEqual([r.get("element") for r in records(done, self.CONV) if r.get("element")], [] if met else ["usage_condition"])
        self.assertIn("copy_attack", [e["kind"] for e in done.log[len(state.log):]])
        self.audited(done)

    def test_energy_is_the_same_as_before(self):
        for build in (T19.energy_short, T19.with_coin):
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in T19.use(build(tr(n)), T19.TAILS).log] for n in (72, 73)]
            self.assertEqual(*logs)
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_conditions_with_their_own_processing_still_stop(self):
        """はがしてすてるカードがないワザなど、条件が処理もかねるものは、1 つ前の集合と同じ。"""
        from kyuura_engine import ResolveDecision

        for n in (72, 73):
            state = T19.received(tr(n), T19.M.mon("PMCG6-043", (H.PSYCHIC,)), 0)  # ナツメのケーシィの「エネループ」（「超」エネルギーカードを手札にもどす）
            while state.decision is not None:
                state = apply_command(state, ResolveDecision(state.decision.player, state.decision.id, state.decision.options[:1]))
            with self.assertRaises(UnsupportedError) as caught:
                apply_command(state, USE)
            self.assertEqual(caught.exception.code, MM2)

    def test_audit_detects_tampering(self):
        done = apply_command(T19.condition_not_met(tr(73)), USE)
        self.assertEqual(s2a_problems(done), [])
        at = lambda log: position(log, convention=self.CONV, element="usage_condition")
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_attack", lambda log: log[at(log)].update(source="PMCG1-066#0")),
                              ("other_element", lambda log: log[at(log)].update(element="energy")), ("twice", lambda log: log.insert(at(log), dict(log[at(log)]))),
                              ("not_copied", lambda log: log.pop(position(log, kind="copy_attack")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
