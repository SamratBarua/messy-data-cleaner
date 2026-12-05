import unittest

from cleaner import rules


class RuleTests(unittest.TestCase):
    def test_name(self):
        self.assertEqual(rules.clean_name("  PATEL,  priya ")[0], "Priya Patel")
        self.assertEqual(rules.clean_name("o'neil smith-jones")[0], "O'Neil Smith-Jones")
        self.assertEqual(rules.clean_name("N/A"), ("", "missing name"))

    def test_email(self):
        self.assertEqual(rules.clean_email(" Maya.Kim@Example.COM ")[0], "maya.kim@example.com")
        self.assertEqual(rules.clean_email("leo(at)example.com")[0], "leo@example.com")
        self.assertEqual(rules.clean_email("a@example.con")[0], "a@example.com")
        self.assertIsNotNone(rules.clean_email("not-an-email")[1])

    def test_phone(self):
        for raw in ["717.555.0100", "(717) 555-0100", "+1 717-555-0100", "7175550100"]:
            self.assertEqual(rules.clean_phone(raw), ("(717) 555-0100", None))
        self.assertEqual(rules.clean_phone(""), ("", None))
        self.assertIsNotNone(rules.clean_phone("555-01")[1])

    def test_date(self):
        for raw in ["2026-03-04", "03/04/2026", "3/4/26", "Mar 04, 2026", "04-Mar-2026"]:
            self.assertEqual(rules.clean_date(raw), ("2026-03-04", None), raw)
        self.assertIsNotNone(rules.clean_date("13/45/2026")[1])
        self.assertIsNotNone(rules.clean_date("1890-01-01")[1])

    def test_state(self):
        self.assertEqual(rules.clean_state(" pennsylvania ")[0], "PA")
        self.assertEqual(rules.clean_state("penn")[0], "PA")
        self.assertEqual(rules.clean_state("nj")[0], "NJ")
        self.assertIsNotNone(rules.clean_state("Atlantis")[1])

    def test_zip(self):
        self.assertEqual(rules.clean_zip("8608")[0], "08608")
        self.assertEqual(rules.clean_zip("171011234")[0], "17101-1234")
        self.assertIsNotNone(rules.clean_zip("12")[1])

    def test_status(self):
        self.assertEqual(rules.clean_status(" WIP ")[0], "In Progress")
        self.assertEqual(rules.clean_status("Done")[0], "Closed")
        self.assertIsNotNone(rules.clean_status("pending vendor")[1])

    def test_amount(self):
        self.assertEqual(rules.clean_amount("$1,234.5")[0], "1234.50")
        self.assertEqual(rules.clean_amount("(25)")[0], "-25.00")
        self.assertIsNotNone(rules.clean_amount("about 200")[1])


if __name__ == "__main__":
    unittest.main()
