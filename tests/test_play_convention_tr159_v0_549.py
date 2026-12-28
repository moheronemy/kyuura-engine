"""v0.549（docs/play-convention-tr159-v0.549.md）: 「ぶきみなとおぼえ」で手札から出させられたアンノーンの、場に出した時の特殊能力を、入れ替える前に持ち主が使えるプレイ用の続行規約
PC-ATTACK-HAND-BENCH-REACTIONS@1（開発用の集合 CS-KYUURA-PLAY-TR159@1。v0.473 の規約と入れかえ）。

利用者の決定（2026-12-28。決定用の一覧 docs/play-stop-decision-sheet-v0.541.md の AD5 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import AttachEnergy, EndTurn, Phase, ResolveDecision, UseAttack, apply_command
from kyuura_engine import conventions as C
from kyuura_engine.legal_actions import ActionHost
from tests import helpers as H
from tests import test_play_convention_tr145_v0_473 as T145
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import log_problems, observation_problems, s2a_problems

HB1, HD, TL, HOUNDOOM, HOUNDOUR, ENTEI = T145.HB1, T145.HD, T145.TL, T145.HOUNDOOM, T145.HOUNDOUR, T145.ENTEI
E_UNOWN, R_UNOWN, I_UNOWN, V_UNOWN = "PF2-002", "PRN-035", "neo2-023", "neo4-053"  # ［ENGAGE］・［REASSURE］・［INCREASE］・［VANISH］
SWITCHES = ("forced_switch", "forced_switch_skipped")


def board(key, theirs=(E_UNOWN,), **kw):
    return T145.board(key, "howl", theirs=theirs, gym=kw.pop("gym", False), **kw)


def howl(state, pick=0):
    """「ぶきみなとおぼえ」を使い、``pick`` 番目のカードを選ぶ。"""
    state = apply_command(state, UseAttack(0, 0))
    return apply_command(state, ResolveDecision(0, state.decision.id, state.decision.options[pick:pick + 1]))


def answer(state, choices):
    return apply_command(state, ResolveDecision(state.decision.player, state.decision.id, tuple(choices)))


def card(state, player):
    return state.cards[state.players[player].active.card].card_id


class AttackHandEntryPowerTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 159, "0.549.0", "PC-ATTACK-HAND-BENCH-REACTIONS", (HB1,), T145.MinefieldTest.CONV
    PATHS, DOC, SHEET = ("minefield", "entry_power"), "play-convention-tr159-v0.549", "play-stop-decision-sheet-v0.541.md"
    CARDS = (HOUNDOOM, E_UNOWN, R_UNOWN, I_UNOWN, V_UNOWN)

    def stops(self):
        return []

    def test_strict_and_previous_sets_still_halt(self):
        for uid in (E_UNOWN, R_UNOWN, I_UNOWN, V_UNOWN):
            for key in (C.DEFAULT_SET, tr(158)):
                with self.subTest(uid=uid, key=key[0]):
                    done = apply_command(board(key, (uid,)), UseAttack(0, 0))
                    self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, HB1))

    def asked(self, uid, **kw):
        state = howl(board(tr(159), (uid, H.WATER, H.WATER), **kw))
        placed = state.players[1].bench[-1]
        self.assertEqual((state.decision.kind, state.decision.player, state.decision.options), ("entry_power", 1, (placed.pokemon_id,)))
        (record,) = records(state, self.CONV)
        self.assertEqual((record["player"], record["target_owner"], record["pokemon_id"], record["element"]), (0, 1, placed.pokemon_id, "entry_power"))
        self.audited(state)
        return state, placed

    def finished(self, state, uid):
        self.assertEqual((state.phase, state.current_player, card(state, 1)), (Phase.MAIN, 1, uid))
        kinds = [e["kind"] for e in state.log]
        self.assertEqual(sum(kinds.count(k) for k in SWITCHES), 1)
        self.assertEqual(kinds.count("attack"), 1)
        self.audited(state)

    def test_declined(self):
        for uid in (E_UNOWN, R_UNOWN, I_UNOWN, V_UNOWN):
            with self.subTest(uid=uid):
                state, _ = self.asked(uid)
                self.finished(answer(state, ()), uid)

    def test_engage(self):
        """おたがいに手札をもどすかを決めたあとに、入れ替える。"""
        state, placed = self.asked(E_UNOWN)
        state = answer(state, (placed.pokemon_id,))
        asked = []
        while state.decision is not None:
            asked.append(state.decision.player)
            self.audited(state)
            state = answer(state, state.decision.options[:1] if state.decision.options else ())
        self.assertEqual(sorted(asked), [0, 1])
        self.finished(state, E_UNOWN)
        self.assertEqual(len(state.players[0].hand), 4)

    def test_reassure(self):
        state, placed = self.asked(R_UNOWN, bench=({"card": E_UNOWN, "damage": 20},))
        self.finished(done := answer(state, (placed.pokemon_id,)), R_UNOWN)
        self.assertEqual([p.damage for p in done.players[1].bench], [0, 0])

    def test_vanish(self):
        """「おもて」で、対戦ポケモンのアンノーンを手札にもどす: 空いたバトル場に出してから、ワザの続き。出したポケモンを出したなら、入れ替えない。"""
        for side, bench in ((HD, (H.RATTATA,)), (TL, (H.RATTATA,))):
            for promote in (0, 1) if side is HD else (0,):
                with self.subTest(side=side.value, promote=promote):
                    state, placed = self.asked(V_UNOWN, opponent=E_UNOWN, bench=bench)
                    state = answer(H.with_coin_results(state, side), (placed.pokemon_id,))
                    while state.decision is not None:
                        self.audited(state)
                        d = state.decision
                        state = answer(state, d.options[promote:promote + 1] if d.kind == "promote_active" else d.options[:1])
                    self.finished(state, V_UNOWN)
                    kinds = [e["kind"] for e in state.log]
                    self.assertEqual("forced_switch_skipped" in kinds, side is HD and promote == 1)

    def test_no_chance_under_the_gas(self):
        """「かがくへんかガス」で力が消えていれば、機会はなく、そのまま入れ替える（規約の記録もない）。［INCREASE］は、出したあとのベンチに空きがなければ使えない。"""
        for uid, bench in ((E_UNOWN, ({"card": H.MUK, "evolved_from": H.GRIMER},)), (I_UNOWN, (H.RATTATA,) * 4)):
            with self.subTest(uid=uid):
                done = howl(board(tr(159), (uid, H.WATER), bench=bench))
                while done.decision is not None:
                    done = answer(done, ())
                self.finished(done, uid)

    def test_legal_actions(self):
        """操作の候補から、最後まで進められる。"""
        host = ActionHost.from_state(board(tr(159), (E_UNOWN, H.WATER)))
        host.game.submit(UseAttack(0, 0), submitter=0)
        host.invalidate()
        for _ in range(8):
            state = host.game.state
            if state.decision is None:
                break
            session = host.session(state.decision.player)
            found = session.candidates()
            candidate = found["candidates"][0]
            stage = session.inputs(found["game"], found["revision"], candidate["id"])["stages"][0]
            picks = [o["id"] for o in stage["options"]][:stage["count"]["max"]]
            self.assertTrue(session.check(found["game"], found["revision"], candidate["id"], picks)["valid"])
            session.submit(found["game"], found["revision"], candidate["id"], picks)
        self.finished(host.game.state, E_UNOWN)

    def test_other_reactions_still_stop(self):
        for name, theirs, kw in (("entei", (ENTEI,), {}), ("gym", (E_UNOWN,), {"gym": True})):
            with self.subTest(name=name):
                done = apply_command(board(tr(159), theirs, **kw), UseAttack(0, 0))
                self.assertEqual((done.phase, done.halt.code), (Phase.HALTED, HB1))
        provoked = apply_command(T145.board(tr(159), "provoke", theirs=(E_UNOWN, H.RATTATA), gym=False), UseAttack(0, 0))
        self.assertEqual(len(provoked.decision.context_value("unresolved_choices")), 1)  # ちょうはつ: アンノーンは選ぶと止める

    def test_earlier_path_is_the_same(self):
        for attack in ("provoke", "howl"):
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in T145.use(T145.board(tr(n), attack), (0,), sides=(TL,)).log] for n in (158, 159)]
            self.assertEqual(*logs)
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def test_audit_from_the_start_and_tampering(self):
        """正式な対戦開始からの局: 相手の手札のたねポケモンがアンノーン[E] だけのときに、「ぶきみなとおぼえ」を使う。"""
        need = [c for c in __import__("kyuura_engine.cards", fromlist=["load_card_pool"]).load_card_pool().definitions[HOUNDOOM].attacks[0].cost]
        g = Game((deck({HOUNDOUR: 4, HOUNDOOM: 4, "neo1-094": 4, H.WATER: 10}), deck({E_UNOWN: 4, H.CHANSEY: 1})), ((HOUNDOUR, HOUNDOOM, *["neo1-094"] * len(need)), (E_UNOWN, H.CHANSEY)),
                 conventions="CS-KYUURA-PLAY-TR159@1")
        g.place(0, HOUNDOUR).place(1, H.CHANSEY).start()
        g.do(AttachEnergy(0, g.uid(0, "neo1-094"), g.active(0).card)).end(2).evolve(0, HOUNDOOM)
        for _ in range(len(need) - 1):
            g.do(AttachEnergy(0, g.uid(0, "neo1-094"), g.active(0).card)).end(2)
        done = g.do(UseAttack(0, 0)).answer_all().state
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("owner", lambda log: log[at(log)].update(target_owner=0)), ("other", lambda log: log[at(log)].update(pokemon_id=1)), ("element", lambda log: log[at(log)].update(element="minefield")),
                              ("late", lambda log: log.append(log.pop(at(log)))), ("no_answer", lambda log: log.pop(position(log, kind="pokemon_power")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
