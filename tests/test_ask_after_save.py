"""Ask once a save went well (2026-12-04, hub card tool-ask): from the third save that wrote at
least one file, one line under the status asks for feedback, with 「의견·제안 보내기」 and
「다시 보지 않기」.

No real browser, no network and no settings file written: webbrowser.open is replaced,
conftest refuses any outside connection, prefs.save only records, and the settings-file tests
point i18n.SETTINGS_PATH at a temporary folder.
"""
from __future__ import annotations

import json
import os
import urllib.parse
import webbrowser

import pytest

import i18n
import net
import prefs as prefs_mod
import update_check as uc

VERSION = "0.2.4"
KO = f"https://chaekgalpi.co.kr/tools/musictag?utm_source=app&utm_medium=ask&v={VERSION}#feedback"
EN = f"https://chaekgalpi.co.kr/en/tools/musictag?utm_source=app&utm_medium=ask&v={VERSION}#feedback"
TEXTS = {  # hub instruction 2026-12-04 section 2, same as the web versions
    "ko": ("도움이 됐나요? 써 보신 소감이나 바라는 점을 들려주세요.", "의견·제안 보내기", "다시 보지 않기"),
    "en": ("Did this help? Tell us how it went or what you would like.", "Feedback & suggestions",
           "Don't show again"),
    "ja": ("お役に立ちましたか？使ってみたご感想やご要望をお聞かせください。", "ご意見・ご提案を送る", "今後表示しない"),
    "zh-CN": ("有帮助吗？欢迎告诉我们使用感受或建议。", "发送意见和建议", "不再显示"),
}


# ------------------------------------------------------------ the address
@pytest.mark.parametrize("lang, expected", [("ko", KO), ("en", EN), ("ja", EN), ("zh-CN", EN)])
def test_ask_address_for_each_language(lang, expected):
    assert uc.feedback_url("musictag", VERSION, lang, medium="ask") == expected


def test_ask_addresses_one_korean_three_english():
    urls = [uc.feedback_url("musictag", VERSION, code, medium="ask") for code in i18n.LANGS]
    paths = sorted(urllib.parse.urlsplit(u).path for u in urls)
    assert paths == ["/en/tools/musictag"] * 3 + ["/tools/musictag"]
    for u in urls:
        assert u.startswith("https://chaekgalpi.co.kr/")
        parts = urllib.parse.urlsplit(u)
        q = urllib.parse.parse_qs(parts.query)
        assert q == {"utm_source": ["app"], "utm_medium": ["ask"], "v": [VERSION]}
        assert parts.fragment == "feedback" and u.endswith("#feedback")


def test_header_button_address_is_unchanged():
    assert uc.feedback_url("musictag", VERSION, "ko") == KO.replace("utm_medium=ask", "utm_medium=feedback")
    assert uc.feedback_url("musictag", VERSION, "ko", medium="feedback") == uc.feedback_url("musictag", VERSION, "ko")


@pytest.mark.parametrize("medium", ["", "evil&x=1", "ASK", None, "app"])
def test_unknown_medium_falls_back_to_feedback(medium):
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(uc.feedback_url("musictag", VERSION, "en", medium=medium)).query)
    assert q["utm_medium"] == ["feedback"]


# ------------------------------------------------------------ the settings file
@pytest.fixture
def settings_file(tmp_path, monkeypatch):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(i18n, "SETTINGS_PATH", str(path))
    return path


def test_defaults_when_missing(settings_file):
    p = prefs_mod.load()
    assert p.ask_count == 0 and p.ask_off is False


