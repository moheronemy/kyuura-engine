"""v0.279（docs/copied-lasting-effects-v0.279.md）: 番をまたぐ効果を与えるワザのうち、写したポケモンのカードにないワザを指さない 4 つの要素（返す効果・「どくをだす」・
相手のワザを使えなくする効果・「おいうち」）を、相手のワザとして使えるようにした（v0.278 までは、エンジンの未対応 ``UNSUPPORTED_COPIED_ATTACK``・
``UNSUPPORTED_MIRROR_MOVE_ATTACK``）。

ルールの読み方は変えていない（「相手のワザを自分のワザとして使う」ときの「このカード」はワザを使ったポケモン。v0.31 から）。続行規約ではなく、どの規約の集合でも同じ動作。
効果を与えたワザを印刷したカードは、v0.49 の ``attack_card`` で記録する（書き出しの形は v0.49 のまま）。写したポケモンのカードにないワザを指す効果（「あわあわ」・
「メガバーン」・「つるぎのまい」・「ロックオン」）は、未対応のまま。盤面は ``build_test_state`` で作った 1 か所の規定を確かめるためのもので、自然な対戦の結果ではない。
"""

from __future__ import annotations

import json
import pathlib
import unittest

from kyuura_engine import PlayTrainer, UnsupportedError
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import IllegalActionError
from kyuura_engine.resolution import programs as P
from kyuura_engine.state import PursuitOnRetreat
from tests import helpers as H
from tests.helpers import apply_kernel
from tests.test_retreat_return_active_powers_v0_117 import MURKROW, answer, attack, audited, board, mon, new_events, retreat
from tests.test_unown_family_powers_v0_96 import snap

ROOT = pathlib.Path(__file__).resolve().parent.parent
HD, TL = CoinSide.HEADS, CoinSide.TAILS
W, F, R = H.WATER, H.FIGHTING, H.FIRE
KAKUNA, MAGNEMITE = "neo2-007", "neo2-043"
KAKUNA_MON = {"card": KAKUNA, "energy": [], "evolved_from": ["neo2-002"]}
METRONOME = 1  # ピッピの「ゆびをふる」の位置
COPY_UNSUPPORTED = "UNSUPPORTED_COPIED_ATTACK"
LIFTED = (P.SelfRetaliation, P.SelfSecretePoison, P.OpponentAttackLock, P.OpponentPursuitOnRetreat)
KEPT = (P.SelfNextTurnAttackDamage, P.SelfAttackLock, P.SelfFailureWaiver)
# 相手はベンチのエビワラーと入れ替えて「ジャブ」（20。ピッピの弱点で 40）を使う
PUNCHER = {"opponent_bench": (mon(H.HITMONCHAN, (F,)), mon(H.RATTATA)), "opponent_hand": (H.SWITCH,)}


def copied(opponent, choice, *coins, **kw):
    """7 番にピッピが「ゆびをふる」で相手の ``choice`` 番目のワザを使ったあと（8 番・相手の番）。"""
    state = board(mon(H.CLEFAIRY, (W, W, W)), opponent=opponent, **kw)
    waiting = attack(state, METRONOME)
    assert choice not in waiting.decision.context_value("unsupported_choices", ())
    return state, answer(waiting, (choice,), *coins)


def punch(state, *coins):
    """相手が「ポケモンいれかえ」でエビワラーを出して、「ジャブ」を使う。"""
    card = next(u for u in state.players[1].hand if state.cards[u].card_id == H.SWITCH)
    state = apply_kernel(state, PlayTrainer(1, card))
    while state.decision is not None:
        state = answer(state, (state.decision.options[0],))
    return state, attack(state, 0, *coins)


