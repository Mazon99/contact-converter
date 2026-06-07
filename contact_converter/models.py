"""Data models shared across parser and exporter modules."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Phone:
    """A phone number with optional type labels (e.g. Mobile, Business)."""

    number: str
    labels: list[str] = field(default_factory=list)


@dataclass
class Email:
    """An email address with optional type labels."""

    address: str
    labels: list[str] = field(default_factory=list)


@dataclass
class Address:
    """A physical mailing address with optional type labels."""

    street: str = ""
    locality: str = ""  # city
    region: str = ""  # state/province
    postal_code: str = ""
    country: str = ""
    labels: list[str] = field(default_factory=list)


@dataclass
class Contact:
    """Normalized contact record used by both parser and VCF exporter."""

    # Name fields
    given_name: str = ""
    family_name: str = ""
    middle_name: str = ""
    prefix: str = ""
    suffix: str = ""
    formatted_name: str = ""
    nickname: str = ""

    # Collections
    phones: list[Phone] = field(default_factory=list)
    emails: list[Email] = field(default_factory=list)
    addresses: list[Address] = field(default_factory=list)
    urls: list[str] = field(default_factory=list)

    # Work info
    organization: str = ""
    job_title: str = ""
    department: str = ""

    # Other
    notes: str = ""
    birthday: str = ""  # YYYY-MM-DD
    photo_base64: str = ""
    photo_mime: str = "image/jpeg"

    # Source tracking
    source_file: str = ""

    def display_name(self) -> str:
        """Best available display name for filenames and FN field."""
        if self.formatted_name.strip():
            return self.formatted_name.strip()
        parts = [self.given_name, self.family_name]
        joined = " ".join(p.strip() for p in parts if p.strip())
        if joined:
            return joined
        if self.emails:
            return self.emails[0].address
        if self.phones:
            return self.phones[0].number
        return "Unknown"

    def has_importable_data(self) -> bool:
        """True if the contact has at least a name, email, or phone."""
        name = self.given_name or self.family_name or self.formatted_name
        return bool(name or self.emails or self.phones)
