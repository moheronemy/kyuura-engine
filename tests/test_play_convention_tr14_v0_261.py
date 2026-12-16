"""v0.261（docs/play-convention-tr14-v0.261.md）: ワザの効果でバトル場のポケモンを山札・手札にもどし、同じワザで HP 以上になったポケモンがいる場面（RD9）のプレイ用の続行規約
PC-LEAVE-KNOCKOUT-ORDER@1（開発用の集合 CS-KYUURA-PLAY-TR14@1）。

利用者の決定（2026-12-16。決定用の一覧 docs/play-stop-decision-sheet-v0.254.md の D2 の案 A: きぜつの処理（サイド・勝ち負け）を先に行い、対戦が続くなら次の番のプレイヤーから
空いたバトル場に出す）。明示的に選んだ TR14 の集合だけで有効。プレイ用の取り決めで、史実の裁定の確定ではない（RD9 の停止コードは厳密側・既存の集合で active のまま）。

確かめの種類を分ける（どれも構築盤面。規約集合は操作の前に置く）:

- 登録（集合・照合値・既存の集合が同じ・照会）
- 厳密側（既定の集合と TR13）は今のまま、宣言の前に止まる（状態・ログ・乱数は変わらない）
- TR14: もどす → きぜつの処理 → サイド → 勝ち負け → 次の番のプレイヤーからバトル場に出す。控えがいないときの勝ち負け
- もどさない結果（コイン）・HP 以上のポケモンがいない場面は、既定の集合と同じログ
- 記録は全員に同じに見える。ログの監査（改ざんの検出）・保存と復元・対戦の入口
"""

from __future__ import annotations

import inspect
import json
import pathlib
import types
import unittest

from kyuura_engine import UseAttack
from kyuura_engine import adapter as A
from kyuura_engine import conventions as C
from kyuura_engine import diagnostics as D
from kyuura_engine import snapshot as S
from kyuura_engine.errors import UnsupportedError
from kyuura_engine.observation import visible_log
from kyuura_engine.resolution import PREFLIGHT_MODES
from kyuura_engine.resolution import programs as P
from tests import helpers as H
from tests import test_play_convention_tr11_v0_258 as T11
from tests import test_play_convention_tr13_v0_260 as T13
from tests import test_sand_attack_retreat_lock_v0_36 as V36
from tests.helpers import build_test_state, with_coin_results
from tests.log_audit import s2a_problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR14, TR13 = ("CS-KYUURA-PLAY-TR14", 1), ("CS-KYUURA-PLAY-TR13", 1)
CONV_ID = "PC-LEAVE-KNOCKOUT-ORDER"
RD9 = "UNRESOLVED_RETURN_IN_PLAY_TO_DECK_KNOCKOUT"
STRICT_SETS = (C.DEFAULT_SET, TR13)
EXISTING_SET_DIGESTS = {**T13.EXISTING_SET_DIGESTS, TR13: "sha256:b9fbf3008bc30e000d035035265daf678ab266f6f363669f2775da519c43982d"}
under, snap, audited, answer, new_kinds, apply_kernel = T11.under, T11.snap, T11.audited, T11.answer, T11.new_kinds, T11.apply_kernel
HD, TL = V36.H, V36.T
W, F, P_, G, R = H.WATER, H.FIGHTING, H.PSYCHIC, H.GRASS, H.FIRE
# 規約を当てる要素の型（バトル場のポケモンを山札・手札にもどす）と、当てない型
ELEMENTS = ("BubbleJump", "ReturnAttackerToHand", "ReturnBothActivesToDeck", "ReturnOpponentToDeck", "ReturnOpponentToHand", "ReturnSelfToDeck")
EXCLUDED = ("ReturnOwnBenchToDeck",)


def m(card, energy=(), **extra):
    return {"card": card, "energy": list(energy), **extra}


