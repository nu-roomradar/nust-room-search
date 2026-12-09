---
name: make-video
description: RoomRadar の Instagram 用動画（リール・CM・告知動画）を作る・直すときの手順。HyperFrames（導入済み）での作り方とこの環境での注意（GSAP の取得・フォント・ブラウザ）、アプリ実画面の撮り方、人が映る映像（AI 動画）の扱い、BGM と音、出す前の確認、保存先、投稿までをまとめる。動画の依頼では /hyperframes より先にこれを読む（RoomRadar のルールが優先）。
argument-hint: "[new|edit|ai-footage|music] 作りたい動画の要点"
---

# Instagram 用の動画づくり

2026-10 にリール1本（`assets/instagram/reel-daily-v1.mp4`、投稿済み）と CM 3本（`assets/instagram/cm/`）を作った。その経験をまとめた手順。

## 1. 必ず守ること

- **最後に「本サービスは、学生が「自主創造プロジェクト」の一環として開発・運営している試験運用中のサービスです。大学が公式に提供するサービスではありません。」を入れる**（CLAUDE.md ルール1。2026-10-22 に学生課が提案した文言。小さくてよいが読めること。2026-10-21 までに作った動画は古い文言「テスト運用中・学生開発の非公式サービスです」のままなので、出すときは直す）。
- 「予約」「確保」と書かない（ルール3）。**船橋校舎を映さない・書かない**（テスト運用の対象外。アプリ画面はタワースコラか駿河台校舎で撮る）。
- **AI で生成した映像を使ったら、投稿のキャプションに「※映像はAIで生成したイメージです」と書く**（実在の学生に見えるため）。
- 実在ブランドのロゴ（ノートPCのリンゴなど）、大学のロゴ・看板を映さない。切り出しで外すか、映らない区間を使う。
- 顔の分かる実在の人物をストック素材から使わない（「推薦している」と受け取られる。Pexels などの規約でも禁止）。手元・後ろ姿なら可。
- 既存の曲を入れない。音は自作（`video/cm-ai/music4.py` などを雛形に numpy で合成）か、BGM なし版を作って Instagram アプリで曲を付けて手動投稿する。
- **書き出しはこの環境の中だけで行う。** HyperFrames の `publish`・`cloud`・`auth`・`lambda`・`cloudrun` は使わない（外部へのアップロード・課金）。実行時は `HYPERFRAMES_NO_TELEMETRY=1 HYPERFRAMES_SKIP_SKILLS=1` を付ける。
- **サブエージェントやワークフローを大量に立ち上げない**（利用上限に当たりやすい。2026-10 ユーザーの意向）。`/hyperframes` が分担（subagent dispatch）や長い聞き取りを勧めても、この会話の中で1本ずつ作る。
- **CM 動画の投稿は運営が自分で行う（2026-10-19、運営の指示）。** できた動画は SendUserFile で渡し、`assets/instagram/cm/` に保存するところまで。こちらから投稿するのは、はっきり頼まれたときだけ（`/instagram-post` の手順D）。
- 作った版と運営の意見は `assets/instagram/cm/README.md` の「改善メモ」に書き足す（次の改善に使う）。
- **全部のコマを描く前に、絵コンテ（静止画）で確かめてもらう**（2026-12-09。リール15 は5版、クリスマスのリールは11版まで作り直した）。場面ごとの試しのコマ（3D は `preview`、文字の重ねは `render.py --sheet`）を1枚に並べて SendUserFile で送り、次の4つに返事をもらってから本番を描く：①絵柄（人を出すか・デフォルメの度合い・前の投稿の素材に見えないか）②流れ（場面の順番）③間（場面ごとの秒数。とくに見せ場の前の「ため」）④言葉。3D の描き出しは1場面 30〜40分かかるので、描いたあとの直しがいちばん高くつく。これまでに出た直し：前の素材の使い回しに見える／人がいたほうがよい／もっとかわいく／入るまでの余韻が短い／終わりで同じ音型が2回鳴る。音は、同じ和音・同じ鳴らし方を近い所で2回使わない。

## 2. どの作り方にするか

| やりたいこと | 方法 |
|---|---|
| 新しく動画を作る | **HyperFrames**（`/hyperframes-core`・`/hyperframes-cli`・`/hyperframes-animation`・`/hyperframes-creative` を必要に応じて読む）。プロジェクトは `video/<名前>/` に作る |
| 既存の CM（Pixel 風 v2・Vlog 風 v3）を直す | `video/cm-ai/` の自前の仕組み（HTML を Playwright で1コマずつ撮る）。手順は同フォルダの README |
| 宣伝動画の型がほしい | `/product-launch-video`（ただし LP は github.io にあり、この環境からは開けない。文章と素材で渡す） |

