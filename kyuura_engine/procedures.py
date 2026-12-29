"""対戦の進行の共通の手続き（v0.15a。docs/integration-dependencies-v0.15a.md）。

v0.13 まで ``engine.py`` の中にあった、状態を変える手続きのうち、v0.13 の解決の経路（``engine.py``）と v0.15 の解決の基盤
（``kyuura_engine/resolution/``）の両方が使うものです。中身（ルールの意味・ログの形と順番・乱数の使い方）は v0.13 と同じで、
名前の先頭の ``_`` をとっただけです（``engine.py`` は v0.13 の名前で読み込む）。``engine.py`` を読み込みません。

- 番の始まり・終わり: ``begin_turn``・``expire_at_turn_end``（番の終わりの期限）・``discard_expired_attachments``
- ポケモンチェック: ``pokemon_check_poison``（2 の「どく」）・``pokemon_check_sleep_and_paralysis``（3・4 と次の番）
- こんらん: ``confusion_check``・``confusion_damage``・``confusion_damage_problem``
- きぜつ・対戦の終わり・止める: ``knock_out``・``finish``・``halt``

きぜつのあとの流れ（サイド・勝ち負け・交代・決定）は、解決の基盤（``resolution/flow.py``）が持ちます（v0.16b で v0.13 の経路
（``engine.py``）を外し、1 つになった）。
"""

from __future__ import annotations

import itertools
from typing import TYPE_CHECKING

from . import judge
from .coins import CoinSide, flip_coins
from .conditions import CONFUSION_DAMAGE, paralysis_recovery_turn, recover_from_paralysis, recover_from_sleep
from .effects import (
    DARKNESS_BONUS, DARKNESS_RECEIVED_POWER_CODE, PENALTY_DAMAGE, darkness_penalties, darkness_received_power_problem,
    non_attack_received_damage, poison_received_damage, record_non_attack_received, POISON_RECEIVED_POWER_CODE, scram_due, scram_slots, scram_watch, scram_working, SCRAM_TIMING_CODE,
    knocked_by_hp, discard_expiring_energy, miracle_turn_end_problem,
    EXPIRE_TO_HAND,
    TypeReadingsDiffer, attack_damage_modifiers, confusion_power_modifiers, cursed_weakness_multiplier, definition_views, max_hp, poison_received_power_problem,
    same_for_type_readings, shift_duration_error, MAX_HP_DROP_CODE, TRANSFORM_RECOVERED_PATH, TRANSFORM_REVERT_KO_CODE, max_hp_drops, revert_ko_drop_check, revert_ko_drops, state_stop_after, stadium_attack_damage_modifiers,
    pokemon_check_berries, special_energy_effect,
    poison_check_amount, remove_expired_poison_mists, sleep_check_coins,
    DISCARD_BY_KNOCK_OUT, energy_discard_plan, return_discarded_energy,
    bench_guard_holders, char_check_targets,
    confusion_damage_calculation, weakness_resistance_log,
)
from .conventions import continuation_for, continuation_for_path, path_limited, record_application, stop_without_continuation  # v0.142: 止める前の続行規約の照会（v0.143: 分岐の手前の照会と規約を当てた記録）
from .errors import SECRET_PLAN_HIDDEN_CODE, UnsupportedError
from .persistent import (KNOCK_OUT, USED, dealt_attack_damage_reductions, knockout_survivals, received_attack_damage_bonuses, remove_expired_persistent_effects, remove_on_damage, remove_persistent_effects,
                         knockout_lock_continuation, leave_lock, remove_source_left_effects, remove_turn_start_expired_persistent_effects, require_can_leave, unstated_knockout_lock)
from .state import ATTACK_FIELD_POWER_SUPPRESSION, GUARD_SCOPE_ATTACK, OPPONENT_POWER_SUPPRESSION, POWER_SUPPRESSION, Halt, Phase
from .history import note_turn_start
from .history import prune as prune_history
from .zones import draw_cards, return_expired_set_aside

if TYPE_CHECKING:
    from .state import GameResult, GameState, PokemonInPlay

# きぜつのあとの決定の続き（context の "then"）: ポケモンチェックの中（2 の「どく」）のきぜつのあとの決定（v0.3a）。
# 交代が終わったら、ポケモンチェックの残り（3 の「ねむり」・4 の「マヒ」。v0.3b）をしてから次の番を始める。
# 値は v0.3a と同じ（ポケモンチェックの中で、次の番はまだ始まっていないことを表す。書き出しの形を変えないため）
NEXT_TURN = "next_turn"
# v0.42: 特殊能力の処理のあと（きぜつ・場をはなれて空いたバトル場）の決定の続き。サイド・勝ち負け・ふしちょう・交代が終わったら、番のプレイヤーの番に
# もどる（``Phase.MAIN``。特殊能力を使っても番は終わらない。p.311・p.323）。ワザのあと（続きなし = 番の終わり）・ポケモンチェックの中（NEXT_TURN）と区別する
CONTINUE_TURN = "continue_turn"
# v0.544（docs/play-convention-tr154-v0.544.md）: ポケモンチェックの 3・4 の回復のすぐあとのきぜつの決定の続き。3・4 はもう終わっているので、交代が終わったら次の番を始める
BEGIN_TURN = "begin_turn"
IN_CHECK_STEPS = (NEXT_TURN, BEGIN_TURN)  # ポケモンチェックの中（次の番はまだ始まっていない）の決定の続き

# v0.47（KA1。docs/fossil-hidden-info-v0.47.md 4 章）: ポケモンチェックの「どく」のダメージ（ワザによるダメージではない。p.321・p.322）に、受けるダメージを変える
# 常にはたらく特殊能力（カブトの［カブトアーマー］「このカードが受けるダメージは半分(切りすて)になる。(ダメージ以外の効果はそのまま)」）を当てはめるか
POISON_RECEIVED_POWER = Halt(
    code=POISON_RECEIVED_POWER_CODE,
    message=(
        "説明の「受けるダメージ」がポケモンチェックの「どく」のダメージを含むかは、公式ルール 2000.02.14版（p.321 のダメージの計算はワザによるダメージ・p.322 の"
        "「どく」）とカードの文面から決められないので、ダメージを与える前に対戦を止める（KA1）"
    ),
    references=("P43 p.321", "P43 p.322", "P43 p.323", "NEO-2000-OFFICIAL-RULES", "docs/fossil-hidden-info-v0.47.md 4 章"),
)

# v0.91: FA1（v0.89 のだましうち）の停止コード。くろこげマーカーのダメージの「「弱点・抵抗力・特殊能力・その他の効果」に関係なく」でも同じ問い
IGNORED_EFFECTS_SCOPE_CODE = "UNRESOLVED_IGNORED_EFFECTS_SCOPE"

POKEMON_CHECK_DOUBLE_KNOCKOUT = Halt(
    code="UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT",
    message=(
        "ポケモンチェックの「どく」のダメージで、両方のプレイヤーのポケモンがきぜつする。"
        "同時のきぜつか（p.324）、バトル場に出す順番（pp.323〜324。ポケモンチェックはどちらの番でもない。p.323）、"
        "サイドを取る順番を決めるプレイヤー（p.325）が公式ルール 2000.02.14版から決められないので、対戦を止める。"
    ),
    references=("P43 p.322", "P43 p.323", "P43 p.324", "P43 p.325", "NEO-2000-OFFICIAL-RULES", "knockout_timing"),
)


def expire_at_turn_end(state: GameState) -> bool:
    """番の終わりの期限（v0.13 の ``engine._end_turn`` の前半と同じ順番）: ついているトレーナーのトラッシュ（v0.2c）→ ワザによる持続する
    効果（v0.4b）→ こんらんで「にげる」に失敗した記録（v0.3c）→ ログ ``turn_end``。このあとにポケモンチェック。

    v0.59: この番の終わりに、まきちらせ!ベトベトガスの効果（``POWER_SUPPRESSION``）が消えるなら、消えたあと（特殊能力がまたはたらく。CR-POWER-BACK-AFTER-RECOVERY と同じ
    読み方）の状態が受け付けられない状態（決められない姿・ダメージ以外の原因で最大HPがのっているダメージ以下。``effects.state_stop_after``）になるかを、期限の処理の前に
    状態の複製の上で確かめ、なるなら対戦を止めて（``Phase.HALTED``）偽を返す（番の終わりのあとにきぜつの判定はなく、どの操作でも番は終わるので、コマンドを拒否しない。
    v0.48 のポケモンチェックの MH1 と同じ形）。ほかは期限の処理をして真を返す。"""
    # v0.92: やみのはどう（``ATTACK_FIELD_POWER_SUPPRESSION``）も同じ（消える番の終わり）
    if any(record.kind in (POWER_SUPPRESSION, OPPONENT_POWER_SUPPRESSION, ATTACK_FIELD_POWER_SUPPRESSION) and record.expires_turn == state.turn_number
           for record in state.trainer_effects):
        trial = state.clone()
        _expire_at_turn_end(trial)
        stop = state_stop_after(state, trial)
        if stop is not None:
            code, message = stop
            halt(state, Halt(code=code, message=f"番の終わりに特殊能力を消す効果（まきちらせ!ベトベトガス・ふしぎなガス・やみのはどう）が消えると: {message}",
                             references=("GR-2000-P323-KNOCKOUT", "CR-POWER-BACK-AFTER-RECOVERY", "docs/energy-control-power-suppression-v0.59.md")))
            return False
    miracle = miracle_turn_end_problem(state)
    if miracle is not None:
        # v0.85（MEW1）: ［きせきのかぜ］で効果の消えたミラクルエネルギーが、番の終わりに場にある（「つけた番の終わりにトラッシュする」が消えるか決まらない）。番の終わりは
        # どの操作でも来るのでコマンドを拒否せず、期限の処理の前に止める
        code, message = miracle
        halt(state, Halt(code=code, message=message, references=("docs/entry-powers-energy-lifecycle-v0.85.md",)))
        return False
    _expire_at_turn_end(state)
    return True


def _expire_at_turn_end(state: GameState) -> None:
    discard_expired_attachments(state)
    discard_expiring_energy(state)  # v0.85: ミラクルエネルギー（「つけた番の終わりにトラッシュする」）
    remove_expired_persistent_effects(state)
    for p in state.players:
        for pokemon in p.in_play():
            pokemon.retreat_failed_turn = None
            # v0.44: トレーナー「サカキ」の、今の番だけの進化の許可（説明の「今の番」「同じ番で」）
            pokemon.evolution_permission_turn = None
    # v0.31: 「エナジーバーン」で「炎」エネルギーになったエネルギーは、自分の番の終わりにもとにもどる（TXT-CHARIZARD の最新の説明）
    state.energy_burn = ()
    remove_expired_color_effects(state)  # v0.88: ［せんすい］・［エナジーコンバーター］の「この番が終わるまで」
    # v0.49: 「思い出させる」の「この番だけ」（docs/virtual-attacks-transformation-v0.49.md 6 章）。ログ ``recall`` の番で分かるので、消すログは出さない
    state.recalls = ()
    remove_expired_trainer_locks(state)  # v0.47
    remove_expired_trainer_effects(state)  # v0.56
    return_expired_set_aside(state)  # v0.63: くすぐりマシーンで置いておいたカード（「次の相手の番の終わりまで」）
    state.add_event("turn_end", player=state.current_player)


def remove_expired_color_effects(state: GameState) -> None:
    """v0.88（docs/type-energy-colors-v0.88.md 2 章）: 特殊能力で色を変える効果（``GameState.color_effects``。［せんすい］・［エナジーコンバーター］の「この番が終わるまで」）を
    この番の終わりの窓で消す（番の終わり方によらない）。1 つにつきログ ``color_effect_removed``（``reason`` は ``expired``）。勝敗が決まった番は番の終わりが来ないので残る。"""
    for record in state.color_effects:
        if record.turn != state.turn_number:
            raise RuntimeError(f"前の番の色を変える効果 {record} が残っている（番の終わりに消していない。エンジンの不具合）")
        state.add_event("color_effect_removed", player=record.player, pokemon_id=record.source, color_effect=record.kind, target=record.target,
                        color=record.color.value, reason="expired")
    state.color_effects = ()


def remove_expired_trainer_locks(state: GameState) -> None:
    """v0.47: 消える番（``expires_turn``）が今の番の、期限のあるトレーナーの使用の禁止（``GameState.trainer_locks``。ずつう・こうしゅうはの「次の相手の番の終わりまで」）
    を消す。1 つにつきログ ``trainer_lock_removed``（``player``・``source_player``・``effect``・``created_turn``・``expires_turn``・``reason`` は ``expired``）。常にはたらく
    特殊能力による禁止（［アレルギーかふん］）は状態に持たないので関係しない。"""
    kept = []
    for lock in state.trainer_locks:
        if lock.expires_turn == state.turn_number:
            origin = {} if lock.origin == "attack" else {"origin": lock.origin}  # v0.56: トレーナーの効果の禁止だけ書く（ワザの禁止のログの形は v0.55 と同じ）
            state.add_event("trainer_lock_removed", player=lock.player, source_player=lock.source_player, effect=lock.effect,
                            created_turn=lock.created_turn, expires_turn=lock.expires_turn, reason="expired", **origin)
        else:
            kept.append(lock)
    state.trainer_locks = tuple(kept)


def remove_expired_trainer_effects(state: GameState) -> None:
    """v0.56: 消える番（``expires_turn``）が今の番の、プレイヤーに与えた期限のあるトレーナーの効果（``GameState.trainer_effects``。カスミ・キョウの「この番」、見えない壁の
    「次の相手の番が終わるまで」）を消す。1 つにつきログ ``trainer_effect_removed``（``player``・``effect_kind``・``trainer_card``・``card_id``・``created_turn``・``expires_turn``・
    ``reason`` は ``expired``）。番の終わり方（ワザ・番を終える操作・ロケット団員の「うら」）によらず、この番の終わりの窓で消す。"""
    kept = []
    for record in state.trainer_effects:
        if record.expires_turn == state.turn_number:
            state.add_event("trainer_effect_removed", player=record.player, effect_kind=record.kind, trainer_card=record.source_card, card_id=record.card_id,
                            created_turn=record.created_turn, expires_turn=record.expires_turn, reason="expired")
        else:
            kept.append(record)
    state.trainer_effects = tuple(kept)


