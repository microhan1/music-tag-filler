# 音楽タグ補完 (Music Tag Filler)

<img src="assets/icon.png" width="96" alt="icon">

[한국어](README.md) · [English](README.en.md) · [中文](README.zh-CN.md)

> **ファイルはインターネットに送信されません。** 検索語と音声指紋（数字の列）だけを送ります。新しいバージョンの確認だけは例外です（ツール名とバージョンのみ、1 日 1 回、設定でオフ）。

タイトル・アーティスト・アルバム・ジャケットが空の mp3 / flac / m4a / ogg をドロップすると、上段にファイル内の情報、下段に iTunes・MusicBrainz・AcoustID で見つかった候補を表示し、選んだ候補をファイルに書き込みます。サーバーなし（新しいバージョンの確認だけは例外、オフにできます）、インストールなし、保存を押すまでファイルには触れません。

![上下二段の画面](assets/screenshot.png)

## ダウンロード

- **実行ファイル**: [Releases](https://github.com/microhan1/music-tag-filler/releases) から `music-tag-filler.exe` を取得してダブルクリック。インストール不要です。（署名なしのため SmartScreen が警告する場合は「詳細情報 → 実行」）
- **ソースから実行**:

```bash
pip install -r requirements.txt
python main.py
```

- **exe を作る**: `build.bat`（PyInstaller の 1 ファイル exe）。起動中に表示する画像 `assets/splash.png` は `--splash assets\splash.png` で同梱し、`python assets/make_splash.py` で作り直せます。

## 使い方

1. 音楽ファイルまたはフォルダをウィンドウにドロップします。ファイル名から `アーティスト - タイトル` を読み取り、すぐに検索が始まります。
2. 下の表で候補を選び、**選択を適用**（またはダブルクリック）を押します。変わった欄は黄色になり、手で直すこともできます。
3. **保存**を押します。元のタグは `<ファイル名>.tagbak.json` に残り、**元に戻す**でバイト単位まで復元できます。

複数ファイルを入れると各ファイルを検索し、一致度 90 以上の先頭候補を自動選択（灰色チェック）します。一覧を確認してから**すべて保存**を押してください。`track01.mp3` のような名前のファイルは**音で探す**を押します。

**ジャケットの一括登録**：アルバムフォルダのように複数のファイルを入れると、ジャケットのプレビューの下に**このジャケットを全曲に**ボタンが表示されます。

1. ジャケットのあるファイルを選びます。候補の適用、**ジャケット画像を選ぶ**、画像をジャケット欄にドロップして入れたものでも構いません。
2. **このジャケットを全曲に**を押して確認すると、一覧の他のファイルすべてに同じジャケットが入ります。
3. **すべて保存**を押すとファイルに書き込まれます。元に戻すはファイルごとにそのまま使えます。

**ジャケットのない曲だけ検索**：ジャケットのボタンの下にあるこのチェックをオンにしてからファイルやフォルダを入れると、ジャケット（アルバム画像）がすでに入っている曲は一覧に入らず、検索もしません。サブフォルダも同じように絞り込み、タイトルやアーティストがそろっていてもジャケットがなければ一覧に入ります。スキップした曲数はステータス行に出ます。同じアルバムの曲なら、続けて**このジャケットを全曲に**→**すべて保存**でジャケットだけをまとめて入れられます。最初はオフで、オンにすると次に開いたときもオンのままです。

**ジャケットだけ入れる**：すぐ下にあるこのチェックをオンにすると、候補を適用したときにジャケット（アルバム画像）だけが変わり、タイトル・アーティスト・アルバムなどの文字欄はそのままです。識別子と歌詞も入れず、ファイル名も変えません。その間**保存時にファイル名も変更**と**歌詞も入れる**は灰色になります。自分で直した欄は保存されます。検索したあとでオンにしても構いません。候補から入った文字は元に戻り、保存する前にオフにすると入り直します。自動選択は、すでにあるジャケットを変えません。最初はオフで、オンにすると次に開いたときもオンのままです。

アーティストやジャンルが複数入っているファイルでは、画面には最初の値だけが出ます。変えていない欄は残りの値もそのまま保存し、変えた欄は新しい値ひとつになります。

```bash
python main.py song.mp3                      # 番号付きの候補を表示して選ばせる
python main.py music_folder --auto --rename  # 一致度 90 以上なら確認せず保存し、改名も行う
python main.py music_folder --auto --lyrics  # 歌詞のないファイルには歌詞も入れる
python main.py music_folder --auto --only-missing-cover  # ジャケットのないファイルだけ検索し、スキップした数を表示
python main.py music_folder --auto --cover-only  # ジャケットのないファイルにジャケットだけを入れる（--rename、--lyrics とは同時に使えない）
python main.py song.mp3 --undo               # バックアップから元のタグに戻す
```

`python main.py --help` は OS の言語（한국어 · English · 中文 · 日本語）でオプションを表示します。

exe も同じ引数を受け付けます（`music-tag-filler.exe song.mp3 --auto`）。ただしウィンドウモードでビルドしているため、環境によってはコンソールに出力が表示されません。その場合は出力をファイルに向けるか（`> log.txt`）、ソースから実行してください。引数があっても出力先のコンソールが無いときは、そのファイルを読み込んだ画面が開きます。

テストは `pip install -r requirements-dev.txt` の後 `python -m pytest tests` で実行します。フィクスチャは `samples/` の音源を使います。

## 歌詞を入れる

オプション行の **歌詞も入れる** をオンにすると、保存時に歌詞のないファイルへ歌詞を入れます。既定はオフです。初めてオンにしたときと、横の **!** ボタンを押したときに注意事項が表示されます。

- 歌詞は [LRCLIB](https://lrclib.net/) から取得します。利用者が登録した無料の歌詞集で、送るのは曲名・アーティスト・長さだけです。
- すでに歌詞があるファイルには触れません。歌詞のためだけに保存したファイルで歌詞が見つからなければ、ファイルには何も書きません。
- 歌詞欄に `[COWON S9]`・`[3 LINES]` のようなプレーヤーの記号だけがある場合は空欄として扱い、歌詞を入れます。画面には「歌詞ではなく表示用の記号だけ · 空欄として扱います」と表示され、「元に戻す」で元の記号に戻ります。歌詞が見つからなければ記号はそのままです。
- 間違った歌詞より空の歌詞のほうがよいという方針で、次がすべて満たされたときだけ入れます。
  - アーティストが一致する。タイトルだけ同じ別の歌手の曲は使いません。
  - バージョンが一致する。`Instrumental`・`Off Vocal`・`Karaoke` や `TV size` の表記が両方にあるか、両方にないこと。インストのファイルは検索もしません。
  - 長さの差が 3 秒以内で、タイムスタンプ付きの歌詞なら曲の終わりを超えないこと。
  - 同じ曲として登録された歌詞どうしの内容が一致する。同じ文を何度も登録したものは 1 件と数えます。食い違えば入れません。
  - 日本語の原文とそのローマ字表記の登録が両方ある場合は原文を使います。ローマ字表記しかなければローマ字の歌詞が入ります。
  - 登録が 1 件だけでタイムスタンプもなく照合できない場合、曲の長さに対して歌詞が長すぎるとき（1 秒あたり 12 文字超）は入れません。87 秒のイントロに別の曲の歌詞全体が登録されていた例がありました。
- タイムスタンプのない通常の歌詞だけを入れます。
- LRCLIB で「歌詞なし」とされた登録しかない場合は入れず、そう表示します。歌詞のある曲がそう登録されている例があったため「インスト」とは呼びません。
- ファイル情報の下の **歌詞:** 行に結果が出ます。歌詞があれば **歌詞を見る** で内容を確認できます。
- LRCLIB サーバーはよく混雑します。少し待って再度問い合わせ、それでも失敗したらタグだけ保存して「サーバーが混雑」と表示します。もう一度保存すると再検索します。5 曲続けて失敗すると、その保存では歌詞の検索をやめます。
- 「元に戻す」で歌詞を入れる前のファイルに戻ります。
- 歌詞には著作権があります。個人で所有するファイルだけに使い、歌詞入りのファイルを共有しないでください。

| 形式 | 歌詞タグ |
| --- | --- |
| mp3 | `USLT` (言語 `und`) |
| flac · ogg | `LYRICS` (読み込み時は他のソフトが書く `UNSYNCEDLYRICS` も歌詞とみなす) |
| m4a | `©lyr` |

## アーティスト識別子

同じ歌手が `岡田 有希子`、`岡田有希子`、`Yukiko Okada` のように別々の表記で保存されていても後で同一人物としてまとめられるよう、保存時に名前とは別に識別子をタグへ書き込みます。タグ名は MusicBrainz Picard と同じなので他のツールでも読めます。

| 内容 | mp3 | flac · ogg | m4a |
| --- | --- | --- | --- |
| MusicBrainz アーティスト ID | `TXXX:MusicBrainz Artist Id` | `MUSICBRAINZ_ARTISTID` | `MusicBrainz Artist Id` |
| アルバムアーティスト ID | `TXXX:MusicBrainz Album Artist Id` | `MUSICBRAINZ_ALBUMARTISTID` | `MusicBrainz Album Artist Id` |
| アルバム（リリース）ID | `TXXX:MusicBrainz Album Id` | `MUSICBRAINZ_ALBUMID` | `MusicBrainz Album Id` |
| 録音 ID | `UFID:http://musicbrainz.org` | `MUSICBRAINZ_TRACKID` | `MusicBrainz Track Id` |
| ソート名（例: `Okada, Yukiko`） | `TSOP`、`TSO2` | `ARTISTSORT`、`ALBUMARTISTSORT` | `soar`、`soaa` |
| iTunes アーティスト ID | `TXXX:iTunes Artist Id` | `ITUNES_ARTISTID` | `iTunes Artist Id` |

- MusicBrainz の候補を適用すると MusicBrainz ID とソート名を、iTunes の候補なら iTunes アーティスト ID を書き込みます。統合された候補は両方を書き込みます。
- アーティストが複数いる場合は ID も複数書き込みます（mp3 は `/` でつなぎます）。自動選択されたファイルにも書き込みます。
- 入力欄の下の「識別子」行で、そのファイルにどの識別子があるかを確認できます。元に戻すと識別子も元に戻ります。
- 表示用のアーティスト名は選んだ候補の原文です。`settings.json` の `artist_name_preference` を `"latin"` にすると、MusicBrainz がラテン文字の名前を明確に示す場合に限りその名前を使います（既定は `"original"`）。

## タグを埋めたら：フォルダ整理

タグを埋めたら、[音楽フォルダ整理 (music-folder-organizer)](https://github.com/microhan1/music-folder-organizer) で `アーティスト/アルバム/01 - タイトル.mp3` の構成に移し、重複も整理できます。インターネット接続は不要で、実行前にプレビューを表示し、毎回の整理を元に戻せます。

- ここで書き込んだ MusicBrainz・iTunes アーティスト ID で `岡田 有希子`・`岡田有希子` のような表記の違いを一つのフォルダにまとめ（音楽フォルダ整理 v0.1.2 以降）、ソート名は整理ルールの `{artist_sort}` で使えます。
- このツールのバックアップ `<ファイル名>.tagbak.json` も音楽ファイルと一緒に移動するので、フォルダ整理の後もここで **元に戻す** が使えます。

## 音で探すための準備

- `third_party/fpcalc.exe`（Chromaprint）が必要です。リポジトリに同梱しています。無い場合は [Chromaprint Releases](https://github.com/acoustid/chromaprint/releases) から `chromaprint-fpcalc-*-windows-x86_64.zip` を取得し、`fpcalc.exe` を `third_party/` に置くか、`settings.json` の `fpcalc_path` にパスを書きます。
- Releases の exe には AcoustID アプリケーションキーが入っているのでそのまま使えます。ソースから実行する場合は [acoustid.org/new-application](https://acoustid.org/new-application) で無料取得したキーを `settings.json` の `acoustid_key` に書くか、1 行の `acoustid_key.txt`（リポジトリには入らない）に置くと build.bat が exe に同梱します。

## 新しいバージョンの確認

起動時に新しいバージョンがあるかを確かめるため、ツール名（`musictag`）とバージョンだけを 책갈피（Chaekgalpi）サーバー（chaekgalpi.co.kr）に送ります。ファイルは送らず、確認は 1 日 1 回だけで、設定でオフにできます（上部の **新しいバージョンを確認**）。確認はウィンドウが開いた後にバックグラウンドで行い、接続できなければ何も表示しません。

新しいバージョンがあると、ウィンドウ下部に 1 行の通知が出ます。**更新** を押すと Chaekgalpi のツールページが開き、**後で** を押すとそのバージョンは再び通知しません（さらに新しいバージョンが出れば通知します）。自動でダウンロードや置き換えはしません。

![新しいバージョンの通知](assets/update_notice.png)

*図: 通知行の画面。サーバーの応答を偽の値（新バージョン 0.3.0）にして表示した試験画面です。*

## 情報の出典

| 出典 | 用途 | 規約 |
| --- | --- | --- |
| [iTunes Search API](https://performance-partners.apple.com/search-api) | 曲・アルバム・ジャケット | [Apple Media Services 規約](https://www.apple.com/legal/internet-services/itunes/) |
| [MusicBrainz](https://musicbrainz.org/) | 曲・アルバム・リリース情報 | [MusicBrainz API ルール](https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting) |
| [AcoustID](https://acoustid.org/) | 音声指紋 → 録音 ID | [AcoustID サービス規約](https://acoustid.org/webservice) |
| [Cover Art Archive](https://coverartarchive.org/) | アルバムジャケット | [CAA について](https://musicbrainz.org/doc/Cover_Art_Archive) |
| [LRCLIB](https://lrclib.net/) | 歌詞（オプションがオンのときだけ） | [API ドキュメント](https://lrclib.net/docs) |
| [Chaekgalpi ツール](https://chaekgalpi.co.kr/en/tools/musictag?utm_source=github&utm_medium=referral&utm_campaign=tool_cta&utm_content=musictag) | 新しいバージョンの確認（1 日 1 回、オフにできます） | ツール名・バージョン・OS 系統（`win`）だけを送信 |

iTunes 韓国ストアは音楽を販売していないため結果が常に空になります。指定した国で結果が無いときは自動的に米国ストアを使います。曲名・アーティスト名は出典が返した原文のまま表示します。

## しないこと

- 音楽ファイルをどこにもアップロードしません。検索語と音声指紋だけを送ります。新しいバージョンの確認だけは例外です（ツール名とバージョンのみ、1 日 1 回、設定でオフ）。
- 新しいバージョンを自動でダウンロードしたり置き換えたりしません。
- 歌詞はオプションをオンにしたときだけ取得し、既存の歌詞は変えません。`.lrc` ファイルは作りません（必要なら [LRCGET](https://github.com/tranxuanthang/lrcget)）。
- ダウンロード・変換・再生機能はありません。
- ストリーミングサービスのアカウント連携はありません。
- 公式 API のないサービス（Melon・Bugs・Genie など）はスクレイピングしません。
- 保存を押すまでファイルには触れません。

## MusicBrainz Picard との違い

- 設定不要。「ドロップ、選ぶ、保存」の三段階で終わります。
- iTunes 検索を併用し、K-POP・J-POP・中華圏の音楽とジャケットに強いです。
- Windows の表示言語に合わせて韓国語・英語・中国語・日本語のいずれかで開き（その他の言語は英語）、画面からすぐ切り替えられます。

## ご意見・ご提案を送る

使ってみたご感想や、不具合・使いにくい点・欲しい機能は、ウィンドウ上部の **ご意見・ご提案を送る** を押すか、[chaekgalpi.co.kr/en/tools/musictag#feedback](https://chaekgalpi.co.kr/en/tools/musictag#feedback) からログインなしで送れます。ボタンはそのページをブラウザで開くだけで、プログラム自身は何も送信しません。[GitHub Issues](https://github.com/microhan1/music-tag-filler/issues) もこれまでどおり受け付けています。保存がうまくいった3回目からは、状態表示の下に同じページを開く1行が出ます。**今後表示しない** を押すと、もう出ません。

![上部の行にある「ご意見・ご提案を送る」ボタン](assets/feedback_button.png)

*図：ウィンドウ上部の行（韓国語画面）。「새 버전 확인」（新しいバージョンを確認）の右が **ご意見・ご提案を送る** ボタンです。*

## ライセンス

MIT。[LICENSE](LICENSE) 参照。
同梱の `third_party/fpcalc.exe`（Chromaprint）は LGPL-2.1 で、原文は [third_party/LICENSE-chromaprint](third_party/LICENSE-chromaprint) にあります。
