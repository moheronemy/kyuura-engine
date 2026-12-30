"""v0.574（docs/face-down-lost-target-v0.574.md）: うらのカード（マチスの秘策）を効果の対象に選び、おもてにしたら「たねポケモン」でなくトラッシュしたあとの、残りの処理。
盤面は、場の「たねポケモン」のカードを、うらのカードに置きかえて作る（new_game からの対戦ではない）。"""

import dataclasses
import types
import unittest

from kyuura_engine import AttachEnergy, PlayTrainer, ResolveDecision, Retreat, UnsupportedError, UsePokemonPower, check_invariants
from kyuura_engine import conventions as C
from kyuura_engine.cards import load_card_pool
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import IllegalActionError
from tests import helpers as H

GRASS, WATER, FIRE = "PMCG1-097", H.WATER, "PMCG1-098"
WARTORTLE = "PMCG1-027"
LOST_CODE = "UNSUPPORTED_SECRET_PLAN_LOST_TARGET"
STAND_IN = "PMCG1-061"  # ドードー。うらのカードに置きかえる印


def board(mine=(), theirs=(), hand=(), active=H.CHANSEY, opponent=H.CHANSEY, real=FIRE, coins=(), deck=None):
    """``mine``・``theirs`` は控え。``STAND_IN`` のカード（控えかバトル場）を、本当のカードが ``real`` のうらのカードにする。"""
    side = {"prizes": [WATER] * 3}
    state = H.build_test_state([{**side, "deck": deck or [WATER] * 8, "active": active, "bench": list(mine), "hand": list(hand)},
                                {**side, "deck": [WATER] * 8, "active": opponent, "bench": list(theirs)}], turn_number=7, seed=1)
    state.conventions = C.registered_identity(("CS-KYUURA-PLAY-TR171", 1))
    cards = dict(state.cards)
    down = [q.card for p in state.players for q in p.in_play() if cards[q.card].card_id == STAND_IN]
    for uid in down:
        cards[uid] = dataclasses.replace(cards[uid], card_id=real)
    pool = load_card_pool()
    state.cards = types.MappingProxyType(cards)
    state.definitions = types.MappingProxyType({c.card_id: pool.get(c.card_id) for c in cards.values()})
    state.face_down_cards = tuple(down)
    assert check_invariants(state) == []
    return H.with_coin_results(state, *coins) if coins else state


def hidden(state, player):
    return next(q for q in state.players[player].in_play() if state.is_face_down(q))


def play(state, card):
    return H.apply_kernel(state, PlayTrainer(0, H.uids(state, 0, "hand", card)[0]))


def answer(state, *choices):
    return H.apply_kernel(state, ResolveDecision(state.decision.player, state.decision.id, choices))


def kinds(state, start=0):
    return [e["kind"] for e in state.log[start:]]


class Case(unittest.TestCase):
    def gone(self, state, pokemon, player):
        """``pokemon`` は、ついているカードといっしょに持ち主のトラッシュにある。サイドは取られない。"""
        self.assertIsNone(state.find_pokemon(pokemon.pokemon_id))
        self.assertTrue({pokemon.card, *pokemon.energy} <= set(state.players[player].discard))
        self.assertEqual([len(p.prizes) for p in state.players], [3, 3])
        self.assertNotIn("knock_out", kinds(state))
        self.assertEqual(check_invariants(state), [])


