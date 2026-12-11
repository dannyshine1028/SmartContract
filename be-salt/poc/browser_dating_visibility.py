#!/usr/bin/env python3
"""Compare the public Dating API with UI behavior using redacted browser observations."""

import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from urllib.parse import quote

from playwright.sync_api import sync_playwright

ORIGIN = "https://www.be-salt.com"
API_URL = ORIGIN + "/api/getDatingContent"
PAGE_URL = ORIGIN + "/third-wheel-dates"
REQUIRED_FIELDS = {"name", "age", "location", "season", "episode", "image", "hide"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def digest(value):
    return hashlib.sha256(str(value).encode("utf-8")).hexdigest()


def fetch_records():
    request = urllib.request.Request(
        API_URL,
        headers={"Accept": "application/json", "User-Agent": "BeSalt-Security-Research-PoC/1.0"},
        method="GET",
    )
    opener = urllib.request.build_opener(NoRedirect)
    with opener.open(request, timeout=30) as response:
        status = response.status
        if response.geturl() != API_URL:
            raise RuntimeError("API request redirected away from the scoped endpoint")
        if status != 200:
            raise RuntimeError(f"Unexpected API status: {status}")
        body = response.read()
    payload = json.loads(body)
    records = [record for season in payload["seasons"] for record in season if record.get("season") == 8]
    hidden = next((record for record in records if record.get("hide") is True), None)
    visible = next(
        (
            record
            for record in records
            if record.get("hide") is not True
            and not record.get("disabled")
            and (not record.get("matched") or record.get("overrideSend"))
        ),
        None,
    )
    if not hidden or not visible:
        raise RuntimeError("Expected visible and hidden Season 8 records were not both present")
    if not REQUIRED_FIELDS.issubset(hidden):
        raise RuntimeError("Hidden record does not expose all expected fields")
    return body, records, hidden, visible, status


def blocked_route(route, blocked):
    request = route.request
    url = request.url
    allowed = (
        request.method in {"GET", "HEAD"}
        and url.startswith(ORIGIN + "/")
        and request.resource_type not in {"image", "media", "font"}
        and "/customscripts/" not in url
        and "/cdn-cgi/image/" not in url
    )
    if allowed:
        route.continue_()
    else:
        blocked[0] += 1
        route.abort()


def observe_case(browser, label, identifier, expected_identifier):
    blocked = [0]
    context = browser.new_context()
    context.route("**/*", lambda route: blocked_route(route, blocked))
    page = context.new_page()
    url = PAGE_URL + "?date=" + quote(str(identifier), safe="")
    response = page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function(
        "() => document.querySelectorAll('button[aria-label=\"submit\"]').length > 0",
        timeout=30000,
    )
    page.wait_for_timeout(1500)

    observed = page.evaluate(
        """(expectedIdentifier) => {
            const text = document.body ? document.body.innerText : '';
            const casefold = text.toLocaleLowerCase();
            const exact = expectedIdentifier.toLocaleLowerCase();
            const buttons = [...document.querySelectorAll('button[aria-label="submit"]')];
            const profileFormPresent = (
                document.querySelectorAll('input[type="email"]').length === 1
                && document.querySelectorAll('textarea').length === 1
                && document.querySelectorAll('input[placeholder*="SALT User ID"]').length === 1
                && buttons.some(button => button.getAttribute('name') === 'submit')
            );
            return {
                title: document.title,
                hidden_identifier_in_body_text: text.includes(expectedIdentifier) || casefold.includes(exact),
                season_8_heading_present: [...document.querySelectorAll('h1')].some(
                    element => /Season 8/i.test(element.textContent || '')
                ),
                season_8_visible_cards: profileFormPresent ? null : buttons.filter(button =>
                    button.textContent.trim() === 'Send Message'
                    && /Season 8: Episode/i.test(button.parentElement.parentElement.innerText)
                ).length,
                profile_form_present: profileFormPresent,
            };
        }""",
        expected_identifier,
    )
    result = {
        "case": label,
        "document_status": response.status if response else None,
        "query_identifier_sha256": digest(identifier),
        "cookie_count": len(context.cookies()),
        "blocked_request_count": blocked[0],
        "observation": observed,
    }
    context.close()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", help="Optional path for the redacted JSON result")
    args = parser.parse_args()

    body, records, hidden, visible, api_status = fetch_records()
    hidden_identifier = hidden.get("image") or hidden.get("name")
    visible_identifier = visible.get("image") or visible.get("name")
    invalid_identifier = "invalid-control-4d8e6a2c"

    time.sleep(1.1)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        browser_version = browser.version
        cases = [observe_case(browser, "visible_control", visible_identifier, hidden_identifier)]
        time.sleep(1.1)
        cases.append(observe_case(browser, "hidden_record", hidden_identifier, hidden_identifier))
        time.sleep(1.1)
        cases.append(observe_case(browser, "invalid_control", invalid_identifier, hidden_identifier))
        browser.close()

    result = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "method": (
            "Fresh unauthenticated browser context per case; same-origin GET/HEAD only; "
            "images, analytics, external origins, Cloudflare image proxy, and non-GET methods blocked"
        ),
        "browser_version": browser_version,
        "api": {
            "url": API_URL,
            "status": api_status,
            "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
            "season_8_record_count": len(records),
            "hidden_record_count": sum(record.get("hide") is True for record in records),
            "hidden_field_names": sorted(REQUIRED_FIELDS),
            "hidden_field_types": {key: type(hidden[key]).__name__ for key in sorted(REQUIRED_FIELDS)},
            "hidden_identifier_sha256": digest(hidden_identifier),
        },
        "cases": cases,
        "personal_values_printed": False,
    }

    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(rendered)
    sys.stdout.write(rendered)

    hidden_case = next(case for case in cases if case["case"] == "hidden_record")
    invalid_case = next(case for case in cases if case["case"] == "invalid_control")
    visible_case = next(case for case in cases if case["case"] == "visible_control")
    passed = (
        visible_case["observation"]["profile_form_present"]
        and not hidden_case["observation"]["profile_form_present"]
        and not invalid_case["observation"]["profile_form_present"]
        and not hidden_case["observation"]["hidden_identifier_in_body_text"]
        and hidden_case["observation"]["season_8_visible_cards"] == 15
        and invalid_case["observation"]["season_8_visible_cards"] == 15
    )
    if not passed:
        print("Observed UI controls did not match the expected visibility asymmetry", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
