"""v0.577（docs/play-convention-tr172-v0.577.md）: マルマインの［エネエネ］でつける先に選んだ自分のうらのカード（マチスの秘策）が、「たねポケモン」でなくトラッシュしたら、マルマインも「きぜつ」し、
エネルギーはどこにもつかない。プレイ用の続行規約 PC-BUZZAP-LOST-TARGET-KNOCKED-OUT@1（開発用の集合 CS-KYUURA-PLAY-TR172@1）。

利用者の決定（2026-12-30。v0.574 の文書 docs/face-down-lost-target-v0.574.md の 4 章）。プレイ用の取り決めで、公式の裁定ではない（厳密側・既存の集合は、今までどおり止まる）。
"""

from __future__ import annotations

import dataclasses
import types
import unittest

from kyuura_engine import PromoteActive, ResolveDecision, TakePrize, UnsupportedError, UsePokemonPower, apply_command, check_invariants
from kyuura_engine.cards import load_card_pool
from kyuura_engine.state import Phase
from tests import helpers as H
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import s2a_problems

CODE = "UNSUPPORTED_SECRET_PLAN_LOST_TARGET"
ELECTRODE = {"card": "PMCG1-040", "evolved_from": ["PMCG1-037"], "energy": [H.WATER]}  # マルマイン
FIRE, STAND_IN = "PMCG1-098", "PMCG1-061"  # ドードー: うらのカードに置きかえる印
DOWN = {"card": STAND_IN, "energy": [FIRE]}


def board(key, *, active=ELECTRODE, bench=(DOWN, H.CHANSEY), real=FIRE):
    """``STAND_IN`` のポケモンを、本当のカードが ``real`` のうらのカードにする（None ならおもてのまま）。"""
    side = {"deck": [H.WATER] * 8, "prizes": [H.WATER] * 3}
    state = H.build_test_state([{**side, "active": active, "bench": list(bench)}, {**side, "active": H.CHANSEY, "bench": [H.SQUIRTLE]}], turn_number=7, seed=1)
    if real is not None:
        cards = dict(state.cards)
        down = [q.card for q in state.players[0].in_play() if cards[q.card].card_id == STAND_IN]
        for uid in down:
            cards[uid] = dataclasses.replace(cards[uid], card_id=real)
        state.cards = types.MappingProxyType(cards)
        state.definitions = types.MappingProxyType({c.card_id: load_card_pool().get(c.card_id) for c in cards.values()})
        state.face_down_cards = tuple(down)
    assert check_invariants(state) == []
    return under(state, key)


def electrode(state):
    return next(q for q in state.players[0].in_play() if state.cards[q.card].card_id == "PMCG1-040")


def target(state):
    return next(q for q in state.players[0].in_play() if q.energy and state.cards[q.energy[0]].card_id == FIRE)


def asked(key, **options):
    """［エネエネ］を宣言して、つける先を聞かれている。"""
    state = board(key, **options)
    return apply_command(state, UsePokemonPower(0, electrode(state).pokemon_id, 0))


def choose(state):
    return ResolveDecision(0, state.decision.id, (target(state).pokemon_id,))


def finish(state):
    """サイドを取り、かわりのポケモンを出す。"""
    while state.decision is not None:
        d = state.decision
        if d.kind == "take_prize":
            state = apply_command(state, TakePrize(d.player, 0))
        elif d.kind == "promote_active":
            state = apply_command(state, PromoteActive(d.player, state.players[d.player].bench[0].card))
        else:
            state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:1]))
    return state


class Tr172Test(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 172, "0.577.0", "PC-BUZZAP-LOST-TARGET-KNOCKED-OUT", (CODE,)
    PATHS, DOC, SHEET, CARDS = ("buzzap_target",), "play-convention-tr172-v0.577", "face-down-lost-target-v0.574.md", ("PMCG1-040",)

    def stops(self):
        return [("控えのうらのカード", asked, ResolveDecision(0, asked(tr(172)).decision.id, (target(asked(tr(172))).pokemon_id,)), CODE)]

    def lost(self, state):
        """つける先に選んだ結果。うらのカードもマルマインも、ついていたカードといっしょにトラッシュし、相手がサイドを 1 枚取る。"""
        gone = [*target(state).cards(), *electrode(state).cards()]
        user = electrode(state).pokemon_id
        done = finish(apply_command(state, choose(state)))
        self.audited(done)
        self.assertEqual(s2a_problems(done), [])
        self.assertTrue(set(gone) <= set(done.players[0].discard))
        self.assertEqual([len(p.prizes) for p in done.players], [3, 2])
        self.assertEqual([r["pokemon_id"] for r in records(done, self.CONV)], [user])
        self.assertEqual((done.energy_roles, [e for e in done.log if e["kind"] == "energy_conversion"]), ((), []))
        return done

    def test_electrode_in_the_active_spot(self):
        done = self.lost(asked(tr(172)))
        self.assertEqual((done.phase, done.current_player, [done.cards[q.card].card_id for q in done.players[0].in_play()]), (Phase.MAIN, 0, [H.CHANSEY]))

    def test_electrode_on_the_bench(self):
        """マルマインが控え。うらのカードが控えなら、バトル場はそのまま。うらのカードがバトル場なら、かわりを出す。"""
        for active, bench in ((H.CHANSEY, (ELECTRODE, DOWN)), (DOWN, (ELECTRODE, H.CHANSEY))):
            with self.subTest(active=str(active)):
                done = self.lost(asked(tr(172), active=active, bench=bench))
                self.assertEqual([done.cards[q.card].card_id for q in done.players[0].in_play()], [H.CHANSEY])

    def test_no_pokemon_left(self):
        done = self.lost(asked(tr(172), active=DOWN, bench=(ELECTRODE,)))
        self.assertEqual((done.phase, done.log[-1]["kind"], done.log[-1]["winner"]), (Phase.GAME_OVER, "game_end", 1))

    def test_only_target_is_refused_before_use_in_the_previous_set(self):
        """うらのカードしか選べないとき、1 つ前の集合では、使う前に断る。"""
        with self.assertRaises(UnsupportedError) as caught:
            asked(tr(171), active=DOWN, bench=(ELECTRODE,))
        self.assertEqual(caught.exception.code, CODE)

    def test_other_targets_are_the_same(self):
        """「たねポケモン」のうらのカードと、おもてのポケモンには、今までどおりつく。"""
        for real in (H.RATTATA, None):
            with self.subTest(real=real):
                logs = []
                for number in (171, 172):
                    state = asked(tr(number), real=real)
                    pid = target(state).pokemon_id
                    done = finish(apply_command(state, choose(state)))
                    self.assertEqual(len(done.energy_roles), 1)
                    self.assertIn(done.energy_roles[0].card, done.find_pokemon(pid)[1].energy)
                    logs.append([dict(e) for e in done.log])
                self.assertEqual(*logs)

    def test_audit_finds_tampering(self):
        state = asked(tr(172))
        done = finish(apply_command(state, choose(state)))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("record", lambda log: log.pop(at(log))), ("pokemon", lambda log: log[at(log)].update(pokemon_id=99))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
