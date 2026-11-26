"""Synthetic IME DOM events against real UI assets; no physical keyboard claim.

Run --browser with an existing Playwright/Chromium Python (no new dependency).
The existing loopback harness gates synthetic HTTP responses and ignores abort
only in its test transport, so obsolete responses exercise the UI's serial guards.
Pytest checks harness delivery; the one-shot browser command checks interaction.
"""

import json
import sys
import threading
import traceback
from urllib.parse import urlencode
from urllib.request import urlopen

from test_web_response_ordering import ROOT, TRANSPORT, loopback, payload


def test_a1_ime_harness_serves_the_checkout_assets():
    with loopback() as (origin, _pending):
        for path, name in (("/", "index.html"), ("/app.js", "app.js")):
            with urlopen(origin + path) as response:
                assert response.read() == (ROOT / "web" / name).read_bytes()
    assert "signal: undefined" in TRANSPORT  # Delayed replies must survive abort.


def test_a2_ime_harness_preserves_committed_unicode_and_empty_controls():
    with loopback() as (origin, _pending):
        for text in ("日本語 Ω", "резерв 漢字", "", "  "):
            with urlopen(origin + "/suggest?" + urlencode({"q": text})) as response:
                assert json.load(response) == payload("/suggest", text, "smart", "http-test")


class Session:
    def __init__(self, page, pending, expect):
        self.page, self.pending, self.expect = page, pending, expect
        self.query = page.locator("#query")
        self.popup = page.locator("#suggestions")

    def calls(self):
        return self.page.evaluate("window.audit.calls")

    def advance(self):
        self.page.clock.run_for(250)

    def event(self, kind, value=None, **properties):
        return self.query.evaluate("""(input, x) => {
          if (x.value !== null) input.value = x.value;
          const options = {bubbles: true, cancelable: true, ...x.properties};
          const event = x.kind.startsWith('composition')
            ? new CompositionEvent(x.kind, options)
            : x.kind === 'keydown' ? new KeyboardEvent(x.kind, options)
            : new InputEvent(x.kind, options);
          input.dispatchEvent(event);
          return {prevented: event.defaultPrevented, value: input.value};
        }""", {"kind": kind, "value": value, "properties": properties})

    def request(self, path, text):
        self.page.wait_for_function(
            "x => window.audit.calls.some(c => c.path === x[0] && c.q === x[1])",
            arg=[path, text],
        )
        return [c for c in self.calls() if c["path"] == path and c["q"] == text][-1]["token"]

    def finish(self, token):
        for _ in range(100):
            if token in self.pending:
                break
            threading.Event().wait(0.01)
        assert token in self.pending
        self.pending[token]["event"].set()
        self.page.wait_for_function("t => window.audit.completed.includes(t)", arg=token)
        # Drain response.json() and rendering without depending on the fake clock.
        self.page.evaluate("() => Promise.resolve()")

    def hidden(self, text):
        self.expect(self.query).to_have_value(text)
        self.expect(self.popup).to_be_hidden()
        self.expect(self.query).to_have_attribute("aria-expanded", "false")
        assert self.query.get_attribute("aria-activedescendant") is None


def browser_a1_interim_input_keys_and_obsolete_response(s):
    s.query.fill("準備 Ω")
    s.advance()
    old = s.request("/suggest", "準備 Ω")
    before = s.calls()
    s.event("compositionstart")
    # Return to the old text: text equality cannot protect the pending response.
    for text in ("準", "準備", "準備 Ω"):
        s.event("input", text, isComposing=True, inputType="insertCompositionText")
        for key in ("ArrowDown", "ArrowUp", "Enter", "Escape"):
            assert s.event("keydown", key=key, isComposing=True) == {
                "prevented": False, "value": text,
            }
        s.advance()
        assert s.calls() == before
    # Even a native form submit generated during composition cannot search.
    s.page.locator("#search-form").evaluate("form => form.requestSubmit()")
    s.finish(old)
    s.hidden("準備 Ω")
    assert s.calls() == before
    # After commit, normal input/response/keys must work again.
    s.event("compositionend", "準備 完了", data="完了")
    s.advance()
    s.finish(s.request("/suggest", "準備 完了"))
    s.expect(s.popup).to_be_visible()


def browser_a1_visible_choice_and_queued_timer(s):
    s.query.fill("未送信 ζ")
    s.event("compositionstart")
    s.advance()
    s.hidden("未送信 ζ")
    assert s.calls() == []  # Invalidate an ordinary input's queued debounce.
    s.event("input", "途中")  # Composition state also covers missing event flags.
    s.advance()
    assert s.calls() == []
    s.event("compositionend", "候補 β")
    s.event("input", "候補 β")
    s.advance()
    s.finish(s.request("/suggest", "候補 β"))
    s.expect(s.popup).to_be_visible()
    s.query.press("ArrowDown")
    before = s.calls()
    s.event("compositionstart")
    # State also guards events whose isComposing flag is absent/false.
    for key in ("ArrowDown", "Enter"):
        assert not s.event("keydown", key=key)["prevented"]
    s.hidden("候補 β")
    s.advance()
    assert s.calls() == before
    s.event("compositionend", "候補 β")
    # A new composition preempts the not-yet-dispatched commit debounce.
    s.event("compositionstart")
    s.event("input", "途中", isComposing=True)
    s.advance()
    s.hidden("途中")
    assert s.calls() == before


