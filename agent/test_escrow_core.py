import unittest

from escrow_core import Escrow, EscrowError, Status, sha256_hex

NOW = 1_800_000_000.0


class TestEscrow(unittest.TestCase):
    def setUp(self):
        self.e = Escrow()
        self.e.fund("buyer", 1000)

    def make(self, amount=400, deadline=NOW + 3600):
        return self.e.create_job("buyer", "seller", amount, deadline,
                                 sha256_hex("job spec"), now=NOW)

    def test_happy_path(self):
        jid = self.make()
        self.assertEqual(self.e.balance("buyer"), 600)
        self.e.deliver("seller", jid, sha256_hex("deliverable"), now=NOW + 10)
        self.e.release("buyer", jid)
        self.assertEqual(self.e.balance("seller"), 400)
        self.assertEqual(self.e.jobs[jid].status, Status.RELEASED)

    def test_refund(self):
        jid = self.make(250)
        with self.assertRaises(EscrowError):
            self.e.refund(jid, now=NOW + 10)
        self.e.refund(jid, now=NOW + 3601)
        self.assertEqual(self.e.balance("buyer"), 1000)

    def test_seller_claim_after_grace(self):
        jid = self.make(300)
        self.e.deliver("seller", jid, sha256_hex("x"), now=NOW + 10)
        with self.assertRaises(EscrowError):
            self.e.claim_timeout("seller", jid, now=NOW + 3601)
        self.e.claim_timeout("seller", jid, now=NOW + 3600 + 86401)
        self.assertEqual(self.e.balance("seller"), 300)

    def test_guards(self):
        with self.assertRaises(EscrowError):
            self.make(0)
        with self.assertRaises(EscrowError):
            self.e.create_job("buyer", "buyer", 10, NOW + 10, "h", now=NOW)
        with self.assertRaises(EscrowError):
            self.make(10, deadline=NOW)
        with self.assertRaises(EscrowError):
            self.make(99999)
        jid = self.make(100)
        with self.assertRaises(EscrowError):
            self.e.release("buyer", jid)
        with self.assertRaises(EscrowError):
            self.e.deliver("stranger", jid, "h", now=NOW)
        self.e.deliver("seller", jid, "h", now=NOW)
        with self.assertRaises(EscrowError):
            self.e.refund(jid, now=NOW + 7200)
        self.e.release("buyer", jid)
        with self.assertRaises(EscrowError):
            self.e.release("buyer", jid)


if __name__ == "__main__":
    unittest.main()
