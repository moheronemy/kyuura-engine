"""v0.519（docs/pursuit-after-retreat-energy-v0.519.md）: 「おいうち」を受けたポケモンの「にげる」の確かめと規約の記録は、「にげる」ためのエネルギーをトラッシュしたあとの場で計算する
（鋼エネルギーを払うと、「-10」がなくなる）。"""

import unittest

from kyuura_engine import Retreat, UnsupportedError, apply_command
from tests import helpers as H
from tests import test_retreat_return_active_powers_v0_117 as T117
from tests.audit_games import position
from tests.convention_checks import tr, under
from tests.log_audit import observation_problems, s2a_problems

RR1, METAL, F = "UNRESOLVED_RETREAT_REACTION_TIMING", "neo1-095", H.FIGHTING


def fled(energy, key, paid, *, dark=True, damage=0):
    """「おいうち」を受けたエビワラー（にげるエネルギー 2）が、``paid`` の種類のエネルギー 2 枚を払ってにげる。"""
    state = T117.pursued(T117.mon(H.HITMONCHAN, energy, damage=damage))
    if not dark:
        state = T117.without_dark(state)
    state = under(state, key)
    p = state.players[1]
    cards = tuple(u for u in p.active.energy if state.cards[u].card_id in paid)[:2]
    return apply_command(state, Retreat(1, cards, p.bench[0].card))


class PursuitAfterEnergyTest(unittest.TestCase):
    def amounts(self, done):
        log = done.log
        return log[position(log, kind="convention_applied", convention="PC-PURSUIT-AFTER-SWITCH")]["amount"], log[position(log, kind="pursuit_damage")]["amount"]

    def test_paid_metal_no_longer_reduces(self):
        for energy, paid, amount in (((METAL, F), (METAL, F), 10), ((METAL, METAL), (METAL,), 10), ((F, F, METAL), (F,), 0)):
            with self.subTest(energy=energy):
                done = fled(energy, tr(149), paid)
                self.assertEqual(self.amounts(done), (amount, amount))
                self.assertEqual((s2a_problems(done), observation_problems(done)), ([], []))

    def test_difference_seen_only_after_paying(self):
        """鋼 2 枚では、払う前ならどちらの場所でも 0。払ったあとは、バトル場 20・ベンチ 10 で違うので、この規約のない集合では止まる。"""
        with self.assertRaises(UnsupportedError) as caught:
            fled((METAL, METAL), tr(61), (METAL,))
        self.assertEqual(caught.exception.code, RR1)

    def test_same_place_does_not_stop(self):
        """悪エネルギーがなければ場所で変わらないので、規約の記録なしで 10 を受ける。"""
        for key in (tr(61), tr(149)):
            done = fled((METAL, F), key, (METAL, F), dark=False)
            self.assertEqual(done.log[position(done.log, kind="pursuit_damage")]["amount"], 10)
            self.assertFalse(any(e["kind"] == "convention_applied" and e["convention"] == "PC-PURSUIT-AFTER-SWITCH" for e in done.log))


if __name__ == "__main__":
    unittest.main()