@pytest.mark.parametrize("raw, count, off", [
    ({"ask_count": 2, "ask_off": True}, 2, True),
    ({"ask_count": -5}, 0, False),
    ({"ask_count": 10 ** 9}, prefs_mod.ASK_COUNT_MAX, False),
    ({"ask_count": "3", "ask_off": "yes"}, 0, False),
    ({"ask_count": True, "ask_off": 1}, 0, False),
    ({"ask_count": 3.0}, 0, False),
])
def test_odd_values_fall_back(settings_file, raw, count, off):
    settings_file.write_text(json.dumps(raw), encoding="utf-8")
    p = prefs_mod.load()
    assert (p.ask_count, p.ask_off) == (count, off)


def test_only_a_number_and_a_flag_are_written(settings_file):
    settings_file.write_text(json.dumps({"lang": "ko", "rename": True}), encoding="utf-8")
    p = prefs_mod.load()
    p.ask_count, p.ask_off = 3, True
    prefs_mod.save(p)
    data = json.loads(settings_file.read_text(encoding="utf-8"))
    assert data["ask_count"] == 3 and data["ask_off"] is True
    assert data["lang"] == "ko" and data["rename"] is True
    assert [k for k in data if k.startswith("ask")] == ["ask_count", "ask_off"]
    assert prefs_mod.load().ask_count == 3


# ------------------------------------------------------------ the App
class Browser:
    def __init__(self, result=True):
        self.calls: list[str] = []
        self.result = result

    def __call__(self, url, *args, **kwargs):
        self.calls.append(url)
        if isinstance(self.result, BaseException):
            raise self.result
        return self.result


@pytest.fixture
def browser(monkeypatch):
    b = Browser()
    monkeypatch.setattr(webbrowser, "open", b)
    return b


@pytest.fixture(scope="module")
def module_app():
    """One hidden App for the module; prefs.save only records what it would write."""
    import gui

    before = i18n.current_lang()
    mp = pytest.MonkeyPatch()
    saved: list[prefs_mod.Prefs] = []
    mp.setattr(i18n, "save_settings", lambda data: None)
    mp.setattr(prefs_mod, "save", lambda p: saved.append(prefs_mod.Prefs(**vars(p))))
    mp.setattr(prefs_mod, "load", lambda: prefs_mod.Prefs())
    mp.setattr(gui.App, "_probe_online", lambda self: None)
    mp.setattr(net, "APP_VERSION", VERSION)
    real_check = uc.check_async
    mp.setattr(uc, "check_async", lambda *a, **k: True)  # only while the App starts (conftest needs the real one)
    i18n.set_lang("ko", persist=False)
    a = gui.App()
    a.root.withdraw()
    mp.setattr(uc, "check_async", real_check)
    a.saved_prefs = saved
    yield a
    a._closing = True
    a._thumb_pool.shutdown(wait=False, cancel_futures=True)
    a.covers.close()
    a.root.destroy()
    mp.undo()
    i18n.set_lang(before, persist=False)


@pytest.fixture
def app(module_app, browser):
    a = module_app
    switch_lang(a, "ko")
    a.prefs.ask_count, a.prefs.ask_off = 0, False
    a.var_save_alert.set(False)
    a._hide_ask()
    if a._feedback_win is not None and a._feedback_win.winfo_exists():
        a._feedback_win.destroy()
    a._feedback_win = None
    a.saved_prefs.clear()
    return a


def switch_lang(app, code):
    app.var_lang.set(i18n.LANG_NAMES[code])
    app._on_lang()


def good_save(app, count=1):
    app._save_done(count, [], 0, "")


def shown(app) -> bool:
    return app._ask_visible()


def test_first_two_saves_show_nothing_third_shows_the_line(app):
    good_save(app)
    assert not shown(app) and app.prefs.ask_count == 1
    good_save(app, 5)
    assert not shown(app) and app.prefs.ask_count == 2
    good_save(app)
    assert shown(app) and app.prefs.ask_count == 3
    good_save(app)
    assert shown(app) and app.prefs.ask_count == 4


def test_each_count_is_written_to_the_settings(app):
    for _ in range(3):
        good_save(app)
    assert [p.ask_count for p in app.saved_prefs] == [1, 2, 3]
    assert all(p.ask_off is False for p in app.saved_prefs)


