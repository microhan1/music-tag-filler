"""An ordinary save keeps the second artist and the second genre (LESSONS A32, 2026-12-17).

The window shows the first value of a field. Up to v0.2.12 a save wrote that one value back even
when nobody had touched the field, so the others were lost. A field is now written only when it
says something else than the file. Files are made in tmp_path from the committed samples.
"""
from __future__ import annotations

import json
import os

import pytest
from mutagen.flac import FLAC
from mutagen.id3 import ID3, TCOM, TPE1, TPE2
from mutagen.mp4 import MP4
from mutagen.oggvorbis import OggVorbis

import pipeline
import prefs as prefs_mod
import tags
from match import Candidate
from tests.test_cover_only import (FORMATS, GREEN, KINDS, TEXT, add, app, apply_first_row, cli, colour,  # noqa: F401
                                   make, module_app, png, sha)
from tests.test_missing_cover import wait_idle

ARTISTS, GENRES = [TEXT["artist"], "가수 둘"], ["Rock", "Pop"]
OTHERS = {"title": [TEXT["title"]], "album": [TEXT["album"]], "track": [TEXT["track"]]}
KEYS = {"mp3": {"title": "TIT2", "artist": "TPE1", "album": "TALB", "track": "TRCK", "genre": "TCON"},
        "m4a": {"title": "\xa9nam", "artist": "\xa9ART", "album": "\xa9alb", "track": "trkn", "genre": "\xa9gen"},
        "flac": {"title": "title", "artist": "artist", "album": "album", "track": "tracknumber", "genre": "genre"}}
KEYS["ogg"] = KEYS["flac"]


def stored(path: str, field: str) -> list[str]:
    """Read with mutagen alone, not with the code under test."""
    fmt = os.path.splitext(path)[1][1:]
    key = KEYS[fmt][field]
    if fmt == "mp3":
        return [str(x) for x in ID3(path, translate=False)[key].text]
    values = {"flac": FLAC, "m4a": MP4, "ogg": OggVorbis}[fmt](path).tags[key]
    return ["%d/%d" % v if isinstance(v, tuple) else str(v) for v in values]


def both(path: str) -> tuple[list[str], list[str]]:
    return stored(path, "artist"), stored(path, "genre")


def same_song(**changes) -> Candidate:
    """A result that agrees with the file on artist and genre and brings a cover."""
    values = dict(title=TEXT["title"], artist=TEXT["artist"], album=TEXT["album"], album_artist="새 앨범 가수",
                  year=TEXT["year"], track=TEXT["track"], genre="Rock", score=95, sources=["iTunes"],
                  cover_url="https://covers.invalid/a", mb_artist_ids=["new-artist-id"], itunes_artist_id="123")
    return Candidate(**{**values, **changes})


def offer(monkeypatch, cand: Candidate) -> None:
    monkeypatch.setattr(pipeline, "search_text", lambda *a, **k: pipeline.SearchResult([cand], []))


# ------------------------------------------------------------ saving
@pytest.mark.parametrize("fmt, v24", KINDS)
@pytest.mark.parametrize("edited", [None, "title", "album"])
def test_untouched_artist_and_genre_keep_every_value(tmp_path, fmt, v24, edited):
    path = make(str(tmp_path / f"song.{fmt}"), v24=v24)
    original = sha(path)
    assert both(path) == (ARTISTS, GENRES)
    new = tags.read_file(path).tags
    if edited:
        setattr(new, edited, "손으로 고침")
    for _ in range(2):  # the second save starts from what the first one wrote
        pipeline.save_file(path, new, png(GREEN), prefs_mod.Prefs(), rename=False, ids=tags.Ids(itunes_artist_id="7"),
                           lyrics="새 가사")
        assert both(path) == (ARTISTS, GENRES)
        for field, values in OTHERS.items():
            assert stored(path, field) == (["손으로 고침"] if field == edited else values)
    info = tags.read_file(path)
    assert info.tags == new and info.ids.itunes_artist_id == "7" and info.lyrics == "새 가사"
    assert colour(info.cover) == GREEN
    assert tags.restore_backup(path) is True and sha(path) == original


