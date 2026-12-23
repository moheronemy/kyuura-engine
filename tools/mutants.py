"""変異試験の定義（v0.18e から版管理する）。docs/verification-reproducibility-v0.18e.md。

v0.17 までは、変異の定義を作業ごとの外の場所に置いていた（版管理されず、どの版で何を走らせたかを後から確かめられなかった）。v0.18e から、
定義をこのファイルに置き、実行は ``tools/run_mutants.py`` で行う。

1 つの変異は「ファイル・置きかえる前の文字列（ちょうど 1 か所）・置きかえたあとの文字列」で、コードに 1 か所だけ誤りを入れる。

- ``origin``: 最初に作った版（v0.15d の M01〜M20 は v0.16e で今のコードに合わせた。R は v0.16e、S は v0.17d、V は v0.18e）。
- ``witnesses``（``WITNESSES``）: 元のコードでは通り、変異を入れると失敗するはずのテスト（unittest の id）。変異が狙った欠陥を実際に起こした
  ことを、このテストが失敗することで確かめる（構文の誤り・別の所の失敗で「見つけた」と数えない）。v0.18e の全体の実行（``full``）で失敗した
  テストの中から、変異の狙いに合うものを選んだ。
- 構文として正しくない変異（置きかえたあとがコンパイルできない・JSON として読めない）は、見つけた数に入れない（``run_mutants.py`` が
  ``invalid`` と記録する）。

コードを変えて置きかえる前の文字列が見つからなくなったら、tests/test_mutation_definitions_v0_18e.py が失敗する。そのときは、同じ誤りを
今のコードの場所に入れるように定義を直し、直したことを docs に書く（変異を消して数を減らさない）。
"""

from __future__ import annotations

from dataclasses import dataclass

R = "kyuura_engine/resolution/"


@dataclass(frozen=True)
class Mutant:
    id: str
    title: str
    path: str
    old: str
    new: str
    origin: str

    @property
    def witnesses(self) -> tuple[str, ...]:
        return WITNESSES.get(self.id, ())


# 全体の実行（``run_mutants.py full``）で走らせるテストのモジュール。v0.17d の 29 と、v0.18 で加えたもの
MODULES = (
    "tests.test_kernel_invariants_v0_15", "tests.test_kernel_integration_v0_15", "tests.test_preflight_v0_15c",
    "tests.test_event_kernel_v0_14", "tests.test_counterattack_v0_10", "tests.test_transparency_v0_9", "tests.test_guts_v0_11",
    "tests.test_phoenix_v0_12", "tests.test_rocket_moltres_v0_12", "tests.test_shell_attack_v0_13", "tests.test_harden_v0_4b",
    "tests.test_chemical_gas_v0_8", "tests.test_unresolved_boundaries_v0_4e", "tests.test_machamp_games_v0_10", "tests.test_moltres_games_v0_12",
    "tests.test_contract_adapter_v0_16", "tests.test_preflight_consolidation_v0_16c", "tests.test_wrong_phase_message_v0_16d",
    "tests.test_legacy_reference_v0_16", "tests.test_damage_drain_v0_4d", "tests.test_alakazam_line_v0_7", "tests.test_simultaneous_ko",
    "tests.test_combat", "tests.test_decisions", "tests.test_trainers", "tests.test_decision_integrity_v0_4e",
    "tests.test_rocket_snorlax_v0_17b", "tests.test_existing_elements_v0_17a", "tests.test_pokemon_powers_v0_5",
    # v0.18 で加えたテスト
    "tests.test_unresolved_research_v0_18b", "tests.test_sabrinas_slowpoke_v0_18c", "tests.test_mid_window_decisions_v0_18d",
    "tests.test_research_links_v0_18e",
)
# tests/test_mutation_definitions_v0_18e.py（定義そのものの検査）は入れない（変異の欠陥を見つけるテストではない）

