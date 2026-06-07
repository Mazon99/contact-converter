"""Tests for batch folder conversion."""

import shutil
import tempfile
import unittest
from pathlib import Path

from contact_converter.converter import convert_folder, find_contact_files

FIXTURES = Path(__file__).parent / "fixtures"


class TestConverter(unittest.TestCase):
    def test_convert_folder_writes_vcf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source"
            dest = Path(tmp) / "dest"
            source.mkdir()
            shutil.copy(FIXTURES / "forrest_gump.contact", source / "forrest_gump.contact")

            result = convert_folder(source, dest, combined=True)

            self.assertEqual(result.converted, 1)
            self.assertEqual(result.errors, 0)
            self.assertTrue(any(dest.glob("*.vcf")))
            self.assertTrue((dest / "all_contacts.vcf").exists())

    def test_recursive_scan_finds_nested_contacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source"
            nested = source / "nested"
            nested.mkdir(parents=True)
            shutil.copy(FIXTURES / "forrest_gump.contact", nested / "forrest_gump.contact")

            flat = find_contact_files(source, recursive=False)
            deep = find_contact_files(source, recursive=True)

            self.assertEqual(len(flat), 0)
            self.assertEqual(len(deep), 1)


if __name__ == "__main__":
    unittest.main()
