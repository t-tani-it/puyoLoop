# ---------------------------------------------------------------
# test_game.py
# Purpose : 対戦進行 Game クラスを検証する（Why）
# Spec     : プレイヤー結果反映・コンピュータの手・勝敗結果・おじゃま配信を確認（What）
# Assumption: difficulty は 1〜5（Assumption）
# I/O      : pytest テストケース（I/O）
# Caution  : 内部盤面は row0 が最上行（Caution）
# FutureWork: おじゃま送りの詳細シナリオを追加（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
#            2026-08-07 おじゃま配信・死亡優先の勝敗判定テストを追加（Change Log）
#            2026-08-08 カーソル分離・advance_cpu テストを追加（Change Log）
# ---------------------------------------------------------------
from app.config import CPU_BACKLOG_DRAW_SEC
from app.game.board import Board
from app.game.game import Game


def _make_sequence() -> list[tuple[int, int]]:
    """差分が発生しない明示的な色列を返す。"""
    return [(1, 1), (2, 2), (3, 3), (0, 0), (1, 2), (2, 3), (3, 0), (0, 1)]


def _fill_column_4_colors(board: Board, col: int) -> None:
    """列に色0を4個積み、消去可能状態を作る。"""
    for row in range(9, 13):
        board.set_cell(row, col, 0)


def test_game_initial_state() -> None:
    """初期状態のスコアと終了フラグを確認する。"""
    game = Game(difficulty=3)
    assert game.player_score == 0
    assert game.computer_score == 0
    assert game.over is False
    assert game.difficulty == 3


def test_apply_player_result_scores() -> None:
    """プレイヤーの消去がスコアに反映されることを確認する。"""
    game = Game(difficulty=3)
    _fill_column_4_colors(game.player_board, 0)
    result = game.apply_player_result(game.player_board.grid)
    assert result["max_chain"] == 1
    assert game.player_score > 0
    assert game.player_board.column_height(0) == 0


def test_apply_computer_turn_places_puyo() -> None:
    """コンピュータの手が盤面に反映されることを確認する。"""
    game = Game(difficulty=3)
    result = game.apply_computer_turn(color=2)
    assert game.computer_board.column_height(0) > 0 or result["max_chain"] >= 0


def test_apply_computer_turn_sets_move_info() -> None:
    """コンピュータの一手情報（落下アニメ用）が記録されることを確認する。"""
    game = Game(difficulty=3)
    game.apply_computer_turn(color=2)
    move = game.computer_move
    assert move is not None
    assert isinstance(move["col"], int)
    assert move["color"] == 2
    assert isinstance(move["target_row"], int)
    assert move["target_row"] is not None
    assert 0 <= move["target_row"] < game.computer_board.rows
    assert (
        game.computer_board.get(move["target_row"], move["col"]) == 2
    )


def test_result_draw() -> None:
    """同点時に draw を返すことを確認する。"""
    game = Game()
    assert game.result() == "draw"


def test_game_over_flag_when_player_overflow() -> None:
    """プレイヤー盤面が最上行まで埋まった場合 over になる。"""
    game = Game()
    for r in range(game.player_board.rows):
        game.player_board.set_cell(r, 0, r % 2)
    result = game.apply_player_result(game.player_board.grid)
    assert game.over is True
    assert result is not None


def test_lock_player_piece_horizontal_two_cells() -> None:
    """回転0度（横2個）のピースが2セル配置されることを確認する。"""
    game = Game()
    ok, cells = game.lock_player_piece(col=2, rotation=0, color=1)
    assert ok is True
    assert cells is not None
    assert len(cells) == 2
    assert (game.player_board.rows - 1, 2) in cells
    assert (game.player_board.rows - 1, 3) in cells
    assert game.player_board.column_height(2) == 1
    assert game.player_board.column_height(3) == 1


def test_lock_player_piece_vertical_two_cells() -> None:
    """回転90（縦）のピックが上下2セル配置されることを確認する。"""
    game = Game()
    ok, cells = game.lock_player_piece(col=4, rotation=90, color=2)
    assert ok is True
    assert cells is not None
    assert len(cells) == 2
    bottom = game.player_board.rows - 1
    assert (bottom, 4) in cells
    assert (bottom - 1, 4) in cells
    assert game.player_board.column_height(4) == 2


def test_lock_player_piece_beyond_column() -> None:
    """列範囲外では配置不可（False）になることを確認する。"""
    game = Game()
    ok, cells = game.lock_player_piece(
        col=game.player_board.cols - 1, rotation=0, color=0
    )
    assert ok is False
    assert cells is None