def pokemon_check_poison(state: GameState, knockout_check=None, answers: tuple | None = None, fire_scram=None) -> list[tuple[int, PokemonInPlay]] | None:
    """ポケモンチェック（p.323）の始まりと 1 の「指示されたこと」（v0.78 の悪エネルギー）と 2 の「どく」のダメージ（v0.13 の ``engine._pokemon_check`` の前半と同じ）。

    ログ ``pokemon_check`` →（v0.78）悪エネルギーの効果（ログ ``darkness_energy_damage``・``darkness_energy_counters``）→ どく状態のポケモンにダメージ（ログ ``poison_damage``）。
    HP 以上のダメージのポケモン（番を終えたプレイヤーの場から。バトル場 → ベンチ）を返す。両方のプレイヤーのポケモンがきぜつする場合は、ダメージを与える前に対戦を止め
    （``UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT``）、None を返す。v0.253: ただし 1 の「指示されたこと」がなく 2 の「どく」だけできぜつするなら止めずに、両方のポケモンを
    返す（``_pokemon_check_plan``。``knockout_check`` はそこへ渡す）。

    v0.78（docs/darkness-metal-energy-v0.78.md 5 章）: 1 と 2 のあいだのきぜつの判定の時点は決めない（どの時点でも結果が変わらない場合だけを処理する: 両方のプレイヤーの
    ポケモンがきぜつするなら 1・2 を合わせて止める）。［ずらかる］のポケモンの残りHPが、1・2 の途中で「10」になってそのあと変わるなら、はたらく時点で結果が変わるので、
    ダメージを与える前に止める（SC1）。悪エネルギーの効果は、ワザによるダメージではないので「ダメージを受けない」状態・持続する効果（どちらの番でもない。p.323）を
    見ない（どくと同じ）。受けるダメージを変える常にはたらく特殊能力で量が変わるなら DE1、「悪」「わるい」ポケモンかが
    VS1 で決まらなければ VS1 で、どれもダメージを与える前に止める。鋼エネルギー（NIP1X-010）は悪エネルギーのダメージ（カードごと）・どくのダメージを「-10」する。

    v0.91（docs/marker-check-field-reset-v0.91.md 4 章）: 1 の「指示されたこと」に、くろこげマーカーのコイン（ログ ``char_check``）と「うら」の 20 ダメージ（ログ ``char_damage``。
    弱点・抵抗力・特殊能力・その他の効果に関係なく）を加えた。どのコインの結果でも 1・2 の確かめ（``_pokemon_check_plan``）で止めないことを
    コインの前に確かめる（``_char_coin_stop``）。実際の処理の順番は 悪エネルギー → くろこげマーカー → きのみ → どく。くろこげマーカーがなければ v0.90 までと同じ。

    v0.534（docs/darkness-bench-guard-v0.534.md）: 悪エネルギーのダメージに［ベンチガード］を使えるなら、コイン・ダメージの前に、持ち主に使うかを聞く決定を出して None を返す
    （``_offer_check_question``）。答えのあとは ``answers``（それまでの答え。``check_answers``）で続ける（ログ ``pokemon_check`` は書き直さない）。
    """
    if answers is None:
        state.add_event("pokemon_check")
        answers = ()
        if not _reveal_darkness_holders(state):
            return None
    steps = _ScramSteps(state)

    def settle() -> None:
        # v0.545（docs/play-convention-tr155-v0.545.md）: 1 つの処理ごとに、残りHPが「10」になった［ずらかる］を、続行規約によりその時点ではたらかせる（もどすのは ``resolution.flow`` が渡す
        # ``fire_scram``。先読みの ``_leave_for_scram`` と同じ時点・同じ条件）
        for owner, pokemon, slot in steps.due(state):
            record_application(state, steps.lookup, player=owner, pokemon_id=pokemon.pokemon_id)
            fire_scram(owner, pokemon, slot)

    order = (state.current_player, 1 - state.current_player)  # ログの順（番を終えたプレイヤーの場から）
    # v0.91（docs/marker-check-field-reset-v0.91.md 4 章）: くろこげマーカーのコイン（1 の「指示されたこと」）。どのコインの結果でも止めないことを、コインを投げる前に確かめる
    chars = char_check_targets(state, check_sides(order, answers))
    guards = check_guards(answers)
    if _offer_check_question(state, order, answers, knockout_check):
        return None
    base, first = state, check_first(state, order, answers)
    char_damages: tuple[tuple[int, int], ...] = ()
    if chars:
        stop = _char_coin_stop(state, order, chars, answers, knockout_check)
        if stop is not None:
            halt(state, stop)
            return None
    else:
        plan = _pokemon_check_plan(state, order, knockout_check=knockout_check, answers=answers)
        if isinstance(plan, Halt):
            halt(state, plan)
            return None
    if first:  # v0.535: 番を終えたプレイヤーが先にすると決めたきのみ（コイン・ダメージの前。はたらく条件を満たさなければ、このポケモンチェックでははたらかない）
        base = state.clone()
        _run_berries(state, order, first, settle)
        chars = char_check_targets(state, check_sides(order, answers))
    if chars:
        char_damages = _flip_char_coins(state, chars)
    ko_point: list[int] = []
    double: list[tuple[str, tuple[int, ...]]] = []
    passed: list[int] = []
    plan = _pokemon_check_plan(base, order, char_damages, ko_point, knockout_check, double, answers, passed)
    if isinstance(plan, Halt):
        raise RuntimeError(f"ポケモンチェックの確かめのあとに止める理由 {plan.code} が見つかった（コイン・ダメージの前にすべての結果を確かめた。エンジンの不具合）")
    poisoned_ids = plan
    if passed:
        # v0.536（docs/play-convention-tr151-v0.536.md）: 1 の途中で HP 以上になり、そのあとのきのみで HP より小さくなるポケモン。続行規約により、途中ではきぜつさせない
        record_application(state, continuation_for(state, BERRY_ORDER_CODE), pokemon_ids=tuple(passed))
    if ko_point:
        # v0.143（PC-CHECK-KO-POINT）: 1 のあとに HP 以上のポケモンがいて、1 と 2 のあいだに判定する読み方と結果が変わる。規約により 2 のあとに 1 回だけ判定する（今の処理の順のまま）
        record_application(state, continuation_for(state, MID_CHECK_KNOCKOUT_CODE), pokemon_ids=tuple(ko_point))
    for path, pokemon_ids in double:
        # v0.351（docs/play-convention-tr60-v0.351.md）・v0.542（docs/play-convention-tr152-v0.542.md）: 1 の「指示されたこと」をふくむ、両方のプレイヤーのポケモンのきぜつ。
        # 続行規約により、2 のあとに同時のきぜつとして判定する
        record_application(state, continuation_for_path(state, POKEMON_CHECK_DOUBLE_KNOCKOUT.code, path), pokemon_ids=pokemon_ids)
    penalties = darkness_penalties(state, order)
    berries = pokemon_check_berries(state, order)
    per = state.rules.damage_per_counter
    for owner, pokemon, uid, kind in penalties:
        if state.find_pokemon(pokemon.pokemon_id) is None:
            continue  # v0.545: ［ずらかる］で場をはなれた
        if kind == PENALTY_DAMAGE:
            received = non_attack_received_damage(state, pokemon, DARKNESS_BONUS, DARKNESS_RECEIVED_POWER_CODE)
            taken = guards.get(uid, ())  # v0.534: ［ベンチガード］でかわりに受けるサイドン
            amount = received.amount - DARKNESS_BONUS * len(taken)
            record_non_attack_received(state, owner, pokemon, received)
            pokemon.damage += amount
            guarded = {"bench_guard": tuple((pid, DARKNESS_BONUS) for pid in taken)} if taken else {}
            state.add_event("darkness_energy_damage", player=owner, pokemon=pokemon.card, pokemon_id=pokemon.pokemon_id, energy=uid, amount=amount,
                            total_damage=pokemon.damage, **received.log(), **guarded)
            if amount or not taken:
                remove_on_damage(state, owner, pokemon, amount)
            if taken:
                from .movement import guards_take

                guards_take(state, owner, pokemon.pokemon_id, taken, state.cards[uid].card_id)
        else:
            pokemon.damage += per
            state.add_event("darkness_energy_counters", player=owner, pokemon=pokemon.card, pokemon_id=pokemon.pokemon_id, energy=uid, counters=1,
                            total_damage=pokemon.damage)
        settle()
    for pid, amount in char_damages:
        # v0.91: くろこげマーカーの「うら」の「「弱点・抵抗力・特殊能力・その他の効果」に関係なく、20ダメージ」（ワザによるダメージではない。鋼エネルギー・受けるダメージを変える
        # 特殊能力も当てはめない。ログ ``char_damage``）。「かげぶんしん」はダメージを受けたら消える（どくと同じ）
        found = state.find_pokemon(pid)
        if found is None:
            continue  # v0.545: ［ずらかる］で場をはなれた
        owner, pokemon = found
        pokemon.damage += amount
        state.add_event("char_damage", player=owner, pokemon=pokemon.card, pokemon_id=pid, amount=amount, total_damage=pokemon.damage)
        remove_on_damage(state, owner, pokemon, amount)
        settle()
    for owner, pokemon, attached, effect in berries:
        if state.find_pokemon(pokemon.pokemon_id) is None:
            continue  # v0.545
        if pokemon.pokemon_id not in first and effect.triggers(state, pokemon):  # 悪エネルギーのあとの今の場で。v0.535: 順番で結果が変わるなら、番を終えたプレイヤーが決めた順番（``first`` は処理した）
            effect.consume(state, owner, pokemon, attached)
            settle()
    poisoned = [state.find_pokemon(pid) for pid in poisoned_ids]  # 1 のあと（きのみで回復したあと）にどく状態のポケモン
    for owner, pokemon in poisoned:
        # v0.119: どくの量は共通の問い合わせ（どく状態の性質・［ポイズンミスト］・鋼エネルギー（v0.78。NIP1X-010））。決まらない場合は、ダメージを与える前の確かめ（``_pokemon_check_plan``）で
        # 止めた（同じ状態で求め直す）
        found = poison_check_amount(state, owner, pokemon)
        received = poison_received_damage(state, pokemon, found)  # v0.466: KA1 の続行規約（受けるダメージを変える特殊能力）。規約がなければ found.amount と同じ
        amount = received.amount
        record_non_attack_received(state, owner, pokemon, received)
        for code, case in found.conventions:
            # v0.145（docs/poison-mist-play-po-v0.145.md）: どくの量を決めた続行規約ごとに 1 つ、このポケモンの poison_damage の直前に書く（実際の処理だけ。先読み・確かめは書かない）
            record_application(state, continuation_for(state, code, case), pokemon_id=pokemon.pokemon_id, amount=amount,
                               **({"ended_mists": dict(found.ended)[case]} if case is not None else {"poison_mists": found.mists}))
        pokemon.damage += amount
        state.add_event(
            "poison_damage",
            player=owner,
            pokemon=pokemon.card,
            pokemon_id=pokemon.pokemon_id,
            amount=amount,
            total_damage=pokemon.damage,
            **received.log(),
            **_poison_change_log(pokemon, found),
        )
        remove_on_damage(state, owner, pokemon, amount)  # v0.60: 「かげぶんしん」はダメージを受けたら消える（どくのダメージも「ダメージ」）
        settle()
    return [
        (owner, pokemon)
        for owner in order
        for pokemon in state.players[owner].in_play()
        if knocked_by_hp(state, pokemon)
    ]


FACE_DOWN_DARKNESS_PATH = "darkness_energy_check"  # v0.548: FD1 の続行規約の経路（うらのカードに、ポケモンチェックのたびの効果のある悪エネルギーがついている）


def _reveal_darkness_holders(state: GameState) -> bool:
    """v0.548（docs/play-convention-tr158-v0.548.md。FD1。決定用の一覧の AD2）: ポケモンチェックの 1 の始めに、悪エネルギーの効果を受けるうらのカード（マチスの秘策）を、続行規約があればおもてにする
    （「たねポケモン」でなければ、ついているカードごとトラッシュする。``zones.reveal_face_down``）。そのあとの「悪」「わるい」ポケモンかの確かめ・ダメージは、おもてのカードで行う。規約がなければ
    何もしない（名前を読むところで FD1 で止める）。おもてにしたことで受け付けられない状態になれば、対戦を止めて偽。"""
    if not state.face_down_cards:
        return True
    lookup = continuation_for_path(state, SECRET_PLAN_HIDDEN_CODE, FACE_DOWN_DARKNESS_PATH)
    if lookup is None:
        return True
    from .zones import reveal_face_down

    holders = [(owner, pokemon) for owner in (state.current_player, 1 - state.current_player) for pokemon in state.players[owner].in_play()
               if state.is_face_down(pokemon) and any(state.card_def(uid).is_special_energy and special_energy_effect(state, uid).pokemon_check_penalty for uid in pokemon.energy)]
    for owner, pokemon in holders:
        before = state.clone()
        record_application(state, lookup, player=owner, pokemon_id=pokemon.pokemon_id)
        reveal_face_down(state, owner, pokemon, cause="effect")
        stop = state_stop_after(before, state)
        if stop is not None:
            halt(state, Halt(code=stop[0], message=f"ポケモンチェックの悪エネルギーで、うらのカード {pokemon.pokemon_id} をおもてにすると: {stop[1]}",
                             references=("GR-2000-P323-POKEMON-CHECK", "docs/play-convention-tr158-v0.548.md")))
            return False
    return True


def _poison_change_log(pokemon: PokemonInPlay, found) -> dict:
    """v0.119: ログ ``poison_damage`` に加える、どくの量を変えた性質・効果（どく状態のダメージカウンターの数にかける数 ``multiplier``・当てはめた［ポイズンミスト］の発生源の場の番号
    ``poison_mists``）。どちらもなければ空（v0.118 までのログの形は変えない）。"""
    extra: dict = {}
    if found.multiplier != 1:
        extra["multiplier"] = found.multiplier
    if found.mists:
        extra["poison_mists"] = found.mists
    return extra


# v0.534（docs/darkness-bench-guard-v0.534.md）・v0.535（docs/pokemon-check-order-v0.535.md）: ポケモンチェックの途中の決定。コイン・ダメージの前に、1 つずつ聞く。続きの情報は
# ``reactions.CHECK`` の (種類, 問い, それまでの答え) だけで、答えがそろったら、状態を変える処理を止まらずに終える
CHECK_ORDER = "order"  # 問い ("order", きのみのカード, 持ち主, つけているポケモン)。答え ("order", きのみのカード, (0: ダメージが先 / 1: きのみが先,))。決めるのは番を終えたプレイヤー（p.323）
CHECK_GUARD = "guard"  # 問い ("guard", 悪エネルギーのカード, 持ち主, 受けるポケモン)。答え ("guard", 悪エネルギーのカード, かわりに受けるサイドンの並び)
# v0.538（docs/char-coin-order-v0.538.md）: 両方のプレイヤーがくろこげマーカーのコインを投げるとき、どちらの場から投げるか。問い ("sides", 0, 番を終えたプレイヤー, その相手)。
# 答え ("sides", 0, (0: 番を終えたプレイヤーの場から / 1: 相手の場から,))。決めるのは番を終えたプレイヤー（p.323）。どちらでも止まるかは変わらないので、最後に聞く
CHECK_SIDES = "sides"
DAMAGE_FIRST, BERRY_FIRST = 0, 1
OWN_SIDE_FIRST, OTHER_SIDE_FIRST = 0, 1


def check_sides(order: tuple[int, int], answers: tuple) -> tuple[int, int]:
    """くろこげマーカーのコインを投げる場の順番（v0.538）。"""
    return order[::-1] if any(kind == CHECK_SIDES and tuple(taken) == (OTHER_SIDE_FIRST,) for kind, _, taken in answers) else order


def _side_question(state: GameState, order: tuple[int, int], answers: tuple) -> tuple | None:
    """v0.538: 両方のプレイヤーがくろこげマーカーのコインを投げるなら、どちらの場から投げるかの問い（まだ聞いていないとき）。"""
    if any(kind == CHECK_SIDES for kind, _, _ in answers) or len({owner for owner, _, _ in char_check_targets(state, order)}) < 2:
        return None
    return (CHECK_SIDES, 0, *order)


def check_guards(answers: tuple) -> dict[int, tuple[int, ...]]:
    """それまでの答えのうち、［ベンチガード］でかわりに受けるサイドン（悪エネルギーのカード → サイドンの並び）。"""
    return {uid: tuple(taken) for kind, uid, taken in answers if kind == CHECK_GUARD}


def check_first(state: GameState, order: tuple[int, int], answers: tuple) -> frozenset[int]:
    """それまでの答えのうち、ダメージより先に処理するきのみをつけているポケモンの番号（v0.535）。"""
    chosen = {uid for kind, uid, taken in answers if kind == CHECK_ORDER and tuple(taken) == (BERRY_FIRST,)}
    return frozenset(pokemon.pokemon_id for _, pokemon, attached, _ in pokemon_check_berries(state, order) if attached.card in chosen)


def _guard_question(state: GameState, order: tuple[int, int], first: frozenset[int], guards: dict[int, tuple[int, ...]]) -> _GuardAsk | None:
    """実際の処理の順番で、次に聞く［ベンチガード］。なければ None（ダメージの前に止まる理由があるときも None。止めるのは ``_pokemon_check_plan``）。状態を変えない。"""
    trial = state.clone()
    reading = _StepOneReading(first)
    reading.steps = _ScramSteps(trial)
    try:
        _run_berries(trial, order, first, lambda: _leave_for_scram(trial, reading.steps))
        _run_penalties(trial, order, reading, guards, ask=True)
    except _GuardAsk as found:
        return found
    except UnsupportedError:
        return None
    return None


def _chosen_readings(state: GameState, order: tuple[int, int], first: frozenset[int], char_damages: tuple[tuple[int, int], ...],
                     guards: dict[int, tuple[int, ...]]) -> list[_StepOneReading]:
    """v0.535: ``first`` のきのみをすべてのダメージより先に、ほかのきのみをあとに処理する読み方（きのみどうしの順番の比べ方（``_berry_plans``）ごとに 1 つ。最初が実際の処理の順番）。"""
    rest = frozenset(p.pokemon_id for _, p, _, _ in pokemon_check_berries(state, order)) - first
    readings = []
    for first_plan in _berry_plans(state, order, first):
        for rest_plan in _berry_plans(state, order, rest):
            if char_damages:
                blocks: tuple[str, ...] = ("darkness", "char") if _has_darkness(state, order) else ("char",)
                empty = (frozenset(),) * (len(blocks) - 1)
                readings.append(_read_step_one_blocks(state, order, blocks, (first, *empty, rest), (first_plan, *((),) * len(empty), rest_plan), char_damages, guards))
            else:
                readings.append(_read_step_one(state, order, first, first_plan, rest_plan, guards))
    return readings


def _outcomes(state: GameState, order: tuple[int, int], first: frozenset[int], char_damages: tuple[tuple[int, int], ...], guards: dict[int, tuple[int, ...]]) -> tuple:
    """v0.535: ``first`` を先に処理するときの、［ベンチガード］の答えごとの結果。きのみの順番で結果が変わるかを比べる。"""
    found = _guard_question(state, order, first, guards)
    if found is None:
        return ("done", frozenset(reading.signature() for reading in _chosen_readings(state, order, first, char_damages, guards)))
    return ("guard", found.uid, tuple((taken, _outcomes(state, order, first, char_damages, {**guards, found.uid: taken})) for taken in ((), *((pid,) for pid in found.form[0]))))


def _char_outcomes(state: GameState, order: tuple[int, int]) -> list[tuple[tuple[int, int], ...]]:
    """くろこげマーカーのコインの、すべての結果の組のダメージ（コインを投げない）。上限を超えるなら、比べずに止めるので「おもて」だけ。"""
    chars = char_check_targets(state, order)
    if len(chars) > MAX_CHAR_COINS:
        return [()]
    return [tuple((pokemon.pokemon_id, amount) for (_, pokemon, amount), tails in zip(chars, outcome) if tails) for outcome in itertools.product((False, True), repeat=len(chars))]


def _order_question(state: GameState, order: tuple[int, int], answers: tuple) -> tuple | None:
    """v0.535: 次に聞く、きのみとダメージ（悪エネルギー・くろこげマーカー）の順番の問い。先に処理するかで結果が変わるきのみだけ。なければ None。状態を変えない。

    きのみがとりのぞく数は決まっているので、ダメージのあいだに処理しても、結果は、すべての前か後のどちらかと同じになる。ほかのきのみの順番で変わるのは、ほかのポケモンの問い合わせを変える
    きのみ（``_influential_berries``）があるときだけなので、そのときだけ、まだ聞いていないきのみのすべての組で比べる。"""
    berries = [(owner, pokemon.pokemon_id, attached.card) for owner, pokemon, attached, _ in pokemon_check_berries(state, order)]
    asked = {uid for kind, uid, _ in answers if kind == CHECK_ORDER}
    waiting = [entry for entry in berries if entry[2] not in asked]
    if not waiting or not (_has_darkness(state, order) or char_check_targets(state, order)):
        return None
    first = check_first(state, order, answers)
    try:
        influential = _influential_berries(state, order, frozenset(pid for _, pid, _ in berries))
        for owner, pid, uid in waiting:
            others = [other for _, other, _ in waiting if other != pid] if influential else []
            for size in range(len(others) + 1):
                for more in itertools.combinations(others, size):
                    base = first | frozenset(more)
                    if any(_outcomes(state, order, base, damages, {}) != _outcomes(state, order, base | {pid}, damages, {}) for damages in _char_outcomes(state, order)):
                        return (CHECK_ORDER, uid, owner, pid)
    except UnsupportedError:  # 比べる順番の上限（``_berry_plans``）。止めるのは ``_order_limit_stop``
        return None
    return None


