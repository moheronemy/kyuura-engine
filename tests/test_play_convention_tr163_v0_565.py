"""v0.565（docs/play-convention-tr163-v0.565.md）: ［でんせつのからだ］のポケモンに関わる残りのトレーナーも、選べて使える（そのポケモンへの効果だけが起こらない）プレイ用の続行規約
PC-LEGEND-BODY-TRAINER-TARGET-ALL@1（開発用の集合 CS-KYUURA-PLAY-TR163@1。v0.260 の規約と入れかえ）。

利用者の決定（2026-12-30。決定用の一覧 docs/play-stop-decision-sheet-v0.562.md の AE1 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import PlayTrainer, ResolveDecision, UnsupportedError, apply_command
from kyuura_engine import conventions as C
from kyuura_engine import effects as E
from tests import helpers as H
from tests import test_play_convention_tr13_v0_260 as T13
from tests.audit_games import position, rewritten
from tests.convention_checks import ConventionChecks, records, tr
from tests.log_audit import s2a_problems

LB1, RAIKOU, L, W = T13.LB1, T13.RAIKOU, T13.L, T13.W
board, mon, under, uid, field = T13.board, T13.mon, T13.under, T13.uid, T13.field
HEADS, TAILS = H.CoinSide.HEADS, H.CoinSide.TAILS
CHARITY, SURGE, IMAKUNI, DANCE, SUPER_POTION, SUPER_SCOOP, CIRCULATE, COUPLE = "GD4-019", "GD3-021", "PR1-013", "PRN-026", "PMCG1-075", "IP1-009", "PMCG5-067", "neo3-056"
SPECIAL = (SURGE, IMAKUNI, DANCE, SUPER_POTION, SUPER_SCOOP, CIRCULATE, COUPLE)
ATTACHED = {}  # つけて使うトレーナー（型 → カード 1 枚）
for _card, _entry in sorted(E.DEFAULT_EFFECTS._trainers.items()):
    if _entry.effect.legend_body_path == E.LEGEND_BODY_ATTACHED_PATH:
        ATTACHED.setdefault(type(_entry.effect).__name__, _card)
CASES = {card: (HEADS, HEADS) for card in (*ATTACHED.values(), *SPECIAL)}


def stopped_at(card, key, *coins):
    """``card`` を使い、［でんせつのからだ］のポケモン（と、選べるならベンチのガーディ・ニドラン♂）を選ぶ直前の状態と、最後のコマンド。"""
    bench = (mon(H.GROWLITHE, (W,), damage=10), mon(H.RATTATA, damage=10))
    state = under(board(mon(RAIKOU, (L, L), damage=40), bench=bench, hand=(card, H.PONYTA), deck=[H.ARCANINE, W, W, H.ARCANINE, W, W]), key)
    state = H.with_coin_results(state, *(coins or CASES[card]))
    command = PlayTrainer(0, uid(state, card))
    done = apply_command(state, command) if key != C.DEFAULT_SET or card in SPECIAL else None
    if done is None or done.decision is None:
        return state, command
    return done, ResolveDecision(0, done.decision.id, choice_of(done, card))


def choice_of(state, card):
    raikou, growlithe = state.players[0].active, state.players[0].bench[0]
    if card == CIRCULATE:
        return (*raikou.energy, *growlithe.energy)
    if card == COUPLE:
        return (raikou.pokemon_id, growlithe.pokemon_id)
    return (raikou.pokemon_id,) if raikou.pokemon_id in state.decision.options and state.decision.kind == "select_pokemon" else state.decision.options[:1]


class LegendBodyRemainingTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES, REPLACES = 163, "0.565.0", "PC-LEGEND-BODY-TRAINER-TARGET-ALL", (LB1,), T13.CONV_ID
    PATHS = ("attached", "special_condition", "active_to_bench", "energy_paid", "coin_first", "several_chosen")
    DOC, SHEET = "play-convention-tr163-v0.565", "play-stop-decision-sheet-v0.562.md"
    CARDS = (RAIKOU, *CASES)

    def test_strict_and_previous_sets_still_stop(self):
        """既定の集合と TR162 では、使うか、そのポケモンを選ぶと、今までどおり断る（状態・乱数・ログは変わらない）。"""
        for card in CASES:
            for key in (C.DEFAULT_SET, tr(162)):
                with self.subTest(card=card, key=key[0]):
                    state = under(board(mon(RAIKOU, (L, L), damage=40), bench=(mon(H.GROWLITHE, (W,), damage=10),), hand=(card, H.PONYTA)), key)
                    state, command = H.with_coin_results(state, HEADS, HEADS), PlayTrainer(0, uid(state, card))
                    with self.assertRaises(UnsupportedError) as caught:
                        for _ in range(3):
                            before = T13.snap(state)
                            state = apply_command(state, command)
                            command = ResolveDecision(0, state.decision.id, choice_of(state, card))
                    self.assertEqual(caught.exception.code, LB1)
                    self.assertEqual(T13.snap(state), before)

    def stops(self):
        for card in (CHARITY, IMAKUNI):  # 使うときに断るもの（決定のないもの・選べるものが 1 つだけのもの）
            build = lambda key, card=card: under(board(mon(RAIKOU, (L,)), bench=(), hand=(card,)), key)
            yield card, build, PlayTrainer(0, uid(build(C.DEFAULT_SET), card)), LB1

    def used(self, card, *coins):
        state, command = stopped_at(card, tr(163), *coins)
        self.audited(state)
        raikou = state.players[0].active
        done = apply_command(state, command)
        while done.decision is not None and done.decision.kind == "search_deck":
            self.audited(done)
            done = apply_command(done, ResolveDecision(0, done.decision.id, done.decision.options[:1]))
        self.audited(done)
        self.assertIsNone(done.decision)
        self.assertEqual(done.players[0].active.pokemon_id, raikou.pokemon_id)
        self.assertEqual(field(done)[0][0], field(state)[0][0])  # ［でんせつのからだ］のポケモンは変わらない
        self.assertIn(card, [done.cards[u].card_id for u in done.players[0].discard])
        return state, done

    def recorded(self, done, count=1):
        found = records(done, self.CONV)
        self.assertEqual(len(found), count)
        for r in found:
            self.assertEqual((r["player"], r["pokemon_id"]), (0, done.players[0].active.pokemon_id))

    def test_no_effect_on_the_pokemon(self):
        for card in (*ATTACHED.values(), SURGE, IMAKUNI, DANCE, SUPER_POTION, SUPER_SCOOP):
            with self.subTest(card=card):
                state, done = self.used(card)
                self.recorded(done)
                self.assertEqual(field(done), field(state))
                self.assertIn(H.PONYTA, [done.cards[u].card_id for u in done.players[0].hand])  # マチス: 手札のポケモンは出ない

    def test_every_attached_type_is_covered(self):
        self.assertEqual(set(ATTACHED), {"ReduceAttackDamageAsWished", "AttachedEffectGuard", "CounterBerry", "MiracleBerry", "BalloonBerry", "FocusBand",
                                         "CounterClaw", "ExpAll", "PinpointLens"})
        for entry in E.DEFAULT_EFFECTS._trainers.values():
            if entry.effect.stays_in_play and type(entry.effect).__name__ not in ("ProtectAttachedEnergy", "NinjaTrick", "RedoAttackCoins"):  # この 3 つは「タケシの」「キョウの」「ナツメの」ポケモンだけにつける
                self.assertTrue(entry.effect.legend_body_no_effect or entry.effect.legend_body_path == E.LEGEND_BODY_ATTACHED_PATH)

    def test_super_scoop_tails(self):
        state = under(board(mon(RAIKOU, (L,)), hand=(SUPER_SCOOP,)), tr(163))
        done = apply_command(H.with_coin_results(state, TAILS), PlayTrainer(0, uid(state, SUPER_SCOOP)))
        self.assertEqual((done.decision, records(done, self.CONV)), (None, []))

    def test_circulate_returns_the_other_energy(self):
        state, done = self.used(CIRCULATE)
        self.recorded(done)
        self.assertEqual((len(done.players[0].active.energy), done.players[0].bench[0].energy), (2, []))
        self.assertEqual(len(done.players[0].hand), len(state.players[0].hand) + 1)

    def test_breeder_couple_searches_for_the_other(self):
        for coins, count, found in (((HEADS, HEADS), 1, 1), ((HEADS, TAILS), 1, 0), ((TAILS, HEADS), 0, 1), ((TAILS, TAILS), 0, 0)):
            with self.subTest(coins=coins):
                state, done = self.used(COUPLE, *coins)
                self.recorded(done, count)
                self.assertEqual(sum(1 for u in done.players[0].hand if done.cards[u].card_id == H.ARCANINE), found)
                kinds = [e["kind"] for e in done.log[len(state.log):]]
                self.assertEqual((kinds.count("coin_flip"), kinds.count("shuffle")), (2, 1))

    def test_other_choices_are_the_same(self):
        """ほかのポケモン（のカード）だけを選ぶ答えは、TR162 と同じログ。"""
        for card in (CHARITY, SUPER_POTION, SUPER_SCOOP, CIRCULATE, COUPLE, ATTACHED["MiracleBerry"]):
            logs = []
            for key in (tr(162), tr(163)):
                state = under(board(mon(RAIKOU, (L, L), damage=40), bench=(mon(H.GROWLITHE, (W,), damage=10),), hand=(card,)), key)
                try:
                    state = apply_command(H.with_coin_results(state, HEADS), PlayTrainer(0, uid(state, card)))
                except UnsupportedError:
                    self.assertEqual((card, key), (CHARITY, tr(162)))  # お上品攻撃は、対戦ポケモンだけにつける
                    logs = [None, None]
                    break
                other = state.players[0].bench[0]
                picked = other.energy[0] if card == CIRCULATE else other.pokemon_id
                logs.append([dict(e) for e in apply_command(state, ResolveDecision(0, state.decision.id, (picked,))).log])
            with self.subTest(card=card):
                self.assertEqual(logs[0], logs[1])

    def test_earlier_trainers_are_the_same(self):
        name = lambda state: [{k: v for k, v in e.items() if k != "convention"} for e in state.log]
        for label, build, trainer, _ in T13.STEP + T13.SWITCHES + T13.CHOSEN:
            with self.subTest(label=label):
                done = []
                for key in (tr(162), tr(163)):
                    state = T13.play(under(build(), key), trainer)
                    if state.decision is not None:
                        state = T13.answer(state, (state.decision.context_value("legend_body_no_effect", ()) or state.decision.options)[:1])
                    done.append(state)
                self.assertEqual(name(done[0]), name(done[1]))
                self.assertEqual(len(records(done[1], self.CONV)), 1)
                self.audited(done[1])

    def test_audit_finds_tampering(self):
        for card in (CHARITY, SURGE, CIRCULATE, COUPLE):
            _, done = self.used(card)
            at = lambda log: position(log, convention=self.CONV)
            bench = done.players[0].bench[0].pokemon_id
            for label, change in (("pokemon", lambda log: log[at(log)].update(pokemon_id=bench)), ("card", lambda log: log[at(log)].update(card=0)), ("player", lambda log: log[at(log)].update(player=2)),
                                  ("no_block", lambda log: log.pop(at(log) + 1))):
                with self.subTest(card=card, label=label):
                    self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
