# Music Tag Filler (음악 정보 채우기)

<img src="assets/icon.png" width="96" alt="icon">

[한국어](README.md) · [中文](README.zh-CN.md) · [日本語](README.ja.md)

> **Your files are never uploaded.** Only the search query and an audio fingerprint (a string of numbers) are sent. Except the update check (tool name and version only, once a day, can be turned off).

Drop mp3 / flac / m4a / ogg files with missing title, artist, album or cover art. The top half shows what the file contains, the bottom half shows candidates from iTunes, MusicBrainz and AcoustID, and the one you pick is written into the file. No server (except the update check, which can be turned off), no install, nothing is touched before you press Save.

![Two-part window](assets/screenshot.png)

## Download

- **Executable**: grab `music-tag-filler.exe` from [Releases](https://github.com/microhan1/music-tag-filler/releases) and double-click it. Nothing to install. (The exe is unsigned; if SmartScreen warns, choose "More info → Run anyway".)
- **Run from source**:

```bash
pip install -r requirements.txt
python main.py
```

- **Building the exe**: `build.bat` (PyInstaller one-file exe). The picture shown while it starts, `assets/splash.png`, goes in with `--splash assets\splash.png`; `python assets/make_splash.py` redraws it.

## Usage

1. Drop music files or a folder onto the window. `Artist - Title` is read from the file name and the search starts right away.
2. Pick a candidate in the table and press **Apply selected** (or double-click). Changed fields turn yellow; you can edit them by hand.
3. Press **Save**. The original tags are kept in `<file>.tagbak.json`, and **Undo** restores the file byte for byte.

With several files, each one is searched and the first candidate scoring 90 or more is pre-selected (grey check). Step through the list, then press **Save all**. For files with no usable name such as `track01.mp3`, press **Find by sound**.

**Batch cover**: with several files loaded (an album folder, say), a **Use this cover for all** button appears under the cover preview.

1. Select a file that has a cover. A cover you applied from a candidate, picked with **Pick cover image**, or dropped onto the cover area counts too.
2. Press **Use this cover for all** and confirm; every other file in the list gets the same cover.
3. Press **Save all** to write it to the files. Undo still works file by file.

**Search only files without a cover**: tick this box under the cover buttons, then add files or a folder, and songs that already have a cover (album art) stay out of the list and are not searched. Subfolders are filtered the same way, and a song with title and artist filled in is still listed if it has no cover. The status line says how many songs were skipped. If they all belong to one album, **Use this cover for all** and then **Save all** fill in just the covers. The box is off at first and stays ticked the next time you open the app.

**Add the cover only**: with the box just below it ticked, applying a candidate changes only the cover (album art). Title, artist, album and the other text fields stay as they are, no identifiers or lyrics are added, and files are not renamed; **Also rename file on save** and **Also fill lyrics** are greyed out meanwhile. Fields you edit by hand are still saved. You can also tick it after a search: text that came from a candidate goes back to what the file holds, and unticking before you save fills it in again. Automatic picks do not replace a cover the file already has. The box is off at first and stays ticked the next time you open the app.

When a file holds several artists or genres, the window shows the first one. Saving keeps all the values of any field you did not change; a field you did change holds just the new value.

```bash
python main.py song.mp3                      # lists numbered candidates and asks
python main.py music_folder --auto --rename  # saves without asking at match >= 90, renames too
python main.py music_folder --auto --lyrics  # also add lyrics to files without them
python main.py music_folder --auto --only-missing-cover  # searches only files without a cover; prints how many were skipped
python main.py music_folder --auto --cover-only  # adds only the cover to files without one (not with --rename or --lyrics)
python main.py song.mp3 --undo               # restores the original tags from the backup
```

`python main.py --help` prints the options in your OS language (한국어 · English · 中文 · 日本語).

The exe accepts the same arguments (`music-tag-filler.exe song.mp3 --auto`). It is built as a windowed app, so in some environments the console shows no output; redirect it to a file (`> log.txt`) or run from source. With arguments but no console to print to, the window opens with those files loaded.

Tests: `pip install -r requirements-dev.txt`, then `python -m pytest tests`. Fixtures come from the audio in `samples/`.

## Filling lyrics

Turn on **Also fill lyrics** in the option row and saving adds lyrics to files that have none. It is off by default. The cautions appear the first time you turn it on and whenever you press the **!** button next to it.

- Lyrics come from [LRCLIB](https://lrclib.net/), a free collection of lyrics submitted by users. Only the title, the artist and the track length are sent.
- Files that already have lyrics are left alone. When a file was saved only for lyrics and none are found, nothing is written to it.
- A lyrics tag holding only a player marker such as `[COWON S9]` or `[3 LINES]` counts as empty and is filled. The screen shows "holds a marker, not lyrics · treated as empty", and Undo brings the marker back. When no lyrics are found the marker stays.
- A missing lyric is better than a wrong one, so lyrics are added only when all of these hold:
  - The artist matches. Another singer's song with the same title is not used.
  - The version matches. `Instrumental`, `Off Vocal`, `Karaoke` or `TV size` must appear on both sides or on neither. Instrumental files are not even looked up.
  - The length is within 3 seconds, and timed lyrics do not run past the end of the song.
  - The lyrics submitted for the song agree with each other. Copies of one text count once. If they disagree, nothing is added.
  - When a Japanese song has records in Japanese and romanised copies of them, the Japanese text is used. With romanised records only, the romanised lyrics are added.
  - When there is a single record without timestamps, with nothing to compare it to, lyrics far too long for the song (over 12 letters a second) are not added. An 87-second intro once carried another song's whole lyrics.
- Only plain lyrics are added, without timestamps.
- When the only matching records are marked "no lyrics" on LRCLIB, nothing is added and the screen says so. Songs with lyrics were seen marked that way, so this is not called "instrumental".
- The **Lyrics:** line under the file info shows the result. When a file has lyrics, **View lyrics** shows them.
- The LRCLIB server is often busy. The app waits briefly and asks again; if that still fails it saves the tags and marks the file "server busy". Saving again looks again. After 5 failures in a row it stops looking up lyrics for that save.
- Undo returns the file to how it was before the lyrics were added.
- Lyrics are copyrighted. Use them only for your own files and do not share files that contain them.

| Format | Lyrics tag |
| --- | --- |
| mp3 | `USLT` (language `und`) |
| flac · ogg | `LYRICS` (`UNSYNCEDLYRICS`, written by other tools, also counts when reading) |
| m4a | `©lyr` |

## Artist identifiers

So that the same artist saved as `岡田 有希子`, `岡田有希子` or `Yukiko Okada` can later be grouped as one, saving writes identifiers next to the display names. Tag names match MusicBrainz Picard, so other tools read them.

| What | mp3 | flac · ogg | m4a |
| --- | --- | --- | --- |
| MusicBrainz artist ID | `TXXX:MusicBrainz Artist Id` | `MUSICBRAINZ_ARTISTID` | `MusicBrainz Artist Id` |
| Album artist ID | `TXXX:MusicBrainz Album Artist Id` | `MUSICBRAINZ_ALBUMARTISTID` | `MusicBrainz Album Artist Id` |
| Album (release) ID | `TXXX:MusicBrainz Album Id` | `MUSICBRAINZ_ALBUMID` | `MusicBrainz Album Id` |
| Recording ID | `UFID:http://musicbrainz.org` | `MUSICBRAINZ_TRACKID` | `MusicBrainz Track Id` |
| Sort name (e.g. `Okada, Yukiko`) | `TSOP`, `TSO2` | `ARTISTSORT`, `ALBUMARTISTSORT` | `soar`, `soaa` |
| iTunes artist ID | `TXXX:iTunes Artist Id` | `ITUNES_ARTISTID` | `iTunes Artist Id` |

- Applying a MusicBrainz candidate writes the MusicBrainz IDs and sort names; an iTunes candidate writes the iTunes artist ID; a merged candidate writes both.
- Several credited artists give several IDs (joined by `/` in mp3). Auto-selected files get them too.
- The "Identifiers" line under the fields shows what a file has. Undo restores the identifiers as well.
- The display name is the candidate's own. Set `artist_name_preference` to `"latin"` in `settings.json` to use a Latin-script name when MusicBrainz clearly provides one (default `"original"`).

## After the tags: organize the folders

Once the tags are filled, [Music Folder Organizer](https://github.com/microhan1/music-folder-organizer) moves the files into `Artist/Album/01 - Title.mp3` folders and sorts out duplicates. It works offline, shows a preview before anything moves, and can undo every run.

- The MusicBrainz and iTunes artist IDs written here let it put spellings such as `岡田 有希子` and `岡田有希子` into one folder (Music Folder Organizer v0.1.2+), and the sort names are available as `{artist_sort}` in its folder pattern.
- This tool's backups (`<file>.tagbak.json`) move along with the music, so **Undo** here still works after the folders are reorganized.

## Find by sound setup

- `third_party/fpcalc.exe` (Chromaprint) is bundled in the repository. If missing, download `chromaprint-fpcalc-*-windows-x86_64.zip` from [Chromaprint Releases](https://github.com/acoustid/chromaprint/releases) and put `fpcalc.exe` in `third_party/`, or set `fpcalc_path` in `settings.json`.
- The exe from Releases carries an AcoustID application key and works as is. When running from source, register a free key at [acoustid.org/new-application](https://acoustid.org/new-application) and put it in `acoustid_key` in `settings.json`, or in a one-line `acoustid_key.txt` (never committed) that build.bat bundles into the exe.

## Update check

To see whether a newer version exists, the app sends only the tool name (`musictag`) and its version to the 책갈피 (Chaekgalpi) server, chaekgalpi.co.kr, when it starts. No file is sent, it checks at most once a day, and it can be turned off (the **Check for updates** box at the top). The check runs in the background after the window opens; without a connection nothing is shown.

When a newer version exists, a one-line notice appears at the bottom of the window. **Update** opens the tool's page on the Chaekgalpi site; **Later** hides it and that version is not mentioned again (a newer one is). Nothing is downloaded or replaced automatically.

![Update notice](assets/update_notice.png)

*Picture: the notice line, shown with a fake server answer (version 0.3.0) for this screenshot.*

## Data sources

| Source | Used for | Terms |
| --- | --- | --- |
| [iTunes Search API](https://performance-partners.apple.com/search-api) | songs, albums, cover art | [Apple Media Services terms](https://www.apple.com/legal/internet-services/itunes/) |
| [MusicBrainz](https://musicbrainz.org/) | songs, albums, release data | [MusicBrainz API rules](https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting) |
| [AcoustID](https://acoustid.org/) | fingerprint → recording ID | [AcoustID web service terms](https://acoustid.org/webservice) |
| [Cover Art Archive](https://coverartarchive.org/) | album covers | [About the CAA](https://musicbrainz.org/doc/Cover_Art_Archive) |
| [LRCLIB](https://lrclib.net/) | lyrics (only when the option is on) | [API docs](https://lrclib.net/docs) |
| [Chaekgalpi tools](https://chaekgalpi.co.kr/en/tools/musictag?utm_source=github&utm_medium=referral&utm_campaign=tool_cta&utm_content=musictag) | update check (once a day, can be turned off) | sends only the tool name, version and OS family (`win`) |

The Korean iTunes storefront sells no music and returns nothing, so when the chosen country has no results the US store is tried automatically. Titles and artist names are shown exactly as the source returns them.

## What it does not do

- Never uploads a music file anywhere. Only the query and the fingerprint are sent. Except the update check (tool name and version only, once a day, can be turned off).
- Never downloads or replaces itself.
- Lyrics only when the option is on, and existing lyrics are never changed. No `.lrc` files (use [LRCGET](https://github.com/tranxuanthang/lrcget) for those).
- No downloading, converting or playing music.
- No streaming-service accounts.
- No scraping of services without an official API (Melon, Bugs, Genie, ...).
- Nothing is written before you press Save.

## Compared with MusicBrainz Picard

- No setup: drop, pick, save.
- iTunes search alongside MusicBrainz makes it strong for K-pop, J-pop, Chinese music and cover art.
- Opens in Korean, English, Chinese or Japanese to match your Windows display language (English for any other language); you can switch at any time.

## Feedback & suggestions

Tell us how it went, or what's broken, awkward or missing, with **Feedback & suggestions** at the top of the window, or at [chaekgalpi.co.kr/en/tools/musictag#feedback](https://chaekgalpi.co.kr/en/tools/musictag#feedback) — no sign-in needed. The button only opens that page in your browser; the app itself sends nothing. [GitHub Issues](https://github.com/microhan1/music-tag-filler/issues) are welcome as before. From the third save that goes through, one line under the status offers the same page; **Don't show again** turns it off for good.

![The Feedback & suggestions button in the top row](assets/feedback_button.png)

*Picture: the top row of the window (Korean screen). The button right of 「새 버전 확인」 (Check for updates) is **Feedback & suggestions**.*

## License

MIT. See [LICENSE](LICENSE).
The bundled `third_party/fpcalc.exe` (Chromaprint) is LGPL-2.1; the text is in [third_party/LICENSE-chromaprint](third_party/LICENSE-chromaprint).