def table(active, opponent, bench=(H.RATTATA,), opponent_bench=(H.RATTATA,), prizes=3):
    me = {"active": active, "bench": list(bench), "deck": [G] * 10, "prizes": prizes}
    them = {"active": opponent, "bench": list(opponent_bench), "deck": [F] * 10, "prizes": 3}
    return build_test_state([me, them], turn_number=7)


def koffing(**kw):
    """キョウのドガースの「くもがくれガス」（30 ダメージのあと、コインが「おもて」なら自分を山札にもどす）で、相手の対戦ポケモンが HP 以上になる。"""
    return table(m("PMCG6-015", (G, G)), m(H.HITMONCHAN, (F, F), damage=50), **kw)


MACHAMP = m(H.MACHAMP, (F,), evolved_from=[H.MACHOP, H.MACHOKE], evolved_turn=6)
# 名前: (盤面, ワザの位置, コイン, もどすポケモンの持ち主, もどす記録, HP 以上になるポケモンの持ち主)
CASES = {
    "self_to_deck_on_heads": (koffing, 1, (HD,), 0, "return_in_play_to_deck", 1),
    "self_to_deck_on_tails": (lambda: table(m("PMCG6-035", (R,) * 5), m(H.HITMONCHAN, (F, F))), 0, (TL,), 0, "return_in_play_to_deck", 1),
    "self_to_hand_on_heads": (lambda: table(m("PMCG5-027", (W,)), m(H.RATTATA, damage=20)), 0, (HD,), 0, "return_in_play_to_hand", 1),
    "self_and_energy_to_hand": (lambda: table(m("GD6-005", (P_, P_)), m(H.HITMONCHAN, (F, F), damage=60)), 1, (), 0, "return_in_play_to_hand", 1),
    "bubble_jump": (lambda: table(m(H.LIGHT_AZUMARILL, (W, H.DOUBLE_COLORLESS_ENERGY), evolved_from=H.MARILL_NEO1), m(H.RATTATA)), 1, (HD,), 0, "return_in_play_to_hand", 1),
    # ハリケーン: はんげきでワザを使ったポケモンが HP 以上になり、相手の対戦ポケモンを手札にもどす
    "opponent_to_hand": (lambda: table(m(H.PIDGEOT, (G, G, G), evolved_from=[H.PIDGEY, H.PIDGEOTTO], damage=70), MACHAMP), 1, (), 1, "return_in_play_to_hand", 0),
    # やみのこえ: はんげきでワザを使ったポケモンが HP 以上になり、コイン 2 枚が「おもて」で相手の対戦ポケモンを山札にもどす
    "opponent_to_deck": (lambda: table(m(H.SABRINAS_GENGAR, (P_, P_, P_), evolved_from=[H.SABRINAS_GASTLY, H.SABRINAS_HAUNTER], damage=70), MACHAMP), 1, (HD, HD), 1,
                         "return_in_play_to_deck", 0),
}


def attack(state, index, coins=()):
    return apply_kernel(with_coin_results(state, *coins) if coins else state, UseAttack(0, index))


def run_to_end(test, state, index, coins):
    """ワザを使い、決定に最初の選べるもので答えて進める。出来事の種類の並び（決定は ``<種類:プレイヤー>``）と終わりの状態。"""
    done = attack(state, index, coins)
    seq = new_kinds(state, done)
    for _ in range(12):
        if done.decision is None:
            break
        audited(test, done)
        d = done.decision
        seq.append(f"<{d.kind}:{d.player}>")
        before = done
        done = answer(done, d.options[:max(1, d.min_choices)])
        seq += new_kinds(before, done)
    audited(test, done)
    return seq, done


def record_of(done):
    (record,) = [e for e in done.log if e["kind"] == "convention_applied"]
    return record