class TrainerTest(Case):
    def test_attached_trainers_are_discarded(self):
        for card in ("PMCG1-079", "ES2-033", "neo4-104", "neo1-088", "neo3-055", "PRN-005", "neo4-103", "neo4-109"):
            with self.subTest(card=card):
                state = play(board(mine=[STAND_IN], hand=[card]), card)
                target = hidden(state, 0)
                done = answer(state, target.pokemon_id)
                self.gone(done, target, 0)
                self.assertIn(H.uids(state, 0, "hand", card) or done.log[-1]["card"], done.players[0].discard)
                self.assertEqual((done.decision, done.trainer_in_use, kinds(done)[-2:]), (None, None, ["secret_plan_target_lost", "discard_trainer"]))

    def test_trainers_attached_to_the_active(self):
        for card in ("PMCG1-081", "PMCG5-074"):
            with self.subTest(card=card):
                state = board(mine=[H.CHANSEY], hand=[card], active={"card": STAND_IN, "energy": [FIRE]})
                target = hidden(state, 0)
                done = play(state, card)
                self.assertIsNone(done.players[0].active)
                self.assertEqual((done.decision.kind, done.decision.player), ("promote_active", 0))  # かわりを出す
                self.gone(answer(done, *done.decision.options), target, 0)

    def test_warp_point_goes_on_with_the_other_side(self):
        state = play(board(mine=[STAND_IN, H.RATTATA], theirs=[STAND_IN], hand=["PMCG6-080"]), "PMCG6-080")
        theirs, mine = hidden(state, 1), hidden(state, 0)
        active = [p.active.pokemon_id for p in state.players]
        state = answer(state, theirs.pokemon_id)
        self.gone(state, theirs, 1)
        self.assertEqual(state.decision.player, 0)
        done = answer(state, mine.pokemon_id)
        self.gone(done, mine, 0)
        self.assertEqual(([p.active.pokemon_id for p in done.players], done.decision), (active, None))
        switched = answer(state, next(q.pokemon_id for q in state.players[0].bench if not state.is_face_down(q)))
        self.assertNotEqual(switched.players[0].active.pokemon_id, active[0])

    def test_reverse_goes_on_with_the_other_side(self):
        state = play(board(mine=[STAND_IN], theirs=[H.RATTATA], hand=["neo1-075"]), "neo1-075")
        target, before = hidden(state, 0), state.players[0].active.pokemon_id
        state = answer(state, target.pokemon_id)
        self.gone(state, target, 0)
        self.assertEqual((state.decision.player, state.players[0].active.pokemon_id), (0, before))
        done = answer(state, *state.decision.options)
        self.assertEqual(done.players[1].active.pokemon_id, state.decision.options[0])

    def test_returned_pokemon(self):
        """手札・山札にもどす対象がいない。フジろうじんは、「その後、その山札をよくきる」ので、山札を切る。"""
        for card, coins, player in (("PMCG1-092", (), 0), ("PMCG6-089", (CoinSide.HEADS, CoinSide.HEADS), 1), ("PMCG3-048", (), 0)):
            with self.subTest(card=card):
                state = play(board(mine=[{"card": STAND_IN, "energy": [FIRE]}], theirs=[{"card": STAND_IN, "energy": [FIRE]}], hand=[card], coins=coins), card)
                target = hidden(state, player)
                done = answer(state, target.pokemon_id)
                self.gone(done, target, player)
                self.assertEqual((done.decision, "shuffle" in " ".join(kinds(done, len(state.log)))), (None, card == "PMCG3-048"))

    def test_breeder_couple_searches_for_the_rest(self):
        card = "neo3-056"
        deck = ["PMCG1-060", WATER, WATER]  # ラッタ
        state = play(board(mine=[H.RATTATA], active={"card": STAND_IN, "energy": [FIRE]}, hand=[card], coins=(CoinSide.HEADS,), deck=deck), card)
        target, rattata = hidden(state, 0), state.players[0].bench[0].pokemon_id
        both = answer(state, target.pokemon_id, rattata)
        self.gone(both, target, 0)
        self.assertEqual((sum(k == "coin_flip" for k in kinds(both)), both.decision.kind, both.players[0].active), (1, "search_deck", None))  # かわりは使い終えたあと
        done = answer(both, *both.decision.options[:1])
        self.assertEqual(done.decision.kind, "promote_active")
        only = answer(state, target.pokemon_id)  # どれも残らなければ、コインを投げずに山札を切る
        self.assertNotIn("coin_flip", kinds(only))
        self.assertIn("shuffle", " ".join(kinds(only, len(state.log))))

    def test_energy_circulate_returns_the_rest(self):
        card = "PMCG5-067"
        state = play(board(mine=[{"card": STAND_IN, "energy": [FIRE]}, {"card": H.RATTATA, "energy": [GRASS]}], hand=[card]), card)
        target = hidden(state, 0)
        done = answer(state, *state.decision.options)
        self.gone(done, target, 0)
        self.assertEqual([done.cards[u].card_id for u in done.players[0].hand], [GRASS])

    def test_energy_removal_on_a_hidden_card_is_still_undecided(self):
        """相手のうらのカードはアンノーンK（［KEEP］）でありうるので、エネルギーカードをはがす効果は、今までどおり KP1 で断る（本当のカードによらない。v0.181）。"""
        for card, own in (("PMCG1-070", False), ("PMCG1-088", True)):
            with self.subTest(card=card):
                state = play(board(theirs=[{"card": STAND_IN, "energy": [FIRE, WATER]}, {"card": H.RATTATA, "energy": [FIRE, WATER]}],
                                   active={"card": H.CHANSEY, "energy": [WATER]}, hand=[card]), card)
                target = hidden(state, 1)
                if own:
                    state = answer(state, state.players[0].active.energy[0])
                with self.assertRaises(UnsupportedError) as caught:
                    answer(state, target.pokemon_id if own else target.energy[0])
                self.assertEqual(caught.exception.code, "UNRESOLVED_KEEP_PROTECTED_TARGET")

    def test_cost_of_super_energy_removal_is_still_undecided(self):
        """超エネルギーリムーブの「はがしてすてることによって」を、うらのカードごとトラッシュしたことで満たすかは、決まっていない。"""
        card = "PMCG1-088"
        state = play(board(mine=[{"card": STAND_IN, "energy": [GRASS]}], theirs=[{"card": H.RATTATA, "energy": [FIRE, WATER]}], active={"card": H.CHANSEY, "energy": [WATER]},
                           hand=[card]), card)
        with self.assertRaises(UnsupportedError) as caught:
            answer(state, hidden(state, 0).energy[0])
        self.assertEqual(caught.exception.code, LOST_CODE)

    def test_both_actives(self):
        """トロピカルウインドの「うら」で、両方のうらの対戦ポケモンがトラッシュしたら、番でないプレイヤーからかわりを出す。"""
        card = "PR1-074"
        state = play(board(mine=[H.RATTATA], theirs=[H.RATTATA], active=STAND_IN, opponent=STAND_IN, hand=[card], coins=(CoinSide.TAILS,)), card)
        self.assertEqual((state.decision.kind, state.decision.player), ("promote_active", 1))
        state = answer(state, *state.decision.options)
        self.assertEqual((state.decision.kind, state.decision.player), ("promote_active", 0))
        self.assertIsNone(answer(state, *state.decision.options).decision)