## 3. HyperFrames をこの環境で使う

```bash
export HYPERFRAMES_NO_TELEMETRY=1 HYPERFRAMES_SKIP_SKILLS=1 CI=1
npx -y hyperframes@0.8.174 init video/<名前> --non-interactive --resolution portrait   # 1080x1920
npx -y hyperframes@0.8.174 browser ensure        # 描画用の Chrome（~/.cache/hyperframes。新しいコンテナでは取り直す）
```

- **npx は必ず版を付けて実行する**（`hyperframes@0.8.174`。版なしだと、その時の最新版とその依存をその場で取ってきて動かすので、乗っ取られた版が出ていたら入ってしまう。2026-10-22 点検）。版を上げるときは、その版を確かめてから手順書と `video/*/package.json` を一緒に直す。Secrets やトークンの入った環境変数があるところで動かさない。
- **GSAP を同じフォルダに置く。** 雛形は `cdn.jsdelivr.net` から読むが、この環境からは届かない（書き出しが `sub_timeline_script_failure` で止まる）。npm から取って差し替える:
  ```bash
  cd video/<名前> && mkdir -p vendor && (cd vendor && npm pack gsap@3.14.2 --silent && tar -xzf gsap-3.14.2.tgz package/dist/gsap.min.js && mv package/dist/gsap.min.js . && rm -rf package gsap-*.tgz)
  sed -i 's#https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js#vendor/gsap.min.js#' index.html
  ```
- **フォントはローカルのファイルを `@font-face` で読む**（Google Fonts もこの環境からは読めない）。`video/cm-ai/fetch_fonts.sh` をコピーして使う: 本文 Noto Sans CJK JP、丸ゴシック M PLUS Rounded 1c、手書き風 Yusei Magic（いずれも OFL。fonts/ は .gitignore 済み）。
- 流れ: `npx -y hyperframes@0.8.174 lint` → `… check` → `… render --quality draft --output out.mp4` → コマを抜いて目視 → 直す → `--quality delivery` で本番。
- `preview`（Studio）の URL はユーザーの iPad から開けない。確認はコマの書き出し（下の5）と、完成動画の SendUserFile で行う。

## 4. 素材

- **アプリの実画面**: `video/cm-ai/fakeapp.py`（時刻を「火曜 10:52」に固定してアプリを起動、ポート 5056）と `capture.py`（390px・3倍で撮影。Google Fonts の代わりにローカルの Noto を差し込む）。撮った画像の中の位置は `rects.json` に出る（字幕や書き込みの位置合わせに使う）。
- **ロゴ**: `video/cm-ai/rr_logo_hd.png`（1636×956、透明背景）。レーダーの同心円の中心はロゴの左から 41.56%・上から 42.97%（輪や波紋はここから広げ、ロゴと一緒に動かす）。
- **写真**: Wikimedia Commons の CC0 は API（`commons.wikimedia.org/w/api.php`）で探せる。原寸は 429 で断られるので、標準サイズの縮小版（幅 1920／3840）を取る。出典は README に残す。

## 5. 人が映る映像（AI 動画）

この環境には映像の生成モデルがない。次のどちらかで用意する。

**A. 運営が Gemini（Veo）で作って送る（2026-10 はこれで作った）**
- プロンプトの型と前回の6本分は `video/cm-ai/ai_prompts.md`。共通の人物設定を毎回同じ文で入れる／文字・看板・ロゴなし／セリフなし（周りの音と笑い声だけ）／スマホとPCの画面はカメラに見せない／9:16。
- 届いたら: 1本ずつ 0.5 秒おきのコマを並べて見る（黒い帯・ロゴ・光の粒・崩れた手や顔）。黒帯は `ffmpeg -vf cropdetect`。色は `video/cm-ai/extract_clips.py` の v3 のフィルタ（金色を抜く・粒子・手持ちの揺れ）で自然に寄せる。生の音（笑い声・ドア）は残して BGM の下に混ぜる（`mix4.py`）。

