"""v0.357（docs/play-convention-tr66-v0.357.md）: ワザを使うポケモンについているレインボーエネルギーを、ワザの説明の「○」エネルギーの数にも入れる（RB1）プレイ用の続行規約
PC-RAINBOW-AS-TYPED-OWN-ENERGY@1（開発用の集合 CS-KYUURA-PLAY-TR66@1。v0.333 の規約と入れかえ）。

利用者の決定（2026-12-22。決定用の一覧 docs/play-stop-decision-sheet-v0.349.md の J3 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import re
import unittest

from kyuura_engine import ResolveDecision, UnsupportedError, UseAttack, apply_command
from kyuura_engine import effects as E
from kyuura_engine.cards import EnergyType, load_card_pool
from kyuura_engine.coins import CoinSide
from tests import helpers as H
from tests import test_play_convention_tr54_v0_333 as T54
from tests import test_reactive_powers_trainer_damage_v0_61 as T61
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

RB1, RAINBOW, W, HD, TL = T54.RB1, H.RAINBOW_ENERGY, H.WATER, CoinSide.HEADS, CoinSide.TAILS
TENTACRUEL, OMANYTE, LAPRAS, RAICHU = "SI-016", H.DARK_OMANYTE, H.LAPRAS, H.RAICHU_ES2  # ドククラゲ・わるいオムナイト・ラプラス・ライチュウ（相手のポケモンの「水」を数える）
POOL = load_card_pool().definitions
BASIC = {EnergyType.WATER: W, EnergyType.GRASS: H.GRASS, EnergyType.LIGHTNING: H.LIGHTNING, EnergyType.FIRE: H.FIRE, EnergyType.PSYCHIC: H.PSYCHIC, EnergyType.FIGHTING: H.FIGHTING}
COUNTS_OWN = re.compile(r"(?:自分についている|多い|よりも多く|^)「(.)」エネルギー(?:の数|1[つ個]|を1つ追加|がついて)")


def below(card):
    definition = POOL[card]
    if definition.evolves_from is None:
        return None
    if definition.evolves_from == POOL[H.MYSTERIOUS_FOSSIL].name_ja:
        return H.MYSTERIOUS_FOSSIL
    lower = next(c for c, d in sorted(POOL.items()) if d.name_ja == definition.evolves_from and d.category == "pokemon" and d.supported)
    under_it = below(lower)
    return lower if under_it is None else [*(under_it if isinstance(under_it, list) else [under_it]), lower]


def board(key, card=TENTACRUEL, energy=(W, RAINBOW), *sides, opponent=None):
    lower = below(card)
    active = T61.mon(card, energy, **({"evolved_from": lower} if lower else {}))
    return under(H.with_coin_results(T61.table(active, opponent_active=opponent or T61.mon(H.CHANSEY)), *(sides or (HD,) * 12)), key)


def finish(state):
    turn = state.turn_number
    while state.decision is not None and state.turn_number == turn:
        d = state.decision
        state = apply_command(state, ResolveDecision(d.player, d.id, d.options[:max(1, d.min_choices)]))
    return state


class RainbowUnitsTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 66, "0.357.0", "PC-RAINBOW-AS-TYPED-OWN-ENERGY", (RB1,), "PC-RAINBOW-AS-TYPED-OWN-CARD"
    PATHS, DOC, SHEET = ("own_attached_cards", "own_attached_units"), "play-convention-tr66-v0.357", "play-stop-decision-sheet-v0.349.md"
    CARDS = (TENTACRUEL, OMANYTE, RAINBOW)

    def stops(self):
        return [("tentacles", board, UseAttack(0, 0), RB1), ("water_gun", lambda key: board(key, LAPRAS, (W, W, RAINBOW)), UseAttack(0, 0), RB1)]

    def test_one_coin_for_the_rainbow_energy(self):
        """「しょくしゅをつかう」: 「水」1 枚とレインボーエネルギー 1 枚で、コインを 2 枚投げる。"""
        for sides, drawn in (((HD, HD), 4), ((HD, TL), 2)):
            state = board(tr(66), TENTACRUEL, (W, RAINBOW), *sides)
            done = apply_command(state, UseAttack(0, 0))
            log = done.log[len(state.log):]
            self.assertEqual(sum(e["kind"] == "coin_flip" for e in log), 2)
            self.assertEqual([len(e["cards"]) for e in log if e["kind"] == "draw" and e["player"] == 0], [drawn])
            (record,) = records(done, self.CONV)
            self.assertEqual((record["player"], record["source"], record["energy_type"]), (0, f"{TENTACRUEL}#0", "water"))
            self.audited(done)

    def test_same_as_a_basic_energy_card(self):
        """自分の「○」エネルギーの数を数える、対応しているすべてのワザ: レインボーエネルギー 1 枚は、「○」の基本エネルギーカード 1 枚と、同じダメージ・コイン・引く枚数になる。"""
        tried = []
        for card, definition in sorted(POOL.items()):
            for index, attack in enumerate(definition.attacks if definition.category == "pokemon" else ()):
                matched = COUNTS_OWN.search(attack.text_ja or "")
                color = next((t for t in BASIC if matched and t.ja == matched.group(1)), None)
                if color is None or not E.DEFAULT_EFFECTS.attack_entry(card, index) or "そのポケモンについている" in attack.text_ja or "トラッシュ" in attack.text_ja:
                    continue
                cost = tuple(BASIC.get(c, BASIC[color]) for c in attack.cost)
                results = []
                for extra in (BASIC[color], RAINBOW):
                    state = board(tr(66), card, (*cost, extra))
                    done = finish(apply_command(state, UseAttack(0, index)))
                    log = [e for e in done.log[len(state.log):] if e["turn"] == state.turn_number]
                    results.append([(e["kind"], e.get("amount"), e.get("counters"), e.get("result"), len(e.get("cards") or ())) for e in log if e["kind"] != "convention_applied"])
                with self.subTest(card=card, index=index):
                    self.assertEqual(*results)
                    # ［ハイドロポンプ］の登録は、レインボーエネルギーを数えると決めてある（v0.200。記録なし）
                    self.assertEqual(len(records(done, self.CONV)), 0 if getattr(E.DEFAULT_EFFECTS.attack_entry(card, index).effect, "rainbow_provides_type", False) else 1)
                    self.audited(done)
                tried.append(card)
        self.assertGreaterEqual(len(tried), 25)

    def test_at_the_limit_has_no_record(self):
        """「てっぽうみず」（3 個ぶんまで）: 「水」が 3 枚あれば、数えなくても同じなので、1 つ前の集合と同じログ。"""
        logs = [[dict(e) for e in finish(apply_command(board(tr(n), OMANYTE, (W, W, W, RAINBOW)), UseAttack(0, 0))).log] for n in (65, 66)]
        self.assertEqual(*logs)

    def test_the_opponents_energy_still_stops(self):
        state = board(tr(66), RAICHU, (H.LIGHTNING, H.LIGHTNING), opponent=T61.mon(H.CHANSEY, (W, RAINBOW)))
        with self.assertRaises(UnsupportedError) as caught:
            finish(apply_command(state, UseAttack(0, 0)))
        self.assertEqual(caught.exception.code, RB1)

    def test_earlier_path_is_the_same(self):
        for index in (0, 1):
            logs = [[{k: v for k, v in e.items() if k != "convention"} for e in finish(apply_command(T54.board(tr(n)), UseAttack(0, index))).log] for n in (65, 66)]
            self.assertEqual(*logs)
            self.assertEqual(sum(e["kind"] == "convention_applied" for e in logs[1]), 1)

    def game(self):
        g = Game((deck({"PMCG3-011": 4, TENTACRUEL: 4, RAINBOW: 4}), deck({H.CHANSEY: 4})), (("PMCG3-011", TENTACRUEL, W, RAINBOW), (H.CHANSEY,)), conventions="CS-KYUURA-PLAY-TR66@1")
        g.place(0, "PMCG3-011").place(1, H.CHANSEY).start().attach(0, W).end(2).evolve(0, TENTACRUEL).attach(0, RAINBOW)
        g.state = H.with_coin_results(g.state, HD, TL)
        return g.do(UseAttack(0, 0)).end()

    def test_log_audit_from_the_start(self):
        done = self.game().state
        self.assertEqual(len(records(done, self.CONV)), 1)
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))
        dropped = rewritten(done, lambda log: log.pop(position(log, convention=self.CONV)))
        self.assertTrue([p for p in log_problems(dropped) if "エネルギーの個数" in p])

    def test_audit_detects_tampering(self):
        done = apply_command(board(tr(66)), UseAttack(0, 0))
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("other_player", lambda log: log[at(log)].update(player=1)), ("other_attack", lambda log: log[at(log)].update(source=f"{TENTACRUEL}#1")),
                              ("other_color", lambda log: log[at(log)].update(energy_type="darkness")), ("twice", lambda log: log.insert(at(log), dict(log[at(log)]))),
                              ("no_attack", lambda log: log.pop(position(log, kind="attack")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
