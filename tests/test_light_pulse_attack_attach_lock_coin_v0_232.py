"""v0.232: やさしいカイリュー（neo4-094）の［ひかりのはどう］（``AttackEffectGuard``。「次の相手の番、このカードはワザによる「ダメージ以外の効果」を受けない(ダメージは受ける)。」）
で守られた相手に、この要素のコインで相手の対戦ポケモンのワザの禁止かエネルギーカードをつける禁止だけを決め、ほかの要素が同じ相手への通常のダメージだけ（かダメージなし）の
15 登録のワザを使う（docs/light-pulse-attack-attach-lock-coin-v0.232.md。v0.228〜v0.231 と同じ、カード文面に基づく実装解釈。当時の直接裁定は未確認）。0.231.0 ではどれも HC3
（``UNRESOLVED_PREVENTED_EFFECT_COIN``）で止めた。

- 次の相手の番にワザを使えない（［しっぽをふる］ES1-006・ES1-025・QSG-004・QSG-039・PMCG2-037、サイホーンの［にらみつける］PMCG2-030、［あんじをかける］PMCG6-045）・選んだワザを
  使えない（［かなしばり］ES3-004）・このカードがバトル場にいるかぎりワザを使えない（［にらみつける］PRN-008・PRN-011・PRN-025・neo1-024）・以後ワザを使えない（［こおりつかせる］
  neo1-032）・エネルギーカードをつけることができない（［クリスタルビーム］PMCG5-030・PR1-048）: ダメージは今までどおり与え、コインを投げ、「おもて」でも禁止を防ぐ（［かなしばり］は
  ワザを選ぶ決定も出さない）。次の番に、ワザの宣言と手札からエネルギーカードをつけることを受け付ける
- 守りなしでは、禁止は今までどおり: 次の番だけのものは番 10 に消え、［こおりつかせる］は番 10 にも残る。［突風］で発生源がバトル場をはなれると「このカードがバトル場にいるかぎり」の
  禁止は消え、ほかの禁止は残る。［ポケモンいれかえ］で入れ替わったポケモンはワザを使え、はなれたポケモンの効果は消える。［クリスタルビーム］は手札からつけることと［あまごい］を
  止め、［エナジートランス］のつけかえは今までどおり CB1（UNRESOLVED_ATTACH_BLOCK_SCOPE）、控えへのつけることは止めない
- ダメージで相手がきぜつするときは、今までどおりコインを投げない。それ以後ワザを使うときのコイン（［スミをかける］・［オクタンほう］）は HC3 のまま（v0.233 から受理する。当てはめない形の例は［サイコブラスト］・［はかいのうず］に変えた。tests/test_light_pulse_attack_check_marker_coin_v0_233.py）
（v0.238 から［やみのこえ］・［ツイスター］・［すくいなげ］なども受理し、［ひかりのはどう］の相手の HC3 の登録はなくなったので、当てはめない形の例は、受理と、直接・先読みの 3 方法の一致を確かめる形に変えた。tests/test_light_pulse_last_hc3_v0_238.py）
"""
from __future__ import annotations

import inspect
import unittest

from kyuura_engine import AttachEnergy, EndTurn, PlayTrainer, ResolveDecision, UseAttack, UsePokemonPower, apply_command, state_to_dict
from kyuura_engine.coins import CoinSide
from kyuura_engine.errors import EngineError, IllegalActionError
from kyuura_engine.persistent import attack_effect_guard
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as PR
from kyuura_engine.rng import rng_fingerprint
from kyuura_engine.serialize import FORMAT_VERSIONS
from tests.helpers import RATTATA, apply_kernel, build_test_state, neutral_shield_hc3_board, with_coin_results

