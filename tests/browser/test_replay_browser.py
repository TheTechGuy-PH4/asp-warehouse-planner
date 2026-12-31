"""Execute generated and saved offline viewers in real Chromium (separate CI suite)."""

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import tempfile
import unittest

from playwright.sync_api import sync_playwright, expect
from warehouse_asp.domain import Instance
from warehouse_asp.visualize import viewer

ROOT = Path(__file__).resolve().parents[2]


class ReplayBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        try:
            cls.browser = cls.playwright.chromium.launch(headless=True)
        except BaseException:
            cls.playwright.stop()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        self.context = self.browser.new_context(viewport={"width": 1280, "height": 900})
        self.addCleanup(self.context.close)
        self.page = self.context.new_page()
        self.errors = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))

    def assert_frame(self, frame, last):
        page = self.page
        expect(page.locator("#number")).to_have_text(f'{frame["step"]} / {last}')
        expect(page.locator("#scene circle")).to_have_count(len(frame["robots"]))
        for number, robot in enumerate(frame["robots"]):
            circle = page.locator("#scene circle").nth(number)
            expect(circle).to_have_attribute("cx", str((robot["x"] - 1) * 100 + 50))
            expect(circle).to_have_attribute("cy", str((robot["y"] - 1) * 100 + 48))
        expected_actions = "\n".join(frame["actions"]) or "No action"
        expected_remaining = (
            "\n".join(
                f'Order {row["order"]}, product {row["product"]}: {row["units"]}'
                for row in frame["remaining"]
            )
            or "No orders"
        )
        expect(page.locator("#details pre").nth(0)).to_have_text(expected_actions)
        expect(page.locator("#details pre").nth(1)).to_have_text(expected_remaining)
        self.assertEqual(self.errors, [])

    def test_all_saved_replays_load_and_slider_matches_every_frame(self):
        views = sorted((ROOT / "results").glob("*/replay.html"))
        self.assertEqual(len(views), 12)
        for path in views:
            with self.subTest(viewer=path.parent.name):
                trace = json.loads(
                    (path.parent / "trace.json").read_text(encoding="utf-8")
                )
                self.page.goto(path.as_uri())
                self.assert_frame(trace["frames"][0], trace["makespan_steps"])
                slider = self.page.locator("#step")
                slider.focus()
                for frame in trace["frames"][1:]:
                    slider.press("ArrowRight")
                    self.assert_frame(frame, trace["makespan_steps"])
                self.assertTrue(
                    all(row["units"] == 0 for row in trace["frames"][-1]["remaining"])
                )

    def test_fresh_generator_output_executes_and_shows_final_state(self):
        trace = json.loads(
            (ROOT / "results/minimum-study-inst5-60s/trace.json").read_text(
                encoding="utf-8"
            )
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "new-viewer.html"
            path.write_text(
                viewer(Instance.load(ROOT / "instances/inst5.asp"), trace),
                encoding="utf-8",
            )
            self.page.goto(path.as_uri())
            self.assert_frame(trace["frames"][0], 6)
            self.page.locator("#step").focus()
            self.page.locator("#step").press("End")
            self.assert_frame(trace["frames"][-1], 6)

    def test_play_pause_resume_completion_and_restart(self):
        start = datetime(2020, 1, 1, tzinfo=timezone.utc)
        self.page.clock.install(time=start)
        self.page.clock.pause_at(start + timedelta(seconds=1))
        path = ROOT / "results/minimum-study-inst5-60s/replay.html"
        self.page.goto(path.as_uri())
        play = self.page.get_by_role("button", name="Play", exact=True)
        play.click()
        self.page.clock.run_for(650)
        expect(self.page.locator("#number")).to_have_text("1 / 6")
        self.page.get_by_role("button", name="Pause", exact=True).click()
        self.page.clock.run_for(3000)
        expect(self.page.locator("#number")).to_have_text("1 / 6")
        play.click()
        self.page.clock.run_for(650)
        expect(self.page.locator("#number")).to_have_text("2 / 6")
        self.page.locator("#step").focus()
        self.page.locator("#step").press("End")
        expect(self.page.get_by_role("button", name="Play", exact=True)).to_be_visible()
        play.click()
        expect(self.page.locator("#number")).to_have_text("0 / 6")
        self.page.clock.run_for(650 * 7)
        expect(self.page.locator("#number")).to_have_text("6 / 6")
        expect(self.page.get_by_role("button", name="Play", exact=True)).to_be_visible()
        self.assertEqual(self.errors, [])

    def test_desktop_mobile_layout_and_offline_operation(self):
        requests = []
        self.page.on("request", lambda request: requests.append(request.url))
        path = ROOT / "results/minimum-study-inst5-60s/replay.html"
        self.page.goto(path.as_uri())
        for label, width, height in [("desktop", 1280, 900), ("mobile", 390, 844)]:
            with self.subTest(viewport=label):
                self.page.set_viewport_size({"width": width, "height": height})
                self.page.locator("#step").focus()
                self.page.locator("#step").press("End")
                expect(self.page.locator("#number")).to_have_text("6 / 6")
                box = self.page.locator("#scene").bounding_box()
                self.assertGreater(box["width"], 200)
                self.assertGreater(box["height"], 200)
                self.assertTrue(
                    self.page.evaluate(
                        "document.documentElement.scrollWidth <= innerWidth"
                    )
                )
                self.assertEqual(
                    self.page.locator("body").evaluate(
                        "(e)=>getComputedStyle(e).backgroundColor"
                    ),
                    "rgb(255, 255, 255)",
                )
                if os.environ.get("VIEWER_SCREENSHOT_DIR"):
                    output = Path(os.environ["VIEWER_SCREENSHOT_DIR"])
                    output.mkdir(parents=True, exist_ok=True)
                    self.page.screenshot(
                        path=str(output / f"replay-{label}.png"), full_page=True
                    )
        self.assertEqual(
            [url for url in requests if url.startswith(("http:", "https:"))], []
        )
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
