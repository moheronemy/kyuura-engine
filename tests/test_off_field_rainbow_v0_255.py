"""v0.255（docs/off-field-rainbow-v0.255.md）: 場の外（手札・山札・トラッシュ）のレインボーエネルギーは、説明の「「X」エネルギーカード」に当たらない。

v0.58〜v0.254 は、手札・山札・トラッシュのレインボーエネルギーが「「X」エネルギーカード」に当たるかが決まらないので RB2（``UNRESOLVED_RAINBOW_ATTACH_AS_TYPE``）・
FV1（``UNRESOLVED_FERVOR_RAINBOW_ENERGY``）で止めた。v0.255 からは、色のない特殊エネルギーカードとして扱い、選べるものに入れない・数えない・手札に加えない（プレイ用の実装解釈。
``effects.OFF_FIELD_RAINBOW_RULE``。当時の直接の裁定は未確認。研究の問い RB2・FV1 は未解決のまま）。既定の動作を変えたので、厳密な規約の集合でも同じ。

変えていないもの: 場についているレインボーエネルギー（RB1・RB3・RB4）、トラッシュから手札に加える「「X」エネルギーカード」（RB5。``UNRESOLVED_RAINBOW_RECOVER_AS_TYPE``）、
山札の「「X」エネルギーカード」の枚数が足りないかもしれないときの FC1、選べるカードを確かめられないときの PW3。

盤面は構築盤面（``build_test_state``）と、そこからの合法なコマンド。双子（山札とうらのサイドの入れかえ）はテストだけの操作。
"""

from __future__ import annotations

import json
import pathlib
import re
import unittest

from kyuura_engine import IllegalActionError, ResolveDecision, UnsupportedError, UseAttack, UsePokemonPower, apply_command
from kyuura_engine import effects as E
from kyuura_engine.resolution.preflight import PREFLIGHT_MODES
from kyuura_engine.resolution.questions import QUESTIONS
from tests import helpers as H
from tests import test_deck_search_stop_oracles_v0_151 as V151
from tests import test_search_recovery_trainers_v0_73 as V73
from tests.helpers import apply_kernel, build_test_state
from tests.log_audit import command_outcome, twin_command_problems
from tests.test_deck_content_prechecks_v0_147 import SETS, swap_hidden

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "off-field-rainbow-v0.255.md"
RB1, RB2, FV1, RB5, FC1 = ("UNRESOLVED_RAINBOW_ENERGY_TYPE", "UNRESOLVED_RAINBOW_ATTACH_AS_TYPE", "UNRESOLVED_FERVOR_RAINBOW_ENERGY",
                           "UNRESOLVED_RAINBOW_RECOVER_AS_TYPE", "UNRESOLVED_STATED_CARDS_SHORT")
RAINBOW, W, F, L, P = H.RAINBOW_ENERGY, H.WATER, H.FIRE, H.LIGHTNING, H.PSYCHIC
BLASTOISE, SQUIRTLE, WARTORTLE = "PMCG1-032", "PMCG1-023", "PMCG1-027"
LT_SURGES_PIKACHU, BLAINES_VULPIX, QUILAVA, MISTYS_STARMIE, MISTYS_STARYU = "GD3-002", "GD5-003", H.DARK_QUILAVA_NEO4, "GD2-014", "GD2-013"
VIEWERS = (0, 1, None)


def state_of(me, *, conventions=None):
    from kyuura_engine import conventions as C

    state = build_test_state([me, {"active": H.RATTATA, "bench": [H.RATTATA], "deck": [W] * 10}], turn_number=7, current_player=0)
    if conventions is not None:
        state.conventions = C.registered_identity(C.parse_key(conventions))
    return state


def mon(card, energy=(), **extra):
    return {"card": card, "energy": list(energy), **extra}


def uids(state, card_id, zone, player=0):
    return [u for u in getattr(state.players[player], zone) if state.cards[u].card_id == card_id]