def browser_a2_commit_event_orders(s):
    for index, trailing in enumerate(("none", "immediate", "late", "before-end")):
        committed = f"確定 {index} Ω"
        before = len(s.calls())
        s.event("compositionstart")
        s.event("input", "途中", isComposing=True)
        if trailing == "before-end":
            s.event("input", committed, isComposing=False)
        s.event("compositionend", committed, data="確定")
        if trailing == "immediate":
            s.event("input", committed, isComposing=False, inputType="insertText")
        # No request until the debounce expires.
        assert len(s.calls()) == before
        s.advance()
        token = s.request("/suggest", committed)
        s.finish(token)
        if trailing == "late":
            s.event("input", committed, isComposing=False)
        s.advance()
        assert [(c["path"], c["q"]) for c in s.calls()[before:]] == [
            ("/suggest", committed)
        ]
        s.expect(s.query).to_have_value(committed)
        s.expect(s.popup).to_be_visible()
        # Legacy commit key after compositionend must not select a choice.
        for flags in ({"isComposing": True}, {"keyCode": 229}):
            for key in ("ArrowDown", "Enter"):
                assert not s.event("keydown", key=key, **flags)["prevented"]
        assert len(s.calls()) == before + 1
        s.query.press("Escape")
        s.hidden(committed)


def browser_a2_repeated_cancel_empty_and_ordinary_controls(s):
    # Cancelled replacement restores the original value; event.data is empty.
    s.query.fill("元の語 Ω")
    s.event("compositionstart")
    s.event("input", "削除予定", isComposing=True)
    s.event("compositionend", "元の語 Ω", data="")
    s.advance()
    s.finish(s.request("/suggest", "元の語 Ω"))
    s.expect(s.query).to_have_value("元の語 Ω")
    before = len(s.calls())
    for value in ("", "   "):
        s.event("compositionstart")
        s.event("input", "仮", isComposing=True)
        s.event("compositionend", value, data="")
        s.event("input", value)
        s.advance()
        s.hidden(value)
        assert len(s.calls()) == before
    # Two sessions with identical commits each get their own single request.
    for _ in range(2):
        s.event("compositionstart")
        s.event("compositionend", "繰り返し β", data="β")
        s.event("input", "繰り返し β")
        s.advance()
        before += 1
        assert len(s.calls()) == before
        s.finish(s.calls()[-1]["token"])
    s.query.press("ArrowDown")
    s.expect(s.query).to_have_attribute(
        "aria-activedescendant", s.popup.locator('[role="option"]').first.get_attribute("id")
    )
    selected = s.popup.locator('[role="option"]').first.inner_text()
    s.query.press("Enter")
    s.finish(s.request("/search", selected))
    s.hidden(selected)
    s.expect(s.page.locator("#results .card")).to_have_count(4)
    # Plain Enter with no selection still uses the form's native submit event.
    s.query.fill("обычный ввод γ")
    s.query.press("Enter")
    s.finish(s.request("/search", "обычный ввод γ"))
    s.advance()
    assert s.calls()[-1]["path"] == "/search"
    s.expect(s.page.locator("#results .card")).to_have_count(4)
    # Editing after commit is not mistaken for a trailing duplicate input.
    s.query.fill("ещё один ввод δ")
    s.advance()
    s.finish(s.request("/suggest", "ещё один ввод δ"))
    s.query.press("ArrowUp")
    s.query.press("Escape")
    s.hidden("ещё один ввод δ")
    s.page.locator("#search-form").evaluate("form => form.requestSubmit()")
    s.finish(s.request("/search", "ещё один ввод δ"))
    s.expect(s.page.locator("#results .card")).to_have_count(4)
    # Losing focus after a commit must still cancel its queued suggestions.
    before = s.calls()
    s.event("compositionstart")
    s.event("input", "離席 ζ", isComposing=True)
    s.event("compositionend", "離席 ζ")
    s.query.blur()
    s.advance()
    s.hidden("離席 ζ")
    assert s.calls() == before


def browser_check():
    from playwright.sync_api import expect, sync_playwright

    checks = (browser_a1_interim_input_keys_and_obsolete_response,
              browser_a1_visible_choice_and_queued_timer, browser_a2_commit_event_orders,
              browser_a2_repeated_cancel_empty_and_ordinary_controls)
    failures = []
    with loopback() as (origin, pending), sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            print(f"Chromium {browser.version}; synthetic DOM events/API; no physical IME claim")
            for check in checks:
                # Each context has an independent clock and transport token sequence.
                pending.clear()
                page = browser.new_page()
                errors = []
                page.on("pageerror", lambda error, rows=errors: rows.append(str(error)))
                page.add_init_script(TRANSPORT)
                page.route("**/*", lambda route: route.continue_()
                           if route.request.url.startswith(origin + "/") else route.abort())
                try:
                    page.goto(origin)
                    page.clock.install(time=0)
                    page.clock.pause_at(1000)
                    check(Session(page, pending, expect))
                    assert not errors, errors
                    print(f"{check.__name__}: PASS")
                except Exception as error:
                    failures.append(f"{check.__name__}: {error}\n{traceback.format_exc()}")
                    print(failures[-1])
                finally:
                    for row in list(pending.values()):
                        row["event"].set()
                    page.close()
        finally:
            browser.close()
            assert not browser.is_connected()
    assert not failures, "\n".join(failures)
    print("Browser disconnected; loopback server closed and joined.")


if __name__ == "__main__" and "--browser" in sys.argv:
    browser_check()