def _order_limit_stop(state: GameState, order: tuple[int, int]) -> Halt | None:
    """v0.535: きのみごとに「すべてのダメージの前か後か」を聞くだけでは表せない順番で、結果が変わるなら止める理由（エンジンの未対応。順番を決める人は p.323 で決まっている）。きのみどうしの
    順番（かがくへんかガスがもどる前か後か）などで変わる場面。状態を変えない。"""
    everyone = frozenset(p.pokemon_id for _, p, _, _ in pokemon_check_berries(state, order))
    if not everyone:
        return None
    try:
        for damages in _char_outcomes(state, order):
            readings = _step_one_readings(state, order, damages, {})
            if len({reading.signature(passed=False) for reading in readings}) == 1:
                continue
            expressible: set = set()
            for size in range(len(everyone) + 1):
                for first in itertools.combinations(sorted(everyone), size):
                    found = {reading.signature(passed=False) for reading in _chosen_readings(state, order, frozenset(first), damages, {})}
                    if len(found) > 1:
                        return _order_limit_halt(readings)
                    expressible |= found
            if not {reading.signature(passed=False) for reading in readings} <= expressible:
                return _order_limit_halt(readings)
    except UnsupportedError as error:  # v0.82: 順番を比べるきのみが上限より多い
        return Halt(code=error.code, message=error.message, references=("GR-2000-P323-POKEMON-CHECK", "docs/energy-discard-return-v0.82.md 2 章"))
    return None


def _next_check_question(state: GameState, order: tuple[int, int], answers: tuple) -> tuple | _GuardAsk | None:
    """次に聞く問い: 順番（``CHECK_ORDER``）をすべて聞いてから、［ベンチガード］（``CHECK_GUARD``）。最後に、くろこげマーカーのコインを投げる場の順番（``CHECK_SIDES``）。"""
    return (_order_question(state, order, answers) or _guard_question(state, order, check_first(state, order, answers), check_guards(answers))
            or _side_question(state, order, answers))


def _check_stop(state: GameState, order: tuple[int, int], answers: tuple, knockout_check) -> Halt | None:
    """``answers`` のあと、残りの問いにどう答えても止まるなら、その理由（最初に見つけたもの）。終わりまで進める答え方があれば None。状態を変えず、乱数を使わない（くろこげマーカーの
    コインは、どの結果でも止まらないことを確かめる）。"""
    found = _next_check_question(state, order, answers)
    if found is None or not isinstance(found, _GuardAsk) and found[0] == CHECK_SIDES:  # コインを投げる場の順番では、止まるかは変わらない
        chars = char_check_targets(state, order)
        if chars:
            return _char_coin_stop(state, order, chars, answers, knockout_check)
        plan = _pokemon_check_plan(state, order, knockout_check=knockout_check, answers=answers)
        return plan if isinstance(plan, Halt) else None
    if isinstance(found, _GuardAsk):
        choices = [(CHECK_GUARD, found.uid, taken) for taken in ((), *((pid,) for pid in found.form[0] if pid not in found.form[2]))]
    else:
        choices = [(CHECK_ORDER, found[1], (value,)) for value in (DAMAGE_FIRST, BERRY_FIRST)]
    first = None
    for choice in choices:
        stop = _check_stop(state, order, answers + (choice,), knockout_check)
        if stop is None:
            return None
        first = first or stop
    return first


def check_question(state: GameState, answers: tuple, knockout_check=None) -> dict | None:
    """``answers`` のあとに聞く決定の形（``decisions.push_decision`` の引数。``context`` は ``reactions`` が読む）。なければ None。選ぶと対戦が進められなくなる答えは、止める選択にする。"""
    from .decisions import BENCH_GUARD, REACTION_ORDER

    order = (state.current_player, 1 - state.current_player)
    found = _next_check_question(state, order, answers)
    if found is None:
        return None
    if isinstance(found, _GuardAsk):
        options, limit, unresolved, code, reason = found.form
        kind, player, minimum, question = BENCH_GUARD, found.owner, 0, (CHECK_GUARD, found.uid, found.owner, found.pid)
    else:
        options, limit, unresolved, code, reason = (DAMAGE_FIRST, BERRY_FIRST), 1, (), None, None
        kind, player, minimum, question = REACTION_ORDER, state.current_player, 1, found
    for value in options:
        stop = None if value in unresolved else _check_stop(state, order, answers + ((question[0], question[1], (value,)),), knockout_check)
        if stop is not None:
            unresolved, code, reason = (*unresolved, value), code or stop.code, reason or stop.message
    extra: tuple = () if not unresolved else (("unresolved_choices", unresolved), ("unresolved_code", code), ("unresolved_reason", reason))
    return {"kind": kind, "player": player, "options": options, "min_choices": minimum, "max_choices": limit, "context": (("reaction", ("check", question, answers)),) + extra}


def _offer_check_question(state: GameState, order: tuple[int, int], answers: tuple, knockout_check) -> bool:
    """次に聞く決定があれば出して真。どう答えても止まる・聞ける形で順番を表せないなら、聞かずに対戦を止めて真。"""
    from .decisions import BENCH_GUARD, REACTION_ORDER, push_decision

    limit = None if answers else _order_limit_stop(state, order)
    if limit is not None:
        halt(state, limit)
        return True
    if _next_check_question(state, order, answers) is None:
        return False
    stop = _check_stop(state, order, answers, knockout_check)
    if stop is not None:
        halt(state, stop)
        return True
    form = check_question(state, answers, knockout_check)
    if form["kind"] == REACTION_ORDER:
        push_decision(state, kind=REACTION_ORDER, player=form["player"], options=form["options"], resume="reaction", context=form["context"])
        return True
    push_decision(state, kind=BENCH_GUARD, player=form["player"], options=form["options"], resume="reaction", min_choices=form["min_choices"], max_choices=form["max_choices"],
                  context=form["context"])
    return True


def check_answers(state: GameState, decision, choices: tuple[int, ...], knockout_check=None) -> tuple:
    """ポケモンチェックの途中の決定 ``decision`` の答えを加えた、それまでの答え。選ぶと止まる答えなら ``UnsupportedError``（決定は残る）。"""
    _, question, answers = decision.context_value("reaction")
    if set(choices) & set(decision.context_value("unresolved_choices", ())):
        raise UnsupportedError(decision.context_value("unresolved_code"), decision.context_value("unresolved_reason"))
    answers += ((question[0], question[1], tuple(choices)),)
    stop = _check_stop(state, (state.current_player, 1 - state.current_player), answers, knockout_check)
    if stop is not None:
        raise UnsupportedError(stop.code, stop.message)
    return answers


DARKNESS_AND_POISON_PATH = "darkness_and_poison"  # v0.351: 両方のきぜつの続行規約の経路（1 に悪エネルギーの効果があり、くろこげマーカーのダメージ・きのみがない）
BERRY_IN_PLAY_PATH = "berry_in_play"  # v0.542: 場にポケモンチェックのきのみがある（くろこげマーカーのダメージはない）
CHAR_DAMAGE_PATH = "char_damage"  # v0.542: くろこげマーカーのダメージがある


def _pokemon_check_plan(state: GameState, order: tuple[int, int], char_damages: tuple[tuple[int, int], ...] = (),
                        ko_point: list[int] | None = None, knockout_check=None, double: list[tuple[str, tuple[int, ...]]] | None = None,
                        answers: tuple = (), passed: list[int] | None = None) -> Halt | list[int]:
    """ポケモンチェックの 1・2 を、状態の複製の上で確かめる（v0.91 に ``pokemon_check_poison`` から分けた。中身は v0.82 までと同じ）。止める理由があれば ``Halt``、なければ 1 のあとに
    どく状態のポケモンの番号（2 でダメージを受ける）。``char_damages`` は、くろこげマーカーのコインの「うら」で 1 の中でダメージを受けるポケモンの (番号, 量)。状態を変えない。

    v0.143（PC-CHECK-KO-POINT）: 1 と 2 のあいだのきぜつの判定の時点で結果が変わる（PK1）とき、状態の規約集合にきぜつ判定の続行規約があれば止めずに、2 のあとに 1 回だけ判定する
    （今の処理の順のまま）。そのとき ``ko_point`` に 1 のあとに HP 以上のポケモンの番号を入れる（呼ぶ側が規約を当てた記録を書く）。違いの判定（``mid_check_knockout_divergence``）は
    規約があっても呼ぶ（厳密側が止める場面だけを規約の適用として記録する）。

    v0.253（docs/pokemon-check-double-knockout-v0.253.md）: 1 の「指示されたこと」（悪エネルギー・くろこげマーカー・きのみ）がなく、2 の「どく」だけで両方のプレイヤーの
    ポケモンが HP 以上になるなら止めない。``knockout_check`` は、2 のあとの場（複製）と HP 以上のポケモンの (持ち主, ポケモン) の並びを受け取り、きぜつの処理の窓で答えの
    決まらない問い（ふしちょうの P19・P32）に当たるなら理由の文を返す呼び出し（``resolution.flow`` が渡す）。当たるなら、ダメージの前に ``UNRESOLVED_POKEMON_CHECK_DOUBLE_KNOCKOUT``
    で止める。"""
    # v0.535（docs/pokemon-check-order-v0.535.md）: 1 の「指示されたこと」を、決まった順番（``answers``。聞かなかったきのみは、どちらでも結果が同じなので後）で、状態の複製の上で処理する。どの効果も、
    # それを処理する時点の場で判断する（v0.81a）。きのみどうしの順番などで結果が変わらないことは、``_order_limit_stop`` が先に確かめている
    canonical = _chosen_readings(state, order, check_first(state, order, answers), char_damages, check_guards(answers))[0]
    stop = _step_one_stop(canonical)
    if stop is not None:
        return stop
    if passed is not None:
        passed.extend(canonical.passed)  # v0.536: 続行規約の記録は呼ぶ側が書く
    pk1_halt, ko_point_ids = None, None
    after_one = canonical.state
    poisoned_ids = [p.pokemon_id for o in order for p in after_one.players[o].in_play() if p.conditions.poison is not None]
    amounts = {}
    for pid in poisoned_ids:
        # v0.119（PO1〜PO3）: どくの量を変える効果の合わせ方・［ポイズンミスト］の当てはまり方で量が変わるなら、ダメージを与える前に対戦を止める（1 のあとの場で判断する）
        owner, pokemon = after_one.find_pokemon(pid)
        try:
            amounts[pid] = poison_check_amount(after_one, owner, pokemon)
        except UnsupportedError as error:
            return Halt(code=error.code, message=error.message, references=("GR-2000-P322-SPECIAL-CONDITIONS", "GR-2000-P323-POKEMON-CHECK",
                                                                            "docs/damage-reactions-poison-sleep-v0.119.md 5 章"))
        # v0.47（KA1）: 受けるダメージを変える常にはたらく特殊能力（カブトアーマー）を、どくのダメージに当てはめるかは決められない。当てはめると量が変わるなら、
        # ダメージを与える前に対戦を止める。v0.81a: 1 のあと（きのみで回復したあと。かがくへんかガスがもどるなど）の場で判断する。v0.119: 量は鋼エネルギーの前のどくの量（共通の問い合わせ）
        problem = poison_received_power_problem(after_one, owner, pokemon, amounts[pid].before_metal)
        if problem is not None:
            return Halt(code=POISON_RECEIVED_POWER.code, message=f"{problem}。{POISON_RECEIVED_POWER.message}", references=POISON_RECEIVED_POWER.references)
    if canonical.penalties or canonical.chars:  # v0.91: くろこげマーカーのダメージで 1 のあとに HP 以上になるポケモンも
        divergence = mid_check_knockout_divergence(after_one, order)
        if divergence is not None:
            pk1_halt = Halt(code=MID_CHECK_KNOCKOUT_CODE, message=divergence,
                            references=("GR-2000-P323-POKEMON-CHECK", "docs/darkness-metal-energy-v0.78.md 6 章", "docs/shared-checks-pokemon-reuse-v0.79.md 2 章"))
            if continuation_for(state, MID_CHECK_KNOCKOUT_CODE) is None:
                return pk1_halt
            ko_point_ids = [p.pokemon_id for o in order for p in after_one.players[o].in_play() if knocked_by_hp(after_one, p)]
    # 1・2 の処理ごとの (のっているダメージ, 今有効な最大HP, ［ずらかる］がはたらくか) を、処理する時点の場で記録する（v0.81a: 回復で最大HP・特殊能力が変わる）
    after_two = after_one.clone()
    track = _StepTrack(canonical.track)
    for pid in poisoned_ids:
        found = after_two.find_pokemon(pid)
        if found is None:
            continue  # v0.545
        owner, pokemon = found
        pokemon.damage += poison_received_damage(after_one, after_one.find_pokemon(pid)[1], amounts[pid]).amount  # v0.78: 鋼エネルギー（NIP1X-010）。v0.119: 共通の問い合わせの量（1 のあとの場で求めた。2 の中で量を変える効果は変わらない）
        track.record(after_two, order)
        try:
            _leave_for_scram(after_two, canonical.steps)
        except UnsupportedError as error:
            return Halt(code=error.code, message=f"ポケモンチェックの「どく」で［ずらかる］がはたらくと: {error.message}",
                        references=("GR-2000-P323-POKEMON-CHECK", "docs/play-convention-tr155-v0.545.md"))
    for owner in order:
        for pokemon in after_two.players[owner].in_play():
            if track.passes_ten(pokemon.pokemon_id):
                # v0.78: ［ずらかる］（残りHPが「10」になった時）。1・2 の途中で「10」を通る（そのあと変わる）なら、はたらく時点が決まらない（SC1。v0.61 と同じ問い）
                return Halt(code=SCRAM_TIMING_CODE, message=f"ポケモンチェックの悪エネルギー・「どく」の途中で、ポケモン {pokemon.pokemon_id} の残りHPが「10」を通る（SC1）",
                            references=("GR-2000-P323-POKEMON-CHECK", "docs/reactive-powers-trainer-damage-v0.61.md", "docs/darkness-metal-energy-v0.78.md 5 章"))
    knocked_owners = {owner for owner in order for pokemon in after_two.players[owner].in_play() if knocked_by_hp(after_two, pokemon)}  # v0.48: 今有効な最大HP
    if len(knocked_owners) > 1:
        # v0.351: 1 の「指示されたこと」があれば、その経路の続行規約（悪エネルギーの効果だけ: TR60 からの集合。きのみのある場・くろこげマーカーのダメージ: v0.542 の TR152 から）が
        # あるときだけ、「どく」だけの場合（v0.253）と同じ処理に進む。記録は呼ぶ側が書く（``double`` に (経路, ポケモンの番号) を入れる）
        path = (CHAR_DAMAGE_PATH if canonical.chars else BERRY_IN_PLAY_PATH if pokemon_check_berries(state, order) else DARKNESS_AND_POISON_PATH if canonical.penalties else None)
        if path is not None and continuation_for_path(state, POKEMON_CHECK_DOUBLE_KNOCKOUT.code, path) is None:
            if not canonical.penalties and not canonical.chars:
                return POKEMON_CHECK_DOUBLE_KNOCKOUT  # v0.253: 1 の「指示されたこと」（きのみ）がある盤面は、続行規約がなければ今までどおり止める
            what = "（v0.78: 悪エネルギーの効果を含む）" if not canonical.chars else "（v0.91: くろこげマーカーのダメージを含む）"
            return Halt(code=POKEMON_CHECK_DOUBLE_KNOCKOUT.code, message=what + POKEMON_CHECK_DOUBLE_KNOCKOUT.message,
                        references=POKEMON_CHECK_DOUBLE_KNOCKOUT.references + ("docs/darkness-metal-energy-v0.78.md 5 章",))
        knocked = [(owner, pokemon) for owner in order for pokemon in after_two.players[owner].in_play() if knocked_by_hp(after_two, pokemon)]
        if path is not None and double is not None:
            double.append((path, tuple(pokemon.pokemon_id for _, pokemon in knocked)))
        # v0.253（docs/pokemon-check-double-knockout-v0.253.md）: 1 の「指示されたこと」がなく、2 の「どく」のダメージだけで両方のプレイヤーのポケモンがきぜつする。
        # 実装解釈として、両方にどくのダメージを与えてから、いっしょにきぜつの処理に送る（サイドを取る順番は番を終えたプレイヤーが選び、バトル場に出すのは次の番の
        # プレイヤーから。勝ち負けは既存の判定）。きぜつの処理の窓の問い（ふしちょう）に当たるなら、ダメージの前に今までどおり止める（``knockout_check``）
        problem = None if knockout_check is None else knockout_check(after_two, knocked)
        if problem is not None:
            return Halt(code=POKEMON_CHECK_DOUBLE_KNOCKOUT.code, message=f"{POKEMON_CHECK_DOUBLE_KNOCKOUT.message}（v0.253: きぜつの処理の窓で {problem}）",
                        references=POKEMON_CHECK_DOUBLE_KNOCKOUT.references + ("docs/pokemon-check-double-knockout-v0.253.md",))
    elif knocked_owners and knockout_check is not None:
        # v0.556（docs/play-convention-tr160-v0.556.md）: 変身で写した「ふしちょう」を使えるかが決まらないなら、ダメージの前に止める（どの操作でも番は終わるので、操作を断らずに対戦を止める）
        copied = knockout_check(after_two, [(owner, pokemon) for owner in knocked_owners for pokemon in after_two.players[owner].in_play() if knocked_by_hp(after_two, pokemon)], copied=True)
        if copied is not None:
            return Halt(code=copied.code, message=f"ポケモンチェックで: {copied.message}", references=("GR-2000-P323-POKEMON-CHECK", "docs/play-convention-tr160-v0.556.md"))
    leave_stop = _pokemon_check_leave_lock_stop(after_two, order)
    if leave_stop is not None:
        return leave_stop
    if ko_point_ids is not None:
        later = _knockout_stop(after_two, order)
        if later is not None:
            # v0.143: 規約で 2 のあとに判定すると、そのきぜつで場をはなれるポケモンのために、受け付けられない状態（決められない姿・最大HPの低下・TK1・残りHP「10」の［ずらかる］の力が
            # もどる SC2）になる。その停止はダメージのあと（きぜつの処理）に起こり、HP 以上のポケモンが場に残った状態になるので、規約を当てずに、ダメージの前にその停止コードで止める
            # （保守的。docs/play-policy-s2a-v0.143.md 4.5 節）
            code, message = later
            return Halt(code=code, message=(f"ポケモンチェックの 1 のあとに HP 以上になったポケモン {ko_point_ids} を、規約 PC-CHECK-KO-POINT@1 で 2 のあとにきぜつさせると: {message}。"
                                            "そのきぜつの処理で止まるので、ダメージを与える前に止める"),
                        references=pk1_halt.references + ("docs/play-policy-s2a-v0.143.md",))
        if ko_point is not None:
            ko_point.extend(ko_point_ids)
    restored = _knockout_scram_restored_stop(after_two, order)
    if restored is not None:
        return restored
    return poisoned_ids