class RegistrationTest(unittest.TestCase):
    def test_tr14_set_members_and_digests(self):
        spec = C.SETS[TR14]
        self.assertEqual((spec.usage, spec.completeness), (C.USAGE_DEVELOPMENT, C.COMPLETENESS_HALTS))
        tr13 = C.SETS[TR13]
        self.assertEqual(len(tr13.members), 32)
        self.assertEqual(spec.members, tr13.members + ((CONV_ID, 1),))  # TR13@1 の 32 規約と、新しい 1 規約
        self.assertEqual(C.validate(spec), [])
        identity = C.identity_of(spec)
        self.assertEqual(identity.digest, C.PINNED_SET_DIGESTS[TR14])
        for member, version, digest in identity.members:
            self.assertEqual(digest, C.PINNED_CONVENTION_DIGESTS[(member, version)], member)
            self.assertEqual(digest, C.convention_digest(C.CONVENTIONS[(member, version)]), member)
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((convention.layer, convention.approval), (C.LAYER_CONTINUATION, C.APPROVAL_USER_AGREED))
        self.assertEqual(convention.scenes, (RD9,))
        self.assertEqual(convention.content["record"], ["player", "source", "target_owner", "pokemon_id", "pokemon_ids"])
        self.assertIn("2026-12-16", convention.content["adoption"])
        self.assertIn((CONV_ID, 1), C.DEFAULT_REGISTRY.implemented_continuations)
        self.assertEqual([key for key, c in C.CONVENTIONS.items() if RD9 in c.scenes], [(CONV_ID, 1)])

    def test_existing_sets_and_default_are_unchanged(self):
        for key, digest in EXISTING_SET_DIGESTS.items():
            with self.subTest(key=key):
                self.assertEqual(C.PINNED_SET_DIGESTS[key], digest)
                self.assertEqual(C.identity_of(C.SETS[key], for_new_game=False).digest, digest)
                self.assertNotIn((CONV_ID, 1), C.SETS[key].members)
        self.assertEqual(C.DEFAULT_SET, ("CS-KYUURA-CURRENT", 1))

    def test_lookup_only_in_tr14(self):
        for key in STRICT_SETS + ((C.S2A_SET_ID, 1),):
            self.assertIsNone(C.continuation_for(under(koffing(), key), RD9), key)
        found = C.continuation_for(under(koffing(), TR14), RD9)
        self.assertEqual((found.convention, found.scene, found.code), ((CONV_ID, 1), RD9, RD9))

    def test_elements_that_use_the_lookup(self):
        """規約の照会を使う要素の型（バトル場のポケモンをもどす 6 つ）。控えポケモンを山札にもどす要素は使わない（今までどおり問いにする）。"""
        users = sorted(name for name, cls in vars(P).items()
                       if inspect.isclass(cls) and cls.__module__ == P.__name__ and "leave_knockout_lookup(" in inspect.getsource(cls))
        self.assertEqual(users, sorted(ELEMENTS))
        for name in EXCLUDED:
            self.assertIn('question("return_in_play_to_deck_with_knockout"', inspect.getsource(getattr(P, name)))

    def test_attack_that_promotes_inside_the_attack_still_stops(self):
        """ワザの途中でかわりの対戦ポケモンを出す要素のあるワザは、TR14 でも問いにする（出す時点がワザの説明で決まる別の場面）。"""
        state = under(koffing(), TR14)
        asked = []

        def question(key, detail):
            asked.append(key)
            return KeyError(key)

        res = types.SimpleNamespace(question=question)
        with self.assertRaises(KeyError):
            P.leave_knockout_lookup(types.SimpleNamespace(state=state, res=res, program=(P.ReturnSelfToDeck(), P.PromoteFromBench())), [], "")
        self.assertEqual(asked, ["return_in_play_to_deck_with_knockout"])
        found = P.leave_knockout_lookup(types.SimpleNamespace(state=state, res=res, program=(P.ReturnSelfToDeck(),)), [], "")
        self.assertEqual(found.convention, (CONV_ID, 1))

    def test_engine_does_not_branch_on_the_convention_name(self):
        for path in (ROOT / "kyuura_engine").rglob("*.py"):
            if path.name != "conventions.py":
                self.assertNotIn(f'"{CONV_ID}"', path.read_text(encoding="utf-8"), path.name)


