# RoomRadar — プロジェクト指示

日本大学理工学部の空き教室検索サービス。学生開発・**試験運用中のサービスで、大学公式ではない**（自主創造プロジェクトの一環）。ユーザーとのやり取りは日本語で行う。運営者は iPad から Claude Code on the web だけを使う（ローカル端末は無い。GitHub の操作は `gh api`（REST）で行う。組み込みの GitHub MCP ツールは 2026-12 に廃止された。`gh api` が 403「GitHub access to this repository is not enabled」になるセッションでは Actions・Issue を見られないので、黙って飛ばさず運営者に伝える。main の状態は `git fetch origin main` で見られる）。

## 構成と配信先

- リポジトリは Organization **`nu-roomradar`** 所有（2026-08、個人アカウント名がLPのURLに露出していたため移管）。セッションの `origin` が旧個人アカウントを指していてもリダイレクトされる。
- `app.py` — Flask検索アプリ本体。**Render**（https://nust-room-search.onrender.com ）でホスティング。Renderの参照元は `nu-roomradar/nust-room-search` の `main`。**Render の自動デプロイは切ってあり、`render-deploy.yml` が main のアプリの変更を授業のない時間（月〜土 20:30 以降・朝 9:00 まで・日曜）にだけ Deploy Hook で反映する**（2026-10-26。授業中に入った変更はその夜 20:30 以降に。定期実行は2時間おき。`docs/OPERATIONS.md` 4.10）。
- `index.html` / `about.html` / `intro.html` / `dashboard.html` — LP（紹介ページ）とその「このサービスについて」（運営・データ・情報の扱い・開発メンバー・校舎の模型。2026-11-07 に LP から分けた。CSS は `assets/lp/lp.css` を共有）、はじめての人が2分で読める紹介（`intro.html`。2026-11-20、12/12 の交流会で URL を渡すために作った。日本語だけ。利用の数字・船橋・先の約束は書かない）と運営用アナリティクス。**GitHub Pages**（https://nu-roomradar.github.io/nust-room-search/ ）で配信。
- `schedule_final.db` — 時間割DB。**複数年度を同居させ、`年度` 列を持つ**（`schedules.年度` / `classrooms.年度`）。教室は年度で増減するので、教室マスタも年度ごと。アプリは年度と学期を利用者に選ばせ、既定は「いまの年度・いまの学期」。原本は `data/source/<年度>/` の `<区分>_<学部>_<学科>_..._時間割表N面_*.xls`（教務ページ配布の時間割表。区分 1=理工学部 2=短期大学部 3=博士前期 4=博士後期）。原本が入っている年度フォルダを**全部**読む（`--year` で1年度に絞れる）。`python scripts/build_schedule_db.py --report` で原本から作り直せる。既定では本番DBを上書きせず `schedule_final.new.db` に出す。教室名は**全角・半角の違いを NFKC で統一**し、「1456/7/8」のような**合同教室の略記は 1456・1457・1458 に分けて**入れる（2026-09、ユーザー指示。`build_schedule_db.py` の規則D・`ROOM_FIXES`）。本番DBは全区分のビルド結果と完全に一致する（`test_full_build_reproduces_production_db_exactly`）。差し替え時は `tests/test_schedule_db.py` と `tests/test_build_schedule_db.py` が検査する。手順は `docs/OPERATIONS.md`。
- **短期大学部は船橋校舎を理工学部と共用している。** 短大の授業が入った教室を「空き」と出さないよう schedules には取り込むが、**教室マスタ（検索結果に出る教室）は理工学部・大学院からだけ作る**（短大専用教室は行っても使えるとは限らないため安全側に倒す）。この方針を変えると空き判定の意味が変わるので、変更前にユーザーに確認する。
- `school_bookings.py` — 教務課の教室使用予定（授業以外の予約）を取り込み、その時間帯の教室を「空き」に出さない部品。**仮の実装**で、環境変数 `SCHOOL_BOOKINGS_URL`／`SCHOOL_BOOKINGS_FILE` が無ければ何もしない（2026-10-22。データの形式が学生課から来たら最終調整して出す）。**2026-12-06 から、学生課にもらった閲覧用の ID で「教室予約状況」のサイトを1日6回読む形を足した**（Render の環境変数 `SCHOOL_BOOKINGS_URL`・`SCHOOL_BOOKINGS_ID`・`SCHOOL_BOOKINGS_PASSWORD` があるときだけ動く）。**このサイトは一般の学生が見られないもの。場所・ID・画面・中身を、アプリ・LP・Instagram・リポジトリに出さない。** 予約者名などは読んだその場で捨て、データはリポジトリにもディスクにも置かない。手順は `docs/OPERATIONS.md` 4.9。
- `data/classes_<年度>.csv` — 授業の生データ一覧（`python scripts/export_classes.py` で年度ごとに生成）。DB が捨てている **時間割CD・単位・対象学年・教員名** も入っている。アプリは読まない（検索が使うのは `schedule_final.db` だけ）。
- `reports.db` — 「実は使われていた」報告の揮発データ（実行時に自動生成）。**コミットしない**（.gitignore済み）再デプロイで消える。反映は自動で授業のない時間にずれるので、main への push は授業中でもよい。**授業中に force で即時反映するときだけ、報告が消えることをユーザーに伝えてから行う**（永続ディスクは付けない方針）。**運営者が Render の Auto-Deploy を Off にし、Secrets に `RENDER_DEPLOY_HOOK` を入れるまでは、従来どおりアプリに影響する push を授業時間外にする**（設定済みかは Actions の「検索アプリを Render に反映」が成功しているかで分かる）。仮予約（`reservations.db`）は 2026-10 に廃止した（ルール3）。
- **テスト運用（2026-10-13〜12-19、暫定）**：理工学部学生課と協議のうえ実施。対象は駿河台キャンパス（タワースコラ・駿河台校舎）。**船橋校舎は学生課の管轄外**のため、LP・ポスターなどの周知物にも検索画面にも出さない。**2026-12-06（v2.10.0）から、検索に出すのは学生課から示された範囲の45室だけ**（船橋校舎・タワー・スコラ7階以上・製図室・範囲に無い教室は出さない。2026-12-05 の学生課の正式なメールによる。決まりは `room_scope.py` の1か所。時間割DBの行は短大の判定にも使うので消さない。範囲を変えるときはユーザーに確認する。`docs/OPERATIONS.md` 8.）。企画書・窓口は `docs/OPERATIONS.md` 2.
- `data/instagram_*` — Instagram の投稿ごとの数字。2026-08 にいったん止め、**2026-11-18 に週次の記録として再開**した。`instagram-insights.yml` が毎週月曜 6:17 JST に取り、投稿の傾向を見て次の投稿に生かす改善のサイクルに使う（ストーリーは取らない。`docs/OPERATIONS.md` 4.12、分析は `/instagram-review`）。
- `data/ga4_*` — GA4 の利用状況。`ga4-weekly.yml` が毎週月曜 6:07 JST に直前1週を `data/ga4_weekly.md`（表）に追記する（2026-10 再開。テスト運用の利用データ。Secrets と設定は `docs/OPERATIONS.md` 4.6）。