def _knockout_scram_restored_stop(after: GameState, order: tuple[int, int]) -> Halt | None:
    """v0.144（docs/sc2-integrity-fix-v0.144.md）: ポケモンチェックの 1・2 のあとの場（状態の複製）で HP 以上のポケモンがきぜつの処理で場をはなれると、残りHPが「10」で消えていた
    ［ずらかる］の力がもどる（SC2。``effects.scram_restored_by_leaving``）なら、ダメージを与える前に止める ``Halt``。状態を変えない。

    v0.143 まではこの問いをきぜつの判定の窓（ダメージのあと）で確かめていたので、HP 以上のポケモンが場に残った状態で止まり、状態の確かめ（``StateIntegrityError``）がコマンドを
    受け付けなかった（両方の集合で同じ）。SC2 の答えは決めない（止めるコード・理由は今のまま。止める位置だけをダメージの前にする。v0.48 の MH1・v0.93 の AL1 と同じ形）。"""
    from .effects import (
        SCRAM_RESTORED_CODE,
        SCRAM_RESTORED_REASON,
        scram_restored_by_leaving,
    )

    gone = {p.pokemon_id for o in order for p in after.players[o].in_play() if knocked_by_hp(after, p)}
    if not gone:
        return None
    restored = scram_restored_by_leaving(after, gone)
    if restored is None:
        return None
    pid, sources = restored
    return Halt(code=SCRAM_RESTORED_CODE,
                message=(f"ポケモンチェックで: ポケモン {pid}（かがくへんかガスのポケモン {sources} がきぜつする）: {SCRAM_RESTORED_REASON}。"
                         "きぜつの処理で起こるので、ダメージを与える前に止める"),
                references=("GR-2000-P323-POKEMON-CHECK", "docs/reactive-powers-trainer-damage-v0.61.md", "docs/sc2-integrity-fix-v0.144.md"))


def _knockout_stop(after: GameState, order: tuple[int, int]) -> tuple[str, str] | None:
    """v0.143: ポケモンチェックの 2 のあとの場（状態の複製）で HP 以上のポケモンが場をはなれたとしたら、受け付けられない状態になるなら (コード, 理由の文)。変身の姿が変わって最大HPが
    下がる TK1（``effects.revert_ko_drop_check``）と、``effects.state_stop_after``（決められない姿・最大HPの低下 MH1・［ずらかる］の力がもどる SC2）。状態を変えない。"""
    from .effects import TRANSFORM_CHECK_PATH, TRANSFORM_REVERT_KO_CODE, max_hp_drops, revert_ko_drop_check, reverted_with

    gone = {p.pokemon_id for o in order for p in after.players[o].in_play() if knocked_by_hp(after, p)}
    if not gone:
        return None
    if continuation_for_path(after, TRANSFORM_REVERT_KO_CODE, TRANSFORM_CHECK_PATH) is not None:
        gone |= {p.pokemon_id for _, p in reverted_with(after, gone)}  # v0.352: 続行規約があれば、変身のもとといっしょに「きぜつ」する（``flow._pokemon_check``）
    left = after.clone()
    for owner in order:
        player = left.players[owner]
        if player.active is not None and player.active.pokemon_id in gone:
            player.active = None
        player.bench = [p for p in player.bench if p.pokemon_id not in gone]
    drops = max_hp_drops(after, left)
    try:
        revert_ko_drop_check(after, left, drops)
    except UnsupportedError as error:
        return error.code, error.message
    return state_stop_after(after, left)


def _pokemon_check_leave_lock_stop(after: GameState, order: tuple[int, int]) -> Halt | None:
    """v0.93（docs/active-leave-locks-v0.93.md 4.3 節）: ポケモンチェックの 1・2 のあとの場（状態の複製）で、「バトル場をはなれられない」効果を受けたバトル場のポケモンが、
    きぜつの例外を書いていない効果を受けたまま HP 以上なら AL1（きぜつの処理でバトル場をはなれるかが決まらない）、力のはたらく［ずらかる］の残りHPが「10」なら AL3（もどれない
    まま、あとではたらくかが決まらない）。ポケモンチェックはどちらの番の操作でもないので、ダメージを与える前に対戦を止める（v0.48 の MH1 と同じ形）。"""
    from .effects import (
        LEAVE_LOCK_KNOCKOUT_CODE,
        LEAVE_LOCK_KNOCKOUT_REASON,
        LEAVE_LOCK_SCRAM_CODE,
        LEAVE_LOCK_SCRAM_REASON,
        leave_lock_scram_lookup,
        scram_due,
        scram_slots,
        scram_working,
    )
    references = ("GR-2000-P323-POKEMON-CHECK", "GR-2000-P323-KNOCKOUT", "docs/active-leave-locks-v0.93.md")
    for owner in order:
        active = after.players[owner].active
        if active is None or after.is_face_down(active):
            continue
        if knocked_by_hp(after, active):
            lock = leave_lock(after, owner, active, knock_out=True)
            if lock is not None:
                return Halt(code=LEAVE_LOCK_KNOCKOUT_CODE, message=f"ポケモンチェックで、ポケモン {active.pokemon_id}（{lock.kind}・与えた番 {lock.created_turn}）: {LEAVE_LOCK_KNOCKOUT_REASON}",
                            references=references)
    for owner, pokemon, slot in scram_slots(after):
        if after.players[owner].active is pokemon and scram_due(after, pokemon, slot) and scram_working(after, pokemon, slot) \
                and leave_lock(after, owner, pokemon) is not None and leave_lock_scram_lookup(after) is None:  # v0.419: 続行規約があれば、はたらかせない（``kernel.settle_scram``）
            return Halt(code=LEAVE_LOCK_SCRAM_CODE, message=f"ポケモンチェックで、ポケモン {pokemon.pokemon_id}: {LEAVE_LOCK_SCRAM_REASON}", references=references)
    return None


# v0.91（KK1）: 両方のプレイヤーが、自分の場のくろこげマーカーのポケモンについてコインを投げる順番。v0.538 からは止めずに、番を終えたプレイヤーに聞く（p.323。
# docs/char-coin-order-v0.538.md）。定数は、研究の記録と続行規約 PC-CHECK-SIDE-ORDER@1 の参照のために残す
CHAR_COIN_ORDER_CODE = "UNRESOLVED_POKEMON_CHECK_CHAR_COIN_ORDER"
# v0.91: コインを投げる前に試す結果の組の上限（くろこげマーカーのポケモンの数。組は 2 の数乗）。多ければ試さずに止める（エンジンの未対応）
MAX_CHAR_COINS = 6
CHAR_COIN_LIMIT_CODE = "UNSUPPORTED_POKEMON_CHECK_CHAR_COINS"


def _char_coin_stop(state: GameState, order: tuple[int, int], chars: list[tuple[int, PokemonInPlay, int]], answers: tuple = (), knockout_check=None) -> Halt | None:
    """v0.91: くろこげマーカーのコインを投げる前に止める理由。

    - 両方のプレイヤーがコインを投げるなら、どちらの場から投げるかは、番を終えたプレイヤーに聞く（p.323。v0.538。``_side_question``。v0.537 までは KK1 で止めた）。1 人のプレイヤーのコインは、
      そのプレイヤーが場の並び（バトル場 → ベンチ）の順に投げる（あいだにほかのコインが入らないので、結果の分布も割り当ても変わらない。v0.60 のサンダーストームと同じ）
    - どの結果の組でも、1・2 の確かめ（``_pokemon_check_plan``。BY1・PK1・SC1・両方のきぜつ・FA1 など）で止めないこと。止める組があれば、コインの結果で止めるかが変わらないように、
      コインを投げる前に止める（ほかのコイン・状態は変えない）"""
    if len(chars) > MAX_CHAR_COINS:
        return Halt(code=CHAR_COIN_LIMIT_CODE,
                    message=f"ポケモンチェックのくろこげマーカーのコインが {len(chars)} 枚あり、コインの前に試す結果の組の上限（{MAX_CHAR_COINS} 枚）を超える（エンジンの未対応）",
                    references=("docs/marker-check-field-reset-v0.91.md 4 章",))
    for outcome in itertools.product((False, True), repeat=len(chars)):
        damages = tuple((pokemon.pokemon_id, amount) for (_, pokemon, amount), tails in zip(chars, outcome) if tails)
        plan = _pokemon_check_plan(state, order, damages, knockout_check=knockout_check, answers=answers)  # v0.542: きぜつの処理の窓の問いも、コインの前に確かめる
        if isinstance(plan, Halt):
            sides = "・".join(f"ポケモン {pokemon.pokemon_id} が{'うら' if tails else 'おもて'}" for (_, pokemon, _), tails in zip(chars, outcome))
            return Halt(code=plan.code, message=f"くろこげマーカーのコインが（{sides}）なら: {plan.message}。コインの結果で対戦を止めるかが変わらないよう、コインを投げる前に止める",
                        references=tuple(plan.references) + ("docs/marker-check-field-reset-v0.91.md 4 章",))
    return None


def _flip_char_coins(state: GameState, chars: list[tuple[int, PokemonInPlay, int]]) -> tuple[tuple[int, int], ...]:
    """v0.91: くろこげマーカーのポケモンの持ち主が、1 匹に 1 枚ずつコインを投げる（ログ ``coin_flip`` の ``source`` は ``pokemon_check``・``effect`` は ``char``、ログ ``char_check``
    （``player``・``pokemon``・``pokemon_id``・``result``・``damaged``））。「うら」のポケモンの (番号, ダメージ) を返す（ダメージは 1 の処理で与える）。"""
    damages = []
    for owner, pokemon, amount in chars:
        flips = flip_coins(state, owner, 1, source="pokemon_check", effect="char", card=pokemon.card, pokemon_id=pokemon.pokemon_id)
        tails = flips.results[0] is CoinSide.TAILS
        state.add_event("char_check", player=owner, pokemon=pokemon.card, pokemon_id=pokemon.pokemon_id, result=flips.results[0].value, damaged=tails)
        if tails:
            damages.append((pokemon.pokemon_id, amount))
    return tuple(damages)


# v0.81（BY1。docs/pokemon-tools-stadiums-v0.81.md 4 章）: ポケモンチェックの 1 の「指示されたこと」の中の、悪エネルギーの効果ときのみの順番
BERRY_ORDER_CODE = "UNRESOLVED_POKEMON_CHECK_BERRY_ORDER"


class _StepTrack:
    """ポケモンチェックの 1・2 の処理ごとの、場のポケモンの (のっているダメージ, 今有効な最大HP, ［ずらかる］がはたらくか) の並び（v0.81a。処理する時点の場で記録する。
    ［ずらかる］の SC1 の確かめに使う）。"""

    def __init__(self, base: _StepTrack | None = None):
        self.seq: dict[int, list[tuple[int, int, bool]]] = {pid: list(values) for pid, values in base.seq.items()} if base else {}

    def record(self, state: GameState, order: tuple[int, int]) -> None:
        for owner in order:
            for pokemon in state.players[owner].in_play():
                if state.is_face_down(pokemon):
                    continue  # v0.67: うらのカードは HP を読まない（ダメージがのらない）
                entry = (pokemon.damage, max_hp(state, pokemon), scram_watch(state, pokemon))
                values = self.seq.setdefault(pokemon.pokemon_id, [])
                if not values or values[-1][:2] != entry[:2]:
                    values.append(entry)

    def passes_ten(self, pid: int) -> bool:
        """途中（最初と最後を除く）で残りHPが「10」になり、［ずらかる］がはたらき、そのあと変わるか。"""
        values = self.seq.get(pid, [])
        return any(hp - damage == 10 and watch and (damage, hp) != values[-1][:2] for damage, hp, watch in values[1:-1])


SCRAM_CHECK_CASE = "pokemon-check"  # v0.545: SC1 の続行規約の事例（ポケモンチェックの 1・2 の途中）


class _ScramSteps:
    """v0.545（docs/play-convention-tr155-v0.545.md。SC1。決定用の一覧の AD4）: ポケモンチェックの 1・2 の処理を 1 つ終えるごとに、その処理で残りHPが「10」になり、力がはたらいている［ずらかる］の
    ポケモンを見つける。続行規約がなければ、いつも空（今までどおり、「10」を通りすぎるなら SC1 で止め、最後に「10」なら 2 のあとにはたらかせる）。"""

    def __init__(self, state: GameState):
        self.lookup = continuation_for(state, SCRAM_TIMING_CODE, SCRAM_CHECK_CASE)
        self.seen = self._values(state)
        self.left: set[int] = set()

    def _values(self, state: GameState) -> dict[int, tuple[int, int]]:
        return {} if self.lookup is None else {pokemon.pokemon_id: (pokemon.damage, max_hp(state, pokemon)) for _, pokemon, _ in scram_slots(state)}

    def due(self, state: GameState) -> list:
        """直前の処理で残りHPが「10」になった［ずらかる］の (持ち主, ポケモン, 特殊能力)。前から「10」だったポケモン（力がもどった場面。SC2）と、バトル場をはなれられないポケモン（AL3）は、
        ここでは扱わない（``resolution.kernel.settle_scram``）。"""
        if self.lookup is None:
            return []
        before, self.seen = self.seen, self._values(state)
        found = [(owner, pokemon, slot) for owner, pokemon, slot in scram_slots(state)
                 if before.get(pokemon.pokemon_id, self.seen[pokemon.pokemon_id]) != self.seen[pokemon.pokemon_id]
                 and scram_due(state, pokemon, slot) and scram_working(state, pokemon, slot) and leave_lock(state, owner, pokemon) is None]
        if len(found) > 1:
            raise UnsupportedError(SCRAM_TIMING_CODE, f"ポケモンチェックの 1 つの処理で、ポケモン {[pokemon.pokemon_id for _, pokemon, _ in found]} の残りHPが同時に「10」になる（SC1）")
        self.left |= {pokemon.pokemon_id for _, pokemon, _ in found}
        return found


def _leave_for_scram(state: GameState, steps: _ScramSteps) -> None:
    """``_ScramSteps.due`` のポケモンを、状態の複製の場から除く（山札は見ない）。場をはなれて、受け付けられない状態になるなら ``UnsupportedError``。"""
    for owner, pokemon, _ in steps.due(state):
        before = state.clone()
        player = state.players[owner]
        if player.active is pokemon:
            player.active = None
        else:
            player.bench = [other for other in player.bench if other is not pokemon]
        revert_ko_drop_check(before, state, max_hp_drops(before, state))
        stop = state_stop_after(before, state)
        if stop is not None:
            raise UnsupportedError(*stop)


class _StepOneReading:
    """ポケモンチェックの 1 の「指示されたこと」の、ある順番の読み方の結果（v0.81a）。``first`` のきのみ（場のポケモンの番号）を先に、悪エネルギーの効果を次に、残りの
    きのみを最後に、状態の複製の上で処理した。``stop`` は止める理由（その読み方の処理の途中で、DE1・VS1・［ベンチガード］の未対応・受け付けられない状態になった）。

    v0.91: くろこげマーカーのダメージ（``chars``）もあれば、``blocks`` は悪エネルギーの効果（``"darkness"``）とくろこげマーカーのダメージ（``"char"``）を処理する順番、``groups`` は
    それぞれのまとまりの前・あいだ・あとに処理するきのみ（``first`` は ``groups`` の最初）。"""

    def __init__(self, first: frozenset[int], blocks: tuple[str, ...] = ("darkness",), groups: tuple[frozenset[int], ...] | None = None):
        self.first = first
        self.blocks = blocks
        self.groups = groups
        self.state: GameState | None = None
        self.stop: Halt | None = None
        self.penalties: list[tuple[int, int, int, str, int]] = []
        self.chars: list[tuple[int, int, int]] = []  # v0.91: (持ち主, 番号, 量)
        self.passed: tuple[int, ...] = ()
        self.track = _StepTrack()
        self.steps: _ScramSteps | None = None  # v0.545
        self.plans: tuple = ((), ())

    def signature(self, passed: bool = True) -> tuple:
        """結果（のっているダメージ・特殊状態・ついているトレーナー、または止める理由のコード）。``passed`` なら、途中で HP 以上になってから HP より小さくなったポケモンもふくむ。"""
        if self.stop is not None:
            return ("stop", self.stop.code)
        field = tuple((p.pokemon_id, p.damage, p.conditions, tuple(t.card for t in p.trainers)) for player in self.state.players for p in player.in_play())
        return ("done", field, self.passed if passed and continuation_for(self.state, BERRY_ORDER_CODE) is None else ())  # v0.536: 続行規約があれば、途中で HP に届いても続ける