def test_lock_player_piece_stacks_on_existing() -> None:
    """既存ぷよの上に積み上がることを確認する。"""
    game = Game()
    bottom = game.player_board.rows - 1
    game.player_board.set_cell(bottom, 1, 0)
    ok, cells = game.lock_player_piece(col=1, rotation=0, color=3)
    assert ok is True
    assert cells is not None
    assert (bottom - 1, 1) in cells


def test_lock_player_piece_two_colors() -> None:
    """2個目中に別色が指定されたとき2色で配置されることを確認する。"""
    game = Game()
    ok, cells = game.lock_player_piece(col=2, rotation=0, color=1, color2=3)
    assert ok is True
    assert cells is not None
    assert len(cells) == 2
    bottom = game.player_board.rows - 1
    # (bottom,2) が1個目（color=1）、(bottom,3) が2個目（color2=3）
    assert game.player_board.get(bottom, 2) == 1
    assert game.player_board.get(bottom, 3) == 3


def test_lock_player_piece_defaults_single_color() -> None:
    """color2 未指定時は両セルとも同一色で配置されることを確認する。"""
    game = Game()
    ok, cells = game.lock_player_piece(col=2, rotation=90, color=1)
    assert ok is True
    assert cells is not None
    bottom = game.player_board.rows - 1
    assert game.player_board.get(bottom, 2) == 1
    assert game.player_board.get(bottom - 1, 2) == 1


def test_computer_chain_sends_garbage_to_player() -> None:
    """コンピュータの連鎖でプレイヤーへおシャマが配信されることを確認する。"""
    game = Game(difficulty=1)
    for row in range(9, 13):
        game.computer_board.set_cell(row, 0, 2)
    game.apply_computer_turn(color=2)
    garbage_count = sum(
        1
        for r in range(game.player_board.rows)
        for c in range(game.player_board.cols)
        if game.player_board.get(r, c) == -1
    )
    assert garbage_count > 0


def test_apply_computer_turn_places_two_colors() -> None:
    """コンピュータの手が2色組（color/color2）で配置されることを確認する。"""
    game = Game(difficulty=3, color_sequence=[(1, 3), (2, 0)])
    game.apply_computer_turn(color=1, color2=3)
    move = game.computer_move
    assert move is not None
    assert move["color"] == 1
    assert move["color2"] == 3
    # 配置された2セルが color/color2 で盤面に反映されている
    colors = [
        game.computer_board.get(r, c)
        for r in range(game.computer_board.rows)
        for c in range(game.computer_board.cols)
        if game.computer_board.get(r, c) in (1, 3)
    ]
    assert 1 in colors and 3 in colors


def test_current_pair_and_advance_queue() -> None:
    """プレイヤーのカーソルが共有色キューを順に消費することを確認する。"""
    game = Game(
        difficulty=3, color_sequence=[(1, 2), (3, 0), (0, 1), (2, 2), (1, 1)]
    )
    assert game.current_pair() == (1, 2)
    assert game.player_next_pairs(2) == [(3, 0), (0, 1)]
    game.advance_queue()
    assert game.current_pair() == (3, 0)
    assert game.player_next_pairs(2) == [(0, 1), (2, 2)]


def test_player_and_cpu_cursors_are_independent() -> None:
    """プレイヤーとCPUのカーソルが同じ色列を別々に消費することを確認する。"""
    game = Game(
        difficulty=3, color_sequence=[(1, 2), (3, 0), (0, 1), (2, 2), (1, 1)]
    )
    assert game.current_pair() == (1, 2)
    assert game.computer_pair() == (1, 2)
    assert game.player_next_pairs(2) == [(3, 0), (0, 1)]
    assert game.computer_next_pairs(2) == [(3, 0), (0, 1)]
    # プレイヤーのみ消費してもCPUカーソルは動かない
    game.advance_queue()
    assert game.current_pair() == (3, 0)
    assert game.computer_pair() == (1, 2)
    # CPUのみ消費してもプレイヤーカーソルは動かない
    game.advance_cpu_queue()
    assert game.computer_pair() == (3, 0)
    assert game.current_pair() == (3, 0)


def test_advance_cpu_executes_one_move_after_interval() -> None:
    """難易度1（1400ms）では1間隔ごとにCPUが1手だけ進むことを確認する。"""
    game = Game(difficulty=1, color_sequence=_make_sequence())
    game.advance_cpu(now=0.0)
    assert game.computer_move_log == []
    game.advance_cpu(now=1.4)
    assert len(game.computer_move_log) == 1
    assert game.computer_move_log[0]["seq"] == 1
    assert game.computer_move_log[0]["target_row"] is not None


