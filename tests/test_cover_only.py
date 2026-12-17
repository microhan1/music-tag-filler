"""「표지만 넣기」 (cover only), 2026-12-17.

With the option on, applying a search result changes the cover and nothing else: text fields,
identifiers, lyrics and the file name stay, in the window and in the file. "Stay" is checked on
everything the file holds besides its pictures, not on the seven fields the window shows: an
ordinary save drops ID3v2.4-only frames and every other picture (LESSONS A31).

Every file is made in tmp_path from the committed samples: no user music. The App is real, shown
off-screen, writes no settings and never goes online (conftest refuses outside connections).
"""
from __future__ import annotations

import base64
import hashlib
import io
import os
import shutil
import threading

import pytest
from mutagen.flac import FLAC, Picture
from mutagen.id3 import (APIC, COMM, ID3, TALB, TCON, TDRC, TIT2, TPE1, TPE2, TRCK, TSOT, TXXX, TYER, UFID, USLT)
from mutagen.mp4 import MP4, MP4Cover, MP4FreeForm
from mutagen.oggvorbis import OggVorbis

import i18n
import pipeline
import prefs as prefs_mod
import tags
import update_check as uc
from match import Candidate
from tests.test_missing_cover import inside, box, pump, show_files, wait_idle
from tests.test_tags import FIXTURES, _ensure_fixtures

FORMATS = ("mp3", "flac", "m4a", "ogg")
SAMPLE = {"mp3": "sample-a.mp3", "flac": "sample-b.flac", "ogg": "sample-c.ogg", "m4a": "sample-d.m4a"}
RED, GREEN, BLUE = (200, 20, 20), (20, 160, 60), (20, 60, 200)
TEXT = dict(title="내 제목", artist="가수 하나", album="내 앨범", year="2005-03-14", track="3/12", genre="Rock")
LYRICS = "첫 줄\n둘째 줄"
V1 = b"TAG" + "한글제목".encode("cp949").ljust(30, b"\0") + b"\0" * 94 + b"\x11"


def png(color) -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color).save(buf, "PNG")
    return buf.getvalue()


def colour(data: bytes | None):
    """The main colour of a cover (it is stored as a JPEG, so only roughly the one given)."""
    from PIL import Image

    if not data:
        return None
    with Image.open(io.BytesIO(data)) as im:
        got = im.convert("RGB").getpixel((32, 32))
    return next(c for c in (RED, GREEN, BLUE) if all(abs(a - b) < 12 for a, b in zip(got, c)))


def picture(color, kind: int) -> Picture:
    pic = Picture()
    pic.type, pic.mime, pic.desc, pic.data = kind, "image/png", "", png(color)
    return pic