def _run_berries(state: GameState, order: tuple[int, int], pids: frozenset[int], settle=lambda: None) -> None:
    """``pids`` の場のポケモンのきのみを、処理する時点の場で、はたらく条件を満たすなら処理する（状態の複製の上で。ログも複製に残る）。v0.545: ``settle`` は、1 つ処理するごとの［ずらかる］の確かめ。"""
    for owner, pokemon, attached, effect in pokemon_check_berries(state, order):
        if pokemon.pokemon_id in pids and state.find_pokemon(pokemon.pokemon_id) is not None and effect.triggers(state, pokemon):
            effect.consume(state, owner, pokemon, attached)
            settle()


def _run_berry_plan(state: GameState, order: tuple[int, int], plan: tuple[frozenset[int], ...], reading: _StepOneReading) -> None:
    """きのみを ``plan`` のまとまりの順に処理し、まとまりごとに受け付けられない状態を確かめる（v0.82。止める理由は ``UnsupportedError``）。"""
    for group in plan:
        before = state.clone()

        def settle() -> None:
            reading.track.record(state, order)
            _leave_for_scram(state, reading.steps)

        _run_berries(state, order, group, settle)
        reading.track.record(state, order)
        found = state_stop_after(before, state)
        if found is not None:
            raise UnsupportedError(*found)


def _berry_view(state: GameState, order: tuple[int, int], skip: int) -> tuple:
    """きのみの順番に関わる、場のポケモン（``skip`` の番号を除く）の問い合わせの答え（v0.82）: 今有効な最大HP（求めると止まるならその停止コード）・今の姿・特殊能力が
    消えているか・きのみがはたらくか。状態を変えない。"""
    from .continuous import power_suppressed
    from .effects import current_form, powers_of

    triggers = {p.pokemon_id: effect.triggers(state, p) for _, p, _, effect in pokemon_check_berries(state, order)}
    view = []
    for owner in order:
        for pokemon in state.players[owner].in_play():
            if pokemon.pokemon_id == skip or state.is_face_down(pokemon):
                continue
            try:
                hp = max_hp(state, pokemon)
                form = repr(current_form(state, pokemon))
                powers = tuple(power_suppressed(state, slot.power, pokemon) for slot in powers_of(state, pokemon))
            except UnsupportedError as error:
                hp, form, powers = error.code, None, None
            view.append((pokemon.pokemon_id, hp, form, powers, triggers.get(pokemon.pokemon_id)))
    # v0.84: はたらいている［きせきのかぜ］（場の特殊エネルギーカードの効果（悪エネルギーのポケモンチェックの効果など）が消えるか。きのみで特殊状態が回復すると、はたらき始める）
    from .effects import miraculous_wind_sources

    view.append(("miraculous_wind", miraculous_wind_sources(state)))
    return tuple(view)


def _influential_berries(state: GameState, order: tuple[int, int], pids: frozenset[int]) -> list[int]:
    """``pids`` のきのみのうち、それだけを先に処理すると、ほかの場のポケモンの最大HP・姿・特殊能力・きのみがはたらくかが変わるもの（v0.82。かがくへんかガス・
    ［へんしん］のポケモンの回復など）。ほかのきのみはつけているポケモンのダメージ・特殊状態・どうぐだけを変え、ほかのポケモンの問い合わせを変えないので、たがいの順番で
    結果は変わらない。状態を変えない。"""
    found = []
    for pid in sorted(pids):
        trial = state.clone()
        before = _berry_view(trial, order, pid)
        try:
            _run_berries(trial, order, frozenset({pid}))
            after = _berry_view(trial, order, pid)
        except UnsupportedError:
            after = None
        if after != before:
            found.append(pid)
    return found


# v0.82: 順番を比べるきのみ（ほかのポケモンの問い合わせを変えるきのみ）の数の上限。並べ方は（数）! ×（数 + 1）通りなので、場に 4 つ以上あれば比べずに止める（エンジンの未対応）
MAX_INFLUENTIAL_BERRIES = 3
BERRY_ORDER_LIMIT_CODE = "UNSUPPORTED_BERRY_ORDER_LIMIT"


def _berry_plans(state: GameState, order: tuple[int, int], pids: frozenset[int]) -> list[tuple[frozenset[int], ...]]:
    """``pids`` のきのみの、比べる処理の順番（v0.82。docs/energy-discard-return-v0.82.md 2 章）。ほかのポケモンの問い合わせを変えるきのみ（``_influential_berries``）が
    なければ、まとめて 1 つ。あれば、それらのすべての並べ方と、ほかのきのみのまとまりをはさむ位置のすべて（ほかのきのみの結果は、先に処理した変えるきのみの組だけで
    決まり、どの組も並べ方の先頭の部分になる）。変えるきのみが ``MAX_INFLUENTIAL_BERRIES`` より多ければ、比べずに止める（エンジンの未対応）。"""
    from itertools import permutations

    if not pids:
        return [()]
    influential = _influential_berries(state, order, pids)
    if not influential:
        return [(pids,)]
    if len(influential) > MAX_INFLUENTIAL_BERRIES:
        raise UnsupportedError(BERRY_ORDER_LIMIT_CODE,
                               f"ポケモンチェックの 1 で、ほかのポケモンの問い合わせを変えるきのみが {len(influential)} つあり、比べる順番の上限（{MAX_INFLUENTIAL_BERRIES}）を超える（エンジンの未対応）")
    others = pids - frozenset(influential)
    plans = []
    for perm in permutations(influential):
        for cut in range(len(perm) + 1):
            groups = [frozenset({pid}) for pid in perm[:cut]] + ([others] if others else []) + [frozenset({pid}) for pid in perm[cut:]]
            plan = tuple(groups)
            if plan not in plans:
                plans.append(plan)
    return plans


class _GuardAsk(Exception):
    """v0.534: 悪エネルギーのダメージに［ベンチガード］を使えるが、まだ答えがない（``_guard_question`` だけが受ける）。"""

    def __init__(self, uid: int, owner: int, pid: int, form: tuple):
        super().__init__(uid)
        self.uid, self.owner, self.pid, self.form = uid, owner, pid, form


def _darkness_guard_form(state: GameState, owner: int, pokemon: PokemonInPlay, amount: int) -> tuple | None:
    """v0.534: 悪エネルギーのダメージ ``amount`` に使える［ベンチガード］の決定の形（``movement.guard_choice``）。なければ None。受けるのが対戦ポケモン・もう HP 以上のポケモンなら聞かない。"""
    from .movement import guard_choice

    if knocked_by_hp(state, pokemon):
        return None
    return guard_choice(state, owner, pokemon, amount, lambda p: None if darkness_received_power_problem(state, p, DARKNESS_BONUS) is not None
                        else non_attack_received_damage(state, p, DARKNESS_BONUS, DARKNESS_RECEIVED_POWER_CODE).amount)


def _run_penalties(state: GameState, order: tuple[int, int], reading: _StepOneReading, guards: dict[int, tuple[int, ...]], ask: bool = False) -> None:
    """悪エネルギーの効果を、処理する時点の場で求めて（対象・DE1）、状態の複製の上でのせる。止める理由は ``UnsupportedError``。v0.534: ``guards`` は、悪エネルギーのカードごとの、
    ［ベンチガード］でかわりに受けるサイドン（使えない読み方では使わない）。``ask`` なら、まだ答えのない［ベンチガード］で ``_GuardAsk``。"""
    per = state.rules.damage_per_counter
    penalties = darkness_penalties(state, order)
    for owner, pokemon, _, kind in penalties:
        if kind != PENALTY_DAMAGE:
            continue
        problem = darkness_received_power_problem(state, pokemon, DARKNESS_BONUS)
        if problem is not None:
            raise UnsupportedError(DARKNESS_RECEIVED_POWER_CODE, problem)
    for owner, pokemon, uid, kind in penalties:
        if state.find_pokemon(pokemon.pokemon_id) is None:
            continue  # v0.545: ［ずらかる］で場をはなれた
        amount = per
        if kind == PENALTY_DAMAGE:
            amount = non_attack_received_damage(state, pokemon, DARKNESS_BONUS, DARKNESS_RECEIVED_POWER_CODE).amount
            form = _darkness_guard_form(state, owner, pokemon, amount)
            if form is not None and uid not in guards and ask:
                raise _GuardAsk(uid, owner, pokemon.pokemon_id, form)
            for pid in guards.get(uid, ()) if form is not None else ():
                amount -= DARKNESS_BONUS
                next(p for p in state.players[owner].bench if p.pokemon_id == pid).damage += DARKNESS_BONUS
        pokemon.damage += amount
        reading.penalties.append((owner, pokemon.pokemon_id, uid, kind, amount))
        reading.track.record(state, order)
        _leave_for_scram(state, reading.steps)


def _run_char(state: GameState, order: tuple[int, int], damages: tuple[tuple[int, int], ...], reading: _StepOneReading) -> None:
    """v0.91: くろこげマーカーの「うら」のダメージを、状態の複製の上でのせる（「弱点・抵抗力・特殊能力・その他の効果」に関係なく。量は変えない）。控えのポケモンに、ほかの控えの
    ［ベンチガード］を使えるなら、だれの効果を除くか（受けるポケモン自身の効果だけか、ほかのポケモンの特殊能力も除くか）で結果が変わるので止める（FA1。v0.89 のだましうちと同じ問い。
    止める理由は ``UnsupportedError``）。"""
    for pid, amount in damages:
        found = state.find_pokemon(pid)
        if found is None and pid in reading.steps.left:
            continue  # v0.545
        if found is None:
            raise RuntimeError(f"くろこげマーカーのポケモン {pid} が、1 の途中で場にいない（1 ではポケモンは場をはなれない。エンジンの不具合）")
        owner, pokemon = found
        if state.players[owner].active is not pokemon and bench_guard_holders(state, owner, pokemon):
            raise UnsupportedError(IGNORED_EFFECTS_SCOPE_CODE,
                                   f"控えのポケモン {pid} がくろこげマーカーの {amount} ダメージを受けるとき、ほかの控えの［ベンチガード］を使える。「「弱点・抵抗力・特殊能力・"
                                   "その他の効果」に関係なく」が、受けるポケモン自身の持っている効果だけを除くのか、ほかのポケモンの特殊能力も除くのかは、印刷の文面・kyuura の記録から"
                                   "決められない（FA1）")
        pokemon.damage += amount
        reading.chars.append((owner, pid, amount))
        reading.track.record(state, order)
        _leave_for_scram(state, reading.steps)


def _read_step_one(state: GameState, order: tuple[int, int], first: frozenset[int], first_plan: tuple[frozenset[int], ...],
                   rest_plan: tuple[frozenset[int], ...], guards: dict[int, tuple[int, ...]]) -> _StepOneReading:
    reading = _StepOneReading(first)
    reading.plans = (first_plan, rest_plan)
    trial = state.clone()
    reading.steps = _ScramSteps(trial)
    reading.track.record(trial, order)
    stage = "berry"
    try:
        _run_berry_plan(trial, order, first_plan, reading)
        stage = "darkness"
        _run_penalties(trial, order, reading, guards)
        stage = "berry"
        after_darkness = trial.clone()
        _run_berry_plan(trial, order, rest_plan, reading)
        # 悪エネルギーのあとに HP 以上になり、そのあとのきのみで HP より小さくなる（1 の途中のきぜつの判定の時点で結果が変わる）ポケモン
        reading.passed = tuple(sorted(p.pokemon_id for player in trial.players for p in player.in_play()
                                      if not knocked_by_hp(trial, p) and after_darkness.find_pokemon(p.pokemon_id) is not None
                                      and knocked_by_hp(after_darkness, after_darkness.find_pokemon(p.pokemon_id)[1])))
    except UnsupportedError as error:
        if stage == "darkness":
            reading.stop = Halt(code=error.code, message=f"ポケモンチェックの悪エネルギーで: {error.message}",
                                references=("GR-2000-P323-POKEMON-CHECK", "docs/darkness-metal-energy-v0.78.md 5 章"))
        else:
            reading.stop = Halt(code=error.code, message=f"ポケモンチェックの 1 のきのみ（どうぐ）で回復すると: {error.message}",
                                references=("GR-2000-P323-POKEMON-CHECK", "GR-2000-P323-KNOCKOUT", "docs/berry-maxhp-fixes-v0.81a.md 2 章",
                                            "docs/energy-discard-return-v0.82.md 2 章"))
        return reading
    reading.state = trial
    return reading


def _read_step_one_blocks(state: GameState, order: tuple[int, int], blocks: tuple[str, ...], groups: tuple[frozenset[int], ...],
                          plans: tuple[tuple[frozenset[int], ...], ...], char_damages: tuple[tuple[int, int], ...],
                          guards: dict[int, tuple[int, ...]]) -> _StepOneReading:
    """v0.91: くろこげマーカーのダメージのある 1 の読み方。``groups[i]`` のきのみ（``plans[i]`` の順番）を ``blocks[i]`` の前に、最後の ``groups`` を最後に処理する。途中のまとまり
    （悪エネルギー・くろこげマーカー）のあとに HP 以上で、最後に HP より小さくなるポケモンを ``passed`` に入れる（1 の途中のきぜつの判定の時点で結果が変わる）。"""
    reading = _StepOneReading(groups[0], blocks, groups)
    reading.plans = plans
    trial = state.clone()
    reading.steps = _ScramSteps(trial)
    reading.track.record(trial, order)
    stage = "berry"
    snapshots = []
    try:
        for index, block in enumerate(blocks):
            stage = "berry"
            _run_berry_plan(trial, order, plans[index], reading)
            stage = block
            if block == "darkness":
                _run_penalties(trial, order, reading, guards)
            else:
                _run_char(trial, order, char_damages, reading)
            snapshots.append(trial.clone())
        stage = "berry"
        _run_berry_plan(trial, order, plans[-1], reading)
        reading.passed = tuple(sorted(p.pokemon_id for player in trial.players for p in player.in_play()
                                      if not knocked_by_hp(trial, p) and any(snap.find_pokemon(p.pokemon_id) is not None
                                                                             and knocked_by_hp(snap, snap.find_pokemon(p.pokemon_id)[1]) for snap in snapshots)))
    except UnsupportedError as error:
        if stage == "darkness":
            reading.stop = Halt(code=error.code, message=f"ポケモンチェックの悪エネルギーで: {error.message}",
                                references=("GR-2000-P323-POKEMON-CHECK", "docs/darkness-metal-energy-v0.78.md 5 章"))
        elif stage == "char":
            reading.stop = Halt(code=error.code, message=f"ポケモンチェックのくろこげマーカーで: {error.message}",
                                references=("GR-2000-P323-POKEMON-CHECK", "docs/marker-check-field-reset-v0.91.md 4 章"))
        else:
            reading.stop = Halt(code=error.code, message=f"ポケモンチェックの 1 のきのみ（どうぐ）で回復すると: {error.message}",
                                references=("GR-2000-P323-POKEMON-CHECK", "GR-2000-P323-KNOCKOUT", "docs/berry-maxhp-fixes-v0.81a.md 2 章",
                                            "docs/energy-discard-return-v0.82.md 2 章"))
        return reading
    reading.state = trial
    return reading


def _char_step_one_readings(state: GameState, order: tuple[int, int], everyone: frozenset[int], has_darkness: bool,
                            char_damages: tuple[tuple[int, int], ...], guards: dict[int, tuple[int, ...]]) -> list[_StepOneReading]:
    """v0.91: くろこげマーカーのダメージのある 1 の読み方。悪エネルギーの効果もあれば、2 つのまとまりの順番（悪エネルギーが先・くろこげマーカーが先）のどちらでも、きのみを
    それぞれのまとまりの前・あいだ・あとのどこで処理するか（きのみの数を k として 3^k 通り）と、まとまりの中のきのみの順番（``_berry_plans``）をすべて比べる。悪エネルギーの
    効果がなければ、くろこげマーカーの前・あとの 2^k 通り。最初は実際の処理の順番（悪エネルギー → くろこげマーカー → きのみ）。悪エネルギーの効果とくろこげマーカーのダメージは、
    どちらもほかの効果の対象・量を変えない（のせるダメージ・カウンターだけ）が、途中の［ずらかる］・きのみがはたらくかで変わるので比べる。"""
    block_orders = [("darkness", "char"), ("char", "darkness")] if has_darkness else [("char",)]
    ids = sorted(everyone)
    readings = []
    for blocks in block_orders:
        slots = len(blocks) + 1
        assignments = [tuple(slots - 1 for _ in ids)] + [a for a in itertools.product(range(slots), repeat=len(ids)) if a != tuple(slots - 1 for _ in ids)]
        for assignment in assignments:
            groups = tuple(frozenset(pid for pid, slot in zip(ids, assignment) if slot == index) for index in range(slots))
            for plans in itertools.product(*(_berry_plans(state, order, group) for group in groups)):
                readings.append(_read_step_one_blocks(state, order, blocks, groups, plans, char_damages, guards))
    return readings


def _has_darkness(state: GameState, order: tuple[int, int]) -> bool:
    """場のポケモンに、ポケモンチェックのたびの効果のある悪エネルギーがついているか。"""
    return any(state.card_def(uid).is_special_energy and special_energy_effect(state, uid).pokemon_check_penalty for o in order for p in state.players[o].in_play() for uid in p.energy)