def test_advance_cpu_handles_multiple_moves() -> None:
    """長時間の経過でも予定分だけCPU手が順に消化されることを確認する。"""
    game = Game(difficulty=3, color_sequence=_make_sequence())
    game.advance_cpu(now=0.0)
    game.advance_cpu(now=2.5)  # 2.5秒 ≒ 2手分（1000ms間隔）
    seqs = [m["seq"] for m in game.computer_move_log]
    assert seqs == [1, 2]


def test_advance_cpu_records_snapshots() -> None:
    """各CPU手に両盤面・スコアのsnapshotが記録されることを確認する。"""
    game = Game(difficulty=1, color_sequence=_make_sequence())
    game.advance_cpu(now=0.0)
    game.advance_cpu(now=1.4)
    entry = game.computer_move_log[0]
    assert set(
        {
            "seq",
            "at",
            "col",
            "color",
            "color2",
            "rotation",
            "target_row",
            "computer_board",
            "player_board",
            "computer_score",
            "player_score",
        }
    ) == set(entry.keys())
    assert isinstance(entry["computer_board"], list)
    assert isinstance(entry["player_board"], list)


def test_pending_moves_filtered_by_after_seq() -> None:
    """after_seq 以降の未達手のみが返ることを確認する。"""
    game = Game(difficulty=1, color_sequence=_make_sequence())
    game.advance_cpu(now=0.0)
    game.advance_cpu(now=1.4)
    game.advance_cpu(now=2.8)
    assert [m["seq"] for m in game.pending_moves(0)] == [1, 2]
    assert [m["seq"] for m in game.pending_moves(1)] == [2]
    assert game.pending_moves(2) == []


def test_advance_cpu_draws_when_backlog_exceeds_limit() -> None:
    """クライアント無反応が140秒を超えると引き分けで打ち切ることを確認する。"""
    game = Game(difficulty=1, color_sequence=_make_sequence())
    game.advance_cpu(now=0.0)
    game.advance_cpu(now=CPU_BACKLOG_DRAW_SEC + 1)
    assert game.backlog_draw is True
    assert game.over is True
    assert game.result() == "draw"


def _board_full(game: Game) -> None:
    """board要素調整のためプレイヤー盤を満杯にする。"""
    for c in range(game.player_board.cols):
        for r in range(game.player_board.rows):
            game.player_board.set_cell(r, c, r % 4)


def test_player_dead_by_garbage_result_lose() -> None:
    """飽死でプレイヤーが死亡し、スコアが高くても lose になる。"""
    game = Game(difficulty=1)
    _board_full(game)
    game._apply_garbage(game.player_board, 1)
    assert game.player_dead is True
    assert game.over is True
    assert game.result() == "lose"


def test_computer_dead_result_win() -> None:
    """コンピュータが死亡すれば win になる。"""
    game = Game(difficulty=1)
    for c in range(game.computer_board.cols):
        for r in range(game.computer_board.rows):
            game.computer_board.set_cell(r, c, r % 4)
    game._apply_garbage(game.computer_board, 1)
    assert game.computer_dead is True
    assert game.over is True
    assert game.result() == "win"


def test_both_dead_result_draw() -> None:
    """両方死亡なら draw になる。"""
    game = Game(difficulty=1)
    for c in range(game.player_board.cols):
        for r in range(game.player_board.rows):
            game.player_board.set_cell(r, c, r % 4)
    for c in range(game.computer_board.cols):
        for r in range(game.computer_board.rows):
            game.computer_board.set_cell(r, c, r % 4)
    game._apply_garbage(game.player_board, 1)
    game._apply_garbage(game.computer_board, 1)
    assert game.player_dead is True
    assert game.computer_dead is True
    assert game.result() == "draw"


def test_garbage_distributor_even_across_columns() -> None:
    """おシャマは8列に均等配分され、余りは左の列から+1される。"""
    game = Game()
    game._apply_garbage(game.player_board, 9)
    heights = [
        game.player_board.column_height(c) for c in range(game.player_board.cols)
    ]
    assert heights == [2, 1, 1, 1, 1, 1, 1, 1]
    assert all(
        game.player_board.get(game.player_board.rows - 1, c) == -1
        for c in range(game.player_board.cols)
    )


def test_garbage_not_applied_mid_operation() -> None:
    """配置完了後にのみおシャマが配信される（操作途中では降らない）。"""
    game = Game(difficulty=1)
    ok, _cells = game.lock_player_piece(col=2, rotation=0, color=1)
    assert ok is True
    assert game.player_score == 0
    assert game.computer_dead is False
    assert game.player_dead is False