H, T = CoinSide.HEADS, CoinSide.TAILS
G, W, P, F = "PMCG1-097", "PMCG1-099", "PMCG1-101", "PMCG1-102"
DRAGONITE, DRAGONAIR, SWITCH, GUST = "neo4-094", "neo4-093", "PMCG1-073", "PMCG1-072"
SQUIRTLE, BLASTOISE, VENUSAUR = "PMCG1-023", "PMCG1-032", "PMCG1-011"
HC3 = "UNRESOLVED_PREVENTED_EFFECT_COIN"

# 登録: (ワザを使うポケモン, ワザの番号, やさしいカイリューへのダメージ, ［ひかりのはどう］が防ぐ要素, 守りなしの持続する効果, 番 8 のワザの宣言の拒否のコード)
NEXT_TURN = ("attack_lock", "CannotAttack", "ATTACK_PREVENTED")
SOURCE = ("attack_lock", "CannotAttackWhileSourceActive", "ATTACK_PREVENTED")
LOCKS = {
    "ES1-006#0": ({"card": "ES1-006", "energy": [F]}, 0, 0, *NEXT_TURN),  # ［しっぽをふる］
    "ES1-025#1": ({"card": "ES1-025", "energy": [F]}, 1, 0, *NEXT_TURN),
    "QSG-004#0": ({"card": "QSG-004", "energy": [F]}, 0, 0, *NEXT_TURN),
    "QSG-039#1": ({"card": "QSG-039", "energy": [F]}, 1, 0, *NEXT_TURN),
    "PMCG2-037#0": ({"card": "PMCG2-037", "energy": [F]}, 0, 0, *NEXT_TURN),
    "PMCG2-030#0": ({"card": "PMCG2-030", "energy": [F]}, 0, 0, *NEXT_TURN),  # サイホーンの［にらみつける］
    "PMCG6-045#0": ({"card": "PMCG6-045", "energy": [P]}, 0, 0, *NEXT_TURN),  # ［あんじをかける］
    "ES3-004#0": ({"card": "ES3-004", "energy": [F]}, 0, 0, "attack_lock", "CannotUseAttack", "ATTACK_LOCKED"),  # ［かなしばり］
    "PRN-008#0": ({"card": "PRN-008", "energy": [F]}, 0, 0, *SOURCE),  # ［にらみつける］（このカードがバトル場にいるかぎり）
    "PRN-011#0": ({"card": "PRN-011", "energy": [F]}, 0, 0, *SOURCE),
    "neo1-024#0": ({"card": "neo1-024", "energy": [F]}, 0, 0, *SOURCE),
    "PRN-025#0": ({"card": "PRN-025", "energy": [F], "evolved_from": "PMCG2-017"}, 0, 0, *SOURCE),
    "neo1-032#0": ({"card": "neo1-032", "energy": [W, W], "evolved_from": "neo1-027"}, 0, 10, "attack_lock", "PeriodAttackLock", "ATTACK_PREVENTED"),  # ［こおりつかせる］
    "PMCG5-030#0": ({"card": "PMCG5-030", "energy": [W, F]}, 0, 20, "attach_lock", "CannotAttachEnergy", None),  # ［クリスタルビーム］
    "PR1-048#0": ({"card": "PR1-048", "energy": [W, F]}, 0, 20, "attach_lock", "CannotAttachEnergy", None),
}
ATTACK_BANS = {rid: v for rid, v in LOCKS.items() if v[5] is not None}
ATTACH_BANS = {rid: v for rid, v in LOCKS.items() if v[5] is None}
RATTATA_F = {"card": RATTATA, "energy": [F]}