def _step_one_readings(state: GameState, order: tuple[int, int], char_damages: tuple[tuple[int, int], ...], guards: dict[int, tuple[int, ...]]) -> list[_StepOneReading]:
    """ポケモンチェックの 1 の「指示されたこと」の、比べる読み方（v0.81a。docs/berry-maxhp-fixes-v0.81a.md 2 章）。最初は悪エネルギーが先（実際の処理の順番）。

    悪エネルギーの効果どうしは、のせるダメージ・カウンターがほかの悪エネルギーの効果の対象・量を変えないので、まとめて処理する。悪エネルギーの効果は、
    きのみの回復（特殊状態がなくなる → かがくへんかガス・［へんしん］がもどる）で対象・量・止める理由が変わり、きのみはつけているポケモンの悪エネルギーのダメージで
    はたらくかが変わるので、場に悪エネルギーの効果があるときは、悪エネルギーより先に処理するきのみの組をすべて比べる（きのみの数を k として 2^k 通り。場のポケモンの
    数までなので有限）。

    v0.82（docs/energy-discard-return-v0.82.md 2 章）: きのみどうしも、回復でかがくへんかガス・［へんしん］がもどって、ほかのポケモンの最大HP・特殊能力・きのみが
    はたらくかが変わるなら、順番で結果（受け付けられない状態になるか）が変わる。そのようなきのみ（``_influential_berries``）があれば、まとまりの中の順番を
    ``_berry_plans`` のとおり比べる（v0.81a はまとめた前後だけを確かめていた）。状態を変えない。"""
    everyone = frozenset(p.pokemon_id for _, p, _, _ in pokemon_check_berries(state, order))
    has_darkness = _has_darkness(state, order)
    if char_damages:
        return _char_step_one_readings(state, order, everyone, has_darkness, char_damages, guards)  # v0.91
    subsets = [frozenset()]
    if everyone and has_darkness:
        ids = sorted(everyone)
        subsets += [frozenset(pid for bit, pid in enumerate(ids) if mask >> bit & 1) for mask in range(1, 1 << len(ids))]
    readings = []
    for first in subsets:
        for first_plan in _berry_plans(state, order, first):
            for rest_plan in _berry_plans(state, order, everyone - first):
                readings.append(_read_step_one(state, order, first, first_plan, rest_plan, guards))
    return readings


def _step_one_stop(reading: _StepOneReading) -> Halt | None:
    """決まった順番の読み方 ``reading`` の結果から止める理由: 処理の途中で止まる理由（DE1・MH1 など）、または、途中で HP 以上になったポケモンが、そのあとのきのみで HP より小さくなる
    （BY1。途中できぜつするかが決まらない）。なければ None。v0.534 までは、順番の読み方で結果が変わるときも BY1 で止めた（v0.535 から、順番は番を終えたプレイヤーに聞く）。v0.536（docs/play-convention-tr151-v0.536.md）: 続行規約があれば、
    BY1 では止めない（2 のあとに 1 回だけ判定する。今の処理の順のまま）。"""
    if reading.stop is not None or not reading.passed or continuation_for(reading.state, BERRY_ORDER_CODE) is not None:
        return reading.stop
    return Halt(code=BERRY_ORDER_CODE,
                message=(f"ポケモンチェックの 1 の「指示されたこと」の途中で、ポケモン {list(reading.passed)} が HP 以上のダメージになり、そのあとのきのみで HP より小さくなる。きのみの前にきぜつするかは、"
                         "公式ルール 2000.02.14版（p.323）と記録から決められないので、対戦を止める（BY1）"),
                references=("GR-2000-P323-POKEMON-CHECK", "GR-2000-P323-KNOCKOUT", "docs/pokemon-tools-stadiums-v0.81.md 4 章", "docs/pokemon-check-order-v0.535.md"))


def _order_limit_halt(readings: list[_StepOneReading]) -> Halt:
    stops = sorted({reading.stop.code for reading in readings if reading.stop is not None})
    return Halt(code=BERRY_ORDER_LIMIT_CODE,
                message=("ポケモンチェックの 1 の「指示されたこと」で、きのみどうしなどの順番で結果が変わる" + (f"（順番によっては {'・'.join(stops)} で止まる）" if stops else "")
                         + "。順番は番を終えたプレイヤーが決める（p.323）が、エンジンが聞けるのは、きのみごとに、ダメージより先かあとかだけなので、対戦を止める（エンジンの未対応）"),
                references=("GR-2000-P323-POKEMON-CHECK", "docs/energy-discard-return-v0.82.md 2 章", "docs/pokemon-check-order-v0.535.md"))


# v0.79（PK1。docs/shared-checks-pokemon-reuse-v0.79.md 2 章）: ポケモンチェックの 1（悪エネルギー）でポケモンが HP 以上になったとき、1 と 2 のあいだにきぜつの判定をする
# （そのポケモンが場をはなれてから 2 の「どく」を処理する）か、2 のあとにまとめて判定するかは、公式ルール 2000.02.14版の p.323 の順番（指示されたこと → どく → ねむり →
# マヒ）と記録から決まらない。v0.78 は、どの時点でも結果が変わらない場合だけを処理するとしていたが、そのポケモンが場をはなれると 2 の処理・2 のあとのきぜつの判定の
# 問い合わせ（かがくへんかガスで消えていた特殊能力がもどる・［へんしん］の姿が変わる など）が変わる場合を確かめていなかった
MID_CHECK_KNOCKOUT_CODE = "UNRESOLVED_POKEMON_CHECK_MID_KNOCKOUT"


def _mid_check_view(state: GameState, order: tuple[int, int], keep: frozenset[int]) -> dict[int, tuple]:
    """ポケモンチェックの 2 の「どく」と 2 のあとのきぜつの判定が使う問い合わせの答え（v0.79。``keep`` の番号の場のポケモンごと）: どくのダメージ（KA1 で止めるか・
    鋼エネルギーを当てはめた量）・2 のあとに今有効な最大HP以上になるか・2 のあとに［ずらかる］の残りHP「10」になるか、と、2 のあとに HP 以上になるポケモンの特殊能力が消えているか（きぜつするときに使える
    特殊能力の機会）。答えを求めると止まる（VS1 など）なら、その停止コード。状態を変えない。"""
    from .continuous import power_suppressed
    from .effects import powers_of

    view: dict[int, tuple] = {}
    for owner in order:
        for pokemon in state.players[owner].in_play():
            if pokemon.pokemon_id not in keep:
                continue
            try:
                poison = pokemon.conditions.poison
                if poison is None:
                    received = None
                else:
                    found = poison_check_amount(state, owner, pokemon)  # v0.119: 共通の問い合わせ（PO1〜PO3 で止まるなら、その停止コード）
                    if poison_received_power_problem(state, owner, pokemon, found.before_metal) is not None:
                        received = POISON_RECEIVED_POWER.code
                    else:
                        received = poison_received_damage(state, pokemon, found).amount
                final = pokemon.damage + (received if isinstance(received, int) else 0)
                hp = max_hp(state, pokemon)
                knocked = final >= hp
                powers = tuple((str(slot.key), power_suppressed(state, slot.power, pokemon)) for slot in powers_of(state, pokemon)) if knocked else ()
                view[pokemon.pokemon_id] = (received, knocked, hp - final == 10 and scram_watch(state, pokemon), powers)
            except (UnsupportedError, TypeReadingsDiffer) as error:
                view[pokemon.pokemon_id] = ("stop", getattr(error, "code", type(error).__name__))
    return view


def mid_check_knockout_divergence(after: GameState, order: tuple[int, int]) -> str | None:
    """1 の悪エネルギーのあとに HP 以上のポケモンがいるとき、そのポケモンが 1 と 2 のあいだに場をはなれる読み方と、2 のあとまで場に残る読み方で、ほかのポケモンの 2 の処理・
    2 のあとのきぜつの判定の問い合わせ（``_mid_check_view``）が変わるなら、止める理由（PK1。v0.79）。変わらないなら None（v0.78 と同じに処理する）。

    ``after`` は 1 の結果をのせた状態の複製（悪エネルギーのダメージ・ダメージカウンター・きのみ。v0.81a から呼ぶ側が渡す）。場をはなれる読み方の複製では、HP 以上の
    ポケモンを場から除く。v0.80
    （docs/neo-trainer-components-v0.80.md 2 章）: 場をはなれる読み方では、バトル場が空いたプレイヤーが 2 の前にバトル場に出しうるポケモン（控えのどれか）を、
    出しうるすべての組で出してから比べる（出したポケモンで［へんしん］の姿・最大HP・特殊能力が変わる）。控えがいなければ空のまま。また、場をはなれる読み方で 2 の前に
    対戦が終わりうる（ポケモンがいなくなる・サイドがなくなる）のに、場に残る読み方の 2 のあとに HP 以上になるポケモンがいれば、勝ち負けが変わりうるので止める。
    カード id で分けず、場の問い合わせだけで比べる。状態を変えない。"""
    knocked = {p.pokemon_id for o in order for p in after.players[o].in_play() if knocked_by_hp(after, p)}  # v0.533: うらのカードの HP は読まない
    if not knocked:
        return None
    keep = frozenset(p.pokemon_id for o in order for p in after.players[o].in_play()) - knocked
    stay = _mid_check_view(after, order, keep)
    for promoted, left in _mid_check_leave_readings(after, order, knocked):
        leave = _mid_check_view(left, order, keep)
        changed = sorted(pid for pid in keep if stay.get(pid) != leave.get(pid))
        where = f"（バトル場に出すポケモン {promoted}）" if promoted else ""
        if changed:
            return (f"ポケモンチェックの 1（悪エネルギー）でポケモン {sorted(knocked)} が HP 以上になり、1 と 2 のあいだにきぜつの判定をする（場をはなれる）かで、ポケモン {changed} の"
                    f" 2 の「どく」・きぜつの判定の問い合わせが変わる{where}（場に残る: {[stay.get(pid) for pid in changed]}、場をはなれる: {[leave.get(pid) for pid in changed]}）。"
                    "1 と 2 のあいだのきぜつの判定の時点は公式ルール 2000.02.14版（p.323）と記録から決められないので、ダメージを与える前に対戦を止める（PK1）")
        later = sorted(pid for pid in keep if isinstance(stay.get(pid), tuple) and len(stay[pid]) == 4 and stay[pid][1])
        if later and _mid_check_game_ends(after, left, order, knocked):
            return (f"ポケモンチェックの 1（悪エネルギー）でポケモン {sorted(knocked)} が HP 以上になり、1 と 2 のあいだにきぜつの判定をする（場をはなれる）と 2 の前に対戦が"
                    f"終わりうるが、2 のあとまで場に残るなら 2 のあとにポケモン {later} も HP 以上になる（勝ち負けが変わりうる）。1 と 2 のあいだのきぜつの判定の時点は公式ルール"
                    " 2000.02.14版（p.323）と記録から決められないので、ダメージを与える前に対戦を止める（PK1）")
    return None


def _mid_check_leave_readings(after: GameState, order: tuple[int, int], knocked: set[int]):
    """v0.80: 場をはなれる読み方の複製（HP 以上のポケモンを除き、バトル場が空いたプレイヤーは控えのどれかを出す）を、出しうるすべての組で返す（(出したポケモンの番号の並び,
    状態)）。控えのいないプレイヤーのバトル場は空のまま。"""
    import itertools

    choices = []
    for owner in order:
        player = after.players[owner]
        bench = [p.pokemon_id for p in player.bench if p.pokemon_id not in knocked]
        emptied = player.active is not None and player.active.pokemon_id in knocked
        choices.append([(owner, pid) for pid in bench] if emptied and bench else [None])
    for combination in itertools.product(*choices):
        left = after.clone()
        for owner in order:
            player = left.players[owner]
            if player.active is not None and player.active.pokemon_id in knocked:
                player.active = None
            player.bench = [p for p in player.bench if p.pokemon_id not in knocked]
        promoted = []
        for pick in combination:
            if pick is None:
                continue
            owner, pid = pick
            player = left.players[owner]
            player.active = next(p for p in player.bench if p.pokemon_id == pid)
            player.bench = [p for p in player.bench if p.pokemon_id != pid]
            promoted.append(pid)
        yield tuple(promoted), left


def _mid_check_game_ends(after: GameState, left: GameState, order: tuple[int, int], knocked: set[int]) -> bool:
    """v0.80: 場をはなれる読み方で、2 の前に対戦が終わりうるか（ポケモンがいなくなったプレイヤーがいる、またはきぜつで取るサイドがサイドの枚数以上になる。p.311）。"""
    from .effects import counts_as_knockout

    for owner in order:
        if not left.players[owner].in_play():
            return True
        taken = sum(1 for p in after.players[1 - owner].in_play() if p.pokemon_id in knocked and counts_as_knockout(after, p))
        if taken and taken >= len(after.players[owner].prizes):
            return True
    return False


def finish(state: GameState, result: GameResult) -> None:
    # v0.103（docs/neutral-shield-attack-origin-v0.103.md 9 章）: 効果の途中で対戦が終わった使用中のトレーナー（ポケモン育て屋さんで進化させたゲンガーの［やみのちから］で、相手の場に
    # ポケモンがいなくなった）を、使い終えたときと同じく持ち主のトラッシュにすててから終える（内側 → 外側の順。ログ ``discard_trainer``）。v0.102 までは使用中のカードを残したまま
    # 終え、不変条件の違反（内部エラー）で止まっていた。使用中のトレーナーがなければ何もしない（勝ち負けを判定する時点は変えない）
    while state.trainer_in_use is not None or state.trainer_stack:
        if state.trainer_in_use is not None:
            used, state.trainer_in_use = state.trainer_in_use, None
        else:
            used, state.trainer_stack = state.trainer_stack[-1], state.trainer_stack[:-1]
        state.players[used.player].discard.append(used.card)
        state.add_event("discard_trainer", player=used.player, card=used.card)
    state.result = result
    state.phase = Phase.SUDDEN_DEATH if result.outcome == "sudden_death" else Phase.GAME_OVER
    state.decision = None
    state.add_event("game_end", outcome=result.outcome, winner=result.winner, conditions=result.conditions)


def halt(state: GameState, halt: Halt, *, outside_convention: bool = False) -> None:
    """原典で決められない処理に当たったので、対戦を止める（``Phase.HALTED``。終端）。

    v0.142: 止める前に、規約集合の続行規約を照会する（``conventions.stop_without_continuation``。この版はいつも「なし」で、今までどおり止める。停止コードに 2 つ以上の事例があるコードは、
    ここでは事例を特定しない）。v0.501: ``outside_convention`` は、同じ停止コードの続行規約が当てない場面だと、呼ぶ側が決めているとき（HB1 の規約は爆発ジムのコインだけを続け、場に出たときの
    特殊能力を持つカードは止める）。"""
    if not outside_convention and not path_limited(state, halt.code):  # v0.351: 経路を限った規約の、ほかの経路は止める
        stop_without_continuation(state, halt.code)
    state.phase = Phase.HALTED
    state.halt = halt
    state.decision = None
    state.add_event("halted", code=halt.code)


def begin_turn(state: GameState, player: int) -> None:
    """番の最初に山札から必ず 1 枚引く。引けなければその時点で負け（p.309）。"""
    state.turn_number += 1
    state.current_player = player
    state.energy_attachments_this_turn = 0
    state.energy_attached_by_powers_this_turn = 0  # v0.6（ポケモンパワーで手札からつけた枚数）
    state.power_uses_this_turn = ()  # v0.31（「自分の番ごとに1回使える」特殊能力を使ったポケモン）
    state.stadium_uses_this_turn = ()  # v0.57（「自分の番ごとに1回」のスタジアムの効果。セキチクシティジム）
    state.phase = Phase.MAIN
    state.add_event("turn_start", player=player)
    remove_turn_start_expired_persistent_effects(state)  # v0.34: 「次の自分の番の始めに消える」持続する効果（「なきつく」）
    remove_expired_poison_mists(state)  # v0.119: ［ポイズンミスト］の「次の自分の番の始めまで」
    prune_history(state)  # v0.62: 2 つ前の番より古いワザの履歴を消す（ログは残さない）
    note_turn_start(state)  # v0.100: 番でないプレイヤーの場のカード（プレイヤーの記録 ``TurnField``。読むカードのない対戦では何もしない）
    if state.turn_number == 1 and not state.rules.first_player_draws_on_first_turn:
        return
    if not state.players[player].deck:
        state.add_event("deck_out", player=player)
        finish(state, judge.deck_out(player))
        return
    draw_cards(state, player, 1)


def discard_expired_attachments(state: GameState) -> None:
    """有効期限（``AttachedTrainer.discard_at_end_of_turn``）が今の番のついているトレーナーをトラッシュする。

    番のプレイヤーの場（バトル場 → ベンチ）、相手の場の順。トラッシュにあるカードには順番がない（p.312）。
    """
    for owner in (state.current_player, 1 - state.current_player):
        for pokemon in state.players[owner].in_play():
            expired = [t for t in pokemon.trainers if t.discard_at_end_of_turn == state.turn_number]
            for attached in expired:
                pokemon.trainers.remove(attached)
                card_owner = state.cards[attached.card].owner
                destination = state.effects.trainer_entry(state.cards[attached.card].card_id).effect.expiry_destination
                if destination == EXPIRE_TO_HAND:
                    # v0.66: お上品攻撃の「相手の番が終わったら、手札にもどす」。つけたプレイヤー（``attached.player``）と持ち主は同じ（つけて使うトレーナーは錯乱ジム・
                    # サイキックコントロールで借りて使えない）。違えば、もどす手札が決まらないのでエンジンの不具合
                    if card_owner != attached.player:
                        raise RuntimeError(f"ついているトレーナー {attached.card} をつけたプレイヤー {attached.player} が持ち主 {card_owner} と違う（エンジンの不具合）")
                    state.players[card_owner].hand.append(attached.card)
                    state.add_event("return_attached_trainer", player=card_owner, card=attached.card, pokemon=pokemon.card, pokemon_id=pokemon.pokemon_id,
                                    reason="end_of_turn")
                    continue
                state.players[attached.player].discard.append(attached.card)
                state.add_event(
                    "discard_attached_trainer",
                    player=attached.player,
                    card=attached.card,
                    pokemon=pokemon.card,
                    pokemon_id=pokemon.pokemon_id,
                    reason="end_of_turn",
                )


