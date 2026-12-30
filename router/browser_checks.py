"""Opt-in, offline acceptance for trusted self-contained HTML select exercises."""
from __future__ import annotations

from .repository import RouterError, require


def check_select(file, fragment, probe, executable):
    require(isinstance(probe, dict) and executable, "Live interaction requires source probe and --browser")
    cases = probe.get("cases")
    require(isinstance(cases, dict) and len(cases) >= 2
            and all(k.strip() and isinstance(v, str) and v.strip() for k, v in cases.items())
            and len(set(cases.values())) >= 2, "Need distinct inputs and outputs")
    for field in ("control", "result"):
        require(isinstance(probe.get(field), str) and probe[field].strip(), "Missing control or result ID")
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError as exc:
        raise RouterError("Browser verification requires Playwright") from exc
    try:
        with sync_playwright() as api:
            browser = api.chromium.launch(executable_path=executable)
            try:
                page = browser.new_page(viewport={"width": 360, "height": 780}, service_workers="block")
                page.set_default_timeout(2000)
                page.route("**/*", lambda route: route.abort())
                page.set_content('<meta http-equiv="Content-Security-Policy" content="default-src '
                                 "'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'" + '">'
                                 + file.read_text(encoding="utf-8"))
                panel = page.locator("id=" + fragment)
                control = panel.locator("id=" + probe["control"])
                output = panel.locator("id=" + probe["result"])
                require(control.is_visible() and output.is_visible()
                        and control.evaluate("el => el.tagName === 'SELECT' && !!(el.ariaLabel || "
                                             "[...el.labels].some(l => l.innerText.trim()) || "
                                             "document.getElementById(el.getAttribute('aria-labelledby'))?.innerText.trim())"),
                        "Missing visible labelled select or output")
                for value, expected in cases.items():
                    control.select_option(value)
                    require(output.inner_text().strip() == expected, "Unexpected interaction result")
                options = control.locator("option").evaluate_all("items => items.map(e => e.value)")
                require(len(options) >= 2 and options[1] in cases, "Missing keyboard test expectation")
                control.select_option(options[0])
                control.press("ArrowDown")
                require(control.input_value() == options[1] and output.inner_text().strip() == cases[options[1]],
                        "Keyboard interaction failed")
            finally:
                browser.close()
    except Error as exc:
        raise RouterError(f"Browser verification failed: {exc}") from exc