def board(attacker, defender="guard", coin=H, damage=20):
    """主体 1 のやさしいカイリュー（HP 100・闘エネルギー 3。控えは闘エネルギー 1 のコラッタ。手札に［ポケモンいれかえ］・［突風］・闘エネルギー 2）が番 6 に［ひかりのはどう］を使い
    （guard）、または使わずに番を終え（none）、主体 0 の番 7。two は使わずに番を終えるやさしいハクリュー（ワザ 2 つ）、powers は使わずに番を終えるゼニガメ（水エネルギー 1）で、控えに
    コラッタ・カメックス（［あまごい］）・フシギバナ（［エナジートランス］。草エネルギー 1）、手札に水エネルギー 2 も持つ。主体 0 のワザのコインは ``coin``（そのあとは「うら」）。"""
    bench, hand = [RATTATA_F], [SWITCH, GUST, F, F]
    if defender == "two":
        active = {"card": DRAGONAIR, "energy": [F, F, F], "damage": damage, "evolved_from": "PMCG1-065"}
    elif defender == "powers":
        active = {"card": SQUIRTLE, "energy": [W]}
        bench = [RATTATA_F, {"card": BLASTOISE, "energy": [W], "evolved_from": [SQUIRTLE, "PMCG1-027"]},
                 {"card": VENUSAUR, "energy": [G], "evolved_from": ["PMCG1-001", "PMCG1-008"]}]
        hand = hand + [W, W]
    else:
        active = {"card": DRAGONITE, "energy": [F, F, F], "damage": damage, "evolved_from": ["PMCG1-065", DRAGONAIR]}
    st = build_test_state([{"active": attacker, "bench": [RATTATA], "deck": [RATTATA] * 6},
                           {"active": active, "bench": bench, "hand": hand, "deck": [RATTATA] * 6}], current_player=1, turn_number=6)
    if defender == "guard":
        st = apply_command(with_coin_results(st, H), UseAttack(1, 0))
    else:
        st = apply_command(st, EndTurn(1))
    return with_coin_results(st, coin, *([T] * 4))


def run(st, attack, apply=apply_command, answer=0, **kw):
    new = apply(st, UseAttack(0, attack), **kw)
    while new.decision is not None:
        new = apply(new, ResolveDecision(new.decision.player, new.decision.id, (new.decision.options[answer if new.decision.player == 0 else 0],)), **kw)
    return new


def settle(state):
    while state.decision is not None:
        state = apply_command(state, ResolveDecision(state.decision.player, state.decision.id, (state.decision.options[0],)))
    return state


def attack_events(before, after):
    out = []
    for e in after.log[len(before.log):]:
        if e["kind"] == "turn_end":
            break
        out.append(dict(e))
    return out


def hand(state, card_id):
    return next(u for u in state.players[1].hand if state.cards[u].card_id == card_id)


def attack(state, index=0):
    """主体 1 の対戦ポケモンのワザ（コインは「うら」）。受け付ければ番は主体 0 に移る。"""
    return settle(apply_command(with_coin_results(state, *([T] * 6)), UseAttack(1, index)))


def attach(state, target):
    return apply_command(state, AttachEnergy(1, hand(state, F), target.card))


def trainer(state, card_id):
    return settle(apply_command(state, PlayTrainer(1, hand(state, card_id))))


def next_turn(state):
    """主体 1 の番 8 を終え、主体 0 の番 9 を終えて、主体 1 の番 10 へ。"""
    st = settle(apply_command(with_coin_results(state, *([T] * 6)), EndTurn(1)))
    return settle(apply_command(with_coin_results(st, *([T] * 6)), EndTurn(0)))


def effects(pokemon):
    return sorted(type(x).__name__ for x in pokemon.persistent_effects)


def full(state):
    return state_to_dict(state, format_version=max(FORMAT_VERSIONS)), [dict(e) for e in state.log], rng_fingerprint(state.rng)


def code_of(test, call):
    with test.assertRaises((EngineError, IllegalActionError)) as raised:
        call()
    return raised.exception.code


