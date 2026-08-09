# ---------------------------------------------------------------
# schemas.py
# Purpose : API 入出力用の Pydantic スキーマを定義する（Why）
# Spec     : リクエスト/レスポンスの形状・検証ルールを提供する（What）
# Assumption: 現時点の骨格では scores と users の主要型を定義する（Assumption）
# I/O      : 各種モデル・スキーマ定義（I/O）
# Caution  : ORM と Pydantic を分離し、ConfigDict(from_attributes) を利用する（Caution）
# Future工作: ゲーム進行用スキーマ（対戦状態等）を追加する（Future Work）
# ChangeLog: 2026-08-07 初版作成（Change Log）
#            2026-08-10 ScoreResponse に player_name を追加（Change Log）
# ==============================
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ---- User ----
class UserCreate(BaseModel):
    """ユーザー作成リクエスト。

    Attributes:
        name: プレイヤー名（一意）。1〜50文字。
    """

    name: str = ...  # 型ヒント付き必須フィールド


class UserResponse(BaseModel):
    """ユーザー取得レスポンス。

    Attributes:
        id: ユーザーID
        name: プレイヤー名
        created_at: 作成日時
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime


# ---- Score ----
class ScoreCreate(BaseModel):
    """スコア記録リクエスト。

    Attributes:
        user_id: プレイヤーID
        difficulty: 難易度（1〜5）
        score: 獲得スコア
        result: 勝敗結果（win/lose/draw）
    """

    user_id: int
    difficulty: int
    score: int = 0
    result: str = "lose"


class ScoreResponse(BaseModel):
    """スコア取得レスポンス。

    Attributes:
        id: スコアID
        user_id: プレイヤーID
        player_name: プレイヤー名（一覧時は users をJOINして設定。
            create_score 等 ORMから直接作る場面では空文字になる）。
        difficulty: 難易度
        score: 獲得スコア
        result: 勝敗結果
        played_at: プレイ日時
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    player_name: str = ""
    difficulty: int
    score: int
    result: str
    played_at: datetime


# ---- Game ----
class GameStartRequest(BaseModel):
    """ゲーム開始リクエスト。

    Attributes:
        difficulty: 難易度（1〜5）。
    """

    difficulty: int = 3


class GameMoveRequest(BaseModel):
    """プレイヤーの一手リクエスト。

    Attributes:
        col: ぷよを配置する列。
        rotation: 回転度数（0,90,180,270）。
        color: 配置するぷよの色（1個目）。
        color2: 配置するぷよの色（2個目）。未指定時は color と同じ（単色組）。
    """

    col: int
    rotation: int = 0
    color: int = 0
    color2: int | None = None


class ComputerMoveResponse(BaseModel):
    """CPUの一手の再生用レコード（ポーリングで1手ずつ送る）。

    Attributes:
        seq: 通し番号（単調増加・未達判定に使用）。
        col: 基準の列番号。
        color / color2: 1個目/2個目のぷよの色。
        rotation: 回転度数。
        target_row: 基準セルの着地行（配置不可時は None）。
        computer_board: この手適用後のコンピュータ盤面。
        player_board: この手適用後のプレイヤー盤面（おじゃま反映済み）。
        computer_score / player_score: この手適用後の各スコア。
    """

    seq: int
    col: int
    color: int
    color2: int
    rotation: int
    target_row: int | None = None
    computer_board: list[list[int | None]]
    player_board: list[list[int | None]]
    computer_score: int
    player_score: int


class GameResponse(BaseModel):
    """ゲームの状態レスポンス。

    Attributes:
        game_id: ゲームID（以降の操作に使用）。
        player_board: プレイヤー盤面。
        computer_board: コンピュータ盤面。
        player_score / computer_score: 各得点。
        over: 終了フラグ。
        result: 勝敗（終了時のみ意味を持つ）。
        computer_move: 直近のコンピュータの一手情報（落下アニメ用）。
            ゲーム開始時は None。配置後は {col, color, color2, rotation, target_row}。
        computer_moves: 未達（seq after_seq より後）のCPU手一覧。
        player_piece: プレイヤーが次に使用する組の色 {color, color2}。
        player_next: プレイヤーのNEXT表示用の組リスト（最大2組）。
        computer_next: コンピュータのNEXT表示用の組リスト（最大2組）。
    """

    game_id: int
    player_board: list[list[int | None]]
    computer_board: list[list[int | None]]
    player_score: int
    computer_score: int
    over: bool
    result: str | None = None
    computer_move: dict[str, int | None] | None = None
    computer_moves: list[ComputerMoveResponse] = Field(default_factory=list)
    player_piece: dict[str, int] | None = None
    player_next: list[dict[str, int]] = Field(default_factory=list)
    computer_next: list[dict[str, int]] = Field(default_factory=list)
