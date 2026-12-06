"""検索に出す教室の範囲（2026-12-06〜。理工学部学生課の依頼。正式なメールは 2026-12-05 立山さん）。
教室マスタ（schedule_final.db の classrooms）からは消さず、アプリの表示だけで絞る。あとで戻せるように、決まりはここ1か所に置く。
  ・船橋校舎は出さない（学生課の管轄外。時間割の行は、短大の授業の判定に使うので DB に残す）
  ・タワー・スコラは6階まで（7階以上は出さない）
  ・製図室（学科で使う製図室。名前に「製図」が入る教室）は出さない
  ・学生課から示された範囲（教務課が貸し出しを管理している教室）に無い教室も出さない（SHOWN_ROOMS に無い教室は出さない。
    2026-12-06 に運営の指示で範囲を確かめた。教室マスタに新しい教室が増えても、ここに足すまでは出ない＝安全側）
app.py・tests・紹介ページの教室数（tests/test_lp.py）が、この決まりを使う。docs/OPERATIONS.md 8."""
import re
import unicodedata

HIDDEN_BUILDINGS = {"船橋校舎"}
TOWER = "タワースコラ"
TOWER_MAX_FLOOR = 6
HIDDEN_NAME_WORDS = ("製図",)
# 出してよい教室（名前は NFKC にそろえた教室マスタの名前）。タワー・スコラ 24室＋駿河台校舎 21室＝45室
SHOWN_ROOMS = {
    "タワースコラ": {"S101", "S201", "S202", "S203", "S204", "S301", "S302", "S303", "S304", "S305", "S306",
                "S401", "S402", "S403", "S404", "S405", "S406", "S407", "S504", "S505",
                "S601", "S602", "S603", "S604"},
    "駿河台校舎": {"131", "132", "133", "134", "141", "142", "143", "144", "151", "152", "153", "154", "171",
              "831", "832", "841", "842", "843", "851", "852", "CSTホール"},
}


def tower_floor(name):
    """タワー・スコラの教室名から階を読む。S101→1、S706建築スライド室→7、S1201→12。読めなければ None"""
    m = re.match(r"S(\d{3,4})", unicodedata.normalize("NFKC", str(name)))
    return int(m.group(1)[:-2]) if m else None


def is_shown(name, building):
    """この教室を検索・教室の1週間・教室さがしに出すか"""
    if building in HIDDEN_BUILDINGS or str(name) not in SHOWN_ROOMS.get(building, ()):
        return False
    if any(w in str(name) for w in HIDDEN_NAME_WORDS):
        return False
    if building == TOWER:
        f = tower_floor(name)
        if f is None or f > TOWER_MAX_FLOOR:
            return False
    return True