class GuardedTest(unittest.TestCase):
    def test_damage_coin_and_lock_prevented_then_attack_and_attach(self):
        for rid, (attacker, index, dealt, element, _effect, _code) in LOCKS.items():
            for side in (H, T):
                with self.subTest(registration=rid, side=side):
                    st = board(attacker, "guard", side)
                    target = st.players[1].active
                    self.assertIsNotNone(attack_effect_guard(st, target))
                    new = apply_command(st, UseAttack(0, index))
                    self.assertIsNone(new.decision)  # ［かなしばり］もワザを選ぶ決定を出さない
                    ev = attack_events(st, new)
                    self.assertEqual([(e["player"], e["result"]) for e in ev if e["kind"] == "coin_flip"], [(0, side.value)])
                    self.assertEqual([e["element"] for e in ev if e["kind"] == "effect_prevented" and e["pokemon_id"] == target.pokemon_id],
                                     [element] if side is H else [])
                    self.assertEqual([e for e in ev if e["kind"] == "persistent_effect_added"], [])
                    active = new.players[1].active
                    self.assertEqual((active.pokemon_id, active.damage, active.persistent_effects), (target.pokemon_id, 20 + dealt, ()))
                    self.assertEqual((new.current_player, new.turn_number), (1, 8))
                    attached = attach(new, active)  # 次の番: 手札からつけることができる
                    self.assertEqual(len(attached.players[1].active.energy), 4)
                    used = attack(attached)  # 次の番: ワザを使える
                    self.assertEqual((used.current_player, used.turn_number), (0, 9))
                    self.assertIn("attack", [e["kind"] for e in used.log[len(attached.log):]])

    def test_knocked_out_by_the_damage_no_coin(self):
        for rid in ("neo1-032#0", "PMCG5-030#0", "PR1-048#0"):
            attacker, index, dealt, *_rest = LOCKS[rid]
            with self.subTest(registration=rid):
                st = board(attacker, "guard", H, damage=100 - dealt)
                done = run(st, index)
                ev = attack_events(st, done)
                self.assertEqual([e for e in ev if e["kind"] in ("coin_flip", "effect_prevented", "persistent_effect_added")], [])
                self.assertEqual(len(done.players[0].prizes), 5)
                self.assertEqual(done.card_def(done.players[1].active.card).id, RATTATA)

    def test_every_preflight_mode_matches_the_direct_command(self):
        boards = [(a, i, s, d, 20) for a, i, *_ in LOCKS.values() for s in (H, T) for d in ("guard", "none")]
        boards += [(LOCKS[rid][0], LOCKS[rid][1], H, "guard", 100 - LOCKS[rid][2]) for rid in ("neo1-032#0", "PMCG5-030#0")]
        boards += [(LOCKS["ES3-004#0"][0], 0, s, "two", 20) for s in (H, T)] + [(LOCKS["PMCG5-030#0"][0], 0, s, "powers", 20) for s in (H, T)]
        for attacker, index, side, defender, damage in boards:
            st = board(attacker, defender, side, damage)
            direct = run(st, index)
            for mode in PREFLIGHT_MODES:
                with self.subTest(card=attacker["card"], side=side, defender=defender, damage=damage, mode=mode):
                    self.assertEqual(full(run(st, index, apply_kernel, preflight=mode)), full(direct))