@pytest.mark.parametrize("fmt, v24", KINDS)
def test_a_changed_field_holds_the_new_value_alone(tmp_path, fmt, v24):
    path = make(str(tmp_path / f"song.{fmt}"), v24=v24)
    original = sha(path)
    new = tags.read_file(path).tags
    new.artist = "다른 가수"
    tags.make_backup(path)
    tags.write_file(path, new)
    assert both(path) == (["다른 가수"], GENRES)
    new.genre = "Jazz"
    tags.write_file(path, new)
    assert both(path) == (["다른 가수"], ["Jazz"])
    new.artist = ""  # emptied: the field goes, with every value it had
    tags.write_file(path, new)
    assert tags.read_file(path).tags == new
    assert tags.restore_backup(path) is True and sha(path) == original


@pytest.mark.parametrize("fmt, v24", KINDS)
def test_changing_only_the_year(tmp_path, fmt, v24):
    """The year lives in TYER and TDRC in an mp3: the old one must not win."""
    path = make(str(tmp_path / f"song.{fmt}"), v24=v24)
    new = tags.read_file(path).tags
    new.year = "1999"
    tags.write_file(path, new)
    assert tags.read_file(path).tags == new and both(path) == (ARTISTS, GENRES)


def test_other_mp3_fields_with_two_values_are_not_joined(tmp_path):
    path = make(str(tmp_path / "song.mp3"))
    id3 = ID3(path, translate=False)
    id3.add(TPE2(encoding=1, text=["앨범 가수 1", "앨범 가수 2"]))
    id3.add(TCOM(encoding=1, text=["작곡 1", "작곡 2"]))
    id3.save(path, v2_version=3, v23_sep=None)
    new = tags.read_file(path).tags
    new.title = "새 제목"
    tags.write_file(path, new)
    id3 = ID3(path, translate=False)
    assert id3.version[:2] == (2, 3)
    assert id3["TPE2"].text == ["앨범 가수 1", "앨범 가수 2"] and id3["TCOM"].text == ["작곡 1", "작곡 2"]


# ------------------------------------------------------------ undo
def change_the_audio(path: str) -> None:
    """Make byte-exact undo impossible, as another program re-writing the file would."""
    record = json.load(open(tags.backup_path(path), encoding="utf-8"))
    record["layout"] = None
    json.dump(record, open(tags.backup_path(path), "w", encoding="utf-8"))


@pytest.mark.parametrize("cover", [False, True])
@pytest.mark.parametrize("fmt, v24", KINDS)
def test_undo_by_values_brings_every_value_back(tmp_path, fmt, v24, cover):
    path = make(str(tmp_path / f"song.{fmt}"), cover, v24)
    before = tags.read_file(path).tags
    pipeline.save_file(path, tags.Tags(title="X", artist="Y", genre="Z"), png(GREEN), prefs_mod.Prefs(), rename=False)
    assert both(path) == (["Y"], ["Z"])
    change_the_audio(path)
    assert tags.restore_backup(path) is False
    assert both(path) == (ARTISTS, GENRES)
    assert all(stored(path, f) == v for f, v in OTHERS.items())
    info = tags.read_file(path)
    assert bool(info.cover) is cover
    assert info.tags == before


@pytest.mark.parametrize("fmt", FORMATS)
def test_undo_by_values_removes_a_value_added_later(tmp_path, fmt):
    path = make(str(tmp_path / f"song.{fmt}"))
    one = tags.Tags(title="T", artist="혼자", genre="Folk")
    tags.write_file(path, one)
    tags.make_backup(path)
    a = {"flac": FLAC, "m4a": MP4, "ogg": OggVorbis, "mp3": ID3}[fmt](path)
    if fmt == "mp3":
        a["TPE1"] = TPE1(encoding=3, text=["혼자", "나중"])
    else:
        a.tags[KEYS[fmt]["artist"]] = ["혼자", "나중"]
    a.save()
    change_the_audio(path)
    assert tags.restore_backup(path) is False
    assert both(path) == (["혼자"], ["Folk"]) and tags.read_file(path).tags == one


