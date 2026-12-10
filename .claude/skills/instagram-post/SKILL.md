---
name: instagram-post
description: RoomRadar公式Instagram（@roomradar_nust）へのフィード／ストーリー／リール投稿を GitHub Actions（instagram-post.yml）経由で行う手順。投稿の実行、告知ストーリーの生成と目視確認、キャプション作成（#日大生プロジェクト自動付与）、story_headline の見出し決め、弔事ストーリー、IG_ACCESS_TOKEN 失効の相談で使う。ワークフロー起動前に必ずユーザー確認を取る。
disable-model-invocation: true
argument-hint: "[feed|story|condolence|token] 投稿内容や相談の要点"
---

# Instagram 投稿（GitHub Actions 経由）

## 前提
- リポジトリは Organization `nu-roomradar` の `nust-room-search`（既定ブランチ `main`）。GitHub 操作は `gh api`（REST）で行う（ローカル端末は無い。組み込みの GitHub MCP ツール `mcp__github__*` は 2026-12 に廃止。`gh pr`・`gh workflow` などの GraphQL を使う命令は通らない）。セッションの `origin` が旧個人アカウントを指していても、URL・`gh api` の owner は `nu-roomradar` を使う。
- **`gh api` が 403（GitHub access to this repository is not enabled for this session）になるセッションでは、手順A〜E の起動と追跡ができない。** そのときは運営者に伝える（新しいチャットを `nu-roomradar/nust-room-search` で開くと使える見込み）。**予約投稿（手順F）は `git push` だけで動くので、そのセッションでも出せる。**下の `gh api` の書き方は 2026-12-09 に MCP の呼び出しから書き直したもので、403 のセッションで書いたため実際には試せていない。最初に使うときは、追跡の命令（読むだけ）から試す。
- 投稿はすべて `.github/workflows/instagram-post.yml` を workflow_dispatch で実行する。実体は `scripts/post_to_instagram.py`（Graph API v21.0。`graph.instagram.com` → `graph.facebook.com` の順にホスト判定）。詳細は各スクリプトの docstring を参照。
- secrets は `IG_ACCESS_TOKEN` / `IG_ACCOUNT_ID` の2つだけ。
- **投稿は外部公開される操作。ワークフローを起動する前に、入力値一式をユーザーに提示して承認を得る。承認前に起動しない。**
- 公開済み投稿のキャプションは API では編集・削除不可（Instagram アプリからの手動のみ）。起動前の確認が最後の砦。

## ワークフロー入力（instagram-post.yml）
| 入力 | 内容 |
|---|---|
| `post_type` | `feed` / `story` / `reel` / `carousel`（既定 feed） |
| `image_url` | 投稿する画像の公開 URL（https://…）。必須。リールではカバー画像。カルーセルでは2〜10枚の URL を空白区切り |
| `video_url` | リールの動画（mp4）の公開 URL。`post_type=reel` のときだけ使う |
| `caption` | キャプション。フィードのみ。ストーリーでは無視される |
| `also_story` | フィード投稿時に告知ストーリー画像を生成する（既定 true。`post_type=feed` のときだけ有効） |
| `post_story` | 生成した告知ストーリーを同じ実行でそのまま投稿する（既定 false。true にすると**未確認の画像が公開される**。確認前は必ず false） |
| `story_headline` | 告知ストーリーの見出し。**毎回明示する**（未入力だとキャプションの1行目がそのまま入り、長すぎて不自然な位置で改行される）。全角14文字程度が収まりの目安 |

真偽値は文字列 `"true"` / `"false"` で渡す。`caption` などの入力値は 2026-10 から環境変数でスクリプトに渡しているので、`"` や `$` を含んでも壊れない（それ以前は含めないようにしていた）。

## キャプションの規則（フィード・リール・カルーセル）

