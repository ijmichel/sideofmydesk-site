"""Run with: python3 -m unittest discover -s tools"""
import unittest

import build_watch as watch


class VideoIdTest(unittest.TestCase):
    def test_reads_every_link_form(self):
        for url in ("https://www.youtube.com/watch?v=nSp_vWTHrMI&t=5", "https://youtu.be/nSp_vWTHrMI?si=x",
                    "https://youtube.com/shorts/nSp_vWTHrMI", "https://m.youtube.com/watch?v=nSp_vWTHrMI"):
            self.assertEqual(watch.video_id(url), "nSp_vWTHrMI")

    def test_refuses_other_links(self):
        for url in ("https://example.com/watch?v=nSp_vWTHrMI", "https://youtu.be/short", "nSp_vWTHrMI"):
            with self.assertRaises(ValueError):
                watch.video_id(url)


class PageTest(unittest.TestCase):
    def test_title_and_link_are_enough(self):
        page = watch.render_video(watch.Video("nSp_vWTHrMI", 'Tools <I> "ship"', "tools"), [])
        self.assertIn("<h1>Tools &lt;I&gt; &quot;ship&quot;</h1>", page)
        self.assertIn('data-video="nSp_vWTHrMI"', page)
        self.assertIn("forms/10251715/subscriptions", page)
        self.assertNotIn("In this video", page)
        self.assertNotIn("$", page.replace("$750", ""))

    def test_slug_drops_series_name(self):
        self.assertEqual(watch.slugify("On-Prem Claude: AI Agents | Special Edition"), "on-prem-claude-ai-agents")

    def test_description_fits_search_results(self):
        self.assertLessEqual(len(watch.shorten("word " * 80)), watch.DESCRIPTION_LIMIT)


if __name__ == "__main__":
    unittest.main()