class RetaliationTest(unittest.TestCase):
    CASES = (("ほのおのかべ", mon(H.ROCKETS_MOLTRES, (R,)), 0, 10), ("こうらがえし", mon(H.DARK_WARTORTLE, (W,), evolved_from=H.ROCKET_SQUIRTLE), 1, 40),
             ("クロスカウンター", mon(H.ROCKETS_HITMONCHAN, (F,)), 0, 80))

    def test_the_copier_holds_the_effect_and_returns_damage(self):
        for name, opponent, index, amount in self.CASES:
            with self.subTest(attack=name):
                _, given = copied(opponent, index, **PUNCHER)
                [effect] = given.players[0].active.persistent_effects
                self.assertEqual((type(effect).__name__, effect.attack_card, effect.attack_index, effect.source_card),
                                 ("Retaliation", opponent["card"], index, given.players[0].active.card))
                self.assertEqual((effect.created_turn, effect.active_turn), (7, 8))
                audited(self, given)
                before, hit = punch(given, HD)
                [fired] = new_events(before, hit, "retaliation")
                self.assertEqual((fired["amount"], fired["effect"], fired["pokemon_id"]), (amount, f"{opponent['card']}#{index}", given.players[0].active.pokemon_id))
                returned = [e for e in new_events(before, hit, "damage") if e.get("retaliation")]
                self.assertEqual([(e["player"], e["amount"]) for e in returned], [(1, amount)])
                audited(self, hit)

    def test_cross_counter_tails_returns_nothing(self):
        _, given = copied(mon(H.ROCKETS_HITMONCHAN, (F,)), 0, **PUNCHER)
        before, hit = punch(given, TL)
        self.assertEqual(new_events(before, hit, "retaliation"), [])

    def test_the_log_names_the_copied_attack(self):
        state, given = copied(mon(H.ROCKETS_MOLTRES, (R,)), 0)
        [copy] = new_events(state, given, "copy_attack")
        [added] = new_events(state, given, "persistent_effect_added")
        self.assertEqual((copy["effect"], copy["copied"], added["effect"], added["pokemon_id"]),
                         (f"{H.CLEFAIRY}#1", f"{H.ROCKETS_MOLTRES}#0", f"{H.ROCKETS_MOLTRES}#0", state.players[0].active.pokemon_id))


class SecretePoisonTest(unittest.TestCase):
    def test_the_copier_poisons_the_attacker_and_damages_the_bench(self):
        _, given = copied(KAKUNA_MON, 0, **PUNCHER)
        [effect] = given.players[0].active.persistent_effects
        self.assertEqual((effect.kind, effect.attack_card, effect.attack_index, effect.amount), ("secrete_poison", KAKUNA, 0, 10))
        before, hit = punch(given)
        [fired] = new_events(before, hit, "secrete_poison")
        self.assertEqual((fired["effect"], fired["trigger"], fired["received_damage"]), (f"{KAKUNA}#0", f"{H.HITMONCHAN}#0", 40))
        self.assertIsNotNone(hit.players[1].active.conditions.poison)
        bench = [e for e in new_events(before, hit, "damage") if e.get("secrete_poison")]
        self.assertEqual([(e["player"], e["amount"], e["weakness"]) for e in bench], [(1, 10, False), (1, 10, False)])
        audited(self, hit)

    def test_same_result_in_every_preflight_mode_and_after_a_copy(self):
        state = board(mon(H.CLEFAIRY, (W, W, W)), opponent=KAKUNA_MON)
        results = set()
        for mode in ("derived", "legacy", "derived_full"):
            waiting = apply_kernel(state.clone(), H.UseAttack(0, METRONOME), preflight=mode)
            done = apply_kernel(waiting, H.ResolveDecision(0, waiting.decision.id, (0,)), preflight=mode)
            results.add(json.dumps(snap(done), sort_keys=True, default=repr))
        self.assertEqual(len(results), 1)


class OpponentAttackLockTest(unittest.TestCase):
    def test_amnesia_locks_the_chosen_attack_of_the_opponent(self):
        state = board(mon(H.CLEFAIRY, (W, W, W)), opponent=mon(H.MISTYS_POLIWAG, (W, W)))
        waiting = attack(state, METRONOME)
        self.assertEqual(waiting.decision.context_value("unsupported_choices"), (0,))  # 「あわあわ」は未対応のまま
        choosing = answer(waiting, (1,))
        self.assertEqual((choosing.decision.kind, choosing.decision.player, choosing.decision.options), ("select_opponent_attack", 0, (0, 1)))
        locked = answer(choosing, (0,))
        [effect] = locked.players[1].active.persistent_effects
        self.assertEqual((effect.kind, effect.attack_card, effect.attack_index, effect.target_attack_index, effect.source_card),
                         ("cannot_use_attack", H.MISTYS_POLIWAG, 1, 0, state.players[0].active.card))
        audited(self, locked)
        with self.assertRaises(IllegalActionError) as raised:
            attack(locked, 0, HD)
        self.assertEqual(raised.exception.code, "ATTACK_LOCKED")
        attack(locked, 1, HD)  # 選ばなかったワザは使える

    def test_disable_flips_its_coin(self):
        for coin, count in ((HD, 1), (TL, 0)):
            with self.subTest(coin=coin):
                state = board(mon(H.CLEFAIRY, (W, W, W)), opponent=mon(H.VENONAT_ES3, (H.GRASS,)))
                done = answer(attack(state, METRONOME), (0,), coin)
                while done.decision is not None:
                    done = answer(done, (done.decision.options[0],))
                self.assertEqual(len([e for e in done.players[1].active.persistent_effects if e.kind == "cannot_use_attack"]), count)
                audited(self, done)

    def test_pidgeottos_mirror_move_repeats_amnesia(self):
        """ピジョンの「オウムがえし」も同じ確かめ（``copy_status``）を使う（v0.278 までは ``UNSUPPORTED_MIRROR_MOVE_ATTACK``）。"""
        state = board(mon(H.PIDGEOTTO, (W, W, W), evolved_from=H.PIDGEY), opponent=mon(H.MISTYS_POLIWAG, (W, W)), current=1, turn=6)
        received = answer(attack(state, 1), (0,))  # 相手の「ドわすれ」で、ピジョンの「ふきとばし」が使えなくなる
        choosing = attack(received, 1)
        self.assertEqual(choosing.decision.kind, "select_opponent_attack")
        done = answer(choosing, (0,))
        [copy] = new_events(received, done, "copy_attack")
        self.assertEqual((copy["copied"], copy["received_turn"]), (f"{H.MISTYS_POLIWAG}#1", 6))
        [effect] = done.players[1].active.persistent_effects
        self.assertEqual((effect.kind, effect.attack_card, effect.target_attack_index), ("cannot_use_attack", H.MISTYS_POLIWAG, 0))
        audited(self, done)