2026-12-10 に、これまでの38本のキャプションと運営者の直しを調べて、一から書き直した（運営者の指示）。
**下の「型」をそのまま使い、中身だけを書き替える。型から外れた案を出さない**（リール15・16 の最初の案は、区切り線・案内のかたまり・いつものタグが抜けていて、型と違っていた）。

### 型（上から順。段落のあいだは1行あける）

```
<絵文字1つ> <見出し>

<本文：短い段落を2〜4つ>

使う前には、ドア越しにチラッと確認を！🚪
時間割にない授業や急な教室変更もあります

※<数字や絵の断り書き。要るときだけ>

📍 駿河台キャンパス（タワー・スコラ／駿河台校舎）
🔗 プロフィールのリンクから！登録なし・無料
⏳ テスト運用は12/19（土）まで（予定）

━━━━━━━━━
※本サービスは、学生が「自主創造プロジェクト」の一環として開発・運営している試験運用中のサービスです。大学が公式に提供するサービスではありません。空き教室の利用可否は各自でご確認ください。

#RoomRadar #日大理工 #日本大学理工学部 #空き教室 #空き教室検索 #空きコマ #日大生プロジェクト #自主創造プロジェクト #駿河台 #大学生活 #キャンパスライフ
```

### それぞれの決まり

1. **見出し（1行目）**：絵文字1つ＋半角の空白＋見出し。全角20字くらいまで。問いかけか、言い切り。リールは、動画の最初の一言と同じにする。告知ストーリーの見出しにも使う行なので、この1行だけで何の投稿か分かるようにする。
2. **本文**：1文を1行に。1行は全角25字くらいまで（スマホで折り返さない長さ）。段落は2〜4つ。動画や画像に出したことを言葉でなぞる。手順は ①②③ で並べてよい。
3. **ドア越しの確認**：型の2行をそのまま入れる（毎回）。
4. **断り書き（※）**：試算の条件、測り方、「動画の教室は見せ方の例」など、数字や絵に断りが要るときだけ。作り方（3DCG・AI など）の断り書きは入れない（2026-11-29・12-02 運営者）。
5. **案内のかたまり**：📍・🔗・⏳ の3行。
   - ⏳ の行は 12/19 までの投稿にだけ入れる。そのあとの投稿では外し、「続けます」とも書かない（学生課と相談中）。
6. **区切り線と必須の表記**：線は「━」を9つ。表記は型の文をそのまま（学生課の文言＋「空き教室の利用可否は各自でご確認ください。」）。言い換えない・削らない。
7. **ハッシュタグ**：型の11個を、この順番のまま。足さない・減らさない。`#日大生プロジェクト` は自主創造プロジェクトの規定で必須（`scripts/post_to_instagram.py` の `ensure_required_tags()` が無ければ自動で付ける。**この仕組みを壊さない**）。船橋のタグは入れない。
8. **「！」と絵文字**（2026-12-07 運営者「！もっと使っていいよ、あと絵文字。毎回この指摘をしている」）：最初の案から入れる。
   - 「！」：見出し（問いかけのときは「？」）、本文の決めの文、ドアの行、🔗 の行。全体で5〜8個。
   - 絵文字：見出しの頭に1つ、本文は段落ごとに1〜2個（文の終わり）、型の4つ（🚪📍🔗⏳）。全体で8〜11個。
   - 入れない所：必須の表記とハッシュタグの行。
9. **長さ**：全体で400〜500字（カルーセルは700字まで）。長くしても届く人・反応は増えていない（`docs/instagram_review.md`）。
10. **頼みごとは入れない**：「コメントで教えて」「友だちに送って」は、頼んだ4本で0件だった（2026-12-09 の振り返り）。入れるのは運営者が決めたときだけ。誘導は 🔗 の行にまかせる。
11. **言葉**：です・ます。むずかしい言葉・カタカナ語を避ける。数字は、時間割から数えたものか、公開済みのもの（検索1,000回）だけ。根拠を `assets/instagram/cm/README.md` に書く。

### 書かないこと