@pytest.mark.parametrize("call", [
    lambda a: a._save_done(0, [], 0, ""),  # nothing saved
    lambda a: a._save_done(2, [], 0, "", cancelled=True),  # cancelled part way
    lambda a: a._save_done(0, [], 0, "", cancelled=True),
    lambda a: a._save_done(0, [], 0, "", lyrics={"added": 0, "none": 3}),  # lyrics looked up, none written
], ids=["zero", "cancelled", "cancelled-zero", "lyrics-none"])
def test_zero_and_cancelled_are_not_counted(app, call):
    app.prefs.ask_count = 2
    call(app)
    assert app.prefs.ask_count == 2 and not shown(app)
    assert app.saved_prefs == []


@pytest.mark.parametrize("kind", ["failed", "broken", "errored"])
def test_a_save_with_a_failure_is_not_counted(app, monkeypatch, kind):
    import gui

    errors: list = []
    monkeypatch.setattr(gui.messagebox, "showerror", lambda *a, **k: errors.append(a))
    app.prefs.ask_count = 2
    app._save_done(3, ["a.mp3"] if kind == "failed" else [], 0, "",
                   broken=["b.mp3"] if kind == "broken" else None,
                   errored=["c.mp3"] if kind == "errored" else None)
    assert app.prefs.ask_count == 2 and not shown(app)
    assert len(errors) == 1


def test_a_bad_save_takes_the_line_away(app, monkeypatch):
    import gui

    monkeypatch.setattr(gui.messagebox, "showerror", lambda *a, **k: None)
    app.prefs.ask_count = 2
    good_save(app)
    assert shown(app)
    app._save_done(1, ["a.mp3"], 0, "")
    assert not shown(app)
    good_save(app)
    assert shown(app)


def test_ask_off_means_never(app):
    app.prefs.ask_count, app.prefs.ask_off = 10, True
    for _ in range(3):
        good_save(app)
    assert not shown(app)


def test_send_opens_the_ask_page_and_turns_the_line_off(app, browser):
    app.prefs.ask_count = 2
    good_save(app)
    app.btn_ask_send.invoke()
    assert browser.calls == [KO]
    assert app.prefs.ask_off is True and not shown(app)
    assert app.saved_prefs[-1].ask_off is True
    assert app._feedback_win is None  # the browser opened: no window
    good_save(app)
    assert not shown(app)


@pytest.mark.parametrize("code, expected", [("en", EN), ("ja", EN), ("zh-CN", EN)])
def test_send_follows_the_screen_language(app, browser, code, expected):
    switch_lang(app, code)
    app.prefs.ask_count = 2
    good_save(app)
    app.btn_ask_send.invoke()
    assert browser.calls == [expected]


def test_dont_show_again_hides_and_opens_nothing(app, browser):
    app.prefs.ask_count = 2
    good_save(app)
    app.btn_ask_off.invoke()
    assert browser.calls == []
    assert app.prefs.ask_off is True and not shown(app)
    assert app.saved_prefs[-1].ask_off is True
    good_save(app)
    assert not shown(app)


def test_no_browser_shows_the_address_to_copy(app, browser):
    browser.result = webbrowser.Error("no runnable browser")
    app.prefs.ask_count = 2
    good_save(app)
    app.btn_ask_send.invoke()  # must not raise
    win = app._feedback_win
    assert win is not None and win.winfo_exists()
    entries = [w for w in all_children(win) if w.winfo_class() == "Entry"]
    assert [e.get() for e in entries] == [KO]
    assert app.prefs.ask_off is True


def test_header_button_still_counts_as_feedback(app, browser):
    app.prefs.ask_count = 2
    good_save(app)
    app.btn_feedback.invoke()
    assert browser.calls == [KO.replace("utm_medium=ask", "utm_medium=feedback")]
    assert shown(app) and app.prefs.ask_off is False  # the header button leaves the line alone