def make(path: str, cover: bool = False, v24: bool = False, back: bool = False) -> str:
    """A well-kept file: every field, two artists, two genres, IDs, lyrics, tags this tool never
    shows, and the covers asked for. A back cover alone counts as "has a cover" in this tool (as it
    did before), so automatic picks would leave such a file alone."""
    _ensure_fixtures()
    fmt = os.path.splitext(path)[1][1:]
    shutil.copy(os.path.join(FIXTURES, SAMPLE[fmt]), path)
    if fmt == "mp3":
        id3 = ID3()
        frames = [TIT2(encoding=1, text=[TEXT["title"]]), TPE1(encoding=1, text=[TEXT["artist"], "가수 둘"]),
                  TALB(encoding=1, text=[TEXT["album"]]), TPE2(encoding=1, text=["여러 가수"]),
                  TRCK(encoding=0, text=[TEXT["track"]]), TCON(encoding=0, text=["Rock", "Pop"]),
                  COMM(encoding=1, lang="kor", desc="", text=["메모"]), USLT(encoding=1, lang="kor", desc="", text=LYRICS),
                  TXXX(encoding=0, desc="MusicBrainz Artist Id", text=["old-artist-id"]),
                  UFID(owner="http://musicbrainz.org", data=b"old-recording-id")]
        frames += ([TDRC(encoding=0, text=[TEXT["year"]]), TSOT(encoding=1, text=["정렬"])] if v24
                   else [TYER(encoding=0, text=["2005"])])
        if back:  # under the name this tool gives a front cover: both must survive
            frames.append(APIC(encoding=0, mime="image/png", type=4, desc="Cover", data=png(BLUE)))
        if cover:
            frames.append(APIC(encoding=0, mime="image/png", type=3, desc="front", data=png(RED)))
        for frame in frames:
            id3.add(frame)
        id3.save(path, v2_version=4 if v24 else 3, v23_sep=None, v1=0)
        with open(path, "ab") as f:
            f.write(V1)
    elif fmt == "m4a":
        m = MP4(path)
        if m.tags is None:
            m.add_tags()
        free = "----:com.apple.iTunes:"
        m.tags.update({"\xa9nam": [TEXT["title"]], "\xa9ART": [TEXT["artist"], "가수 둘"], "\xa9alb": [TEXT["album"]],
                       "\xa9day": [TEXT["year"]], "trkn": [(3, 12)], "\xa9gen": ["Rock", "Pop"], "\xa9lyr": [LYRICS],
                       "\xa9cmt": ["메모"], "disk": [(1, 2)],
                       free + "MusicBrainz Artist Id": [MP4FreeForm(b"old-artist-id")]})
        if cover:
            m.tags["covr"] = [MP4Cover(png(RED), imageformat=MP4Cover.FORMAT_PNG)]
        m.save()
    else:
        a = FLAC(path) if fmt == "flac" else OggVorbis(path)
        if a.tags is None:
            a.add_tags()
        for key, value in {"title": TEXT["title"], "artist": [TEXT["artist"], "가수 둘"], "album": TEXT["album"],
                           "date": TEXT["year"], "tracknumber": TEXT["track"], "genre": ["Rock", "Pop"],
                           "lyrics": LYRICS, "comment": "메모", "musicbrainz_artistid": "old-artist-id",
                           "replaygain_track_gain": "-6.5 dB"}.items():
            a.tags[key] = value
        pics = ([picture(RED, 3)] if cover else []) + ([picture(BLUE, 4)] if back else [])
        if fmt == "flac":
            for pic in pics:
                a.add_picture(pic)
        elif pics:
            a.tags["metadata_block_picture"] = [base64.b64encode(p.write()).decode("ascii") for p in pics]
        a.save()
    return path


def everything_but_pictures(path: str):
    """What is stored, in the terms of the format itself (no conversion between ID3 versions)."""
    fmt = os.path.splitext(path)[1][1:]
    if fmt == "mp3":
        id3 = ID3(path, translate=False, load_v1=False)
        with open(path, "rb") as f:
            tail = f.read()[-128:]
        return (id3.version, {k: repr(f) for k, f in id3.items() if f.FrameID != "APIC"},
                tail if tail[:3] == b"TAG" else None)
    a = {"flac": FLAC, "m4a": MP4, "ogg": OggVorbis}[fmt](path)
    return {k: [repr(x) for x in v] for k, v in dict(a.tags).items() if k not in ("covr", "metadata_block_picture")}


def back_covers(path: str) -> list[bytes]:
    fmt = os.path.splitext(path)[1][1:]
    if fmt == "mp3":
        return [f.data for f in ID3(path).getall("APIC") if f.type == 4]
    if fmt == "flac":
        return [p.data for p in FLAC(path).pictures if p.type == 4]
    pics = [Picture(base64.b64decode(b)) for b in OggVorbis(path).tags["metadata_block_picture"]]
    return [p.data for p in pics if p.type == 4]