- 「予約」「確保」（仮予約は 2026-10 に廃止）。「リアルタイム」。「公式」（必須の表記の中の打ち消し以外）。「正式」。
- 船橋校舎。利用人数の目安。ほかの学部のアンケートの結果。
- 授業以外の使用の情報が、どこのものか（言うのは「授業以外で使う教室も外す」まで）。
- AI・作り方（「作り方を外に言わない」。`/make-video`）。
- 「静か」「集中」「自習室」を売りにする言い方（`docs/OPERATIONS.md` 2.5）。
- 12/19 のあとの約束。

### 出す前に数える

型の順番どおりか／必須の表記が一字も変わっていないか／タグが11個か／「！」と絵文字の数／字数／書かないことの言葉が入っていないか。運営者に見せるときは、キャプションの下にこの数を1行で添える。

### 弔事

お見舞い・追悼（手順C）は、この型を使わない。絵文字・「！」・タグ・案内を入れない。

## 手順A: フィード投稿（＋告知ストーリー生成）
1. 画像（正方形）を `assets/instagram/` に置き、ユーザー確認のうえコミット・push する（`git config user.email noreply@anthropic.com && git config user.name Claude`）。push 済みならブランチは問わない（SHA で参照するため）。
2. `image_url` は**ブランチ/コミットSHA固定の raw URL** `https://raw.githubusercontent.com/nu-roomradar/nust-room-search/<コミットSHA>/assets/instagram/<file>.png` を渡す。投稿前に `curl -sL "<URL>" | md5sum` と `md5sum <ローカルファイル>` を突き合わせ、キャッシュ齟齬がないか確認すると安全（raw.githubusercontent.com はこの環境から到達可。github.io / onrender.com は不可）。
3. キャプションを上記規則で作り、`story_headline`（全角14文字程度）を決める。
4. 入力値一式（post_type=feed, image_url, caption 全文, also_story=true, post_story=false, story_headline）をユーザーに提示し、承認を得る。
5. 承認後に起動（確認が出る。`.claude/settings.json` の ask）: `gh api -X POST repos/nu-roomradar/nust-room-search/actions/workflows/instagram-post.yml/dispatches -f ref=main -f 'inputs[post_type]=feed' -f 'inputs[image_url]=<URL>' -f 'inputs[caption]=<全文>' -f 'inputs[also_story]=true' -f 'inputs[post_story]=false' -f 'inputs[story_headline]=<見出し>'`（値はすべて文字列。キャプションは改行ごと1つの `-f` に入れる）。
6. 追跡: `gh api 'repos/nu-roomradar/nust-room-search/actions/workflows/instagram-post.yml/runs?per_page=3' --jq '.workflow_runs[] | {id,status,conclusion,created_at}'` で run_id を得る → `gh api repos/nu-roomradar/nust-room-search/actions/runs/<run_id>/jobs --jq '.jobs[] | {id,name,status,conclusion}'` で job_id を得る → `gh api repos/nu-roomradar/nust-room-search/actions/jobs/<job_id>/logs` でログを読む（失敗したジョブも同じ。`conclusion` が `failure` のジョブの id を入れる）。成功ログは `投稿完了！ メディアID: …`。
7. also_story=true のとき、ワークフローは `scripts/make_story_promo.py` で `assets/instagram/auto/latest-story.png`（1080x1920）を生成し、成果物 `promo-story-preview` にアップロードしたうえで github-actions[bot] がそのファイルを `main` にコミット・push する（`data/*.json` と同様、手元と競合したら pull して新しい方を採用）。→ 手順B へ。