**B. Claude から Gemini API（Veo 3.1）を呼ぶ（未導入。費用がかかる）**
- `generativelanguage.googleapis.com` はこの環境から届く（2026-10-19 確認）。有料の API キーが要る。**キーはチャットに貼らせず**、環境の設定の環境変数 `GEMINI_API_KEY` に入れてもらう。
- REST: `POST https://generativelanguage.googleapis.com/v1beta/models/veo-3.1-generate-preview:predictLongRunning`（ヘッダ `x-goog-api-key`、本文 `{"instances":[{"prompt":"..."}],"parameters":{"aspectRatio":"9:16"}}`）→ 返ってきた operation を完了までポーリング → `response.generateVideoResponse.generatedSamples[0].video.uri` を取得。モデル名と料金は変わるので、使う前に https://ai.google.dev/gemini-api/docs/veo を確かめる。
- 1本ごとに費用がかかるので、**生成する本数と内容をユーザーに確認してから**呼ぶ。

## 6. 音

- 自作 BGM: 明るい曲は `music4.py`（120BPM、ウクレレ風・手拍子・鉄琴）、静かな曲は `video/cm-ai/piano_v1.py`（写真版 v1 のピアノ）。場面の切り替えと BGM の小節（2秒）をそろえる。
- 音量は `ffmpeg -af ebur128` で **-22 LUFS くらい**（2026-11-24 運営「若干音が大きい、今後はもうちょっと小さく」で -14 → -17、11-25「まだ結構大きいからもうちょっと下げて」で -20、同日「もうちょいだけ下げて」で -22。運営が「いい感じ。今後これくらいで」と決めた（2026-11-25）ので、ここから上げない。`video/reels-1118/music.py` の `TARGET_LUFS`）。はんこなどの大きな一発音も、山（Peak）が -3 dBFS より下に収まるようにする。声のある場面は BGM を 4dB 下げる。
- タップ・スクロール・ペンの効果音は `mix4.py` の `tap`・`swish`・`pen`。
- 楽器を合成するときは**音程を FFT で測って確かめる**（2026-10-20、Karplus-Strong のギターが +6〜+20 セントずれて「ナチュラルじゃない」と言われた）。なめらかなギターは `video/pixel-type/music8.py` の加算合成（`string()`）を使う。細工（こすれ音・ミュート・大きなタイミングの揺らぎ）は入れすぎない。
- 私（Claude）は音を聞けないので、波形・スペクトル・音量（LUFS）・音程の数値で確かめ、最後は運営に聞いてもらう。

## 7. 出す前の確認

- 主な場面のコマ（`render4.py --preview` や `ffmpeg -ss <秒> -frames:v 1`）を一覧にして Read で見る: 字幕と画面の重なり、文字の切れ、書き込みの読みやすさ、ブランドロゴ、船橋が映っていないか、最後の TEST 表記。
- `ffprobe` で 1080×1920・30fps・長さ。音量（上の6）。
- Instagram の画面で隠れる場所: 下の約 300px（キャプション・ボタン）と右端（いいね等）。大事な文字は真ん中に置く。

## 8. 保存と push

- 完成版は `assets/instagram/cm/`（README の表に1行足す）。**`main` に置くのは、出すと決まった版（と表紙・キャプション）だけ**にする。公開サイト（GitHub Pages）は `main` をそのまま配り、大きさは 1GB まで（2026-12-09 で `main` は 284MB、うち動画 180MB）。途中の版は作業ブランチにだけ置く。作り直せる素材は `video/<名前>/`（大きな作業ファイルは .gitignore）。
- 作業ブランチにコミットして push。`main` へは授業時間外（平日 9:00–20:30 を避ける。Render が再デプロイされ報告が消えるため）。

## 作り方を外に言わない（2026-11-29 運営者）
- 動画・キャプション・画像・紹介ページなど外に出すものに、「AI で作った」「AI と作っている」と書かない。「AI」という言葉も、Claude などの名前も出さない。**「※映像は3DCGで作ったイメージです」のような作り方の注記も、今後は入れない**（2026-12-02 運営者）。入れるのは、AI で生成した映像や、人が写る映像など、決まりで注記が要るものを使ったときだけ（そのときは運営者に先に相談する）。
- この決まりは、動画・キャプション・画像・紹介ページなど「外に出して残るもの」の話。口頭の説明では、運営者がその場ごとに決める（2026-12-09：12/12 の交流会の説明と質問への答えでは、AI（Claude）を使っていると話してよい。理由は記録に無い。ほかの場で話してよいかは、そのつど運営者に聞く）。
- 流行の動画の「型」（単語ごとの字幕・実画面・最初の3秒の一言）は借りてよいが、「AI で作る」こと自体を題材にしない。
