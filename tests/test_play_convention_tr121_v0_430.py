"""v0.430（docs/play-convention-tr121-v0.430.md）: 「バトル場は穴だらけ!」のダメージにも、受けるダメージを減らす効果を当てはめる（TD1）プレイ用の続行規約 PC-TRAINER-DAMAGE-REDUCED@1
（開発用の集合 CS-KYUURA-PLAY-TR121@1）。

利用者の決定（2026-12-24。決定用の一覧 docs/play-stop-decision-sheet-v0.426.md の P5 の案 A）。プレイ用の取り決めで、公式の裁定ではない（停止コードは厳密側・既存の集合で active のまま）。
"""

from __future__ import annotations

import unittest

from kyuura_engine import EndTurn, PlayTrainer, UnsupportedError, UseAttack, apply_command
from kyuura_engine.cards import load_card_pool
from tests import helpers as H
from tests.audit_games import Game, deck, position, rewritten
from tests.convention_checks import ConventionChecks, records, tr, under
from tests.log_audit import log_problems, observation_problems, s2a_problems

TD1, HD, TL, W = "UNRESOLVED_TRAINER_DAMAGE_REDUCTION", H.CoinSide.HEADS, H.CoinSide.TAILS, H.WATER
DIGGER, POOL = H.DIGGER, load_card_pool().definitions
WIGGLY, CLEFABLE, REFLECT, ONIX, KABUTO = "ES1-027", "PMCG2-044", "PMCG5-012", "PMCG1-054", "PMCG3-035"  # ふくらむ・ちいさくなる・リフレクター・かたくなる・［カブトアーマー］
PORYGON, KINGLER = "PMCG6-066", "ES3-014"  # バリアアタック（「ワザによって受けるダメージ」）・もろばバサミ（2 倍）
ATTACKS = {WIGGLY: "ふくらむ", CLEFABLE: "ちいさくなる", REFLECT: "リフレクター", ONIX: "かたくなる", PORYGON: "バリアアタック", KINGLER: "もろばバサミ", KABUTO: None, H.CHANSEY: None}


def below(card):
    if card == KABUTO:
        return {"evolved_from": H.MYSTERIOUS_FOSSIL}
    name = POOL[card].evolves_from
    return {} if name is None else {"evolved_from": next(c for c, d in sorted(POOL.items()) if d.name_ja == name and d.supported and d.evolves_from is None)}


def board(key, card=WIGGLY, *sides):
    """プレイヤー 1 の ``card`` が、前の番に受けるダメージを変えるワザを使ったあとの、プレイヤー 0 の番。手札に「バトル場は穴だらけ!」。コインは「おもて」「うら」（相手が受ける）。"""
    name = ATTACKS[card]
    index = None if name is None else next(i for i, a in enumerate(POOL[card].attacks) if a.name_ja == name)
    energy = [{"water": W, "psychic": H.PSYCHIC, "grass": H.GRASS, "fighting": H.FIGHTING}.get(c.value, W) for c in (POOL[card].attacks[index].cost if name else ())]
    state = H.build_test_state([{"active": H.CHANSEY, "bench": [H.RATTATA], "hand": [DIGGER], "deck": [W] * 8}, {"active": {"card": card, "energy": energy, **below(card)}, "bench": [H.RATTATA], "deck": [W] * 8}],
                               turn_number=8, current_player=1)
    state = apply_command(under(state, key), EndTurn(1) if index is None else UseAttack(1, index))
    return H.with_coin_results(state, *(sides or (HD, TL)))


def dig(state):
    return PlayTrainer(0, H.uids(state, 0, "hand", DIGGER)[0])


class TrainerDamageReducedTest(ConventionChecks, unittest.TestCase):
    TR, VERSION, CONV, SCENES = 121, "0.430.0", "PC-TRAINER-DAMAGE-REDUCED", (TD1,)
    DOC, SHEET, CARDS = "play-convention-tr121-v0.430", "play-stop-decision-sheet-v0.426.md", (WIGGLY, DIGGER)

    def stops(self):
        return [(card, lambda key, card=card: board(key, card), dig(board(tr(121), card)), TD1) for card in (WIGGLY, KABUTO, PORYGON)]

    def test_reductions(self):
        for card, amount in ((WIGGLY, 0), (CLEFABLE, 0), (REFLECT, 0), (ONIX, 0), (KABUTO, 0), (PORYGON, 10)):
            with self.subTest(card=card):
                state = board(tr(121), card)
                target = state.players[1].active
                before = target.damage
                done = apply_command(state, dig(state))
                self.assertEqual((done.players[1].active.damage - before, done.players[0].active.damage - state.players[0].active.damage), (amount, 0))
                (record,) = records(done, self.CONV)
                self.assertEqual([record[k] for k in ("player", "target_owner", "pokemon_id", "amount")], [0, 1, target.pokemon_id, amount])
                self.audited(done)

    def test_doubling_still_stops(self):
        state = board(tr(121), KINGLER)
        with self.assertRaises(UnsupportedError) as caught:
            apply_command(state, dig(state))
        self.assertEqual(caught.exception.code, TD1)

    def test_other_cases_are_unchanged(self):
        logs = []
        for n in (120, 121):
            state = board(tr(n), H.CHANSEY)
            logs.append([dict(e) for e in apply_command(state, dig(state)).log])
        self.assertEqual(*logs)
        state = board(tr(121), WIGGLY, TL)  # 使ったプレイヤーの対戦ポケモンが受ける
        done = apply_command(state, dig(state))
        self.assertEqual((done.players[0].active.damage - state.players[0].active.damage, records(done, self.CONV)), (10, []))
        self.audited(done)

    def game(self):
        """正式な対戦開始からの局: 「ちいさくなる」を使ったベトベターの前で、「バトル場は穴だらけ!」を使う。"""
        grimer = "PMCG3-003"
        index = next(i for i, a in enumerate(POOL[grimer].attacks) if a.name_ja == "ちいさくなる")
        energy = {"grass": H.GRASS}.get(POOL[grimer].attacks[index].cost[0].value, W)
        g = Game((deck({H.CHANSEY: 4, DIGGER: 4}), deck({grimer: 4, energy: 8})), ((H.CHANSEY, DIGGER), (grimer, energy)), conventions="CS-KYUURA-PLAY-TR121@1")
        g.place(0, H.CHANSEY).place(1, grimer).start().end().attach(1, energy).do(UseAttack(1, index))
        g.state = H.with_coin_results(g.state, HD, TL)
        return g.trainer(0, DIGGER).end().state

    def test_log_audit_from_the_start(self):
        done = self.game()
        self.assertEqual((len(records(done, self.CONV)), done.players[1].active.damage), (1, 0))
        self.assertEqual((log_problems(done), s2a_problems(done), observation_problems(done)), ([], [], []))

    def test_audit_detects_tampering(self):
        done = self.game()
        at = lambda log: position(log, convention=self.CONV)
        for label, change in (("player", lambda log: log[at(log)].update(player=1)), ("card", lambda log: log[at(log)].update(card=0)), ("pokemon", lambda log: log[at(log)].update(pokemon_id=99)), ("owner", lambda log: log[at(log)].update(target_owner=0)),
                              ("amount", lambda log: log[at(log)].update(amount=20)), ("damage", lambda log: log[position(log, kind="trainer_damage")].update(amount=10)), ("not_used", lambda log: log.pop(position(log, kind="play_trainer")))):
            with self.subTest(label=label):
                self.assertTrue(s2a_problems(rewritten(done, change)))


if __name__ == "__main__":
    unittest.main()