## 手順B: 告知ストーリーの確認と投稿
1. **ストーリーは画像を目視確認してから投稿する。確認前に投稿しない。** github-actions[bot] は `main` にコミットするが、このセッションは `claude/…` 作業ブランチ上で動くため素の `git pull` では取得できないことがある。`main` の該当ファイルを明示的に取り込む: `git fetch origin main && git checkout FETCH_HEAD -- assets/instagram/auto/latest-story.png`、または `curl -sL https://raw.githubusercontent.com/nu-roomradar/nust-room-search/<botのコミットSHA>/assets/instagram/auto/latest-story.png -o assets/instagram/auto/latest-story.png`（bot のコミット SHA は `git fetch origin main && git log origin/main -3 --format='%H %an %s'` や手順A 6 のログで確認。raw.githubusercontent.com は到達可）。取り込んだ `assets/instagram/auto/latest-story.png` を Read で確認し、ユーザーにも提示して（SendUserFile、または Actions の成果物 `promo-story-preview` / コミットされたファイルを GitHub で開いてもらう）承認を得る。見出しの改行位置・級数（88→54px で2行に収める。収まらなければ最小級数で3行）、埋め込み画像、`プロフィールでチェック` の導線を見る。API 経由のストーリーにはタップ可能なリンクスタンプを付けられないため、画像内文言で誘導する仕様。
2. 直したい場合はセッション内で再生成 → 再確認 → コミット・push。`scripts/make_story_promo.py` は preinstall 済みの Chrome（`/opt/pw-browsers/chromium`。`scripts/_browser.py` が探す）があればそれを使うので、そのまま実行できる（1080x1920 の PNG が出る）:
   ```
   python scripts/make_story_promo.py --feed-image-url <フィード画像の raw URL> --headline <見出し> --out assets/instagram/auto/latest-story.png
   ```
3. 承認が取れたら `post_type=story`、`image_url` = コミット済み `latest-story.png` の SHA 固定 raw URL で起動する（手順A 5〜6 と同じ。起動前に入力値を再提示）。
4. CLAUDE.md の「確認を取ってから `post_story` を有効にして投稿」は、**同一 run 内でフィードと一緒にストーリーまで投稿する場合**の指定（`post_story=true` を使ってよいのは、ユーザーが画像を事前確認済み＝手順B 2 でローカル生成して承認し、フィードと同じ実行でストーリーまで投稿する意図を明示した場合だけ）。`post_story` はワークフローの条件 `post_type == 'feed' && also_story && post_story` のとおり `post_type=feed` の run でしか動かず、確認後にフィード run を再実行するとフィードが二重投稿されるため、**確認後の別 run では `post_type=story` ＋ コミット済み `latest-story.png` の SHA 固定 raw URL で投稿する**（手順B 3）。CLAUDE.md と矛盾しているのではなく、確認後に別 run で投稿するときの手段を補っている。

## 手順C: 単体ストーリー投稿（既存画像・弔事など）
1. 画像（1080x1920）を `assets/instagram/` にコミット・push し、SHA 固定 raw URL を作る。
2. 画像をユーザーに提示して承認を得てから `post_type=story` で起動する。
3. **弔事（お見舞い・追悼）のストーリー**は、QR・LP リンク・CTA・ハッシュタグ・絵文字を一切入れない。ブランドカラー（青/ネイビー）も使わず明朝体（Noto Serif JP）で組む。実例は `scripts/make_condolence_story.py`（暖色グレージュ背景、ロゴ＋「RoomRadar 運営」の署名、上下の安全マージン 150px/240px、Playwright（ブラウザは `scripts/_browser.py` が探す）で `assets/instagram/kumamoto-condolence-story.png` を出力）。新しい弔事は同スクリプトを雛形に文面だけ差し替え、文面もユーザーに確認してから生成する。