@pytest.mark.parametrize("fmt", FORMATS)
def test_a_backup_from_an_older_version_still_restores(tmp_path, fmt):
    path = make(str(tmp_path / f"song.{fmt}"))
    before = tags.read_file(path).tags
    tags.make_backup(path)
    record = json.load(open(tags.backup_path(path), encoding="utf-8"))
    del record["values"]
    json.dump(record, open(tags.backup_path(path), "w", encoding="utf-8"))
    original = sha(path)
    tags.write_file(path, tags.Tags(title="X", artist="Y"))
    assert tags.restore_backup(path) is True and sha(path) == original
    tags.write_file(path, tags.Tags(title="X", artist="Y"))
    record["layout"] = None
    json.dump(record, open(tags.backup_path(path), "w", encoding="utf-8"))
    assert tags.restore_backup(path) is False and tags.read_file(path).tags == before


# ------------------------------------------------------------ the window and the command line
@pytest.mark.parametrize("fmt, v24", KINDS)
def test_window_one_song_saved_after_an_edit(app, tmp_path, monkeypatch, fmt, v24):  # noqa: F811
    offer(monkeypatch, same_song(score=10))
    path = make(str(tmp_path / f"song.{fmt}"), v24=v24)
    original = sha(path)
    add(app, [path])
    app.var_fields["title"].set("손으로 고침")
    app.save_current()
    wait_idle(app)
    assert stored(path, "title") == ["손으로 고침"] and both(path) == (ARTISTS, GENRES)
    app.undo_current()
    wait_idle(app)
    assert sha(path) == original


@pytest.mark.parametrize("fmt, v24", KINDS)
@pytest.mark.parametrize("changes, expected", [
    ({}, (ARTISTS, GENRES)),
    ({"artist": "찾은 가수"}, (["찾은 가수"], GENRES)),
    ({"artist": "찾은 가수", "genre": "Jazz"}, (["찾은 가수"], ["Jazz"])),
])
def test_window_a_row_applied_by_hand(app, tmp_path, monkeypatch, fmt, v24, changes, expected):  # noqa: F811
    offer(monkeypatch, same_song(title="찾은 제목", score=10, **changes))
    path = make(str(tmp_path / f"song.{fmt}"), v24=v24)
    original = sha(path)
    add(app, [path])
    apply_first_row(app)
    app.save_current()
    wait_idle(app)
    assert stored(path, "title") == ["찾은 제목"] and both(path) == expected
    app.undo_current()
    wait_idle(app)
    assert sha(path) == original


def test_window_several_songs_picked_automatically(app, tmp_path, monkeypatch):  # noqa: F811
    """Automatic picks fill blanks only: even a result with another artist leaves both values."""
    offer(monkeypatch, same_song(artist="찾은 가수", genre="Jazz"))
    paths = [make(str(tmp_path / f"song-{i}.{f}"), v24=v) for i, (f, v) in enumerate(KINDS)]
    originals = {p: sha(p) for p in paths}
    add(app, paths)
    assert all(s.auto for s in app.files)
    app.save_all()
    wait_idle(app)
    for p in paths:
        assert sha(p) != originals[p] and both(p) == (ARTISTS, GENRES), p
        assert colour(tags.read_file(p).cover) == GREEN
        assert tags.restore_backup(p) is True and sha(p) == originals[p], p


def test_cli_auto(cli, tmp_path, monkeypatch):  # noqa: F811
    offer(monkeypatch, same_song(artist="찾은 가수", genre="Jazz"))
    paths = [make(str(tmp_path / f"song-{i}.{f}"), v24=v) for i, (f, v) in enumerate(KINDS)]
    originals = {p: sha(p) for p in paths}
    monkeypatch.setattr(prefs_mod, "load", lambda: prefs_mod.Prefs())
    assert cli.main([str(tmp_path), "--auto", "--lang", "ko"]) == 0
    for p in paths:
        assert sha(p) != originals[p] and both(p) == (ARTISTS, GENRES), p


def test_a_year_no_one_can_parse_gives_way_to_a_new_one(tmp_path):
    """An old TYER that is not a year must not come back in place of the new one."""
    path = make(str(tmp_path / "song.mp3"))
    id3 = ID3(path, translate=False)
    id3["TYER"].text = ["20xx"]
    id3.save(path, v2_version=3, v23_sep=None)
    new = tags.read_file(path).tags
    new.year = "1999"
    tags.write_file(path, new)
    assert tags.read_file(path).tags.year == "1999"