def test_line_sits_under_the_status_in_the_action_bar(app):
    app.prefs.ask_count = 2
    good_save(app)
    assert app.frm_ask.master is app.lbl_status.master
    info, status = app.frm_ask.grid_info(), app.lbl_status.grid_info()
    assert int(info["row"]) == int(status["row"]) + 1  # the row right under the status
    assert int(info["column"]) == 0  # from the left edge, so the longest language fits


def test_showing_the_line_opens_no_window_and_takes_no_focus(app):
    def toplevels():
        return [w for w in app.root.winfo_children() if w.winfo_class() == "Toplevel" and w.winfo_exists()]

    root = app.root
    root.geometry(f"{app.px(1200)}x{app.px(800)}+-5000+-5000")
    root.deiconify()
    try:
        root.update()
        app.btn_save.focus_set()
        root.update()
        focus, windows = root.focus_get(), toplevels()
        app.prefs.ask_count = 2
        good_save(app)
        root.update()
        assert shown(app) and app.frm_ask.winfo_ismapped()
        assert root.focus_get() is focus
        assert toplevels() == windows
        assert app.btn_save.instate(["!disabled"])  # the next job is not blocked
    finally:
        root.withdraw()


@pytest.mark.parametrize("code", i18n.LANGS)
def test_texts_in_every_language(app, code):
    strings = i18n._I18n._load_file(code)
    q, send, off = TEXTS[code]
    assert (strings["ask_question"], strings["btn_ask_send"], strings["btn_ask_off"]) == (q, send, off)
    assert strings["btn_feedback"] == send  # the header button has the same name
    switch_lang(app, code)
    assert app.lbl_ask.cget("text") == q
    assert app.btn_ask_send.cget("text") == send
    assert app.btn_ask_off.cget("text") == off


def test_no_reward_or_rating_wording():
    words = ("별점", "리뷰", "보상", "rating", "review", "reward", "star", "★", "评分", "奖励", "レビュー", "評価")
    for code in i18n.LANGS:
        strings = i18n._I18n._load_file(code)
        text = " ".join(strings[k] for k in ("ask_question", "btn_ask_send", "btn_ask_off")).lower()
        assert not any(w in text for w in words), code


@pytest.mark.parametrize("code", i18n.LANGS)
def test_line_fits_the_smallest_window(app, code):
    switch_lang(app, code)
    root = app.root
    root.geometry(f"{app.px(960)}x{app.px(700)}+-5000+-5000")
    root.deiconify()
    try:
        app.prefs.ask_count = 2
        good_save(app)
        root.update()
        bar = app.frm_ask.master
        right = app.frm_ask.winfo_x() + app.frm_ask.winfo_width()
        assert right <= bar.winfo_width()
        assert app.btn_ask_off.winfo_width() >= app.btn_ask_off.winfo_reqwidth()
    finally:
        root.withdraw()


def test_whole_flow_touches_no_network(app, browser, network_blocked, update_server_blocked):
    for code in i18n.LANGS:
        switch_lang(app, code)
        app.prefs.ask_count, app.prefs.ask_off = 2, False
        good_save(app)
        app.btn_ask_send.invoke()
    app.prefs.ask_off = False
    good_save(app)
    app.btn_ask_off.invoke()
    app.root.update()
    assert len(browser.calls) == 4
    assert network_blocked == []
    assert update_server_blocked.calls == []


def test_user_settings_file_is_not_touched(app):
    path = i18n.SETTINGS_PATH
    before = os.path.getmtime(path) if os.path.exists(path) else None
    app.prefs.ask_count = 2
    good_save(app)
    app.btn_ask_off.invoke()
    after = os.path.getmtime(path) if os.path.exists(path) else None
    assert before == after


def all_children(w):
    out = []
    for c in w.winfo_children():
        out.append(c)
        out.extend(all_children(c))
    return out