## 手順D: リール投稿（2026-10〜）
1. 動画は 1080x1920・30fps・H.264（yuv420p、`-movflags +faststart`）・AAC ステレオ 128kbps の mp4 にする。カバーは 1080x1920 の JPEG。どちらも `assets/instagram/` にコミットし、**`main` に push する**。
2. `video_url` は **GitHub Pages の URL**（`https://nu-roomradar.github.io/nust-room-search/assets/instagram/<file>.mp4`）を使う。raw.githubusercontent.com は mp4 を `application/octet-stream` で返すため、`video/mp4` で返す Pages を使う。push 後に Pages の公開（`pages build and deployment` の run）が終わってから起動する。新しいファイル名にすればキャッシュの心配はない。`image_url`（カバー）は手順A と同じ SHA 固定の raw URL でよい。
3. 入力値一式（post_type=reel, video_url, image_url, caption 全文）をユーザーに提示し、承認を得てから起動する。`also_story` はリールでは使われない。
4. 動画は Instagram 側の変換に数分かかる。スクリプトは最大10分待つ。ログ冒頭の `[INFO] <URL> -> 200 video/mp4 …` で、Instagram が取りに行く URL が公開されていたかを確かめられる。
5. BGM は著作権の心配がない自作の音（numpy で合成）か無音にする。既存の曲を入れない。Instagram アプリで曲を付けたいときは、アプリから手で投稿する（API からは Instagram の楽曲を付けられない）。

## 手順E: カルーセル投稿（2026-10-29〜）
1. 画像を2〜10枚、同じ縦横比（例 1080x1350）で作り、`assets/instagram/` にコミット・push する。縦横比は1枚目に合わせて切られるので、全部そろえる。
2. `post_type=carousel`、`image_url` に**SHA 固定の raw URL を並べたい順に空白区切り**で入れる（`scripts/post_to_instagram.py --carousel-urls` に渡る）。`caption` は手順A と同じ規則（`#日大生プロジェクト` は自動付与）。`also_story` はカルーセルでは使われない（ストーリーは手順C で別に出す）。
3. 入力値一式（post_type=carousel, image_url の並び, caption 全文）をユーザーに提示し、承認を得てから起動する。ログに `1枚目のコンテナID` … と `投稿完了！ メディアID` が出る。
4. 「試験運用中・大学公式ではない」の表示は、少なくとも1枚目と最後の1枚に入れる（途中だけ見られることがあるので、できれば全部の画像に）。

## トークン失効（投稿・集計が急に失敗し出したとき）

使っているのは **Instagram ビジネスログイン方式**（実行ログの `[INFO] 使用エンドポイント: https://graph.instagram.com` で確認済み。Facebookページ経由の古い方式ではない）。`IG_ACCESS_TOKEN` は**長期アクセストークンで有効期限は発行から60日**。

1. **まず期限を疑う。** `get_job_logs` の `[ERROR] … type= code= message=` を見る（`OAuthException` / code=190 なら期限切れ・無効）。週次の運用ヘルスチェックも同じ失効を Issue で知らせる。
2. **再発行**（ユーザーの作業。Claude 側からはできない）:
   1. https://developers.facebook.com/apps/ で RoomRadar のアプリを開く
   2. 左メニュー **Instagram** → **API setup with Instagram business login**（日本語UIなら「Instagramビジネスログインを使用したAPIセットアップ」）
   3. **「3. Generate access tokens」**の `@roomradar_nust` の横で **Generate token** → Instagram にログイン → 長いトークンが出る。**画面を閉じると二度と見られない**
   4. 同じ画面の **Instagram account ID** が `IG_ACCOUNT_ID` と一致しているか確認（変わっていなければ触らない）
3. **Secret の差し替え**（ユーザーの作業。MCP ではできない）:
   https://github.com/nu-roomradar/nust-room-search/settings/secrets/actions → `IG_ACCESS_TOKEN` を更新。
   iPad で編集ボタンが出ないときは Safari の「デスクトップ用Webサイトを表示」。
4. **確認**: `gh api -X POST repos/nu-roomradar/nust-room-search/actions/workflows/ops-healthcheck.yml/dispatches -f ref=main -f 'inputs[dry_run]=true'` を回し、
   ログの `Instagram: アクセストークンは有効です` を見る。本番実行（dry_run なし）なら Issue #23 系が自動で閉じる。
5. 失敗した run を `gh api -X POST repos/nu-roomradar/nust-room-search/actions/runs/<run_id>/rerun-failed-jobs` で再実行するか、改めて起動する（再起動前にユーザー確認）。