## 守るべきルール

1. **「試験運用中・大学公式ではない」表記を消さない**: 検索アプリの画面（`templates/index.html`・`room.html`・`room_search.html`）・LP（`index.html`・`about.html`・`intro.html`）・dashboard.html・ポスターに常設。誤認防止のため必須。文言は 2026-10-22 に理工学部学生課が提案したもの（「本サービスは、学生が「自主創造プロジェクト」の一環として開発・運営している試験運用中のサービスです。大学が公式に提供するサービスではありません。」）にそろえる。動画・Instagram も同じ趣旨にする。
2. **Instagram投稿キャプションには `#日大生プロジェクト` が必須**（自主創造プロジェクトの規定）。`scripts/post_to_instagram.py` が自動付与するので、この機構を壊さない。ストーリーズにはキャプション自体が無いので対象外。
3. **仮予約は廃止（2026-10、学生課との協議）。再導入しない**: 公開文言で「予約」「確保」と書かない。後継の「利用人数の目安」（授業のない教室を何人くらいが使っているかの共有）は裏で作ってよいが、**公開は学生課の了承を得てから**（2026-11-11 運営判断：テスト運用中は出さず、結果報告で「次にやりたいこと」として提案する。それまでは 2026-10-20 の方針で「テスト運用中に新機能として出す方向」だった）。人数は大まかな段階で示し、一人で使っている人が分からないようにする（安心感。`docs/OPERATIONS.md` 2.5）。
4. コミットは `git config user.email noreply@anthropic.com && git config user.name Claude` で行う（Verified表示のため）。
5. **本番（`main`）に出す前に、運営者の確認と承認を取る**（2026-09 ユーザー指示）。利用者に見える変更（アプリ・LP・ダッシュボード・時間割DB）は、まず作業ブランチにコミット・push し、変わる画面のスクショ（390px と PC 幅。`/verify-ui`）を SendUserFile で送り、何が変わるか・判断が要る点を伝える。**「OK」と明示されてから** `main` に push する。直しを頼まれたら直して再提示する。承認されたらすぐ main に出してよい（アプリの反映は授業のない時間に自動でずれるので、授業中に出したら「反映は今夜 20:30 以降」と伝える）。docs・テストだけの変更はこの確認なしでよい（Render は作り直さない）。
6. **利用者に見える変更には版番号 vX.Y.Z を付ける**（2026-11-16〜。X＝節目は運営者の指示でだけ上げる、Y＝新しくできること・新しいページ・見た目の刷新・範囲の変更、Z＝直し）。ルール5の確認で「出せば v○.○.○ の見込み」と添え、main に出したらその日のうちに `docs/CHANGELOG.md` の先頭に足す。番号の元はリポジトリ直下の `VERSION` で、全ページの足元と about の「バージョン」に出している（上げるときに直す所は 4.11。`tests/test_version.py` が一致を検査）。決まりと境界の例は `docs/OPERATIONS.md` 4.11。2026-12-20 時点は v2.11.2。