class UnguardedTest(unittest.TestCase):
    def test_attack_bans_on_the_next_turn(self):
        for rid, (attacker, index, _dealt, _element, effect, code) in ATTACK_BANS.items():
            with self.subTest(registration=rid):
                done = run(board(attacker, "none", H), index)
                locked = done.players[1].active
                self.assertEqual((done.current_player, done.turn_number, effects(locked)), (1, 8, [effect]))
                self.assertEqual(code_of(self, lambda: attack(done)), code)
                self.assertEqual(len(attach(done, locked).players[1].active.energy), 4)  # ワザの禁止はエネルギーをつけることを止めない
                switched = trainer(done, SWITCH)  # 入れ替わったポケモンはワザを使える。はなれたポケモンの効果は消える
                self.assertEqual(switched.card_def(switched.players[1].active.card).id, RATTATA)
                self.assertEqual([p.persistent_effects for p in switched.players[1].bench if p.pokemon_id == locked.pokemon_id], [()])
                self.assertEqual(attack(switched).current_player, 0)
                gusted = trainer(done, GUST)  # 発生源（主体 0 のバトル場のポケモン）がはなれる
                if effect == "CannotAttackWhileSourceActive":
                    self.assertEqual(attack(gusted).current_player, 0)
                else:
                    self.assertEqual(code_of(self, lambda: attack(gusted)), code)
                later = next_turn(done)
                if effect == "PeriodAttackLock":  # ［こおりつかせる］: 以後（バトル場をはなれるまで）
                    self.assertEqual(effects(later.players[1].active), [effect])
                    self.assertEqual(code_of(self, lambda: attack(later)), code)
                    moved = trainer(later, SWITCH)
                    self.assertEqual([p.persistent_effects for p in moved.players[1].bench if p.pokemon_id == locked.pokemon_id], [()])
                else:  # 次の相手の番が終わると消える
                    self.assertEqual(later.players[1].active.persistent_effects, ())
                    self.assertEqual(attack(later).current_player, 0)

    def test_kanashibari_locks_only_the_chosen_attack(self):
        attacker = LOCKS["ES3-004#0"][0]
        for answer in (0, 1):
            with self.subTest(answer=answer):
                st = board(attacker, "two", H)
                new = apply_command(st, UseAttack(0, 0))
                self.assertEqual((new.decision.kind, new.decision.player, new.decision.options), ("select_opponent_attack", 0, (0, 1)))
                done = run(st, 0, answer=answer)
                self.assertEqual(code_of(self, lambda: attack(done, answer)), "ATTACK_LOCKED")
                self.assertEqual(attack(done, 1 - answer).current_player, 0)
                later = next_turn(done)
                self.assertEqual(attack(later, answer).current_player, 0)

    def test_crystal_beam_attach_routes(self):
        for rid, (attacker, index, *_rest) in ATTACH_BANS.items():
            with self.subTest(registration=rid):
                done = run(board(attacker, "none", H), index)
                locked = done.players[1].active
                self.assertEqual(effects(locked), ["CannotAttachEnergy"])
                self.assertEqual(code_of(self, lambda: attach(done, locked)), "ENERGY_ATTACH_PREVENTED")
                self.assertEqual(len(attach(done, done.players[1].bench[0]).players[1].bench[0].energy), 2)  # 控えにはつけられる
                self.assertEqual(attack(done).current_player, 0)  # ワザは使える
                later = next_turn(done)
                self.assertEqual(later.players[1].active.persistent_effects, ())
                self.assertEqual(len(attach(later, later.players[1].active).players[1].active.energy), 4)
        done = run(board(LOCKS["PMCG5-030#0"][0], "powers", H), 0)
        locked = done.players[1].active
        rattata, blastoise, venusaur = done.players[1].bench
        grass = venusaur.energy[0]

        def rain_dance(state, target):
            return apply_command(state, UsePokemonPower(1, blastoise.pokemon_id, 0, energy=hand(state, W), target=target.pokemon_id))

        def energy_trans(state, target):
            return apply_command(state, UsePokemonPower(1, venusaur.pokemon_id, 0, energy=grass, source=venusaur.pokemon_id, target=target.pokemon_id))

        self.assertEqual(effects(locked), ["CannotAttachEnergy"])
        self.assertEqual(code_of(self, lambda: rain_dance(done, locked)), "ENERGY_ATTACH_PREVENTED")  # 特殊能力で手札からつける
        self.assertEqual(len(rain_dance(done, blastoise).players[1].bench[1].energy), 2)
        self.assertEqual(code_of(self, lambda: energy_trans(done, locked)), "UNRESOLVED_ATTACH_BLOCK_SCOPE")  # 場のエネルギーのつけかえ（CB1。今までどおり）
        self.assertEqual(len(energy_trans(done, rattata).players[1].bench[0].energy), 2)
        later = next_turn(done)
        self.assertEqual(len(rain_dance(later, later.players[1].active).players[1].active.energy), 2)
        self.assertEqual(len(energy_trans(later, later.players[1].active).players[1].active.energy), 2)

    def test_tails_no_lock(self):
        for rid, (attacker, index, *_rest) in LOCKS.items():
            with self.subTest(registration=rid):
                done = run(board(attacker, "none", T), index)
                self.assertEqual(done.players[1].active.persistent_effects, ())
                self.assertEqual(len(attach(done, done.players[1].active).players[1].active.energy), 4)
                self.assertEqual(attack(done).current_player, 0)