**自動更新が入っている（2026-09〜）**: `.github/workflows/ig-token-refresh.yml` が毎月1日に `refresh_access_token` で60日先まで延長し、Secret を書き換える（`scripts/refresh_ig_token.py`）。**通常は人がやることは無い。** 上の手動再発行が要るのは、自動更新が止まっていて**失効まで至った**ときだけ（`code=190`／`既に失効しています`）。
自動更新には `IG_REFRESH_PAT`（Secrets への書き込み権限を持つ PAT）が要る。作り方と失敗時の切り分けは `docs/OPERATIONS.md` の 4.5。

## 手順F: 予約投稿（2026-11-29〜。チャットを開いていなくても、時刻が来たら出る）
運営者の希望（「OK を出しておけば、予約の時間にチャットを開かなくても勝手に投稿されるようにしたい」）で作った。日時を決めて出す投稿は、原則これを使う。
1. **OK は1投稿につき1回、合言葉は「ALLOK」**：動画（または画像）・表紙・キャプション全文・日時を**必ず一度にまとめて**見せ、「ALLOK」と返してもらう（2026-11-29 運営者の決定）。**予約の一覧に入れてよいのは「ALLOK」をもらった一式だけ。**「OK」だけの返事は、その時見せた一部への了解として扱い、一覧には入れない（一式をまとめて見せ直して「ALLOK」をもらう）。分けて何度も聞かない。直しが入ったら、直した一式をもう一度まとめて見せて「ALLOK」をもらう。見せるときは最後に「これで予約してよければ「ALLOK」と返してください」と書く。
2. OK をもらったら、動画・表紙・キャプションのファイルを main に置く（リールは Pages の URL、表紙は SHA 固定の raw URL。md5 で突き合わせる）。
3. `data/instagram_queue.json` の `posts` に1件足して main に push する。項目：`id`・`at`（`2026-12-04T15:40:00+09:00` の形）・`post_type`・`video_url`・`image_url`・`caption_file`（main にあるキャプションのファイル）・`approved`（いつ何に「ALLOK」をもらったか）・`status: "pending"`。**一覧に入れてよいのは「ALLOK」済みのものだけ**（入っていること＝ALLOK 済み、という決まり）。
4. `.github/workflows/instagram-scheduled.yml` が一覧を見て、時刻を過ぎた `pending` を1件ずつ出す（`scripts/post_scheduled.py`）。**GitHub の schedule（10分ごと）は混むと数時間に1回まで間引かれる**ので、予約を入れたら、その時刻の1〜2分後に動く Claude の予定（send_later）も入れる。予定では一覧の `"kick"` を今の時刻に書き換えて main に push するだけ（push で予約投稿のワークフローがすぐ動く。投稿の起動の確認は出ない）。時刻から6時間以上たったものは出さずに `stale` にする。
5. 結果は一覧の `status` に残る（`posted` ならメディアID、`failed` なら理由）。`failed` は自動でやり直さない。原因を見て運営者に伝え、出し直すならもう一度 OK をもらう。
6. 取りやめるときは `status` を `canceled` にして push する。中身や時刻を変えるときは、変えた一式に「ALLOK」をもらってから書き換える（取りやめだけは「やめて」の一言でよい）。
7. 投稿のあとは、README（`assets/instagram/cm/README.md`）に投稿日時とメディアIDを書き足す（次にこのチャットで作業するときでよい）。
   - **リールのストーリーは、運営者がアプリで手でシェアする**（2026-11-29 運営者の決定）。リールが出たと報告するときに「アプリでこのリールをストーリーにシェアしてください（紙飛行機 →「ストーリーズに追加」）」と一言添える。API からはリールをシェアしたストーリー（押すとリールに飛ぶもの）を出せないため。
8. いきなり出すとき（予約しない）は、これまでどおり手順D（instagram-post.yml を起動。起動の前に確認が出る）。
