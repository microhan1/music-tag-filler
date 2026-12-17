"""settings.json values with type checking.

The file sits next to the exe where anyone can edit it, so nothing in it is
trusted: a wrong type or an unknown value falls back to the default.
"""
from __future__ import annotations

import dataclasses

import i18n
from search_itunes import COUNTRIES, COUNTRY_FOR_LANG


ASK_FROM = 3  # the ask line shows from the third successful save on
ASK_COUNT_MAX = 1000  # the count stops here: past ASK_FROM only "shown or not" matters


@dataclasses.dataclass
class Prefs:
    country: str = ""  # "" = follow the UI language
    acoustid_key: str = ""
    fpcalc_path: str = ""
    rename: bool = False
    save_alert: bool = False  # pop up a dialog after saving; the status line always reports
    lyrics: bool = False  # look lyrics up on LRCLIB when saving a file that has none
    lyrics_notice_seen: bool = False  # the cautions are shown once when lyrics is first turned on
    only_missing_cover: bool = False  # when adding files, leave out the ones that already carry a cover
    cover_only: bool = False  # a picked candidate changes the cover only; text, IDs, lyrics and file name stay
    update_check: bool = True  # once a day, ask the tools site whether a newer version exists
    update_check_last: str = ""  # YYYY-MM-DD of the last check the server answered
    update_check_skipped: str = ""  # "Later" was pressed for this version: do not show it again
    cover_max_px: int = 1000
    # the one-line "did this help?" after a save: how many saves wrote at least one file
    # (only the number - no file names), and whether the line was turned off for good
    ask_count: int = 0
    ask_off: bool = False
    # "original": the artist name as the source credits it; "latin": a Latin-script
    # name when MusicBrainz clearly provides one (IDs are written either way)
    artist_name_preference: str = "original"

    def effective_country(self) -> str:
        if self.country in COUNTRIES:
            return self.country
        return COUNTRY_FOR_LANG.get(i18n.current_lang(), "US")


def load() -> Prefs:
    raw = i18n.load_settings()
    default = Prefs()

    def typed(key: str, kind: type):
        value = raw.get(key)
        ok = isinstance(value, kind) and (kind is bool or not isinstance(value, bool))
        return value if ok else getattr(default, key)

    p = Prefs(
        country=typed("country", str).upper(),
        acoustid_key=typed("acoustid_key", str).strip(),
        fpcalc_path=typed("fpcalc_path", str),
        rename=typed("rename", bool),
        save_alert=typed("save_alert", bool),
        lyrics=typed("lyrics", bool),
        lyrics_notice_seen=typed("lyrics_notice_seen", bool),
        only_missing_cover=typed("only_missing_cover", bool),
        cover_only=typed("cover_only", bool),
        update_check=typed("update_check", bool),
        update_check_last=typed("update_check_last", str).strip()[:10],
        update_check_skipped=typed("update_check_skipped", str).strip()[:32],
        cover_max_px=typed("cover_max_px", int),
        ask_count=typed("ask_count", int),
        ask_off=typed("ask_off", bool),
        artist_name_preference=typed("artist_name_preference", str).strip().lower(),
    )
    if p.artist_name_preference not in ("original", "latin"):
        p.artist_name_preference = default.artist_name_preference
    if p.country not in COUNTRIES:
        p.country = ""
    if not 0 <= p.ask_count <= ASK_COUNT_MAX:
        p.ask_count = ASK_COUNT_MAX if p.ask_count > ASK_COUNT_MAX else 0
    if not 200 <= p.cover_max_px <= 4000:
        p.cover_max_px = default.cover_max_px
    return p


def save(p: Prefs) -> None:
    settings = i18n.load_settings()
    settings.update(dataclasses.asdict(p))
    i18n.save_settings(settings)