class PowerTest(Case):
    def use(self, state, **choices):
        return H.apply_kernel(state, UsePokemonPower(0, state.players[0].active.pokemon_id, 0, **choices))

    def test_moved_cards_stay(self):
        """つけ替える・のせかえる・手札からつける先がいなくなったら、エネルギーカード・ダメージカウンターは動かない。"""
        venusaur = {"card": "PMCG1-011", "evolved_from": ["PMCG1-001", "PMCG1-008"], "energy": [GRASS]}
        state = board(mine=[STAND_IN], active=venusaur)
        target, me = hidden(state, 0), state.players[0].active
        done = self.use(state, energy=me.energy[0], source=me.pokemon_id, target=target.pokemon_id)
        self.gone(done, target, 0)
        self.assertEqual(done.players[0].active.energy, me.energy)
        alakazam = {"card": "PMCG1-049", "evolved_from": ["PMCG1-043", "PMCG1-046"], "damage": 20}
        state = board(mine=[STAND_IN], active=alakazam)
        target, me = hidden(state, 0), state.players[0].active
        done = self.use(state, source=me.pokemon_id, target=target.pokemon_id)
        self.gone(done, target, 0)
        self.assertEqual(done.players[0].active.damage, 20)

    def test_rain_dance_needs_a_water_pokemon(self):
        blastoise = {"card": "PMCG1-032", "evolved_from": ["PMCG1-023", WARTORTLE]}
        state = board(mine=[STAND_IN], active=blastoise, hand=[WATER], real=WARTORTLE)
        target = hidden(state, 0)
        done = self.use(state, energy=state.players[0].hand[0], target=target.pokemon_id)
        self.gone(done, target, 0)
        self.assertEqual(done.players[0].hand, state.players[0].hand)
        state = board(mine=[STAND_IN], active=blastoise, hand=[WATER], real=FIRE)
        with self.assertRaises(IllegalActionError) as caught:  # 「水」ポケモンではないので選べない。うらのまま
            self.use(state, energy=state.players[0].hand[0], target=hidden(state, 0).pokemon_id)
        self.assertEqual(caught.exception.code, "WRONG_POKEMON_TYPE")

    def test_once_per_turn_power_is_used(self):
        state = board(mine=[{"card": STAND_IN, "energy": [FIRE]}], active={"card": "neo3-051", "evolved_from": ["PMCG1-064"]})
        target = hidden(state, 0)
        done = self.use(state, energy=target.energy[0], source=target.pokemon_id)
        self.gone(done, target, 0)
        self.assertEqual((done.decision, len(done.power_uses_this_turn), done.color_effects), (None, 1, ()))

    def test_chosen_energy_of_the_rest_moves(self):
        """［ファイヤーレイズ］: うらのカードについていたカードはトラッシュし、残りのカードだけをつけ替える。"""
        charizard = {"card": "PF2-009", "evolved_from": ["PMCG1-014", "PMCG1-017"]}
        state = self.use(board(mine=[{"card": STAND_IN, "energy": [FIRE]}, {"card": H.RATTATA, "energy": [FIRE]}], active=charizard))
        target, other = hidden(state, 0), state.players[0].bench[1].energy[0]
        done = answer(state, *state.decision.options)
        self.gone(done, target, 0)
        self.assertEqual(done.players[0].active.energy, [other])

    def test_buzzap_is_still_undecided(self):
        state = self.use(board(mine=[STAND_IN, H.RATTATA], active={"card": "PMCG1-040", "evolved_from": ["PMCG1-037"]}))
        with self.assertRaises(UnsupportedError) as caught:
            answer(state, hidden(state, 0).pokemon_id)
        self.assertEqual(caught.exception.code, LOST_CODE)