class StrictTest(unittest.TestCase):
    def test_declaration_still_stops(self):
        for key in STRICT_SETS:
            for name, (build, index, _, _, _, _) in CASES.items():
                with self.subTest(key=key, case=name):
                    state = under(build(), key)
                    before = snap(state)
                    for mode in PREFLIGHT_MODES:
                        with self.assertRaises(UnsupportedError) as raised:
                            apply_kernel(state, UseAttack(0, index), preflight=mode)
                        self.assertEqual(raised.exception.code, RD9)
                    self.assertEqual(snap(state), before)


class ContinueTest(unittest.TestCase):
    def test_knockout_then_prize_then_promotion_from_the_next_player(self):
        for name, (build, index, coins, owner, returned, knocked_owner) in CASES.items():
            with self.subTest(case=name):
                state = under(build(), TR14)
                target = state.players[owner].active
                knocked = state.players[knocked_owner].active
                seq, done = run_to_end(self, state, index, coins)
                record = record_of(done)
                self.assertEqual((record["convention"], record["version"], record["scene"], record["code"]), (CONV_ID, 1, RD9, RD9))
                self.assertEqual((record["player"], record["target_owner"], record["pokemon_id"], tuple(record["pokemon_ids"])),
                                 (0, owner, target.pokemon_id, (knocked.pokemon_id,)))
                self.assertEqual(record["source"], f"{state.cards[state.players[0].active.card].card_id}#{index}")
                i = seq.index("convention_applied")
                # もどす → きぜつの処理 → サイド → 次の番のプレイヤー（1）→ 番のプレイヤー（0）の順にバトル場に出す → 番の終わり
                tail = [k for k in seq[i:] if k != "shuffle"]
                self.assertEqual(tail[:3], ["convention_applied", returned, "knock_out"])
                taker = 1 - knocked_owner
                self.assertEqual(tail[3:11], [f"<take_prize:{taker}>", "take_prize", "<promote_active:1>", "promote_active", "<promote_active:0>", "promote_active",
                                              "turn_end", "pokemon_check"])
                self.assertIsNone(done.result)
                self.assertEqual((done.current_player, done.turn_number), (1, 8))
                self.assertEqual(len(done.players[taker].prizes), 2)
                for player in (0, 1):
                    self.assertIsNotNone(done.players[player].active)
                # もどしたポケモンのカードは、持ち主の山札か手札にある（トラッシュではない）
                zone = done.players[owner].deck if returned.endswith("deck") else done.players[owner].hand
                self.assertIn(target.card, zone)
                self.assertNotIn(target.card, done.players[owner].discard)
                self.assertIn(knocked.card, done.players[knocked_owner].discard)

    def outcome(self, **kw):
        state = under(koffing(**kw), TR14)
        seq, done = run_to_end(self, state, 1, (HD,))
        self.assertIn("take_prize", seq)  # 勝ち負けの判定は、サイドを取ったあと
        self.assertNotIn("promote_active", seq)
        return done.result

    def test_win_and_loss_are_judged_after_the_prize(self):
        """控えがいないプレイヤーは、きぜつの処理とサイドのあとの判定で、バトル場に出せないので負ける（p.311 の表。満たした条件の数を比べる）。"""
        lost = self.outcome(bench=())
        self.assertEqual((lost.outcome, lost.winner), ("win", 1))
        won = self.outcome(opponent_bench=())
        self.assertEqual((won.outcome, won.winner), ("win", 0))
        both = self.outcome(bench=(), opponent_bench=())  # どちらも相手がバトル場に出せない（条件の数が同じ）
        self.assertIsNone(both.winner)
        last_prize = self.outcome(bench=(), prizes=1)  # サイドを取り終える（0）と、相手がバトル場に出せない（1）
        self.assertIsNone(last_prize.winner)
        more = self.outcome(bench=(), opponent_bench=(), prizes=1)  # 0 は 2 つ、1 は 1 つ
        self.assertEqual((more.outcome, more.winner), ("win", 0))

    def test_not_returning_is_the_same_as_the_default_set(self):
        """もどさない結果（コインが「うら」）・HP 以上のポケモンがいない場面は、TR14 でも既定の集合と同じログ（規約の記録はない）。"""
        boards = ((lambda: table(m("PMCG6-015", (G, G)), m(H.HITMONCHAN, (F, F))), 1, (HD,)),
                  (lambda: table(m("PMCG5-027", (W,)), m(H.RATTATA)), 0, (HD,)),
                  (lambda: table(m("GD6-005", (P_, P_)), m(H.HITMONCHAN, (F, F))), 1, ()))
        for build, index, coins in boards:
            with self.subTest(index=index):
                logs = []
                for key in (TR14, C.DEFAULT_SET):
                    seq, done = run_to_end(self, under(build(), key), index, coins)
                    self.assertNotIn("convention_applied", seq)
                    logs.append([dict(e) for e in done.log])
                self.assertEqual(logs[0], logs[1])
        state = under(koffing(), TR14)
        seq, done = run_to_end(self, state, 1, (TL,))  # 「うら」: もどさない。相手はきぜつする
        self.assertNotIn("convention_applied", seq)
        self.assertNotIn("return_in_play_to_deck", seq)
        self.assertIn("knock_out", seq)

    def test_bubble_jump_records_when_it_returns(self):
        """バブルジャンプ: 控えを選ぶ決定の前には記録を書かない。つけ替えて手札にもどす直前に書く。"""
        build, index, coins = CASES["bubble_jump"][:3]
        state = under(build(), TR14)
        waiting = attack(state, index, coins)
        self.assertEqual(waiting.decision.kind, "select_pokemon")
        self.assertNotIn("convention_applied", new_kinds(state, waiting))
        done = answer(waiting, waiting.decision.options[:1])
        kinds = new_kinds(waiting, done)
        self.assertEqual(kinds[kinds.index("convention_applied") + 1], "return_in_play_to_hand")