class PursuitTest(unittest.TestCase):
    def test_the_opponent_takes_damage_when_it_retreats(self):
        _, given = copied(mon(MURKROW, (F, F)), 1)
        defender = given.players[1].active
        [effect] = [e for e in defender.persistent_effects if isinstance(e, PursuitOnRetreat)]
        self.assertEqual((effect.amount, effect.attack, effect.source_card), (10, f"{MURKROW}#1", given.players[0].active.card))
        after = retreat(given)
        [event] = new_events(given, after, "pursuit_damage")
        self.assertEqual((event["amount"], event["target_pokemon_id"], event["attack"]), (10, defender.pokemon_id, f"{MURKROW}#1"))
        audited(self, after)


class StillUnsupportedTest(unittest.TestCase):
    """写したポケモンのカードにないワザを指す効果は、今までどおり未対応（状態を変える前に止める）。"""

    CASES = (("あわあわ", mon(H.MISTYS_POLIWAG, (W, W)), 0), ("つるぎのまい", mon(H.SCYTHER, (W, W)), 0), ("ロックオン", mon(MAGNEMITE, (W, W)), 0))

    def test_choosing_them_stops(self):
        for name, opponent, index in self.CASES:
            with self.subTest(attack=name):
                state = board(mon(H.CLEFAIRY, (W, W, W)), opponent=opponent)
                waiting = attack(state, METRONOME)
                self.assertIn(index, waiting.decision.context_value("unsupported_choices"))
                with self.assertRaises(UnsupportedError) as raised:
                    answer(waiting, (index,))
                self.assertEqual(raised.exception.code, COPY_UNSUPPORTED)

    def test_mega_burn_stops_before_the_declaration(self):
        state = board(mon(H.CLEFAIRY, (W, W, W)), opponent=mon(H.SABRINAS_ALAKAZAM, (W, W), evolved_from=[H.SABRINAS_ABRA, H.SABRINAS_KADABRA]))
        before = snap(state)
        with self.assertRaises(UnsupportedError) as raised:
            attack(state, METRONOME)
        self.assertEqual(raised.exception.code, COPY_UNSUPPORTED)
        self.assertEqual(snap(state), before)

    def test_which_elements_keep_the_limit(self):
        for cls in LIFTED:
            self.assertNotIn("copy_problem", vars(cls), cls.__name__)
        for cls in KEPT:
            self.assertIn("copy_problem", vars(cls), cls.__name__)


class DocumentTest(unittest.TestCase):
    def test_document_and_json(self):
        doc = (ROOT / "docs" / "copied-lasting-effects-v0.279.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "copied-lasting-effects-v0.279.json").read_text(encoding="utf-8"))
        self.assertEqual([e["element"] for e in data["lifted"]], [cls.__name__ for cls in LIFTED])
        self.assertEqual([e["element"] for e in data["kept"]], [cls.__name__ for cls in KEPT])
        self.assertFalse(data["conventions_changed"])
        self.assertFalse(data["export_format_changed"])
        for word in ("UNSUPPORTED_COPIED_ATTACK", "UNSUPPORTED_MIRROR_MOVE_ATTACK", "attack_card", "どくをだす", "メガバーン", "2026-12-19", "続行規約ではありません"):
            self.assertIn(word, doc, word)
        for entry in data["lifted"] + data["kept"]:
            self.assertIn(entry["element"], doc)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md"):
            self.assertIn("copied-lasting-effects-v0.279.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