class ExcludedTest(unittest.TestCase):
    def test_later_attack_coin_keeps_hc3(self):
        # v0.238 から［やみのこえ］・［ツイスター］・［すくいなげ］も受理し、［ひかりのはどう］の相手の HC3 の登録はなくなったので、受理と、直接・先読みの 3 方法の一致を確かめる形に変えた（名前はそのまま。tests/test_light_pulse_last_hc3_v0_238.py）
        # v0.233 から［スミをかける］・［オクタンほう］（それ以後ワザを使うたびにコイン）も受理するので、相手のエネルギーのトラッシュの［サイコブラスト］・［はかいのうず］に変えた（名前はそのまま）。
        # v0.234 からそれも受理するので、選ぶ特殊状態の［デルタビーム］と、ついているカードを手札にもどす［ツイスター］に変え、v0.235 から［デルタビーム］も受理するので、
        # 自分もねむりにする［ねころぶ］に変えた
        for attacker, index in (({"card": "PMCG6-054", "energy": [P, P, P], "evolved_from": ["PMCG6-049", "PMCG6-050"]}, 1),  # ［やみのこえ］（相手がきぜつしなかったらコイン 2 枚。v0.237 から［ねころぶ］は受理するので変えた）
                                ({"card": "ES3-032", "energy": [F, F], "evolved_from": "ES1-024"}, 0)):  # ［ツイスター］
            for side in (H, T):
                with self.subTest(card=attacker["card"], side=side):
                    st = board(attacker, "guard", side)
                    before = full(st)
                    direct = apply_command(st, UseAttack(0, index))
                    for mode in PREFLIGHT_MODES:
                        self.assertEqual(full(apply_kernel(st, UseAttack(0, index), preflight=mode)), full(direct))
                    guarded = st.players[1].active
                    self.assertEqual((direct.decision, direct.players[1].active.pokemon_id, direct.players[1].active.energy), (None, guarded.pokemon_id, guarded.energy))
                    self.assertEqual(full(st), before)

    def test_neutral_shield_hc3_unchanged(self):
        state, command = neutral_shield_hc3_board(0)
        for mode in PREFLIGHT_MODES:
            with self.subTest(mode=mode):
                self.assertEqual(code_of(self, lambda: apply_kernel(with_coin_results(state, H), command, preflight=mode)), HC3)

    def test_the_paths_are_shared_code(self):
        for cls in (PR.OpponentCannotAttack, PR.OpponentAttackLock, PR.OpponentAttackLockWhileSourceActive):
            self.assertIn("allow_light_pulse", inspect.getsource(cls.run))
        self.assertIn("allow_light_pulse", inspect.getsource(PR._opponent_lock))
        self.assertIn("_light_pulse_lock_coin_path", inspect.getsource(PR.OpponentPeriodLock.light_pulse_effect_coin_path))
        self.assertNotIn("light_pulse_effect_coin_path", vars(PR.StopDefenderPowers))  # 特殊能力・進化の禁止は v0.231 の型だけの判定（偽）を受け継ぐ
        self.assertNotIn("light_pulse_effect_coin_path", vars(PR.OpponentEvolutionLock))


if __name__ == "__main__":
    unittest.main()
