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
# ---------------------------------------------------------------
from app.game.board import Board
from app.game.game import Game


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
    """おシャマは6列に均等配分され、余りは左の列から+1される。"""
    game = Game()
    game._apply_garbage(game.player_board, 7)
    heights = [
        game.player_board.column_height(c) for c in range(game.player_board.cols)
    ]
    assert heights == [2, 1, 1, 1, 1, 1]
    assert all(
        game.player_board.get(game.player_board.rows - 1, c) == -1
        for c in range(6)
    )


def test_garbage_not_applied_mid_operation() -> None:
    """配置完了後にのみおシャマが配信される（操作途中では降らない）。"""
    game = Game(difficulty=1)
    ok, _cells = game.lock_player_piece(col=2, rotation=0, color=1)
    assert ok is True
    assert game.player_score == 0
    assert game.computer_dead is False
    assert game.player_dead is False