class ApiTest(unittest.TestCase):
    def test_hosted_game_accepts_only_in_tr14(self):
        state = with_coin_results(under(koffing(), TR14), HD)
        game = A.HostedGame(state.clone())
        self.assertEqual(game.submit(UseAttack(0, 1), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), snap(apply_kernel(state, UseAttack(0, 1))))
        strict = with_coin_results(under(koffing(), C.DEFAULT_SET), HD)
        game = A.HostedGame(strict.clone())
        before = snap(game.state)
        self.assertNotEqual(game.submit(UseAttack(0, 1), submitter=0).outcome, D.ACCEPTED)
        self.assertEqual(snap(game.state), before)

    def test_restore_keeps_the_set_and_the_result(self):
        for name in ("self_to_deck_on_heads", "bubble_jump"):
            with self.subTest(case=name):
                build, index, coins = CASES[name][:3]
                asked = attack(under(build(), TR14), index, coins)
                pick = asked.decision.options[:1]
                report = S.restore_snapshot(S.dumps_snapshot(S.save_snapshot(asked)))
                self.assertEqual(report.status, "restored")
                self.assertEqual(report.state.conventions, C.registered_identity(TR14))
                self.assertEqual(snap(answer(report.state, pick)), snap(answer(asked, pick)))


class AuditTest(unittest.TestCase):
    def done(self):
        return run_to_end(self, under(koffing(), TR14), 1, (HD,))[1]

    def tampered(self, done, change):
        i = next(i for i, e in enumerate(done.log) if e["kind"] == "convention_applied")
        bad = done.clone()
        log = [dict(e) for e in bad.log]
        change(log, i)
        bad.log = type(bad.log)(log)
        return bad

    def test_audit_accepts_the_record_and_detects_tampering(self):
        done = self.done()
        self.assertEqual(s2a_problems(done), [])
        promote = next(dict(e) for e in done.log if e["kind"] == "promote_active")
        for label, change in (("extra_field", lambda log, i: log[i].update(available=1)), ("missing_ids", lambda log, i: log[i].pop("pokemon_ids")),
                              ("empty_ids", lambda log, i: log[i].update(pokemon_ids=())), ("returned_in_ids", lambda log, i: log[i].update(pokemon_ids=(log[i]["pokemon_id"],))),
                              ("bad_player", lambda log, i: log[i].update(player=2)), ("other_user", lambda log, i: log[i].update(player=1)),
                              ("wrong_scene", lambda log, i: log[i].update(scene="UNRESOLVED_POWER_ZERO_CARDS")), ("wrong_version", lambda log, i: log[i].update(version=2)),
                              ("other_pokemon", lambda log, i: log[i].update(pokemon_id=99)), ("other_owner", lambda log, i: log[i].update(target_owner=1)),
                              ("other_attack", lambda log, i: log[i].update(source="PMCG6-015#0")), ("no_attack_key", lambda log, i: log[i].update(source="PMCG6-015")),
                              ("no_return", lambda log, i: log.pop(i + 1)),
                              ("promotion_before_knockout", lambda log, i: log.insert(i + 2, {**promote, "turn": log[i]["turn"]}))):
            with self.subTest(label):
                self.assertNotEqual(s2a_problems(self.tampered(done, change)), [])

    def test_strict_sets_do_not_accept_the_record(self):
        done = self.done()
        done.conventions = C.registered_identity(TR13)
        self.assertNotEqual(s2a_problems(done), [])

    def test_record_is_public_and_the_same_for_everyone(self):
        done = self.done()
        records = [[e for e in visible_log(done, viewer) if e["kind"] == "convention_applied"] for viewer in (0, 1, None)]
        self.assertEqual(records[0], records[1])
        self.assertEqual(records[0], records[2])
        self.assertEqual(set(records[0][0]) - {"kind", "turn", "convention", "version", "scene", "code"}, {"player", "source", "target_owner", "pokemon_id", "pokemon_ids"})