# ポケモンチェックの 3 で両方の対戦ポケモンがねむり（どちらが先にコインを投げるか）
SLEEP_COIN_ORDER_CODE = "UNRESOLVED_POKEMON_CHECK_SLEEP_COIN_ORDER"


def pokemon_check_sleep_and_paralysis(state: GameState, knockout_check=None) -> tuple:
    """ポケモンチェックの 3（ねむり）・4（マヒ）をして、次の番を始める（v0.3b。p.322・p.323）。

    2 の「どく」のあと（きぜつがあれば、サイド・判定・交代のあと）に 1 回だけ呼ぶ。3・4 ではダメージを与えないので、
    きぜつは起こらず、プレイヤーの決定も出ない（v0.544 の続行規約の場面を除く）。

    3. ねむり状態のポケモンの側のプレイヤーが、コインを 1 枚投げる（``flip_coins``。``source`` は ``"pokemon_check"``、
       ``effect`` は ``"sleep"``）。「おもて」ならねむり状態から回復し、「うら」ならねむり状態は続く（p.322・p.323）。
       どちらのプレイヤーの番のあとのポケモンチェックでも投げる（p.322「ポケモンチェックのたびに」）。
       ログ ``sleep_check``（``player``・``pokemon``・``pokemon_id``・``result``・``recovered``）。
       両方のプレイヤーの対戦ポケモンがねむり状態なら、どちらが先にコインを投げるか（順番を決める人がいるか）が
       原典で決まらず、順番で乱数の割り当て（どちらのコインがどの結果になるか）が変わるので、コインを投げる前に
       対戦を止める（``UNRESOLVED_POKEMON_CHECK_SLEEP_COIN_ORDER``）。v0.3b の対応カードでは起こらない
       （docs/pokemon-check-v0.3b.md）。v0.143: 状態の規約集合に両側のコインの続行規約（PC-CHECK-SIDE-ORDER@1）があれば止めずに、番を終えたプレイヤーから 1 枚ずつ投げて
       結果をすぐ反映する（回復の結果のすべての組をコインの前に確かめる）。
    4. マヒ状態のポケモンは、マヒ状態になった番の「次の自分（そのポケモンの持ち主）の番」の終わりのポケモンチェックで
       自動的に回復する（p.322・p.323）。コインは投げない。回復する番は ``conditions.paralysis_recovery_turn``。

    v0.544（docs/play-convention-tr154-v0.544.md。TK1。決定用の一覧の AD3）: 回復したポケモンの変身の姿が変わって HP がのっているダメージ以下になり、続行規約（経路 ``recovered``）が
    あれば、次の番を始めずに、そのポケモン（(持ち主, ポケモン)）を返す（呼ぶ側が、3・4 のあとに「きぜつ」させてから次の番を始める）。ほかは空を返す。``knockout_check`` は、そのきぜつの処理で
    答えの決まらない問いに当たるかを、コインの前に複製の上で確かめる（``resolution.flow`` が渡す。(コード, 理由の文) か None）。
    """
    order = (state.current_player, 1 - state.current_player)  # ログの順（番を終えたプレイヤーの場から）
    # 3. 「ねむり」からさめるかどうか（特殊状態になるのはバトル場のポケモンだけ。p.322）
    asleep = [
        (owner, state.players[owner].active)
        for owner in order
        if state.players[owner].active is not None and state.players[owner].active.conditions.asleep
    ]
    side_order = continuation_for(state, SLEEP_COIN_ORDER_CODE) if len(asleep) > 1 else None
    if len(asleep) > 1 and side_order is None:
        halt(
            state,
            Halt(
                code=SLEEP_COIN_ORDER_CODE,
                message=(
                    "ポケモンチェックで、両方のプレイヤーの対戦ポケモンがねむり状態。p.323 の 3 は「ねむり状態になっている"
                    "ポケモンの側のプレイヤーは、コインを投げます」とだけ書き、どちらが先に投げるか（順番を決めるプレイヤー）を"
                    "公式ルール 2000.02.14版から決められない（ポケモンチェックはどちらの番でもない。p.323・p.325）。投げる順番で"
                    "乱数の割り当てが変わるので、コインを投げる前に対戦を止める。"
                ),
                references=("P43 p.322", "P43 p.323", "P43 p.325", "NEO-2000-OFFICIAL-RULES"),
            ),
        )
        return ()
    # v0.48（MH1）: ねむり・マヒから回復すると、そのポケモンの特殊能力（かがくへんかガス）がはたらきはじめ、ほかのポケモンの最大HP（［ガスのからだ］）が下がって、のっている
    # ダメージ以下になる場合がある。ポケモンチェックの 3・4 のあとに、きぜつの判定はない（p.323）ので決められない。ねむりのコイン・マヒの回復の前に止める
    paralyzed_now = [
        (owner, state.players[owner].active)
        for owner in order
        if state.players[owner].active is not None and state.players[owner].active.conditions.paralyzed
        and paralysis_recovery_turn(state, owner, state.players[owner].active.conditions.exclusive.turn) == state.turn_number
    ]
    # v0.49: 回復すると、決められない姿（［へんしん］がはたらきはじめて写す特殊能力（TF1）・写すカード（TF2）、かがくへんかガスがはたらきはじめて「ばける」が消える
    # （DG1））になる場合も、同じくコインの前に止める（``effects.state_stop_after``。MH1 と合わせて確かめる）
    trials = [[(o, p, recover_from_sleep)] for o, p in asleep] + [[(o, p, recover_from_paralysis)] for o, p in paralyzed_now]
    if side_order is not None:
        # v0.143（PC-CHECK-SIDE-ORDER）: 両方がねむり。回復の結果のすべての組（規約の順に 1 匹ずつ反映し、この番に回復するマヒも続けて）を複製の上で処理し、どの組の途中でも回復の
        # 止め方（MH1・TF1・TF2・DG1）で止めないことをコインの前に確かめる（規約ではなく技術的な安全の確かめ。1 匹のときと同じ形で、止める組があればコインの前に止める）
        trials = [[(o, p, recover_from_sleep) for (o, p), heads in zip(asleep, outcome) if heads] + [(o, p, recover_from_paralysis) for o, p in paralyzed_now]
                  for outcome in itertools.product((False, True), repeat=len(asleep))]
        trials = [steps for steps in trials if steps]
    for steps in trials:
        stop = _recovery_steps_stop(state, steps, knockout_check)
        if stop is not None:
            owner, pokemon, (code, message) = stop
            references = (("P43 p.322", "P43 p.323", "GR-2000-P323-POKEMON-CHECK", "GR-2000-P323-KNOCKOUT") if code == MAX_HP_DROP_CODE
                          else ("P43 p.322", "P43 p.323", "GR-2000-P323-POKEMON-CHECK", "docs/virtual-attacks-transformation-v0.49.md"))
            halt(state, Halt(code=code, message=f"ポケモンチェックで、プレイヤー {owner} のポケモン {pokemon.pokemon_id} が回復すると: {message}",
                             references=references))
            return ()
    before = state.clone() if trials else None
    recovering = {p.pokemon_id for steps in trials for _, p, _ in steps}
    if side_order is not None:
        record_application(state, side_order, order=tuple(owner for owner, _ in asleep))
    for owner, pokemon in asleep:
        # v0.119（docs/damage-reactions-poison-sleep-v0.119.md 7 章）: ［ふかいねむり］がはたらいていれば、コインの枚数を変え、すべて「おもて」のときだけ回復する（投げる直前の場で決める
        # 共通の問い合わせ ``sleep_check_coins``）。1 枚のときのログの形は v0.118 までと同じ
        count, sources = sleep_check_coins(state)
        flips = flip_coins(state, owner, count, source="pokemon_check", effect="sleep", card=pokemon.card, pokemon_id=pokemon.pokemon_id)
        recovered = all(face is CoinSide.HEADS for face in flips.results)
        coins = {"result": flips.results[0].value} if count == 1 else {"results": tuple(face.value for face in flips.results), "coins": count, "deep_sleep": sources}
        state.add_event(
            "sleep_check",
            player=owner,
            pokemon=pokemon.card,
            pokemon_id=pokemon.pokemon_id,
            **coins,
            recovered=recovered,
        )
        if recovered:
            recover_from_sleep(state, owner, pokemon)
    # 4. 「マヒ」がなおるかどうか
    for owner in order:
        pokemon = state.players[owner].active
        if pokemon is None or not pokemon.conditions.paralyzed:
            continue
        if paralysis_recovery_turn(state, owner, pokemon.conditions.exclusive.turn) == state.turn_number:
            recover_from_paralysis(state, owner, pokemon)
    changed = recovered_knockouts(before, state, recovering) if before is not None else ()
    if changed:
        lookup = continuation_for_path(state, TRANSFORM_REVERT_KO_CODE, TRANSFORM_RECOVERED_PATH)
        for owner, pokemon in changed:
            record_application(state, lookup, player=state.current_player, pokemon_id=pokemon.pokemon_id, target_owner=owner, element=TRANSFORM_RECOVERED_PATH)
        return changed
    begin_turn(state, 1 - state.current_player)
    return ()


def recovered_knockouts(before: GameState, after: GameState, recovering) -> tuple:
    """v0.544: ``before`` から ``after`` までに「ねむり・マヒ」から回復して（``recovering`` の番号）、変身の姿が変わって HP がのっているダメージ以下になったポケモン（(持ち主, ポケモン)）。
    回復したほかのポケモンの特殊能力のために姿が変わったポケモンは数えない。状態を変えない。"""
    return tuple((owner, pokemon) for owner, pokemon in revert_ko_drops(before, after, max_hp_drops(before, after)) if pokemon.pokemon_id in recovering)


def _recovery_steps_stop(state: GameState, steps, knockout_check=None) -> tuple[int, PokemonInPlay, tuple[str, str]] | None:
    """v0.143: 回復の並び ``steps``（(持ち主, ポケモン, 回復の関数) の並び）を複製の上で順に処理し、途中のどこかで受け付けられない状態になれば (持ち主, ポケモン, (コード, 理由の文))。
    1 つだけの並びは ``_recovery_stop`` と同じ（v0.142 までの 1 匹ずつの確かめ）。状態を変えない。"""
    if len(steps) == 1:
        owner, pokemon, recover = steps[0]
        stop = _recovery_stop(state, owner, pokemon, recover, knockout_check)
        return None if stop is None else (owner, pokemon, stop)
    trial = state.clone()
    recovered = set()
    for owner, pokemon, recover in steps:
        recover(trial, owner, trial.players[owner].active)
        recovered.add(pokemon.pokemon_id)
        stop = _recovered_state_stop(state, trial, recovered, knockout_check)
        if stop is not None:
            return owner, pokemon, stop
    return None


def _recovery_stop(state: GameState, owner: int, pokemon: PokemonInPlay, recover, knockout_check=None) -> tuple[str, str] | None:
    """``pokemon`` がねむり・マヒから回復したとしたら受け付けられない状態になるなら、その (コード, 理由の文)（v0.48 の MH1（最大HPがのっているダメージ以下に下がる）、
    v0.49 の決められない姿（TF1・TF2・DG1）。``effects.state_stop_after``。複製の上で回復させて比べる。状態を変えない）。"""
    trial = state.clone()
    recover(trial, owner, trial.players[owner].active)
    return _recovered_state_stop(state, trial, {pokemon.pokemon_id}, knockout_check)


def _recovered_state_stop(state: GameState, trial: GameState, recovered, knockout_check) -> tuple[str, str] | None:
    """回復のあとの場 ``trial`` が受け付けられない状態なら (コード, 理由の文)（``effects.state_stop_after``）。v0.544: 最大HPの低下が変身の姿の変化なら、MH1 ではなく TK1 とする。回復した
    ポケモン（``recovered``）の姿の変化で、続行規約があれば止めない。そのきぜつの処理で答えの決まらない問いに当たるなら、その理由で止める。状態を変えない。"""
    changed = recovered_knockouts(state, trial, recovered)
    if changed and continuation_for_path(state, TRANSFORM_REVERT_KO_CODE, TRANSFORM_RECOVERED_PATH) is not None:
        allowed = frozenset(pokemon.pokemon_id for _, pokemon in changed)
        return state_stop_after(state, trial, allowed) or (None if knockout_check is None else knockout_check(trial.clone(), sorted(allowed)))
    stop = state_stop_after(state, trial)
    if stop is not None and stop[0] == MAX_HP_DROP_CODE:
        try:
            revert_ko_drop_check(state, trial, max_hp_drops(state, trial))
        except UnsupportedError as error:
            return error.code, error.message
    return stop


def confusion_check(state: GameState, player: int, pokemon: PokemonInPlay, *, action: str, effect: str) -> bool:
    """こんらん状態のポケモンがワザを使う・にげるときのコイン（v0.3c。p.309 の手順 5・p.311 の手順 3・p.322）。

    持ち主（ワザを使う・「にげる」を宣言したポケモン側のプレイヤー）がコインを 1 枚投げ、「おもて」なら成功（True）。
    ログ ``coin_flip``（``source: "confusion"``、``effect`` はワザなら ``AttackKey`` の文字列、にげるなら ``"retreat"``）と
    ``confusion_check``（``player``・``pokemon``・``pokemon_id``・``action``（``attack``／``retreat``）・``result``・
    ``succeeded``）。ワザの説明のコイン（``source: "attack"``）・ねむりのコイン（``"pokemon_check"``）と区別できる。
    """
    flips = flip_coins(state, player, 1, source="confusion", effect=effect, card=pokemon.card, pokemon_id=pokemon.pokemon_id)
    succeeded = flips.results[0] is CoinSide.HEADS
    state.add_event(
        "confusion_check",
        player=player,
        pokemon=pokemon.card,
        pokemon_id=pokemon.pokemon_id,
        action=action,
        result=flips.results[0].value,
        succeeded=succeeded,
    )
    return succeeded


ATTACK_CHECK_FAILED = "attack_check"  # v0.36: p.309 の手順 4 のコインで失敗したワザ（ログ attack_failed の reason）


def attack_coin_check(state: GameState, player: int, pokemon: PokemonInPlay, check, *, effect: str) -> bool:
    """p.309 のワザを使う手順 4（v0.36）: ワザを使うポケモンが、ワザを失敗させる効果（``state.AttackCoinCheck``。「すなかけ」・「えんまく」など）を
    受けているときのコイン。

    手順 3（宣言）のあと、手順 5（こんらん）の前。効果を受けているポケモン側のプレイヤー（ワザを使うプレイヤー。説明の「…を受けた相手は、…ワザを
    使うときにコインを投げ」）が 1 枚投げ、「おもて」なら成功（True）。ログ ``coin_flip``（``source: "attack_check"``、``effect`` は宣言したワザの
    ``AttackKey`` の文字列）と ``attack_check``（``player``・``pokemon``・``pokemon_id``・``effect``・``persistent_effect``・``source_card``・``created_turn``・
    ``result``・``succeeded``）。ワザの説明のコイン（``"attack"``）・こんらんのコイン（``"confusion"``）と区別できる。説明が「効果は1回できえる」と書く
    効果（``check.single_use``。サンドの「すなかけ」）は、コインを投げたら消す（理由 ``used``。「おもて」でも「うら」でも）。
    """
    flips = flip_coins(state, player, 1, source="attack_check", effect=effect, card=pokemon.card, pokemon_id=pokemon.pokemon_id)
    succeeded = flips.results[0] is CoinSide.HEADS
    state.add_event(
        "attack_check",
        player=player,
        pokemon=pokemon.card,
        pokemon_id=pokemon.pokemon_id,
        effect=effect,
        persistent_effect=check.kind,
        source_card=check.source_card,
        created_turn=check.created_turn,
        result=flips.results[0].value,
        succeeded=succeeded,
    )
    if check.single_use:
        remove_persistent_effects(state, player, pokemon, USED, (check,))
    return succeeded