class HandTest(unittest.TestCase):
    """手札のレインボーエネルギーは「「水」エネルギーカード」ではない（［あまごい］で選べない。ゲーム上できない操作として断る）。"""

    def test_rain_dance_refuses_a_rainbow_and_takes_a_water(self):
        for conventions in SETS:
            with self.subTest(conventions=conventions):
                state = state_of({"active": mon(BLASTOISE, evolved_from=[SQUIRTLE, WARTORTLE]), "hand": [RAINBOW, W], "deck": [W] * 10}, conventions=conventions)
                b = state.players[0].active
                rainbow, water = uids(state, RAINBOW, "hand")[0], uids(state, W, "hand")[0]
                with self.assertRaises(IllegalActionError) as caught:
                    apply_kernel(state, UsePokemonPower(0, b.pokemon_id, 0, energy=rainbow, target=b.pokemon_id))
                self.assertEqual(caught.exception.code, "NOT_BASIC_ENERGY")
                done = apply_kernel(state, UsePokemonPower(0, b.pokemon_id, 0, energy=water, target=b.pokemon_id))
                self.assertEqual(done.players[0].active.energy, [water])
                self.assertIn(rainbow, done.players[0].hand)


class DeckTest(unittest.TestCase):
    """山札のレインボーエネルギーは選べるものに入れない。山札・うらのサイドのどちらにあっても、宣言の結果は同じ（配分を読まない）。"""

    def test_eight_attach_paths_accept_and_do_not_offer_the_rainbow(self):
        for case in V151.RB2_CASES:
            with self.subTest(case=case.name):
                s = V151.board(case, [case.energy] * 10 + [RAINBOW, P])
                twin = swap_hidden(s, RAINBOW)
                self.assertEqual(twin_command_problems([s, twin], [UseAttack(0, 0)], viewers=VIEWERS, owner_knowledge=True, until_public_difference=False), [])
                self.assertEqual(V151.declare(s), ("accepted",))
                x = apply_command(s, UseAttack(0, 0))
                self.assertIsNotNone(x.decision)
                if x.decision.options and x.decision.options[0] in x.players[0].deck:  # 山札のカードを選ぶ決定（控えを先に選ぶ経路は、そのあとで確かめる）
                    self.assertEqual({x.cards[u].card_id for u in x.decision.options}, {case.energy})
                self.assertEqual(tuple(x.decision.context_value("unresolved_choices", ())), ())
                self.assertIsNone(x.decision.context_value("unresolved_code"))

    def test_rainbow_does_not_make_up_a_short_count(self):
        # ゆうでん（「おもて」の数ぶんの「雷」エネルギーカード）: レインボーエネルギーは枚数に数えない。足りないかもしれなければ FC1（v0.254 までは RB2）
        short = V151.board(V151.YUUDEN, [L] * 8 + [RAINBOW, P])
        self.assertEqual(V151.declare(short)[:2], ("UnsupportedError", FC1))
        self.assertEqual(V151.declare(swap_hidden(short, RAINBOW))[:2], ("UnsupportedError", FC1))
        none = V151.board(V151.YUUDEN, [RAINBOW] + [P] * 5)  # 「雷」エネルギーカードがどこにもない: 選べるもののない決定（止めない）
        x = apply_command(none, UseAttack(0, 0))
        self.assertEqual(x.decision.options, ())