class DocumentTest(unittest.TestCase):
    def test_document_and_json_match_the_registration(self):
        doc = (ROOT / "docs" / "play-convention-tr14-v0.261.md").read_text(encoding="utf-8")
        data = json.loads((ROOT / "docs" / "play-convention-tr14-v0.261.json").read_text(encoding="utf-8"))
        convention = C.CONVENTIONS[(CONV_ID, 1)]
        self.assertEqual((data["convention"]["id"], data["convention"]["version"], data["convention"]["digest"]), (CONV_ID, 1, C.PINNED_CONVENTION_DIGESTS[(CONV_ID, 1)]))
        self.assertEqual((data["set"]["id"], data["set"]["version"], data["set"]["digest"], data["set"]["members"]),
                         (TR14[0], 1, C.PINNED_SET_DIGESTS[TR14], len(C.SETS[TR14].members)))
        self.assertEqual(tuple(data["convention"]["scenes"]), convention.scenes)
        self.assertEqual(data["convention"]["record_fields"], convention.content["record"])
        self.assertFalse(data["set"]["default_set_changed"])
        self.assertEqual(sorted(data["elements"]["applied"]), sorted(ELEMENTS))
        self.assertEqual(sorted(data["elements"]["not_applied"]), sorted(EXCLUDED))
        for word in (CONV_ID + "@1", "CS-KYUURA-PLAY-TR14@1", RD9, data["convention"]["digest"], data["set"]["digest"], "2026-12-16", "公式の裁定でも",
                     "実装の読み方", "次の番のプレイヤー"):
            self.assertIn(word, doc, word)
        for path in ("README.md", "docs/implementation-status.md", "docs/rules-2000-02-14.md", "docs/play-stop-decision-sheet-v0.254.md"):
            self.assertIn("play-convention-tr14-v0.261.md", (ROOT / path).read_text(encoding="utf-8"), path)


if __name__ == "__main__":
    unittest.main()
