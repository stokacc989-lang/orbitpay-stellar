import unittest

from merry_agent import handle_text


class TestHandleText(unittest.TestCase):
    def test_help(self):
        self.assertIn("hire", handle_text("help", "alice"))

    def test_full_flow(self):
        out = handle_text("hire 500 2 write a haiku about escrow", "alice")
        self.assertIn("Job #", out)
        jid = out.split("#")[1].split()[0]
        out = handle_text(f"deliver {jid} funds locked, proof delivered", "bob")
        self.assertIn("delivered", out)
        out = handle_text(f"status {jid}", "alice")
        self.assertIn("delivered", out)
        out = handle_text(f"release {jid}", "alice")
        self.assertIn("released", out)

    def test_bad_commands(self):
        self.assertIn("Unknown", handle_text("dance", "alice"))
        self.assertIn("Cannot", handle_text("status 999", "alice"))


if __name__ == "__main__":
    unittest.main()