MUTANTS: tuple[Mutant, ...] = (
    Mutant('M01', '枠の表に返す効果 → 返す効果を加える', R + 'events.py',
           '    FrameKind.RETALIATION: frozenset({FrameKind.POWER_DAMAGE}),',
           '    FrameKind.RETALIATION: frozenset({FrameKind.POWER_DAMAGE, FrameKind.RETALIATION}),',
           origin='v0.15d'),
    # M02: v0.369 で 1 つずつ列から取り出す形に変えたので、置きかえる前の文字列をその形に合わせた（同じ誤りを入れる）
    Mutant('M02', '送る効果を処理したあと列を空にしない', R + 'kernel.py',
           '    while fs.pending:\n        deferred = fs.pending.pop(0)\n        fs.fired += 1',
           '    for deferred in tuple(fs.pending):\n        fs.fired += 1',
           origin='v0.15d'),
    Mutant('M03', '自分のワザのダメージでも受けたときの効果', R + 'kernel.py',
           '        if definition.by_opponent and owner == frame.player:\n            continue',
           '        pass',
           origin='v0.15d'),
    Mutant('M04', 'かがくへんかガスを見ない', R + 'catalog.py',
           # v0.59: かがくへんかガスとまきちらせ!ベトベトガスの確認を ``stopped`` にまとめたので、同じ誤り（はたらいているかでガスを見ない）をその呼び出しに入れる
           '    return not blocked_by_status(instance, pokemon) and active_now(state, instance) and not stopped(state, instance)',
           '    return not blocked_by_status(instance, pokemon) and active_now(state, instance)',
           origin='v0.15d'),
    Mutant('M05', '持続する効果のはたらく番を見ない', R + 'catalog.py',
           '        return instance.implementation.active_turn == state.turn_number',
           '        return True',
           origin='v0.15d'),
    Mutant('M06', '同時のきぜつの原因を確かめない', R + 'kernel.py',
           '    if len(frames) < 2:\n        return',
           '    if True:\n        return',
           origin='v0.15d'),
    Mutant('M07', '先読み: コインのあとも試さない', R + 'preflight.py',
           '    elif recorder.tokens:\n        strategy, roots = "siblings", sibling_roots(tuple(recorder.tokens))',
           '    elif False:\n        strategy, roots = "siblings", sibling_roots(tuple(recorder.tokens))',
           origin='v0.15d'),
    Mutant('M08', '先読み: 実際の処理の乱数をもどさない', R + 'preflight.py',
           '    def restore(self) -> None:\n        self._state.rng = self._rng',
           '    def restore(self) -> None:\n        pass',
           origin='v0.15d'),
    Mutant('M09', '先読み: 最後のコインの逆を試さない', R + 'preflight.py',
           '    return tuple(values[:i] + (other,) for i, (value, arity) in enumerate(tokens) for other in range(arity) if other != value)',
           '    return tuple(values[:i] + (other,) for i, (value, arity) in enumerate(tokens[:-1]) for other in range(arity) if other != value)',
           origin='v0.15d'),
    # v0.39: ギガスパークの ``ChosenBenchDamages.dry_choices`` にも同じ行があるので、エナジーへんかんの行の直前の注を含めて 1 か所にする（同じ誤り）
    Mutant('M10', 'エナジーへんかんの答えを代表だけにもどす', R + 'programs.py',
           '宣言そのものを H4 で拒否してしまう\n        return all_answers(decision, minimum=1)',
           '宣言そのものを H4 で拒否してしまう\n        return [tuple(decision.options[:n]) for n in range(1, decision.max_choices + 1)]',
           origin='v0.15d'),
    Mutant('M11', '答えの順番を試さない', R + 'programs.py',
           'itertools.permutations(decision.options, count)',
           'itertools.combinations(decision.options, count)',
           origin='v0.15d'),
    Mutant('M12', '対応表の型の部分型を親の型の並びで処理する', R + 'contract.py',
           '    builder = BUILDERS.get(type(effect))\n    if builder is not None:\n        return builder(effect)',
           '    builder = builtin_builder(type(effect))\n    if builder is not None:\n        return builder(effect)',
           origin='v0.15d'),
    Mutant('M13', 'きぜつの順番を逆にする', R + 'kernel.py',
           '        for owner in (1 - current, current)',
           '        for owner in (current, 1 - current)',
           origin='v0.15d'),
    Mutant('M14', '上限の境目を 1 つずらす', R + 'preflight.py',
           '        if branches > limit:',
           '        if branches >= limit:',
           origin='v0.15d'),
    Mutant('M15', '上限を超えても受け付ける', R + 'flow.py',
           '        if type(effect) not in v013_checks.VERIFIED or coin_stadium is not None or unknown:',
           '        if False:',
           origin='v0.15d'),  # v0.57: 元の行にクチバシティジムのコインの条件が加わったので、同じ誤り（上限を超えても受け付ける）を今の行に入れる。v0.67: 知らない選択・役割の条件（unknown）も加わった
    Mutant('M16', 'ダメージを受けない状態を見ない', R + 'kernel.py',
           '    void = None if ignored is not None else first_void(res, incoming, receiver_player, receiver, held_by_receiver=defender_effects)\n    if void is not None:',
           '    void = None if ignored is not None else first_void(res, incoming, receiver_player, receiver, held_by_receiver=defender_effects)\n    if False:',
           origin='v0.15d'),  # v0.60: 元の行に「スピードスター」の引数が加わったので、同じ誤り（無効を見ない）を今の行に入れる。v0.103: 発生元の引数（incoming）が加わった。v0.423: 続行規約（だれの効果も計算しない）の条件が加わった
    Mutant('M17', '解決の記録で結果を決める', R + 'kernel.py',
           '    frames = {res.knocked_by[pokemon.pokemon_id] for _, pokemon in knocked(res) if pokemon.pokemon_id in res.knocked_by}',
           '    recorded = {e.pid: e.frame for e in res.trace.of(KnockedOutRecorded)}\n    frames = {recorded[pokemon.pokemon_id] for _, pokemon in knocked(res) if pokemon.pokemon_id in recorded}',
           origin='v0.15d'),
    Mutant('M18', '理由の文の返す量を変える', R + 'kernel.py',
           '    return retaliation_double_knockout_error(fs.frame.source_pid, fs.origin.implementation, fs.applied[target], target, res.state)',
           '    return retaliation_double_knockout_error(fs.frame.source_pid, fs.origin.implementation, fs.applied[target] + 10, target, res.state)',
           origin='v0.15d'),
    Mutant('M19', '複製でなく渡された状態を変える', 'kyuura_engine/engine.py',
           '    new = state.clone()\n    if _probes_receipts(state, command):',  # v0.62: 複製と処理のあいだに、ワザ以外で受けたことの比べを開く
           '    new = state\n    if _probes_receipts(state, command):',
           origin='v0.15d'),
    Mutant('M20', 'こんじょうの決定への答えを解決の基盤に送らない', 'kyuura_engine/engine.py',
           '    if decision.resume in resolution.RESUMES:',
           '    if decision.resume in resolution.RESUMES - {"knock_out"}:',
           origin='v0.15d'),
    Mutant('R01', '処理できない実装を効果のないワザにする', R + 'contract.py',
           '        return (Contract(effect),)\n    raise UnsupportedError(',
           '        return (Contract(effect),)\n    return ()\n    raise UnsupportedError(',
           origin='v0.16e'),
    Mutant('R02', 'v0.13 の約束の実装を先読み derived で複製の上でも処理する', R + 'flow.py',
           '    if is_contract(program):\n        # v0.13 の約束で書いた実装（v0.16b のアダプタ',
           '    if False and is_contract(program):\n        # v0.13 の約束で書いた実装（v0.16b のアダプタ',
           origin='v0.16e'),  # v0.88: ワザといっしょに使う特殊能力の拒否に同じ条件の文が加わったので、置きかえる所をあとの行までにした（同じ誤りを入れる）
    Mutant('R03', 'アダプタが別の状態を受け付ける', R + 'contract.py',
           '        if state is not self.run.state:\n            raise RuntimeError(',
           '        if False:\n            raise RuntimeError(',
           origin='v0.16e'),
    Mutant('R04', '答えのあとにもう一度出した決定で止まらない', R + 'flow.py',
           '    if run.suspended is not None:  # 答えのあとで',
           '    if False:  # 答えのあとで',
           origin='v0.16e'),
    Mutant('R05', 'アダプタの宣言の前の確認で実装の problem を聞かない', R + 'v013_checks.py',
           '    problem: UnsupportedError | None = effect.problem(state, use)',
           '    problem: UnsupportedError | None = None',
           origin='v0.16e'),
    Mutant('R06', '先読み siblings の上限で実際の処理を数えない（v0.15c にもどす）', R + 'preflight.py',
           '    limit = MAX_BRANCHES - (1 if strategy == "siblings" else 0)',
           '    limit = MAX_BRANCHES',
           origin='v0.16e'),
    Mutant('R07', 'WRONG_PHASE の段階の並びを集合の並びにもどす', 'kyuura_engine/checks.py',
           '    require_phase(state, *DECISION_PHASE_ORDER)',
           '    require_phase(state, *frozenset(DECISION_PHASE_ORDER))',
           origin='v0.16e'),
    Mutant('R08', 'AttackUse の比較に枠への入口を含める', 'kyuura_engine/effects.py',
           '    runtime: Any = field(default=None, compare=False, repr=False)',
           '    runtime: Any = field(default=None, compare=True, repr=False)',
           origin='v0.16e'),
    Mutant('R09', '補助関数 finish_damage_elements が何もしない', 'kyuura_engine/effects.py',
           '    _runtime(use, "finish_damage_elements").finish_damage_elements(state)',
           '    return None',
           origin='v0.16e'),
    Mutant('R10', 'トレーナーの決定への答えを解決の基盤に送る', 'kyuura_engine/engine.py',
           '    if decision.resume in resolution.RESUMES:',
           '    if decision.resume in resolution.RESUMES | {"trainer"}:',
           origin='v0.16e'),
    Mutant('R11', 'メガドレインが与えていないダメージでも回復する', R + 'programs.py',
           '        result = run.fs.results[self.source]\n        if result.dealt <= 0:\n            return False',
           '        result = run.fs.results[self.source]\n        if False:\n            return False',
           origin='v0.16e'),
    Mutant('R12', '同時のきぜつの印をつけない', R + 'flow.py',
           # v0.47: きぜつの処理をまとめた _knock_out_all に、同時のきぜつの印を引数で渡すようにした（同じ誤りを今のコードに入れる）
           '    _after_knockouts(res, _knock_out_all(state, gone, simultaneous=len(gone) > 1), None, candidates)',
           '    _after_knockouts(res, _knock_out_all(state, gone, simultaneous=False), None, candidates)',
           origin='v0.16e'),
    Mutant('R13', '補助関数が枠の外でも何もせずに進む', 'kyuura_engine/effects.py',
           '    if runtime is None:\n        raise RuntimeError(\n',
           '    if runtime is None and False:\n        raise RuntimeError(\n',
           origin='v0.16e'),
    Mutant('R14', 'v0.13 の止める関数の上限の型を製品のすべてに広げる', R + 'v013_checks.py',
           'VERIFIED: frozenset[type] = frozenset({',
           'VERIFIED: frozenset[type] = frozenset({E.AttackEffect, ',
           origin='v0.16e'),
    Mutant('S01', 'ねむりでない状態でも発動する', R + 'catalog.py',
           '    return bool(names & instance.definition.disabled_by) or not instance.definition.requires <= names',
           '    return bool(names & instance.definition.disabled_by)',
           origin='v0.17d'),
    Mutant('S02', 'ねむり状態で発動しない（通常の特殊状態の抑止をそのまま当てはめる）', R + 'catalog.py',
           '    frozenset(), "on_damage", True, "damage_source", "power_damage_to_damage_source", frozenset({DamageClass.ATTACK}), True,\n    requires=frozenset({"sleep"}),',
           '    BLOCKING_CONDITIONS, "on_damage", True, "damage_source", "power_damage_to_damage_source", frozenset({DamageClass.ATTACK}), True,\n    requires=frozenset({"sleep"}),',
           origin='v0.17d'),
    Mutant('S03', 'かがくへんかガスを無視する', R + 'catalog.py',
           '    frozenset(), "on_damage", True, "damage_source", "power_damage_to_damage_source", frozenset({DamageClass.ATTACK}), True,\n    requires=frozenset({"sleep"}),',
           '    frozenset(), "on_damage", False, "damage_source", "power_damage_to_damage_source", frozenset({DamageClass.ATTACK}), True,\n    requires=frozenset({"sleep"}),',
           origin='v0.17d'),
    # S04・S07: v0.65 で［ベンチガード］でかわりに受けた分を除いた量（final）で判定するようにしたので、置きかえる前の文字列をその変数に合わせた（同じ誤りを入れる）
    Mutant('S04', 'ダメージを受けていないのに発動する', R + 'kernel.py',
           '    if final > 0:\n        res.trace.record(WindowOpened(Window.DAMAGE_RECEIVING, frame.id))',
           '    if final >= 0:\n        res.trace.record(WindowOpened(Window.DAMAGE_RECEIVING, frame.id))',
           origin='v0.17d'),
    Mutant('S05', 'きぜつした場合に効果を消してしまう', R + 'kernel.py',
           '    if attacker.damage >= hp:\n        state.add_event("counterattack_skipped"',
           '    holder = state.find_pokemon(instance.pokemon_id)[1]\n    if attacker.damage >= hp or holder.damage >= hp_of(state, holder):\n        state.add_event("counterattack_skipped"',
           origin='v0.17d'),
    # S06: v0.87 で［ショックボム］も同じ形で枠を開く（字下げの深い行）ので、行の始めから一致させて、はんげき・わるいねぞうの行に絞った（同じ誤りを入れる）
    Mutant('S06', '不正なダメージ分類（特殊能力のダメージをワザの分類の枠で処理する）', R + 'kernel.py',
           '\n    child = res.open_frame(FrameKind.POWER_DAMAGE, parent=fs.frame.id, player=instance.owner, source_pid=instance.pokemon_id,',
           '\n    child = res.open_frame(FrameKind.RETALIATION, parent=fs.frame.id, player=instance.owner, source_pid=instance.pokemon_id,',
           origin='v0.17d'),
    # S07: v0.56 でダメージをのせたあとにキョウのどくの処理を加えたので、置きかえる前の文字列を送る効果を加える行の直後に絞った（同じ誤りを入れる）
    Mutant('S07', '処理窓を誤る（受けた直後に処理する）', R + 'kernel.py',
           '    fs.pending.extend(deferred)\n    if target == OPPONENT_ACTIVE and final > 0:\n',
           '    fs.pending.extend(deferred)\n    fire_pending(res, fs)\n    if target == OPPONENT_ACTIVE and final > 0:\n',
           origin='v0.17d'),
    # S08: v0.368 で同じ行を fire_ordered（持ち主が順番を選ぶ処理）にも置いたので、置きかえる前の文字列を fire_pending の側の 1 か所に絞った（同じ誤りを入れる）
    Mutant('S08', '同じ効果を二重に発動する', R + 'kernel.py',
           '        ACTIONS[deferred.instance.definition.action](res, fs, deferred)\n\n\ndef deferred_order_lookup(',
           '        ACTIONS[deferred.instance.definition.action](res, fs, deferred)\n        ACTIONS[deferred.instance.definition.action](res, fs, deferred)\n\n\ndef deferred_order_lookup(',
           origin='v0.17d'),
    # S09: v0.36 でくもがくれガスにも同じ確かめを置いたので、置きかえる前の文字列を Status の 1 か所に絞った（同じ誤りを入れる）。v0.46 で、対象が［めんえき］で
    # 特殊状態にならないときの条件を加えたので、置きかえる前の文字列をその条件に合わせた（同じ誤りを入れる）。v0.274 で、止める行を effect_after_no_damage の呼び出しに
    # まとめたので、置きかえる前の文字列をその呼び出しに合わせた（同じ誤りを入れる）
    Mutant('S09', '未解決を勝手に解決する（Z23: ダメージを与えなくても自分をねむりにする）', R + 'programs.py',
           '            if result.dealt <= 0 and not (immune and self.local_coin is None):\n'
           '                effect_after_no_damage(run, result, self.condition)',
           '            if False:\n                effect_after_no_damage(run, result, self.condition)',
           origin='v0.17d'),
    Mutant('S10', '未解決を勝手に解決する（Z9: 弱点・抵抗力を計算しないで進む）', R + 'kernel.py',
           '    if not instance.implementation.ignores_weakness_resistance:',
           '    if False:',
           origin='v0.17d'),
    Mutant('S12', '比べる方法 legacy で VERIFIED にない型も v0.13 の止める関数で確かめる', R + 'flow.py',
           '    if ctx.preflight == "legacy" and type(effect) in v013_checks.VERIFIED and coin_stadium is None and not unknown:',
           '    if ctx.preflight == "legacy" and coin_stadium is None and not unknown:',
           origin='v0.17d'),  # v0.57: 元の行にクチバシティジムのコインの条件が加わったので、同じ誤り（VERIFIED の条件を落とす）を今の行に入れる。v0.67: unknown の条件も加わった
    Mutant('S11', '未解決を勝手に解決する（C18: わるいねぞうのそろってのきぜつを止めない）', R + 'kernel.py',
           '    if len(frames) < 2:\n        return\n    involved =',
           '    if len(frames) < 2 or any(f.origin is not None and f.origin.definition.name == "restless_sleep" for f in res.frames.values()):\n        return\n    involved =',
           origin='v0.17d'),

    # ---- v0.18e（研究との対応・Z23 の場合分け・窓の途中の決定の前提・ナツメのヤドン）
    Mutant('V01', 'Z23 の理由の文で場合を取り違える（要素が無効と最終ダメージが 0）', 'kyuura_engine/effects.py',
           '    why = ("「ダメージを受けない」状態で無効" if result.prevented else "「とうめい」で受けなかった" if result.evaded\n'
           '           else "「かげぶんしん」のコインが「うら」で受けなかった" if result.dodged\n'
           '           else "うらのカードをおもてにしたら「たねポケモン」でなくトラッシュし、対象がいない（Z23-d）" if result.lost else "最終ダメージが 0")',
           '    why = ("最終ダメージが 0" if result.prevented else "「とうめい」で受けなかった" if result.evaded\n'
           '           else "「かげぶんしん」のコインが「うら」で受けなかった" if result.dodged\n'
           '           else "うらのカードをおもてにしたら「たねポケモン」でなくトラッシュし、対象がいない（Z23-d）" if result.lost else "「ダメージを受けない」状態で無効")',
           origin='v0.18e'),  # v0.60: 元の行に「かげぶんしん」の場合を加えて 2 行にしたので、同じ誤り（無効と最終ダメージ 0 を取り違える）を今の 2 行に入れる。v0.67: うらのカードの場合（Z23-d）の行を加えて 3 行にした
    Mutant('V02', '送る効果が残っていてもワザの途中の決定を出す（窓の途中で黙って止まる）', R + 'programs.py',
           '        if self.fs.pending and not carry:\n            raise RuntimeError("決定の前に送る効果が残っている',
           '        if False:\n            raise RuntimeError("決定の前に送る効果が残っている',
           origin='v0.18e'),
    Mutant('V03', '研究の対応表から停止コードを 1 つ落とす（Z23 の停止コードの名前を誤る）', 'kyuura_engine/data/research_links.json',
           '"UNRESOLVED_EFFECT_AFTER_NO_DAMAGE": {',
           '"UNRESOLVED_EFFECT_AFTER_NO_DAMAGES": {',
           origin='v0.18e'),
    Mutant('V04', '「ダメージを与えた後」の効果の前にワザのコインを置く（Z23-d が起こりうる形にする）', R + 'programs.py',
           '    E.DamageAndSelfSleep: lambda e: (Damage(OPP, Printed()), Status(SLEEP, target=SELF, after_damage="damage")),',
           '    E.DamageAndSelfSleep: lambda e: (Coin("coin"), Damage(OPP, Printed(), gate=("coin", HEADS)), Status(SLEEP, target=SELF, after_damage="damage")),',
           origin='v0.18e'),
)