class EnergyAndReactionTest(Case):
    def test_energy_with_an_effect(self):
        for active in (False, True):
            with self.subTest(active=active):
                state = board(mine=[H.RATTATA] if active else [STAND_IN], active=STAND_IN if active else H.CHANSEY, hand=["PMCG4-063"])
                target, energy = hidden(state, 0), state.players[0].hand[0]
                done = H.apply_kernel(state, AttachEnergy(0, energy, target.card))
                self.gone(done, target, 0)
                self.assertIn(energy, done.players[0].discard)
                self.assertEqual(done.decision is not None, active)  # バトル場が空いたら、かわりを出す

    def test_spikes_on_a_retreat(self):
        """「にげる」で出したうらのカードが、相手の［まきびし］のダメージを受けるとき、トラッシュしてかわりを出す。"""
        spikes = next(i for i, d in load_card_pool().definitions.items() if any(p.name_ja == "まきびし" for p in d.powers))
        base = load_card_pool().get(spikes)
        holder = {"card": spikes, "evolved_from": [next(i for i, d in load_card_pool().definitions.items() if d.name_ja == base.evolves_from)]} if base.evolves_from else spikes
        state = board(mine=[STAND_IN, H.RATTATA], active={"card": H.CHANSEY, "energy": [WATER]}, opponent=holder)
        target = hidden(state, 0)
        done = H.apply_kernel(state, Retreat(0, tuple(state.players[0].active.energy), target.card))
        self.gone(done, target, 0)
        self.assertEqual((done.decision.kind, done.decision.player), ("promote_active", 0))
        self.assertNotIn("spikes_damage", kinds(done))


class HiddenInformationTest(Case):
    def test_no_dead_end_when_only_hidden_cards_can_be_chosen(self):
        """「ポケモンぎゃくしめい」で、相手が選べる控えがうらのカードだけで、相手の対戦ポケモンもうらのカード。選んだカードがメタモンでありうるので、どれも受け付けられない（FD1）。使う前に、
        本当のカードによらず同じ理由で断る。"""
        errors = set()
        for real in (FIRE, H.RATTATA):
            state = board(mine=[STAND_IN], opponent=STAND_IN, hand=["neo1-075"], real=real)
            with self.assertRaises(UnsupportedError) as caught:
                play(state, "neo1-075")
            errors.add((caught.exception.code, str(caught.exception)))
        self.assertEqual({code for code, _ in errors}, {"UNRESOLVED_SECRET_PLAN_HIDDEN_PROPERTY"})
        self.assertEqual(len(errors), 1)

    def test_answer_leading_to_a_dead_end_is_refused_without_halting(self):
        """［サイコリンク］のポケモンをバトル場に出すと、次に選べるものが相手のうらのカード（メタモンでありうる）だけになる。使用中のトレーナーを残して対戦を止めず、その答えを断る。"""
        link = {"card": "PMCG6-053", "evolved_from": ["PMCG6-043", "PMCG6-047"]}  # ナツメのフーディン
        for real in (FIRE, H.RATTATA):
            with self.subTest(real=real):
                state = play(board(mine=[link, H.RATTATA], theirs=[STAND_IN], hand=["neo1-075"], real=real), "neo1-075")
                first, second = (q.pokemon_id for q in state.players[0].bench)
                with self.assertRaises(UnsupportedError) as caught:
                    answer(state, first)
                self.assertEqual(caught.exception.code, "UNSUPPORTED_TRANSFORM_COPIED_POWER")
                self.assertEqual(answer(state, second).decision.context_value("stage"), 1)
                with self.assertRaises(UnsupportedError):  # どちらを選んでもそうなるなら、使う前に断る
                    play(board(mine=[link], theirs=[STAND_IN], hand=["neo1-075"], real=real), "neo1-075")


if __name__ == "__main__":
    unittest.main()