class DiscardTest(unittest.TestCase):
    """トラッシュのレインボーエネルギーは選べるものに入れない（トラッシュは公開。宣言の前に止めない）。"""

    def test_attach_from_discard_offers_only_the_typed_basic_energy(self):
        for mode in PREFLIGHT_MODES:
            with self.subTest(mode=mode):
                state = state_of({"active": mon(LT_SURGES_PIKACHU, (L,)), "bench": [H.RATTATA], "deck": [W] * 10, "discard": [L, RAINBOW]})
                asking = apply_kernel(state, UseAttack(0, 0), preflight=mode)
                self.assertEqual(asking.decision.options, tuple(uids(state, L, "discard")))
                done = apply_kernel(asking, ResolveDecision(0, asking.decision.id, asking.decision.options))
                self.assertEqual(uids(done, RAINBOW, "discard"), uids(state, RAINBOW, "discard"))

    def test_only_a_rainbow_in_the_discard_gives_nothing_to_attach(self):
        state = state_of({"active": mon(LT_SURGES_PIKACHU, (L,)), "bench": [H.RATTATA], "deck": [W] * 10, "discard": [RAINBOW]})
        done = apply_kernel(state, UseAttack(0, 0))
        after = done if done.decision is None else apply_kernel(done, ResolveDecision(0, done.decision.id, ()))
        self.assertEqual(uids(after, RAINBOW, "discard"), uids(state, RAINBOW, "discard"))
        self.assertEqual(after.players[0].active.energy if after.players[0].active else [], state.players[0].active.energy)


class MillTest(unittest.TestCase):
    """山札の上からトラッシュしたレインボーエネルギーは、「「X」エネルギーカード」として手札に加えない・数えない（山札・サイドにあっても使う前に止めない）。"""

    def test_fervor_returns_only_fire(self):
        state = V73.board([V73.FERVOR], deck=[V73.FIRE, RAINBOW, V73.FIRE, V73.WATER])
        top = list(state.players[0].deck[:3])
        done = V73.play(state, V73.FERVOR)
        fire = [u for u in top if state.cards[u].card_id == V73.FIRE]
        rainbow = [u for u in top if state.cards[u].card_id == RAINBOW]
        self.assertTrue(all(u in done.players[0].hand for u in fire))
        self.assertTrue(all(u in done.players[0].discard for u in rainbow))
        self.assertIsNone(done.decision)

    def test_fervor_with_only_a_rainbow_among_the_three(self):
        state = V73.board([V73.FERVOR], deck=[V73.WATER, RAINBOW, V73.WATER, V73.FIRE])
        hand = len(state.players[0].hand)
        done = V73.play(state, V73.FERVOR)
        self.assertEqual(len(done.players[0].hand), hand - 1)  # 熱血!を使っただけ（手札に加えるカードはない）
        self.assertEqual(len(done.players[0].deck), 1)

    def test_magma_rush_does_not_count_the_rainbow(self):
        for deck, amount in (([F, RAINBOW, F, W, W, W, W], 40), ([RAINBOW, RAINBOW, W, W, W, W, W], 0)):
            with self.subTest(deck=deck[:3]):
                state = state_of({"active": mon(QUILAVA, (F, F), evolved_from=[H.CYNDAQUIL_PF1]), "bench": [H.RATTATA], "deck": deck})
                done = apply_kernel(state, UseAttack(0, 1))
                damage = [e for e in done.log[len(state.log):] if e["kind"] == "damage"]
                self.assertEqual([e["steps"][0][1] for e in damage] if damage else [0], [amount])


class KeptStopsTest(unittest.TestCase):
    """変えていない停止。"""

    def test_field_rainbow_still_stops_rb1(self):
        state = state_of({"active": mon(MISTYS_STARMIE, (W, RAINBOW), evolved_from=[MISTYS_STARYU]), "bench": [H.RATTATA], "deck": [W] * 10})
        with self.assertRaises(UnsupportedError) as caught:
            apply_kernel(state, UseAttack(0, 0))
        self.assertEqual(caught.exception.code, RB1)

    def test_recover_from_discard_still_stops_rb5(self):
        # おにびあつめ（トラッシュの「炎」エネルギーカードを手札に加える）は、利用者の決定（G3: D5・D8）の対象のコードではないので、今までどおり RB5 で止める
        state = state_of({"active": mon(BLAINES_VULPIX, (F,)), "bench": [H.RATTATA], "deck": [W] * 10, "discard": [F, F, F, RAINBOW]})
        self.assertEqual(command_outcome(state, UseAttack(0, 1))[0][:2], ("UnsupportedError", RB5))

    def test_questions_stay_as_research_records(self):
        self.assertEqual((QUESTIONS["rainbow_attach_type"].code, QUESTIONS["milled_rainbow_energy"].code), (RB2, FV1))
        self.assertEqual((E.RAINBOW_ATTACH_CODE, E.FERVOR_RAINBOW_CODE), (RB2, FV1))
        self.assertIn("場の外", E.OFF_FIELD_RAINBOW_RULE)


