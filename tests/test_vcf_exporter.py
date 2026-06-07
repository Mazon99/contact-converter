"""Tests for vCard 3.0 export."""

import unittest
from pathlib import Path

from contact_converter.parser import parse_contact_file
from contact_converter.vcf_exporter import contact_to_vcard, safe_filename

FIXTURES = Path(__file__).parent / "fixtures"


class TestVcfExporter(unittest.TestCase):
    def test_vcard_has_required_fields(self) -> None:
        contact = parse_contact_file(FIXTURES / "forrest_gump.contact")
        vcard = contact_to_vcard(contact)

        self.assertIn("BEGIN:VCARD", vcard)
        self.assertIn("END:VCARD", vcard)
        self.assertIn("VERSION:3.0", vcard)
        self.assertIn("FN:", vcard)
        self.assertIn("N:", vcard)
        self.assertIn("forrestgump@forrestgump.com", vcard)
        self.assertIn("TEL", vcard)
        self.assertIn("EMAIL", vcard)
        self.assertIn("ORG:", vcard)

    def test_n_field_uses_structural_semicolons(self) -> None:
        """Google Contacts requires unescaped ; delimiters in the N field."""
        contact = parse_contact_file(FIXTURES / "forrest_gump.contact")
        vcard = contact_to_vcard(contact)

        self.assertIn("N:Gump;Forrest;;;", vcard)
        self.assertNotIn(r"N:Gump\;Forrest", vcard)

    def test_adr_field_uses_structural_semicolons(self) -> None:
        """ADR components must be separated by real semicolons, not \\;."""
        contact = parse_contact_file(FIXTURES / "forrest_gump.contact")
        vcard = contact_to_vcard(contact)

        self.assertIn("ADR;TYPE=WORK:;;100 Waters Edge;Baytown;LA;30314;", vcard)
        self.assertNotIn(r"\;\;100 Waters Edge", vcard)

    def test_korean_characters_preserved(self) -> None:
        """Non-English names and addresses must survive conversion as UTF-8."""
        contact = parse_contact_file(FIXTURES / "korean_contact.contact")
        vcard = contact_to_vcard(contact)

        self.assertIn("김민수", vcard)
        self.assertIn("N:김;민수;;;", vcard)
        self.assertIn("서울특별시 종로구", vcard)
        self.assertIn("대한민국", vcard)
        vcard.encode("utf-8")  # must be valid UTF-8 bytes

    def test_safe_filename(self) -> None:
        self.assertEqual(safe_filename("John Doe"), "John_Doe")
        self.assertEqual(safe_filename('Bad<>Name'), "Bad_Name")


if __name__ == "__main__":
    unittest.main()
