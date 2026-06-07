"""Tests for the .contact file parser."""

import unittest
from pathlib import Path

from contact_converter.parser import parse_contact_file

FIXTURES = Path(__file__).parent / "fixtures"


class TestWindowsContactParser(unittest.TestCase):
    def test_parses_forrest_gump_fixture(self) -> None:
        contact = parse_contact_file(FIXTURES / "forrest_gump.contact")

        self.assertEqual(contact.given_name, "Forrest")
        self.assertEqual(contact.family_name, "Gump")
        self.assertEqual(contact.formatted_name, "Gump, Forrest")
        self.assertEqual(len(contact.emails), 1)
        self.assertEqual(contact.emails[0].address, "forrestgump@forrestgump.com")
        self.assertEqual(len(contact.phones), 2)
        self.assertEqual(contact.phones[0].number, "(111) 555-1212")
        self.assertIn("Business", contact.phones[0].labels)
        self.assertEqual(len(contact.addresses), 1)
        self.assertEqual(contact.addresses[0].locality, "Baytown")
        self.assertEqual(contact.organization, "Bubba Gump Shrimp Co.")
        self.assertEqual(contact.job_title, "Shrimp Man")
        self.assertTrue(contact.has_importable_data())

    def test_skips_nil_email_entries(self) -> None:
        contact = parse_contact_file(FIXTURES / "forrest_gump.contact")
        # Only one real email; nil placeholder should be ignored
        self.assertEqual(len(contact.emails), 1)


if __name__ == "__main__":
    unittest.main()