ルール1・2は `.claude/hooks/guard-notices.py` が機械的に検査する（編集前・`git commit`/`push` 前・応答終了前）。CLAUDE.md の指示だけでは強制力がないため。判定は「コミット済みより出現数を減らさない」。表記を意図的に減らす・変えるときは、ユーザーの指示のもとで空ファイル `.claude/guard-relax` を置き（作業後に削除）、フレーズ自体を変えるなら同ファイルの `GUARDED` も更新する。
`.claude/settings.json` の permissions で、秘匿ファイルの読み取りと強制 push は拒否。コマンド実行・編集・`git push` は確認なしで通す（2026-09 ユーザー指示。本番反映の歯止めはルール5の運営者承認で行う）。**確認が出るのは Instagram 投稿（投稿スクリプトと GitHub Actions の起動）だけ**。

## 手順書（skills）

手順の詳細は `.claude/skills/` にあり、CLAUDE.md には書かない。該当する作業では必ず読む。

- `/instagram-post` — フィード／ストーリー／リール投稿、告知ストーリーの目視確認フロー、キャプション規則、弔事ストーリー、トークン失効時の対処
- `/instagram-review` — Instagram の投稿の数字（`data/instagram_*`）から伸びた投稿と傾向を見つけ、次の投稿の案と試しを決める改善のサイクル。結果は `docs/instagram_review.md` に残す
- `/make-poster` — ポスター生成（正式版／静か版、PDF/PPTX）、必須要素、QR の実物デコード確認
- `/verify-ui` — 画面変更後の Playwright スクショ（PC幅・390px）と表記の目視確認
- `/make-video` — Instagram 用の動画（リール・CM）づくり。ルール、HyperFrames の使い方とこの環境での注意、AI 動画の扱い、音、確認、保存。**動画の依頼では `/hyperframes` より先に読む**
- `/hyperframes` ほか `hyperframes-*`・`general-video`・`product-launch-video` — HeyGen の HyperFrames（HTML＋GSAP で動画を書き出す、Apache-2.0）の公式スキル。2026-10 に `npx skills add heygen-com/hyperframes` で必要な分だけ導入（`skills-lock.json`。更新は `npx skills update`）

## 環境の癖

- この環境から github.io・onrender.com 等の公開URLへの到達はプロキシに阻まれる。公開URLの表示確認はユーザーに依頼する。raw.githubusercontent.com は到達可。
- `pip install -r requirements.txt` が debian 製 blinker と衝突する場合は `--ignore-installed blinker` を付ける。
- Playwright のブラウザは preinstall 済み（`/opt/pw-browsers/chromium`。フォルダ名の番号 `chromium-<番号>` は環境が作り直されると変わるので決め打ちにしない。スクリプトは `scripts/_browser.py` の `find_chrome()` で探す）。`playwright install` は不要。
- ネットワークは Custom（既定のパッケージ類＋ `unsplash.com`・`*.unsplash.com`・`*.pexels.com`・`*.wikimedia.org`。2026-10-17 追加）。`cdn.jsdelivr.net` と Google Fonts は届かないので、JS は npm から取って同梱し、フォントはローカルのファイルを使う（`/make-video`）。
- Instagram の長期アクセストークンは約60日で失効する。`ig-token-refresh.yml` が毎月1日と15日に自動延長するので（2026-12-29〜。それまでは1日だけ）通常は人の作業は不要。投稿が急に失敗し出したらまず自動更新が止まっていないかを見る（`docs/OPERATIONS.md` 4.5）。

## 運用の自動化

- `.github/workflows/instagram-scheduled.yml` が10分ごとに `data/instagram_queue.json` を見て、運営者が「ALLOK」を出した予約の投稿を時刻が来たら出す（2026-11-29〜。チャットを開かなくても出る。一覧に入れてよいのは、動画・表紙・キャプション・日時の一式にまとめて「ALLOK」をもらったものだけ。手順は `/instagram-post` の手順F）。
- `.github/workflows/ops-healthcheck.yml` が毎日1回（2026-12-29〜。それまでは毎週月曜）、本番URLの応答と必須表記・Actions の失敗・トークンの有効性と延長の間隔・Instagram の予約投稿が出たか（`data/instagram_queue.json` の failed・stale・時刻を過ぎた pending）を検査し、異常なら Issue を開く（復旧で自動クローズ）。`ci.yml` が push/PR で構文チェックと `tests/` を回す。
- public リポジトリは60日間コミットが無いと GitHub が schedule 実行（ヘルスチェック含む）を止める。止まると自分では検知できない。