def confusion_damage_problem(state: GameState, pokemon: PokemonInPlay, attack_status: frozenset[int] | None = None) -> UnsupportedError | None:
    """こんらんしたワザの 20 ダメージを、原典で決められる形で計算できないなら、その理由（v0.3c）。

    p.322 は「このダメージは「弱点・抵抗力」の影響を受けます」とだけ書く。こんらんのダメージが「ワザによるダメージ」
    （p.321「8」）かは書かれていないので、ワザを使うポケモンについているプラスパワー（「このカードをつけているポケモンの
    ワザが…ダメージを与えるとき」）・ディフェンダー（「ワザによるダメージを受けるとき」。p.257）の効果を計算するかを決め
    られない。それらのカードがついていなければ問題はない。ついていれば、コインを投げる前に止める（コインが「おもて」なら
    問題はないが、投げる前には分からない）。

    v0.46: 同じ問いで、場の常にはたらく特殊能力が、こんらんの 20 をワザのダメージ（このポケモンが与えるダメージ）として扱うなら当てはまるとき（エリカのフシギソウの
    ［くつろぐかおり］の「すべてのワザのダメージ」・わるいオコリザルの［きょうぼう］の「このカードがポケモンに与えるダメージ」。``effects.confusion_power_modifiers``。
    ``attack_status`` はワザが使われた時の特殊状態）も止める（新しい問いにしない）。

    v0.90: 同じ問いで、のろいマーカーののっているポケモンの 20 ダメージに自分の弱点が当てはまる（自分のタイプが自分の弱点のタイプ）なら止める。のろいマーカーは「弱点のタイプの
    ポケモンからワザのダメージを受ける時」の効果で、こんらんの 20 が「ワザによるダメージ」かで「×2」か「×4」かが変わる。弱点が当てはまらなければ止めない（docs/markers-counters-v0.90.md 5 章）
    """
    modifiers = attack_damage_modifiers(state, pokemon, pokemon)
    if modifiers:
        return UnsupportedError(
            "UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS",
            f"こんらん状態のポケモン {pokemon.pokemon_id} に、ダメージを変えるカードがついている。こんらんしたワザで自分が受ける 20 "
            "ダメージに、プラスパワー・ディフェンダーの効果を計算するか（こんらんのダメージが「ワザによるダメージ」か）は"
            "『オフィシャルブック2000』（p.257・p.309・p.321・p.322）から決められないので扱わない",
        )
    owner = state.find_pokemon(pokemon.pokemon_id)[0]
    if cursed_weakness_multiplier(state, pokemon) is not None:
        try:
            # v0.102: 弱点の影響を受けない特殊能力がはたらけば、弱点は当てはまらない（同じ計算 ``confusion_damage_calculation``）
            weak = same_for_type_readings(state, (pokemon,), lambda views: confusion_damage_calculation(state, owner, pokemon, views[0], CONFUSION_DAMAGE).weakness_applied)
        except TypeReadingsDiffer:
            weak = True  # 読み方のどれかで弱点が当てはまる（読み方の違いそのものは、下の確かめが VS1・CE1・CE2・CM1 で止める）
        if weak:
            return UnsupportedError(
                "UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS",
                f"こんらん状態のポケモン {pokemon.pokemon_id} にのろいマーカーがのっていて、こんらんしたワザで自分が受ける 20 ダメージに自分の弱点が当てはまる。のろいマーカーの"
                "「弱点のタイプのポケモンからワザのダメージを受ける時、弱点の計算を「×2」ではなく、「×4」でおこなう」が、この 20 ダメージに当てはまるか（こんらんのダメージが"
                "「ワザによるダメージ」か）は、公式ルール 2000.02.14版（p.309・p.321・p.322）と kyuura の記録から決められないので扱わない（docs/markers-counters-v0.90.md 5 章）",
            )
    try:
        # v0.48: 自分のタイプ（色）と自分の弱点・抵抗力（今有効な値。``effects.definition_views``）。［へんしょく］で変えた色の読み方（VS1）で 20 ダメージの計算が
        # 変わるなら、コインを投げる前に止める（こんらん状態のモルフォンでは［へんしょく］の力が消えているので、変えた色が続くかが決まらない）
        same_for_type_readings(state, (pokemon,), lambda views: confusion_damage_calculation(state, owner, pokemon, views[0], CONFUSION_DAMAGE))
    except TypeReadingsDiffer:
        return shift_duration_error(pokemon, "こんらんしたワザで自分が受ける 20 ダメージの弱点・抵抗力の計算", state=state)
    try:
        # v0.81: 場のスタジアムの、ワザのダメージの変更効果（マダツボミのとう。「無色」ポケモンの使ったワザ）。こんらんの 20 が「ワザによるダメージ」かは決まらない
        # （プラスパワー・ディフェンダーと同じ問い）ので、当てはまりうるならコインの前に止める
        towered = same_for_type_readings(state, (pokemon,), lambda views: bool(stadium_attack_damage_modifiers(state, views[0])))
    except TypeReadingsDiffer:
        return shift_duration_error(pokemon, "こんらんしたワザで自分が受ける 20 ダメージに、スタジアムの効果（「無色」ポケモンの使ったワザ）を当てはめるか", state=state)
    if towered:
        return UnsupportedError(
            "UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS",
            f"こんらん状態のポケモン {pokemon.pokemon_id} のワザがこんらんしたとき、場のスタジアムが「無色」ポケモンの使ったワザのダメージを変える。こんらんしたワザで自分が受ける"
            " 20 ダメージが、そのスタジアムの書く「ワザが、ポケモンにダメージを与えるとき」のダメージか（こんらんのダメージが「ワザによるダメージ」か）は、公式ルール"
            " 2000.02.14版（p.309・p.321・p.322）と kyuura の記録から決められないので扱わない（docs/pokemon-tools-stadiums-v0.81.md 6 章）",
        )
    powers = confusion_power_modifiers(state, pokemon, attack_status)
    if powers:
        return UnsupportedError(
            "UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS",
            f"こんらん状態のポケモン {pokemon.pokemon_id} のワザがこんらんしたとき、ダメージを変える特殊能力（{'・'.join(powers)}）がはたらいている。こんらんしたワザで"
            "自分が受ける 20 ダメージが、その特殊能力の書く「ワザのダメージ」「このカードがポケモンに与えるダメージ」か（こんらんのダメージが「ワザによるダメージ」か）は"
            "『オフィシャルブック2000』（p.309・p.321・p.322）と kyuura の記録から決められないので扱わない",
        )
    if received_attack_damage_bonuses(state, pokemon):
        # v0.92: 「いやなおと」の「このワザを受けた相手が、ワザによるダメージを受けるとき、そのダメージは「+20」される」を受けているポケモンのワザがこんらんした。こんらんの 20 が
        # 「ワザによるダメージ」かで +20 が当てはまるかが変わる（ほかの変更効果と同じ問い。新しい問いにしない）
        return UnsupportedError(
            "UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS",
            f"こんらん状態のポケモン {pokemon.pokemon_id} が、ワザによるダメージを受けるとき「+20」される効果（いやなおと）を受けている。こんらんしたワザで自分が受ける 20 ダメージが"
            "「ワザによるダメージ」かは、公式ルール 2000.02.14版（p.309・p.321・p.322）と kyuura の記録から決められないので扱わない（docs/power-suppression-lasting-locks-v0.92.md 6 章）",
        )
    if dealt_attack_damage_reductions(state, pokemon):
        # v0.108: 「マイナスイオン」・「あまえる」の「このワザを受けた相手が使うワザによるダメージは「-10」される」を受けているポケモンのワザがこんらんした。こんらんの 20（自分が受ける）が
        # 「使うワザによるダメージ」かで -10 が当てはまるかが変わる（ほかの変更効果と同じ問い。新しい問いにしない）
        return UnsupportedError(
            "UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS",
            f"こんらん状態のポケモン {pokemon.pokemon_id} が、使うワザによるダメージを「-10」される効果（マイナスイオン・あまえる）を受けている。こんらんしたワザで自分が受ける 20 ダメージが"
            "「使うワザによるダメージ」かは、公式ルール 2000.02.14版（p.309・p.321・p.322）と kyuura の記録から決められないので扱わない（docs/damage-modifiers-condition-bonuses-v0.108.md 4 章）",
        )
    survival = [e for e in knockout_survivals(state, pokemon) if e.scope == GUARD_SCOPE_ATTACK]
    if survival and pokemon.damage + confusion_damage_calculation(state, owner, pokemon, definition_views(state, pokemon)[0], CONFUSION_DAMAGE).final >= max_hp(state, pokemon):
        # v0.110: 「こうてつか」の「ワザによるダメージで、このカードの残りHPがなくなっても、このカードは「きぜつ」せず」を持つポケモンのワザがこんらんし、自分が受ける 20（弱点・抵抗力の
        # 計算のあと）で残りHPがなくなる。こんらんの 20 が「ワザによるダメージ」かで「きぜつ」するかが変わる（ほかの効果と同じ問い。新しい問いにしない）。HP 以上にならなければ結果は
        # 同じなので止めない。「相手のワザによるダメージ」（こらえる）は自分のこんらんの 20 に当たらない
        return UnsupportedError(
            "UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS",
            f"こんらん状態のポケモン {pokemon.pokemon_id} が、ワザによるダメージで残りHPがなくなっても「きぜつ」しない効果（こうてつか）を持ち、こんらんしたワザで自分が受ける 20 ダメージで"
            "残りHPがなくなる。こんらんのダメージが「ワザによるダメージ」かは、公式ルール 2000.02.14版（p.309・p.321・p.322）と kyuura の記録から決められないので扱わない"
            "（docs/endure-armor-up-v0.110.md 6 章）",
        )
    return None


CONFUSION_DAMAGE_MODIFIERS_CODE = "UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS"


def confusion_damage_ruling(state: GameState, pokemon: PokemonInPlay, attack_status: frozenset[int] | None = None):
    """v0.263（docs/play-convention-tr16-v0.263.md）: こんらんしたワザの 20 ダメージの扱い (止める理由, 当てる続行規約, 規約での計算)。

    - ``confusion_damage_problem`` が何も返さなければ (None, None, None)（今までどおりの 20 ダメージ）
    - A11（``UNRESOLVED_CONFUSION_DAMAGE_MODIFIERS``）で、状態の規約集合に続行規約（``PC-CONFUSION-DAMAGE-AS-ATTACK``）がなければ (理由, None, None)。ほかのコード（色の読み方）も同じ
    - 規約があれば、こんらんの 20 を「ワザによるダメージ」として計算する（``effects.confusion_attack_damage_calculation``）。色の読み方で結果が変わるなら VS1 などの理由、
      計算の順番・使うかの決定が要るなら（規約は決めていない）もとの A11 の理由で止める。計算できれば (None, 規約, 計算)

    状態を変えず、乱数を使わない（宣言の前の確かめ・解決の基盤の処理が同じこの関数を使う）。"""
    from .conventions import continuation_for
    from .damage import DamageOptionRequired, DamageOrderRequired, DamageReductionRequired
    from .effects import confusion_attack_damage_calculation

    problem = confusion_damage_problem(state, pokemon, attack_status)
    if problem is None:
        return None, None, None
    lookup = continuation_for(state, CONFUSION_DAMAGE_MODIFIERS_CODE) if problem.code == CONFUSION_DAMAGE_MODIFIERS_CODE else None
    if lookup is None:
        return problem, None, None
    owner = state.find_pokemon(pokemon.pokemon_id)[0]
    try:
        calc = same_for_type_readings(state, (pokemon,), lambda views: confusion_attack_damage_calculation(state, owner, pokemon, views[0], CONFUSION_DAMAGE, attack_status))
    except TypeReadingsDiffer:
        return shift_duration_error(pokemon, "こんらんしたワザで自分が受ける 20 ダメージの計算（ワザによるダメージとして）", state=state), None, None
    except (DamageOrderRequired, DamageOptionRequired, DamageReductionRequired):
        return problem, None, None
    return None, lookup, calc


def confusion_damage(state: GameState, player: int, pokemon: PokemonInPlay, *, effect: str, calc=None) -> None:
    """ワザがこんらんしたとき、ワザを使ったポケモン自身に 20 ダメージ（v0.3c。p.309 の手順 5・p.322）。

    弱点・抵抗力の影響を受ける（``damage.calculate_confusion_damage``）。ワザの説明による自分へのダメージ
    （``effects.deal_attack_damage`` の ``SELF``。v0.2f）とは別の規定なので、そちらを通さない。ログは ``confusion_damage``
    （``player``・``pokemon``・``pokemon_id``・``effect``（こんらんしたワザの ``AttackKey``）・``amount``・``steps``・
    ``weakness``・``resistance``・``total_damage``）。``damage`` のログ（ワザによるダメージ）とは種類を分ける。
    きぜつはワザのあとと同じきぜつの判定（解決の基盤の ``flow._finish_attack``）で判定する（サイドは相手が取る。p.323）。
    """
    # v0.48: 今有効な値（読み方は宣言の前に確かめた）。v0.102: 弱点・抵抗力の影響を受けない特殊能力（``effects.confusion_damage_calculation``）
    # v0.263: ``calc`` を渡したら（続行規約 PC-CONFUSION-DAMAGE-AS-ATTACK。``confusion_damage_ruling``）、その計算（ワザによるダメージとして）を使い、ログに ``as_attack_damage`` と
    # のろいマーカーの「×4」（``weakness_multiplier``）を書く。渡さなければ今までと同じ計算・同じログ
    extra: dict = {}
    if calc is None:
        calc = confusion_damage_calculation(state, player, pokemon, definition_views(state, pokemon)[0], CONFUSION_DAMAGE)
    else:
        extra["as_attack_damage"] = True
        if calc.weakness_multiplier is not None:
            extra["weakness_multiplier"] = calc.weakness_multiplier
    pokemon.damage += calc.final
    state.add_event(
        "confusion_damage",
        player=player,
        pokemon=pokemon.card,
        pokemon_id=pokemon.pokemon_id,
        effect=effect,
        amount=calc.final,
        steps=calc.steps,
        weakness=calc.weakness_applied,
        resistance=calc.resistance_applied,
        total_damage=pokemon.damage,
        **weakness_resistance_log(calc),  # v0.102
        **extra,  # v0.263
    )
    remove_on_damage(state, player, pokemon, calc.final)  # v0.60: 「かげぶんしん」はダメージを受けたら消える（こんらんの 20 も「ダメージ」）


def knock_out(state: GameState, owner: int, pokemon: PokemonInPlay, simultaneous: bool = False, timing: str | None = None, counted: bool = True,
              to_energy: bool = False) -> None:
    """きぜつ: ダメージカウンターを取りのぞき、ポケモンとついていたカードをすべてトラッシュする（p.323）。

    場を離れたので、このポケモンの番号（pokemon_id）は無効になり、特殊状態もいっしょになくなる（p.322）。
    進化ポケモン（v0.4a）は、重なっているカード（たねポケモンと進化カード。2 進化（v0.4c）なら 3 枚）をすべてトラッシュ
    する。きぜつしたのは 1 匹なので、サイドは 1 枚（重なったカードの数では増えない。p.323）。ログの ``pokemon`` は
    いちばん上のカード、``evolution_stack`` は下のカード（進化していれば。下から順）。
    ``timing``: ポケモンチェックの中のきぜつなら ``"pokemon_check"``（ログに書く。v0.3a）。ワザのあとは None。
    ``counted``: きぜつしたポケモンとしてカウントされるか（v0.47。偽ならなにかの化石・ピッピ人形の「「きぜつ」しても「きぜつ」とカウントされない」。トラッシュは
    同じで、相手はサイドを取らない。ログに ``counted`` が False と書く。真なら書かない（v0.46 までと同じ形））。サイドを取るプレイヤーを決めるのは呼ぶ側。
    """
    p = state.players[owner]
    # v0.93: きぜつの例外を書いていない「バトル場をはなれられない」効果（AL1）は、きぜつの処理の前（``resolution.flow``）に止める（ここに来たら漏れ）
    require_can_leave(state, owner, pokemon, knock_out=True)
    if unstated_knockout_lock(state, owner, pokemon) is not None:
        # v0.377（docs/play-convention-tr83-v0.377.md。決定用の一覧の K6）: 続行規約でここまで来た。きぜつの処理の前に、規約を当てた記録を書く
        from .conventions import record_application

        record_application(state, knockout_lock_continuation(state), player=owner, pokemon_id=pokemon.pokemon_id)
    returns = energy_discard_plan(state, pokemon, pokemon.energy, cause=DISCARD_BY_KNOCK_OUT)  # v0.82: リサイクルエネルギー（場をはなれる前の場で決める）
    was_active = p.active is pokemon
    if was_active:
        p.active = None
    else:
        p.bench.remove(pokemon)
    # 進化していれば、重なっているポケモンのカードもすべてトラッシュする（p.313・p.319・p.323。v0.4a）。サイドは 1 匹ぶん
    # v0.59: ``to_energy`` なら、いちばん上のカードはトラッシュしない（マルマインの［エネエネ］。呼ぶ側がすぐにエネルギーとしてつける。``effects.attach_converted_energy``）
    p.discard.extend(uid for uid in pokemon.cards() if not (to_energy and uid == pokemon.card))
    p.discard.extend(pokemon.energy)
    # ついていたトレーナーカードもいっしょにトラッシュする（「それについていたすべてのカード」p.323。v0.2c）
    extra = {}
    if pokemon.evolution_stack:
        extra["evolution_stack"] = pokemon.evolution_stack  # v0.4a: いちばん上のカード（pokemon）の下にあったカード
    if pokemon.disguise is not None:
        extra["disguise"] = pokemon.disguise  # v0.49: 「ばける」でのせていた進化カード（いっしょにトラッシュする）
    if pokemon.trainers:
        for attached in pokemon.trainers:
            state.players[attached.player].discard.append(attached.card)
        extra["discarded_trainers"] = tuple(t.card for t in pokemon.trainers)
    if simultaneous:
        extra["simultaneous"] = True  # v0.2f: 同じワザでほかのポケモンもきぜつした（p.324）
    if timing is not None:
        extra["timing"] = timing  # v0.3a: ポケモンチェック（どく）できぜつした。v0.42: 特殊能力の処理のあと（ゲンガーの「のろい」）は "power"
    if not counted:
        extra["counted"] = False  # v0.47: なにかの化石・ピッピ人形（進化カードがのっていない）。相手はサイドを取らない
    if to_energy:
        extra["to_energy"] = pokemon.card  # v0.59: トラッシュしないで、エネルギーとしてつけるカード（［エネエネ］）
    state.add_event("knock_out", player=owner, pokemon=pokemon.card, discarded_energy=tuple(pokemon.energy), **extra)
    # 場をはなれたので、ワザによる持続する効果も消える（p.322。v0.4b）。カードではないので、トラッシュには何も置かない
    remove_persistent_effects(state, owner, pokemon, KNOCK_OUT)
    if was_active:
        remove_source_left_effects(state, owner, pokemon)  # v0.92: 発生源がバトル場をはなれたら消える効果（くろいまなざし・ヨーギラスのにらみつける）
    return_discarded_energy(state, returns)  # v0.82: トラッシュに置いたあと（ログ knock_out のあと）

