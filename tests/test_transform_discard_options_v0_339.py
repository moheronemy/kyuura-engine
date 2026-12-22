"""v0.339（docs/transform-discard-options-v0.339.md）: 変身したメタモンが、自分のエネルギーカードをトラッシュするワザを使うと、決定の確かめが ``STATE_INTEGRITY`` になる誤りの直し。"""

from __future__ import annotations

import unittest

from kyuura_engine import IllegalActionError, ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine import effects as E
from kyuura_engine.cards import EnergyType, load_card_pool
from kyuura_engine.effects import DEFAULT_EFFECTS
from kyuura_engine.resolution.contract import program_for
from kyuura_engine.resolution.programs import DiscardOwnEnergy
from tests import helpers as H
from tests import test_reactive_powers_trainer_damage_v0_61 as T61
from tests.convention_checks import tr, under
from tests import test_play_convention_tr11_v0_258 as T11


DITTO, SLOWPOKE, ABRA = "PMCG3-042", "PMCG3-027", "PMCG6-043"
MIXED = (H.FIRE, H.WATER, H.PSYCHIC, H.LIGHTNING, H.GRASS)
HD, TL = H.CoinSide.HEADS, H.CoinSide.TAILS
POOL = load_card_pool().definitions


def below(card):
    """進化カード ``card`` の下に重ねるカード（たねなら None）。"""
    definition = POOL[card]
    if definition.evolves_from is None:
        return None
    lower = next(c for c, d in sorted(POOL.items()) if d.name_ja == definition.evolves_from and d.category == "pokemon" and d.supported)
    under_it = below(lower)
    return lower if under_it is None else [under_it, lower]


def board(card, energy, *sides, key=59, discard=()):
    base = below(card)
    opponent = T61.mon(card, (H.GRASS,)) if base is None else T61.mon(card, (H.GRASS,), evolved_from=base)
    state = under(T61.table(T61.mon(DITTO, energy), bench=(H.RATTATA, H.RATTATA), opponent_active=opponent), tr(key))
    return H.with_coin_results(state, *sides) if sides else state


def finish(state, turn):
    """そのワザの決定に、はじめから必要な数（0 でもよければ 1）を答えて、番が終わるまで進める。"""
    for _ in range(10):
        if state.decision is None or state.turn_number != turn:
            break
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, tuple(d.options[:max(d.min_choices, min(1, d.max_choices))])))
    return state


class TransformDiscardTest(unittest.TestCase):
    def test_scavenge_with_any_color(self):
        """0.338.0 の全デッキの対戦で ``STATE_INTEGRITY`` になった場面: 「炎」だけのメタモンが、ヤドンの「ゴミあさり」を使う。どのカードも選べる。"""
        state = board(SLOWPOKE, (H.FIRE,) * 5)
        active = state.players[0].active
        asked = apply_command(state, UseAttack(0, 1))
        self.assertEqual((asked.decision.kind, asked.decision.options), ("discard_energy", tuple(active.energy)))
        T11.audited(self, asked)
        for card in asked.decision.options:
            done = apply_command(asked, ResolveDecision(0, asked.decision.id, (card,)))
            self.assertIn(card, done.players[0].discard)
            T11.audited(self, done)

    def test_every_discarding_attack(self):
        """自分のエネルギーカードをトラッシュする要素を持つ、すべての対応カードのワザを、1 色だけ・5 色のエネルギーのメタモンで使う。コインはすべて「おもて」・すべて「うら」。整合・内部のエラーがない。"""
        used = 0
        for card, definition in sorted(POOL.items()):
            if definition.category != "pokemon" or not definition.supported:
                continue
            for index, _ in enumerate(definition.attacks):
                entry = DEFAULT_EFFECTS.attack_entry(card, index)
                try:
                    program = () if entry is None else program_for(entry.effect)
                except Exception:  # 要素の並びを持たない実装
                    continue
                if not any(isinstance(element, DiscardOwnEnergy) for element in program):
                    continue
                for energy in ((H.WATER,) * 5, MIXED):
                    for sides in ((HD,) * 6, (TL,) * 6):
                        with self.subTest(card=card, attack=definition.attacks[index].name_ja, energy=energy[0], side=sides[0]):
                            state = board(card, energy, *sides)
                            try:
                                finish(apply_command(state, UseAttack(0, index)), state.turn_number)
                                used += 1
                            except (UnsupportedError, IllegalActionError):
                                pass  # 裁定が決まらない・使えない場面は、今までどおり止まる
        self.assertGreater(used, 50)

    def test_only_while_the_attack_is_processed(self):
        """選べるカードが広がるのは、規約の記録のあるワザのあいだだけ（番が終われば、その色の基本エネルギーカードだけ）。"""
        asked = apply_command(board(SLOWPOKE, MIXED), UseAttack(0, 1))
        count = lambda state: len(E.attached_basic_energy(state, state.players[0].active, EnergyType.PSYCHIC))
        self.assertEqual(count(asked), 5)
        keep = next(u for u in asked.decision.options if asked.cards[u].card_id != H.PSYCHIC)
        done = apply_command(asked, ResolveDecision(0, asked.decision.id, (keep,)))
        self.assertEqual(count(done), 1)

    def test_strict_set_still_stops(self):
        with self.assertRaises(UnsupportedError):
            apply_command(T61.table(T61.mon(DITTO, (H.FIRE,) * 5), bench=(H.RATTATA,), opponent_active=T61.mon(SLOWPOKE, (H.GRASS,))), UseAttack(0, 1))


if __name__ == "__main__":
    unittest.main()
