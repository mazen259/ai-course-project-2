"""End-to-end UI test. Run directly with Python and Playwright Chromium installed."""
import csv
import os
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

PROJECT = Path(__file__).resolve().parents[1]
NAMES = ["DFS", "BFS", "UCS", "IDA*", "A*", "Greedy"]


def test_vacuum_frontend():
    with (PROJECT / "results.csv").open() as data:
        expected = {(r["scenario"], r["algorithm"]): r for r in csv.DictReader(data)}
    server = subprocess.Popen(
        [sys.executable, str(PROJECT / "run.py"), "--port", "0", "--no-browser"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
    )
    try:
        url = server.stdout.readline().split()[-1]
        assert urlopen(url, timeout=5).status == 200
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
            page = browser.new_page(viewport={"width": 1220, "height": 915})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url)
            algorithm = page.locator("#algorithm")
            expect(page.locator("#run")).to_be_enabled()
            expect(algorithm.locator("option")).to_have_text(NAMES)
            expect(page.locator("#scenario option")).to_have_count(4)
            for scenario in ["studio", "detour", "mixed", "clean"]:
                page.locator("#scenario").select_option(scenario)
                for name in NAMES:
                    result = expected[scenario, name]
                    algorithm.select_option(name)
                    page.locator("#run").click()
                    expect(page.locator("#state")).to_have_text(name + " · Solved")
                    assert page.locator(".metric b").all_text_contents()[:3] == [
                        result["energy"], result["actions"], result["expanded"]
                    ]
                    assert page.locator(".action").all_text_contents() == result["plan"].split()
                page.locator("#compare").click()
                assert page.locator("tbody tr td:first-child").all_text_contents() == NAMES
                for row, name in zip(page.locator("tbody tr").all(), NAMES):
                    result = expected[scenario, name]
                    assert row.locator("td").all_text_contents()[1:5] == [
                        "Solved", result["actions"], result["energy"], result["expanded"]
                    ]
            expect(page.locator("#play")).to_be_disabled()  # already-clean scenario
            page.locator("#scenario").select_option("studio")
            algorithm.select_option("A*")
            page.locator("#run").click()
            snapshots = os.environ.get("VACUUM_SCREENSHOTS")
            if snapshots:
                page.screenshot(path=str(Path(snapshots)/"studio.png"), full_page=True)
            page.locator("#next").click()
            expect(page.locator("#step")).to_have_text("Step 1 / 10")
            page.locator("#back").click()
            expect(page.locator("#step")).to_have_text("Step 0 / 10")
            page.locator("#play").click()
            expect(page.locator("#step")).to_have_text("Step 10 / 10", timeout=10000)
            expect(page.locator("#patches")).to_have_text("0 dirty patches")
            expect(page.locator("#next")).to_be_disabled()
            page.set_viewport_size({"width":390, "height":800})
            page.locator("#compare").click()
            expect(page.locator("tbody tr")).to_have_count(6)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert not errors, errors
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    test_vacuum_frontend()
    print("Passed 24 search runs, comparison tables, playback, and mobile layout.")