def sha(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ------------------------------------------------------------ writing
KINDS = [("mp3", False), ("mp3", True), ("flac", False), ("m4a", False), ("ogg", False)]


@pytest.mark.parametrize("cover", [False, True])
@pytest.mark.parametrize("fmt, v24", KINDS)
def test_save_changes_the_front_cover_and_nothing_else(tmp_path, fmt, v24, cover):
    path = make(str(tmp_path / f"song.{fmt}"), cover, v24, back=True)
    original, before = sha(path), everything_but_pictures(path)
    res = pipeline.save_file(path, tags.read_file(path).tags, png(GREEN), prefs_mod.Prefs(rename=True), only_fields=())
    assert res.path == path and not res.renamed and not res.cover_failed
    assert colour(tags.read_file(path).cover) == GREEN
    assert everything_but_pictures(path) == before
    if fmt != "m4a":  # m4a pictures have no kinds
        assert back_covers(path) == [png(BLUE)]
    assert tags.restore_backup(path) is True
    assert sha(path) == original


def test_an_ordinary_save_still_writes_the_way_it_did(tmp_path):
    """only_fields=None is every other save: the changed fields, ID3v2.3, one picture."""
    path = make(str(tmp_path / "song.mp3"), v24=True, back=True)
    pipeline.save_file(path, tags.read_file(path).tags, png(GREEN), prefs_mod.Prefs(), rename=False)
    id3 = ID3(path, translate=False)
    assert id3.version[:2] == (2, 3) and id3["TPE1"].text == [TEXT["artist"], "가수 둘"]
    assert len(id3.getall("APIC")) == 1 and "TSOT" not in id3


@pytest.mark.parametrize("fmt, v24", KINDS)
def test_only_the_edited_field_is_written(tmp_path, fmt, v24):
    path = make(str(tmp_path / f"song.{fmt}"), v24=v24)
    before = everything_but_pictures(path)
    new = tags.read_file(path).tags
    new.title, new.year, new.track = "고친 제목", "1999", "7/9"
    new.artist = "쓰면 안 되는 값"  # not named in only_fields
    pipeline.save_file(path, new, png(GREEN), prefs_mod.Prefs(), only_fields={"title", "year", "track"})
    info = tags.read_file(path)
    assert (info.tags.title, info.tags.year, info.tags.track) == ("고친 제목", "1999", "7/9")
    assert info.tags.artist == TEXT["artist"] and info.lyrics == LYRICS and colour(info.cover) == GREEN
    after = everything_but_pictures(path)
    if fmt == "mp3":
        before, after = before[1], after[1]
    changed = {k for k in set(before) | set(after) if before.get(k) != after.get(k)}
    assert changed <= {"TIT2", "TDRC", "TYER", "TRCK", "title", "date", "tracknumber", "\xa9nam", "\xa9day", "trkn"}


def test_an_edited_field_is_saved_without_a_new_cover_and_can_be_emptied(tmp_path):
    for fmt in FORMATS:
        path = make(str(tmp_path / f"song.{fmt}"), cover=True)
        new = tags.read_file(path).tags
        new.genre = ""
        pipeline.save_file(path, new, None, prefs_mod.Prefs(), only_fields={"genre"})
        info = tags.read_file(path)
        assert info.tags.genre == "" and colour(info.cover) == RED, fmt


def test_files_without_any_tag_get_a_cover(tmp_path):
    _ensure_fixtures()
    for fmt in FORMATS:
        path = str(tmp_path / f"bare.{fmt}")
        shutil.copy(os.path.join(FIXTURES, SAMPLE[fmt]), path)
        before, original = tags.read_file(path).tags, sha(path)
        pipeline.save_file(path, before, png(GREEN), prefs_mod.Prefs(), only_fields=())
        info = tags.read_file(path)
        assert colour(info.cover) == GREEN and info.tags == before, fmt
        assert tags.restore_backup(path) is True and sha(path) == original, fmt


def test_an_mp3_with_only_an_id3v1_tag_keeps_what_it_shows(tmp_path):
    _ensure_fixtures()
    path = str(tmp_path / "old.mp3")
    shutil.copy(os.path.join(FIXTURES, SAMPLE["mp3"]), path)
    with open(path, "ab") as f:
        f.write(b"TAG" + b"Old Title".ljust(30, b"\0") + b"Old Artist".ljust(30, b"\0") + b"\0" * 64 + b"\x11")
    before = tags.read_file(path).tags
    assert before.title == "Old Title"
    pipeline.save_file(path, before, png(GREEN), prefs_mod.Prefs(), only_fields=())
    info = tags.read_file(path)
    assert info.tags == before and colour(info.cover) == GREEN


def test_an_undecodable_cover_writes_nothing(tmp_path):
    path = make(str(tmp_path / "song.mp3"), cover=True)
    original = sha(path)
    res = pipeline.save_file(path, tags.read_file(path).tags, b"not an image", prefs_mod.Prefs(), only_fields=())
    assert res.cover_failed and sha(path) == original


def test_a_read_only_file_is_reported_and_untouched(tmp_path):
    path = make(str(tmp_path / "song.flac"))
    original = sha(path)
    os.chmod(path, 0o444)
    try:
        with pytest.raises(tags.FileLocked):
            pipeline.save_file(path, tags.read_file(path).tags, png(GREEN), prefs_mod.Prefs(), only_fields=())
    finally:
        os.chmod(path, 0o666)
    assert sha(path) == original


# ------------------------------------------------------------ settings
def test_setting_is_off_by_default_and_read_with_its_type(monkeypatch):
    assert prefs_mod.Prefs().cover_only is False
    for raw, expected in (({}, False), ({"cover_only": True}, True), ({"cover_only": "yes"}, False),
                          ({"cover_only": 1}, False)):
        monkeypatch.setattr(i18n, "load_settings", lambda raw=raw: dict(raw))
        assert prefs_mod.load().cover_only is expected, raw


# ------------------------------------------------------------ CLI
def found(score: int = 95, cover: str = "https://covers.invalid/a") -> Candidate:
    return Candidate(title="Found Title", artist="Found Artist", album="Found Album", album_artist="Found AA",
                     year="2020", track="1", genre="Found Genre", score=score, sources=["iTunes"], cover_url=cover,
                     mb_artist_ids=["new-artist-id"], mb_recording_id="new-recording-id", itunes_artist_id="123")


@pytest.fixture
def cli(monkeypatch):
    import main

    stored = prefs_mod.Prefs(rename=True)  # what the window saved: must not rename here either
    monkeypatch.setattr(pipeline, "search_text", lambda *a, **k: pipeline.SearchResult([found()], []))
    monkeypatch.setattr(pipeline, "fetch_cover", lambda *a, **k: png(GREEN))
    monkeypatch.setattr(pipeline, "find_lyrics", lambda *a, **k: pytest.fail("lyrics were looked up"))
    monkeypatch.setattr(prefs_mod, "load", lambda: stored)
    monkeypatch.setattr(i18n, "save_settings", lambda data: None)
    before = i18n.current_lang()
    yield main
    i18n.set_lang(before, persist=False)


def test_cli_auto_puts_the_cover_in_and_keeps_the_rest(cli, tmp_path):
    paths = [make(str(tmp_path / f"song.{f}")) for f in FORMATS]
    before = {p: everything_but_pictures(p) for p in paths}
    assert cli.main([str(tmp_path), "--auto", "--cover-only", "--lang", "ko"]) == 0
    for p in paths:  # still there under the same name
        assert colour(tags.read_file(p).cover) == GREEN and everything_but_pictures(p) == before[p], p


def test_cli_auto_keeps_a_cover_unless_overwrite(cli, tmp_path):
    path = make(str(tmp_path / "song.flac"), cover=True)
    original, before = sha(path), everything_but_pictures(path)
    cli.main([path, "--auto", "--cover-only", "--lang", "ko"])
    assert sha(path) == original and not os.path.exists(path + ".tagbak.json")
    cli.main([path, "--auto", "--cover-only", "--overwrite", "--lang", "ko"])
    assert colour(tags.read_file(path).cover) == GREEN and everything_but_pictures(path) == before


def test_cli_says_when_no_cover_came(cli, tmp_path, monkeypatch, capsys):
    path = make(str(tmp_path / "song.mp3"))
    original = sha(path)
    monkeypatch.setattr(pipeline, "fetch_cover", lambda *a, **k: None)
    cli.main([path, "--auto", "--cover-only", "--lang", "ko"])
    assert i18n.t("msg_cover_only_failed") in capsys.readouterr().out
    assert sha(path) == original


@pytest.mark.parametrize("other", ["--rename", "--lyrics"])
def test_cli_refuses_options_that_contradict_it(cli, tmp_path, capsys, other):
    with pytest.raises(SystemExit) as stop:
        cli.main([str(tmp_path), "--cover-only", other, "--lang", "ko"])
    assert stop.value.code == 2 and i18n.t("cli_cover_only_conflict") in capsys.readouterr().err


def test_cli_without_the_option_still_fills_and_renames(cli, tmp_path):
    path = make(str(tmp_path / "song.mp3"))
    cli.main([path, "--auto", "--lang", "ko"])
    renamed = str(tmp_path / f"{TEXT['artist']} - {TEXT['title']}.mp3")
    info = tags.read_file(renamed)
    assert info.ids.mb_recording_id == "new-recording-id" and colour(info.cover) == GREEN


# ------------------------------------------------------------ window
@pytest.fixture(scope="module")
def module_app():
    import gui

    before = i18n.current_lang()
    mp = pytest.MonkeyPatch()
    mp.setattr(i18n, "save_settings", lambda data: None)
    saved: list = []
    mp.setattr(prefs_mod, "save", lambda p, *a, **k: saved.append(p.cover_only))
    mp.setattr(prefs_mod, "load", lambda: prefs_mod.Prefs())
    mp.setattr(gui.App, "_probe_online", lambda self: None)
    real_check = uc.check_async
    mp.setattr(uc, "check_async", lambda *a, **k: True)
    i18n.set_lang("ko", persist=False)
    a = gui.App()
    mp.setattr(uc, "check_async", real_check)
    a.root.geometry("+-5000+-5000")
    pump(a, 300)
    a.saved_prefs = saved
    yield a
    a._closing = True
    a._thumb_pool.shutdown(wait=False, cancel_futures=True)
    a.covers.close()
    a.root.destroy()
    mp.undo()
    i18n.set_lang(before, persist=False)


@pytest.fixture
def app(module_app, monkeypatch):
    import gui

    a = module_app
    a.var_lang.set(i18n.LANG_NAMES["ko"])
    a._on_lang()
    a.clear_files()
    for var in (a.var_rename, a.var_lyrics, a.var_only_missing_cover):
        var.set(False)
    if a.var_cover_only.get():
        a.chk_cover_only.invoke()
    a.saved_prefs.clear()
    a.score, a.cover, a.gate = 95, "https://covers.invalid/a", threading.Event()
    a.gate.set()
    a.searches = 0

    def search_text(*x, **k):
        a.searches += 1
        if a.searches == 2:
            a.gate.wait(20)
        return pipeline.SearchResult([found(a.score, a.cover)], [])

    a.image = png(GREEN)
    monkeypatch.setattr(gui.pipeline, "search_text", search_text)
    monkeypatch.setattr(gui.pipeline, "fetch_cover", lambda *x, **k: a.image)
    monkeypatch.setattr(gui.pipeline, "fetch_thumb", lambda *x, **k: None)
    monkeypatch.setattr(gui.pipeline, "find_lyrics", lambda *x, **k: pytest.fail("lyrics were looked up"))
    problems: list = []
    for name in ("showerror", "showwarning"):
        monkeypatch.setattr(gui.messagebox, name, lambda *x, **k: problems.append(x))
    monkeypatch.setattr(gui.messagebox, "askyesno", lambda *x, **k: True)
    monkeypatch.setattr(gui.messagebox, "showinfo", lambda *x, **k: None)
    yield a
    a.gate.set()
    wait_idle(a)
    assert problems == []
    a.clear_files()


def add(app, paths) -> None:
    app.add_paths(list(paths))
    wait_idle(app)


def apply_first_row(app) -> None:
    app.tree.selection_set("0")
    app.apply_selected()
    wait_idle(app)


def shown(app) -> dict[str, str]:
    return {f: v.get() for f, v in app.var_fields.items()}


@pytest.mark.parametrize("cover", [False, True])
@pytest.mark.parametrize("fmt, v24", KINDS)
def test_one_song_applied_by_hand(app, tmp_path, fmt, v24, cover):
    """The request: a single well-tagged song, a row applied, saved. Rename and lyrics are ticked
    and must not act."""
    path = make(str(tmp_path / f"song.{fmt}"), cover, v24, back=True)
    original, before = sha(path), everything_but_pictures(path)
    app.var_rename.set(True)
    app.var_lyrics.set(True)
    app.chk_cover_only.invoke()
    add(app, [path])
    fields = shown(app)
    assert fields["title"] == TEXT["title"]
    apply_first_row(app)
    s = app.current
    assert shown(app) == fields and s.changed_fields() == set() and not s.ids_changed()
    assert s.cover_changed and colour(s.load_cover()) == GREEN
    app.save_current()
    wait_idle(app)
    assert s.path == path and os.listdir(tmp_path).count(f"song.{fmt}") == 1
    assert colour(tags.read_file(path).cover) == GREEN
    assert everything_but_pictures(path) == before
    assert fmt == "m4a" or back_covers(path) == [png(BLUE)]
    app.undo_current()
    wait_idle(app)
    assert sha(path) == original


def test_several_songs_picked_automatically(app, tmp_path):
    """Blank text fields stay blank too (album artist here); a cover already there is kept."""
    paths = [make(str(tmp_path / f"song.{f}")) for f in FORMATS]
    covered = make(str(tmp_path / "covered.mp3"), cover=True)
    before = {p: everything_but_pictures(p) for p in [*paths, covered]}
    originals = {p: sha(p) for p in [*paths, covered]}
    app.chk_cover_only.invoke()
    add(app, [*paths, covered])
    assert all(s.auto and not s.changed_fields() and not s.ids_changed() for s in app.files)
    app.save_all()
    wait_idle(app)
    for p in paths:
        assert colour(tags.read_file(p).cover) == GREEN and everything_but_pictures(p) == before[p], p
    assert sha(covered) == originals[covered] and not os.path.exists(covered + ".tagbak.json")
    for p in paths:
        assert tags.restore_backup(p) is True and sha(p) == originals[p], p


def test_off_is_what_it_was(app, tmp_path):
    path = make(str(tmp_path / "song.mp3"))
    add(app, [path])
    apply_first_row(app)
    assert shown(app)["title"] == "Found Title" and app.current.ids_changed()
    app.save_current()
    wait_idle(app)
    info = tags.read_file(path)
    assert (info.tags.title, info.tags.album, info.ids.mb_recording_id) == ("Found Title", "Found Album",
                                                                          "new-recording-id")


@pytest.mark.parametrize("fmt", FORMATS)
def test_text_edited_by_hand_is_saved(app, tmp_path, fmt):
    path = make(str(tmp_path / f"song.{fmt}"))
    app.chk_cover_only.invoke()
    add(app, [path])
    app.var_fields["album"].set("손으로 고친 앨범")
    apply_first_row(app)
    assert shown(app)["album"] == "손으로 고친 앨범"
    app.save_current()
    wait_idle(app)
    info = tags.read_file(path)
    assert info.tags.album == "손으로 고친 앨범" and info.tags.title == TEXT["title"]
    assert info.ids.mb_recording_id != "new-recording-id" and colour(info.cover) == GREEN


# ---- switching it after a search
def test_turned_on_after_a_search_takes_the_found_text_back(app, tmp_path):
    paths = [make(str(tmp_path / f"song.{f}")) for f in FORMATS]
    before = {p: everything_but_pictures(p) for p in paths}
    add(app, paths)
    app._show_file(app.files[0])
    apply_first_row(app)  # the others keep their automatic picks (IDs, blank album artist)
    app.var_fields["genre"].set("내 장르")
    app.chk_cover_only_list.invoke()
    assert app.lbl_status.cget("text") == i18n.t("msg_text_set_aside", count=4)
    assert shown(app)["title"] == TEXT["title"] and shown(app)["genre"] == "내 장르"
    assert [s.changed_fields() for s in app.files] == [{"genre"}, set(), set(), set()]
    app.save_all()
    wait_idle(app)
    for p in paths[1:]:
        assert colour(tags.read_file(p).cover) == GREEN and everything_but_pictures(p) == before[p], p
    assert tags.read_file(paths[0]).tags.genre == "내 장르"


def test_turned_off_again_brings_the_text_back(app, tmp_path):
    add(app, [make(str(tmp_path / "song.mp3"))])
    apply_first_row(app)
    with_text, ids = shown(app), app.current.final_ids()
    app.chk_cover_only.invoke()
    assert shown(app)["title"] == TEXT["title"]
    app.var_fields["album"].set("그 사이 고친 앨범")
    app.chk_cover_only.invoke()
    assert shown(app) == {**with_text, "album": "그 사이 고친 앨범"}
    assert app.current.final_ids() == ids
    assert app.lbl_status.cget("text") == i18n.t("msg_text_back", count=1)


def test_turned_off_leaves_songs_picked_while_it_was_on(app, tmp_path):
    app.chk_cover_only.invoke()
    add(app, [make(str(tmp_path / "song.mp3"))])
    apply_first_row(app)
    app.chk_cover_only.invoke()
    assert app.current.changed_fields() == set() and not app.current.ids_changed()
    apply_first_row(app)  # applying the row again now fills the text
    assert shown(app)["title"] == "Found Title"


def test_text_does_not_come_back_after_a_save(app, tmp_path):
    add(app, [make(str(tmp_path / "song.mp3"))])
    apply_first_row(app)
    app.chk_cover_only.invoke()
    app.save_current()
    wait_idle(app)
    app.chk_cover_only.invoke()
    assert shown(app)["title"] == TEXT["title"] and not app.current.dirty()


def test_turned_on_while_a_list_is_being_searched(app, tmp_path):
    """The worker reads the switch for each file: those done are put back, the rest are cover only."""
    from tests.test_cover_during_batch import run_until

    paths = [make(str(tmp_path / f"song.{f}")) for f in FORMATS]
    app.gate.clear()
    app.add_paths(paths)
    run_until(app, lambda: app.searches == 2 and app.files[0].auto)
    assert app.files[0].ids_changed()
    app.chk_cover_only_list.invoke()
    app.gate.set()
    wait_idle(app)
    assert all(s.auto and not s.changed_fields() and not s.ids_changed() for s in app.files)
    assert all(colour(s.load_cover()) == GREEN for s in app.files)


def test_the_box_is_locked_while_saving(app, tmp_path, monkeypatch):
    path = make(str(tmp_path / "song.mp3"))
    app.chk_cover_only.invoke()
    add(app, [path])
    apply_first_row(app)
    seen = []
    real = pipeline.save_file

    def save_file(*a, **k):
        seen.append(app.chk_cover_only.instate(["disabled"]))
        return real(*a, **k)

    import gui

    monkeypatch.setattr(gui.pipeline, "save_file", save_file)
    app.save_current()
    app.chk_cover_only.invoke()  # a click now does nothing
    wait_idle(app)
    assert seen == [True] and app.var_cover_only.get() is True
    assert app.chk_cover_only.instate(["!disabled"])


# ---- the rest of the window
def test_setting_is_kept_and_greys_the_options_it_switches_off(app):
    app.var_lyrics.set(True)
    app.chk_cover_only.invoke()
    assert app.prefs.cover_only is True and app.saved_prefs == [True]
    assert app.chk_rename.instate(["disabled"]) and app.chk_lyrics.instate(["disabled", "selected"])
    app.chk_cover_only.invoke()
    assert app.prefs.cover_only is False and app.saved_prefs == [True, False]
    assert app.chk_rename.instate(["!disabled"]) and app.chk_lyrics.instate(["!disabled", "selected"])


def test_starts_on_when_it_was_left_on(monkeypatch, module_app):
    import gui

    monkeypatch.setattr(prefs_mod, "load", lambda: prefs_mod.Prefs(cover_only=True, lyrics=True))
    monkeypatch.setattr(uc, "check_async", lambda *a, **k: True)
    monkeypatch.setattr("tkinter._default_root", None)  # images belong to the default root: the second window's
    a = gui.App()
    try:
        a.root.geometry("+-5000+-5000")
        assert a._cover_only and a.var_cover_only.get() and not a._lyrics_on()
        assert a.chk_rename.instate(["disabled"]) and a.chk_lyrics.instate(["disabled"])
    finally:
        a._closing = True
        a._thumb_pool.shutdown(wait=False, cancel_futures=True)
        a.covers.close()
        a.root.destroy()


@pytest.mark.parametrize("cover_url, album, image", [("https://covers.invalid/a", "Found Album", None), ("", "", None)])
def test_no_cover_says_so_without_claiming_text_was_saved(app, tmp_path, monkeypatch, cover_url, album, image):
    import gui

    cand = found(cover=cover_url)
    cand.album = album
    monkeypatch.setattr(gui.pipeline, "search_text", lambda *a, **k: pipeline.SearchResult([cand], []))
    app.image = image
    app.chk_cover_only.invoke()
    add(app, [make(str(tmp_path / "song.mp3"))])
    apply_first_row(app)
    assert app.lbl_status.cget("text") == i18n.t("msg_cover_only_failed")
    assert not app.current.dirty()


@pytest.mark.parametrize("files", [0, 1, 2])
@pytest.mark.parametrize("code", ["ko", "en", "zh-CN", "ja"])
def test_box_is_whole_at_the_smallest_window(module_app, code, files):
    app = module_app
    app.var_lang.set(i18n.LANG_NAMES[code])
    app._on_lang()
    show_files(app, files)
    min_w, min_h = app.root.minsize()
    app.root.geometry(f"{min_w}x{min_h}+-5000+-5000")
    app._fit_pending = True
    pump(app, 300)
    app._fit_top_pane()
    pump(app, 100)
    on, off = app.chk_cover_only, app.chk_cover_only_list
    other = app.chk_only_missing_cover
    if files >= 2:
        on, off, other = off, on, app.chk_only_missing_cover_list
    result = (on.winfo_ismapped(), off.winfo_ismapped(), on.winfo_width() >= on.winfo_reqwidth(),
              on.winfo_height() >= on.winfo_reqheight(), inside(box(on), box(app.frm_top)),
              inside(box(on), box(on.master)), box(on)[1] >= box(other)[3])
    entries = all(inside(box(e), box(app.frm_top)) for e in app.entries.values())
    below = inside(box(app.btn_save), box(app.root)) and inside(box(app.lbl_status), box(app.root))
    show_files(app, 0)
    app.var_lang.set(i18n.LANG_NAMES["ko"])
    app._on_lang()
    assert result == (1, 0, True, True, True, True, True) and entries and below
