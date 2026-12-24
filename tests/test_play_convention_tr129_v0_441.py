"""v0.441（docs/play-convention-tr129-v0.441.md）: 「きあいいっぱつ」を写せる。次の自分の番に写す「どつく」が、2 倍になるか、使えなくなる（HC9）プレイ用の続行規約
PC-COPIED-EFFECTS-ON-OTHER-ATTACKS-HELD@1（開発用の集合 CS-KYUURA-PLAY-TR129@1。v0.413 の規約と入れかえ）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.437.md の Q4 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine.state import CannotUseOwnAttack, NextTurnAttackDamage
from tests import helpers as H
from tests import test_play_convention_tr33_v0_282 as T33
from tests import test_play_convention_tr87_v0_381 as T87
from tests import test_play_convention_tr108_v0_413 as T108
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

COPY, MIRROR, VA1, HD, TL, P, F = T108.COPY, T108.MIRROR, T108.VA1, H.CoinSide.HEADS, H.CoinSide.TAILS, "PMCG1-101", "PMCG1-102"
MEW, MACHOP, MAGNEMITE = "PR1-021", "ES2-021", "neo2-043"
BLOW = f"{MACHOP}#0"


def waiting(key, opponent=MACHOP):
    """プレイヤー 0 のミュウが「サイコデュープ」を使い、相手のワザを選ぶ決定を待つ状態。ワザの位置は、相手のワンリキーの 0（きあいいっぱつ）・1（どつく）、控えのラッキーのワザがその次。"""
    state = H.build_test_state([{"active": {"card": MEW, "energy": [P, F, F, P, P]}, "bench": [H.RATTATA]}, {"active": opponent, "bench": [H.RATTATA]}], current_player=0, turn_number=7)
    return apply_command(under(state, key), UseAttack(0, 1))


choose = T87.choose


def next_own_turn(state):
    return apply_command(apply_command(state, EndTurn(1)), UseAttack(0, 1))


def choice(state, key):
    """決定の選べるもののうち、ワザ ``key`` の位置（なければ None）。"""
    attacks = [f"{card}#{index}" for card, index in state.decision.context_value("copy_attacks")]
    return next((i for i in state.decision.options if attacks[i] == key), None)


class CopiedFocusBlowTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 129, "0.441.0", "PC-COPIED-EFFECTS-ON-OTHER-ATTACKS-HELD", (COPY, MIRROR, VA1), T108.CopiedOnceAttackTest.CONV
    PATHS, DOC, SHEET = (*T108.CopiedOnceAttackTest.PATHS, "copied_other_attack_lock"), "play-convention-tr129-v0.441", "play-stop-decision-sheet-v0.437.md"
    CARDS = (MEW, MACHOP)

    def stops(self):
        sample, wave = waiting(tr(128)), T87.waiting(tr(128), MACHOP)
        return [("psychic_dupe", waiting, ResolveDecision(0, sample.decision.id, (choice(sample, BLOW),)), COPY),
                ("metronome", lambda key: T87.waiting(key, MACHOP), ResolveDecision(0, wave.decision.id, (0,)), COPY)]

    def used(self, *coins):
        start = waiting(tr(129))
        done = choose(start, choice(start, BLOW), *coins)
        (record,) = records(done, self.CONV)
        self.assertEqual((record["player"], record["source"], record["pokemon_id"], record["copied"], record.get("element")), (0, f"{MEW}#1", start.players[0].active.pokemon_id, BLOW, None))
        self.audited(done)
        return done

    def test_heads_doubles_the_copied_attack(self):
        done = self.used(HD)
        (held,) = done.players[0].active.persistent_effects
        self.assertEqual((type(held), held.attack_card, held.attack_index, held.target_attack_index, held.active_turn), (NextTurnAttackDamage, MACHOP, 0, 1, 9))
        again = next_own_turn(done)
        hit = choose(again, choice(again, f"{MACHOP}#1"))
        self.assertEqual([e["amount"] for e in hit.log if e["kind"] == "damage"], [120])  # 30 × 2、弱点（超）で × 2
        self.audited(hit)

    def test_tails_forbids_the_copied_attack(self):
        done = self.used(TL)
        (held,) = done.players[0].active.persistent_effects
        self.assertEqual((type(held), held.attack_card, held.attack_index, held.target_attack_index, held.active_turn), (CannotUseOwnAttack, MACHOP, 0, 1, 9))
        again = next_own_turn(done)
        self.assertIsNone(choice(again, f"{MACHOP}#1"))
        self.assertIsNotNone(choice(again, BLOW))  # 「きあいいっぱつ」は、また選べる
        self.audited(again)

    def test_the_effect_ends_after_the_next_own_turn(self):
        for coin in (HD, TL):
            with self.subTest(coin=coin.value):
                idle = apply_command(apply_command(self.used(coin), EndTurn(1)), EndTurn(0))
                self.assertEqual(idle.players[0].active.persistent_effects, ())
                late = next_own_turn(idle)
                hit = choose(late, choice(late, f"{MACHOP}#1"))
                self.assertEqual([e["amount"] for e in hit.log if e["kind"] == "damage"], [60])  # 30、弱点（超）で × 2
                self.audited(hit)

    def test_metronome(self):
        for coin, options in ((HD, (0, 1)), (TL, (0,))):
            done = choose(T87.waiting(tr(129), MACHOP), 0, coin)
            self.assertEqual(len(records(done, self.CONV)), 1)
            self.assertEqual(next_own_turn(done).decision.options, options)
            self.audited(done)

    def test_mirror_move(self):
        """ピジョンの「オウムがえし」: 受けた「どつく」ではなく、相手への要素のない「きあいいっぱつ」は受けないので、出せない（今までと同じ）。"""
        def after(n):
            state = H.build_test_state([{"active": {"card": H.PIDGEOTTO, "evolved_from": H.PIDGEY, "energy": [F, F, F]}, "bench": [H.CHANSEY]}, {"active": {"card": MACHOP, "energy": [F]}, "bench": [H.CHANSEY]}],
                                       current_player=1, turn_number=8)
            return apply_command(apply_command(H.with_coin_results(under(state, tr(n)), HD), UseAttack(1, 0)), UseAttack(0, 1))
        self.assertEqual(*[[dict(e) for e in after(n).log] for n in (128, 129)])

    def test_lock_on_still_stops(self):
        state = waiting(tr(129), MAGNEMITE)
        with self.assertRaises(UnsupportedError) as caught:
            choose(state, choice(state, f"{MAGNEMITE}#0"))
        self.assertEqual(caught.exception.code, COPY)

    def test_earlier_scenes_are_the_same_as_before(self):
        name = lambda state: [{k: v for k, v in e.items() if k != "convention"} for e in state.log]
        scenes = [lambda n: T87.again(T87.choose(T87.waiting(tr(n)), 0), 1), lambda n: T33.copied(tr(n), T33.POLIWAG, 0, T33.TL)[1], lambda n: T108.choose(T108.clefairy(tr(n)), 0, HD)]
        for make in scenes:
            before, after = make(128), make(129)
            self.assertEqual(name(before), name(after))
            self.assertTrue(records(after, self.CONV))

    def test_log_audit_from_the_start(self):
        for coin, amounts in ((HD, [30]), (TL, [])):  # 30 × 2、ラッキーの抵抗力（超）で − 30
            with self.subTest(coin=coin.value):
                g = Game((deck({MEW: 4, P: 20, F: 20}), deck({MACHOP: 4, H.CHANSEY: 4})), ((MEW, P, F), (H.CHANSEY, MACHOP)), conventions="CS-KYUURA-PLAY-TR129@1")
                g.place(0, MEW).place(1, H.CHANSEY, (MACHOP,)).start().attach(0, P).end(2).attach(0, F).end(2)
                if any(g.state.cards[u].card_id == F for u in g.state.players[0].hand):
                    g.attach(0, F)
                g.state = H.with_coin_results(g.state, coin)
                g.do(UseAttack(0, 1)).answer((choice(g.state, BLOW),)).end().do(UseAttack(0, 1))
                attack = choice(g.state, f"{MACHOP}#1")
                self.assertEqual(attack is None, coin is TL)
                g.state = H.with_coin_results(g.state, HD)
                done = g.answer((choice(g.state, BLOW) if attack is None else attack,)).end().state
                self.assertEqual([e["amount"] for e in done.log if e["kind"] == "damage"], amounts)
                self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        for coin in (HD, TL):
            done = self.used(coin)
            self.assertEqual(s2a_problems(done), [])
            at = lambda log: position(log, convention=self.CONV)
            for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_pokemon", lambda log: log[at(log)].update(pokemon_id=99)),
                                  ("other_attack", lambda log: log[at(log)].update(copied=f"{MACHOP}#1")), ("no_effect", lambda log: log.pop(at(log) + 1)), ("no_record", lambda log: log.pop(at(log)))):
                with self.subTest(label=label, coin=coin.value):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
