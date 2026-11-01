import re
import unittest
from pathlib import Path


class AndroidChatScrollRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = Path("web/index.html").read_text(encoding="utf-8")
        style = re.search(r"<style>(.*?)</style>", cls.html, re.S)
        script = re.search(r"<script>(.*?)</script>", cls.html, re.S)
        if not style or not script:
            raise AssertionError("JARVIS web inline style/script must exist")
        cls.css = style.group(1)
        cls.js = script.group(1)

    def test_android_chat_transcript_owns_its_scroll(self):
        self.assertIn(".chatlog{overflow-anchor:none;overscroll-behavior:contain;scroll-behavior:auto", self.css)
        self.assertIn(".chatlog{height:clamp(180px,38vh,300px);max-height:42dvh", self.css)
        self.assertIn("requestAnimationFrame(()=>{log.scrollTop=log.scrollHeight})", self.js)


    def test_modern_conversation_visual_hierarchy(self):
        self.assertIn(".bubble.user{align-self:flex-end", self.css)
        self.assertIn(".bubble.bot{align-self:flex-start;background:transparent", self.css)
        self.assertIn(".chatlog{gap:22px", self.css)

    def test_mobile_composer_stays_available_and_secondary_panels_hide(self):
        self.assertIn("#form{position:sticky;bottom:0", self.css)
        self.assertIn(".grid>aside{display:none}", self.css)
        self.assertIn("height:calc(100dvh - 245px)", self.css)

    def test_submit_does_not_force_reopen_android_keyboard(self):
        self.assertIn("finally{send.disabled=false;/* Do not force-focus the composer", self.js)
        self.assertNotIn("finally{send.disabled=false;input.focus()", self.js)


if __name__ == "__main__":
    unittest.main()