class NotRaisedTest(unittest.TestCase):
    """RB2・FV1 を投げる経路がエンジンに残っていない（定数と問いの定義だけ）。"""

    def test_engine_sources_do_not_raise_the_two_codes(self):
        package = ROOT / "kyuura_engine"
        for path in [*sorted(package.glob("*.py")), *sorted((package / "resolution").glob("*.py"))]:
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIsNone(re.search(r"question\(\s*\"(rainbow_attach_type|milled_rainbow_energy)\"", text))
                self.assertIsNone(re.search(r"UnsupportedError\(\s*(E\.)?(RAINBOW_ATTACH_CODE|FERVOR_RAINBOW_CODE)", text))
                for name in ("rainbow_attach_error", "rainbow_possible_in_deck_error", "deck_rainbow_possible", "double_attach_rainbow_check",
                             "rainbow_attach_question", "rainbow_deck_attach_question"):
                    self.assertNotIn(name, text)

    def test_stop_ledger_counts_both_as_not_raised(self):
        ledger = json.loads((ROOT / "docs" / "stop-policy-classification.json").read_text(encoding="utf-8"))
        for code in (RB2, FV1):
            with self.subTest(code=code):
                entry = next(e for e in ledger["entries"] if e["id"] == code)
                self.assertEqual((entry["entry_kind"], entry["status"]), ("research_stop_code", "historical"))
                self.assertEqual([s["mechanism"] for s in entry["current_stop"]], ["not_raised"])
                self.assertIn("v0.255", entry["status_basis"])
                self.assertTrue(entry["research"]["in_stop_table"])  # 研究の問いは残す
        recover = next(e for e in ledger["entries"] if e["id"] == RB5)
        self.assertEqual(recover["status"], "active")

    def test_diagnostic_catalog_drops_both(self):
        catalog = (ROOT / "kyuura_engine" / "data" / "diagnostic_catalog.json").read_text(encoding="utf-8")
        for code in (RB2, FV1):
            self.assertNotIn(code, catalog)
        self.assertIn(RB5, catalog)


class DocumentTest(unittest.TestCase):
    def test_version_and_document(self):
        text = DOC.read_text(encoding="utf-8")
        data = json.loads(DOC.with_suffix(".json").read_text(encoding="utf-8"))
        self.assertEqual((data["engine_version"], data["rule"]["kind"]), ("0.255.0", "play_implementation_interpretation"))
        self.assertEqual(sorted(data["rule"]["stop_codes_no_longer_raised"]), sorted([RB2, FV1]))
        self.assertEqual(data["rule"]["stop_codes_kept"], [RB5])
        for phrase in ("OFF_FIELD_RAINBOW_RULE", "RESOLVED_BY_PLAY_INTERPRETATION", "not_raised", RB2, FV1, RB5, "実装解釈", "2026-12-16", "d6efa12", "70b8887", "75af822"):
            self.assertIn(phrase, text)
        self.assertEqual(data["commits"], {"engine": "70b8887", "version": "75af822"})
        self.assertEqual(data["audit_context"]["rejections"], {FV1: 49, RB2: 38})
        self.assertFalse(data["audit_context"]["rerun_in_this_version"])
        self.assertNotIn("\r", text)


if __name__ == "__main__":
    unittest.main()