# 変異ごとの証人のテスト（元のコードで通り、変異で失敗する）。v0.18e の全体の実行の結果から選んだ（docs/verification-reproducibility-v0.18e.md 3 章）
WITNESSES: dict[str, tuple[str, ...]] = {
    'M01': ('tests.test_kernel_integration_v0_15.MessageTest.test_refused_chain_names_the_assumption', 'tests.test_shell_attack_v0_13.RemovalAndChainTest.test_chain_is_refused_even_in_a_broken_state',),
    'M02': ('tests.test_contract_adapter_v0_16.WindowTest.test_effects_before_the_deferred_window_are_refused', 'tests.test_counterattack_v0_10.AtomicityTest.test_internal_error_after_the_counter',),
    'M03': ('tests.test_counterattack_v0_10.SourceTest.test_own_attack_does_not_trigger', 'tests.test_guts_v0_11.SourceTest.test_own_attack_self_damage_does_not_offer',),
    'M04': ('tests.test_counterattack_v0_10.CoinIndependenceTest.test_acceptance_does_not_depend_on_the_coins', 'tests.test_counterattack_v0_10.GasTest.test_either_players_muk_suppresses',),
    'M05': ('tests.test_harden_v0_4b.RemovalTest.test_knock_out_by_self_damage_and_confusion', 'tests.test_event_kernel_v0_14.SharedFilterTest.test_persistent_effect_works_only_on_its_turn',),
    'M06': ('tests.test_counterattack_v0_10.CoinIndependenceTest.test_acceptance_does_not_depend_on_the_coins', 'tests.test_counterattack_v0_10.InvariantTest.test_double_knock_out_guard_after_the_preflight',),
    'M07': ('tests.test_counterattack_v0_10.CoinIndependenceTest.test_acceptance_does_not_depend_on_the_coins', 'tests.test_counterattack_v0_10.KnockOutTest.test_unresolved_regardless_of_the_coins',),
    'M08': ('tests.test_alakazam_line_v0_7.KadabraRecoverTest.test_pending_decision_survives_copies', 'tests.test_counterattack_v0_10.SaveRestoreTest.test_restored_decision_resumes_after_the_counter',),
    'M09': ('tests.test_counterattack_v0_10.CoinIndependenceTest.test_acceptance_does_not_depend_on_the_coins', 'tests.test_counterattack_v0_10.KnockOutTest.test_unresolved_regardless_of_the_coins',),
    'M10': ('tests.test_preflight_consolidation_v0_16c.ProductBoundTest.test_recover_energy_on_a_legal_board_stays_below_the_limit', 'tests.test_preflight_consolidation_v0_16c.ProductBoundTest.test_recover_energy_reaches_the_limit_only_on_an_impossible_board',),
    'M11': ('tests.test_preflight_consolidation_v0_16c.BranchLimitBoundaryTest.test_derived_and_derived_full_agree_at_every_count', 'tests.test_preflight_consolidation_v0_16c.ProductBoundTest.test_recover_energy_on_a_legal_board_stays_below_the_limit',),
    'M12': ('tests.test_contract_adapter_v0_16.BuiltinTest.test_subclass_without_resolve_uses_the_parent_program', 'tests.test_contract_adapter_v0_16.SelectionTest.test_which_implementations_use_the_adapter',),
    'M13': ('tests.test_guts_v0_11.KnockOutAndPrizeTest.test_attacker_is_also_knocked_out', 'tests.test_simultaneous_ko.BothKnockedOutTest.test_full_sequence',),
    'M14': ('tests.test_preflight_consolidation_v0_16c.BranchLimitBoundaryTest.test_derived_and_derived_full_agree_at_every_count', 'tests.test_preflight_consolidation_v0_16c.BranchLimitBoundaryTest.test_v0_15c_off_by_one_is_fixed',),
    'M15': ('tests.test_preflight_consolidation_v0_16c.BranchLimitBoundaryTest.test_derived_and_derived_full_agree_at_every_count', 'tests.test_preflight_consolidation_v0_16c.BranchLimitBoundaryTest.test_v0_15c_off_by_one_is_fixed',),
    'M16': ('tests.test_counterattack_v0_10.DirectTest.test_damage_not_received_does_not_trigger', 'tests.test_damage_drain_v0_4d.DamageResultTest.test_prevented_is_not_calculated',),
    'M17': ('tests.test_kernel_invariants_v0_15.KernelInvariantGameTest.test_invariants_in_natural_games',),
    'M18': ('tests.test_kernel_integration_v0_15.MessageTest.test_stop_messages_are_the_same_on_both_routes', 'tests.test_preflight_v0_15c.EquivalenceTest.test_derived_matches_derived_full_and_the_v0_13_route',),
    'M19': ('tests.test_pokemon_powers_v0_5.AtomicityTest.test_apply_command_does_not_change_the_given_state', 'tests.test_counterattack_v0_10.AtomicityTest.test_accepted_command_does_not_change_the_input',),
    'M20': ('tests.test_guts_v0_11.ConditionAndGasTest.test_poisoned_can_use', 'tests.test_guts_v0_11.DecisionTest.test_answering_is_deterministic',),
    'R01': ('tests.test_contract_adapter_v0_16.SelectionTest.test_unprocessable_implementation_is_refused_before_anything', 'tests.test_contract_adapter_v0_16.SelectionTest.test_which_implementations_use_the_adapter',),
    'R02': ('tests.test_contract_adapter_v0_16.DecisionTest.test_two_step_decisions_with_save_and_restore', 'tests.test_contract_adapter_v0_16.PreflightTest.test_problem_stops_before_the_declaration',),
    'R03': ('tests.test_contract_adapter_v0_16.WindowTest.test_a_different_state_is_refused',),
    'R04': ('tests.test_contract_adapter_v0_16.DecisionTest.test_two_step_decisions_with_save_and_restore', 'tests.test_decision_integrity_v0_4e.DecisionCopyTest.test_copies_at_every_decision',),
    'R05': ('tests.test_contract_adapter_v0_16.PreflightTest.test_problem_stops_before_the_declaration', 'tests.test_contract_adapter_v0_16.PreflightTest.test_resolve_once_and_contract_checks_whatever_the_preflight_mode',),
    'R06': ('tests.test_preflight_consolidation_v0_16c.BranchLimitBoundaryTest.test_derived_and_derived_full_agree_at_every_count', 'tests.test_preflight_consolidation_v0_16c.BranchLimitBoundaryTest.test_v0_15c_off_by_one_is_fixed',),
    'R07': ('tests.test_wrong_phase_message_v0_16d.WrongPhaseMessageTest.test_message_uses_the_phase_definition_order',),
    'R08': ('tests.test_counterattack_v0_10.DirectTest.test_memo_is_not_state', 'tests.test_transparency_v0_9.DirectReceptionTest.test_attack_use_memo_is_not_state',),
    'R09': ('tests.test_contract_adapter_v0_16.OutsideFrameTest.test_helpers_need_the_kernel_frame', 'tests.test_contract_adapter_v0_16.WindowTest.test_effects_before_the_deferred_window_are_refused',),
    'R10': ('tests.test_chemical_gas_v0_8.TransitionTest.test_switch_and_retreat_bring_the_gas_back', 'tests.test_damage_drain_v0_4d.MegaDrainTest.test_dealt_damage_table',),
    'R11': ('tests.test_damage_drain_v0_4d.MegaDrainTest.test_no_damage_dealt_no_heal', 'tests.test_damage_drain_v0_4d.MegaDrainTest.test_prevented_damage_no_heal',),
    'R12': ('tests.test_counterattack_v0_10.OrderTest.test_attacker_already_knocked_out_by_its_own_damage', 'tests.test_guts_v0_11.KnockOutAndPrizeTest.test_attacker_is_also_knocked_out',),
    'R13': ('tests.test_contract_adapter_v0_16.OutsideFrameTest.test_helpers_need_the_kernel_frame',),
    'R14': ('tests.test_preflight_v0_15c.LimitTest.test_verified_implementations_are_the_v0_13_ones',),
    'S01': ('tests.test_rocket_snorlax_v0_17b.RegistrationTest.test_catalog_and_implementation_agree', 'tests.test_rocket_snorlax_v0_17b.RestlessSleepTest.test_double_knock_out_stops_before_the_attack',),
    'S02': ('tests.test_rocket_snorlax_v0_17b.RegistrationTest.test_card_and_registration', 'tests.test_rocket_snorlax_v0_17b.RegistrationTest.test_catalog_and_implementation_agree',),
    'S03': ('tests.test_rocket_snorlax_v0_17b.RestlessSleepTest.test_chemical_gas',),
    'S04': ('tests.test_rocket_snorlax_v0_17b.RestlessSleepTest.test_zero_or_prevented_damage_does_not_trigger',),
    'S05': ('tests.test_rocket_snorlax_v0_17b.RestlessSleepTest.test_double_knock_out_stops_before_the_attack', 'tests.test_rocket_snorlax_v0_17b.RestlessSleepTest.test_knocked_out_snorlax_still_returns',),
    'S06': ('tests.test_rocket_snorlax_v0_17b.RestlessSleepTest.test_double_knock_out_stops_before_the_attack', 'tests.test_rocket_snorlax_v0_17b.TumbleTest.test_counterattack_comes_before_self_sleep',),
    'S07': ('tests.test_rocket_snorlax_v0_17b.RestlessSleepTest.test_attacker_already_knocked_out_by_its_own_damage', 'tests.test_contract_adapter_v0_16.WindowTest.test_effects_before_the_deferred_window_are_refused',),
    'S08': ('tests.test_rocket_snorlax_v0_17b.RestlessSleepTest.test_asleep_snorlax_returns_20', 'tests.test_rocket_snorlax_v0_17b.RestlessSleepTest.test_attacker_already_knocked_out_by_its_own_damage',),
    'S09': ('tests.test_rocket_snorlax_v0_17b.TumbleTest.test_no_damage_stops_before_the_attack', 'tests.test_rocket_snorlax_v0_17b.TumbleTest.test_no_damage_stops_in_every_preflight_mode',),
    'S10': ('tests.test_rocket_snorlax_v0_17b.RestlessSleepTest.test_weakness_resistance_guard',),
    'S12': ('tests.test_rocket_snorlax_v0_17b.TumbleTest.test_no_damage_stops_in_every_preflight_mode',),
    'S11': ('tests.test_rocket_snorlax_v0_17b.RestlessSleepTest.test_double_knock_out_stops_before_the_attack',),
    'V01': ('tests.test_unresolved_research_v0_18b.EffectAfterNoDamageSubcaseTest.test_z23_a_prevented_element', 'tests.test_unresolved_research_v0_18b.EffectAfterNoDamageSubcaseTest.test_z23_b_zero_by_defender',),
    'V02': ('tests.test_mid_window_decisions_v0_18d.DesignAssumptionTest.test_suspend_refuses_pending_effects', 'tests.test_counterattack_v0_10.DirectTest.test_effects_and_decisions_need_the_counter_first',),
    'V03': ('tests.test_research_links_v0_18e.ResearchLinksTest.test_every_question_is_linked_to_its_rulings', 'tests.test_research_links_v0_18e.ResearchLinksTest.test_every_stop_code_is_linked',),
    'V04': ('tests.test_unresolved_research_v0_18b.TargetGoneIsUnreachableTest.test_after_damage_effects_follow_an_unconditional_first_damage_element',),
}
