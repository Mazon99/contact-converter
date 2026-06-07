"""Export normalized Contact objects to vCard 3.0 (.vcf) format."""

from __future__ import annotations

import re
from contact_converter.models import Address, Contact, Email, Phone

# Map Windows contact labels to vCard TYPE parameters
LABEL_TO_VCARD: dict[str, str] = {
    "business": "WORK",
    "personal": "HOME",
    "mobile": "CELL",
    "cellular": "CELL",
    "pcs": "CELL",
    "fax": "FAX",
    "voice": "VOICE",
    "preferred": "PREF",
    "car": "CAR",
    "pager": "PAGER",
    "video": "VIDEO",
    "other": "OTHER",
}

MAX_LINE_LENGTH = 75
# Google Contacts and many importers fail on folded base64 PHOTO lines
MAX_PHOTO_BASE64_LEN = 680_000  # ~500 KB decoded image
PRODID = "-//Contact Converter//EN"


def contact_to_vcard(contact: Contact) -> str:
    """Convert a single Contact to a vCard 3.0 string."""
    lines: list[str] = ["BEGIN:VCARD", "VERSION:3.0", f"PRODID:{PRODID}"]

    # --- Required name fields (FN and N) ---
    fn = contact.formatted_name or _build_formatted_name(contact)
    lines.append(f"FN:{_escape(fn)}")
    lines.append(f"N:{_build_n_field(contact)}")

    if contact.nickname:
        lines.append(f"NICKNAME:{_escape(contact.nickname)}")

    # --- Phones ---
    for phone in contact.phones:
        types = _map_labels(phone.labels, default_voice=True)
        type_str = _format_types(types)
        lines.append(f"TEL{type_str}:{_escape(phone.number)}")

    # --- Emails ---
    for email in contact.emails:
        types = _map_labels(email.labels)
        type_str = _format_types(types or ["INTERNET"])
        lines.append(f"EMAIL{type_str}:{_escape(email.address)}")

    # --- Addresses ---
    for addr in contact.addresses:
        types = _map_labels(addr.labels)
        type_str = _format_types(types)
        lines.append(f"ADR{type_str}:{_format_adr(addr)}")

    # --- Organization ---
    if contact.organization:
        lines.append(f"ORG:{_escape(contact.organization)}")
    if contact.job_title:
        lines.append(f"TITLE:{_escape(contact.job_title)}")

    # --- URLs ---
    for url in contact.urls:
        lines.append(f"URL:{_escape(url)}")

    # --- Notes ---
    if contact.notes:
        lines.append(f"NOTE:{_escape(contact.notes)}")

    # --- Birthday ---
    if contact.birthday:
        lines.append(f"BDAY:{contact.birthday}")

    # --- Photo (embedded base64) — omitted if oversized; never line-folded ---
    photo_b64 = _clean_base64(contact.photo_base64)
    if photo_b64 and len(photo_b64) <= MAX_PHOTO_BASE64_LEN:
        mime = contact.photo_mime.split("/")[-1].upper() if "/" in contact.photo_mime else "JPEG"
        lines.append(f"PHOTO;ENCODING=b;TYPE={mime}:{photo_b64}")

    lines.append("END:VCARD")
    return _fold_lines(lines)


def contacts_to_combined_vcard(contacts: list[Contact]) -> str:
    """Join multiple contacts into one .vcf file (multiple BEGIN/END blocks)."""
    return "\r\n".join(contact_to_vcard(c) for c in contacts)


def _build_formatted_name(contact: Contact) -> str:
    """Build a display name from structured name parts."""
    parts: list[str] = []
    if contact.prefix:
        parts.append(contact.prefix)
    if contact.given_name:
        parts.append(contact.given_name)
    if contact.middle_name:
        parts.append(contact.middle_name)
    if contact.family_name:
        parts.append(contact.family_name)
    if contact.suffix:
        parts.append(contact.suffix)
    return " ".join(parts) if parts else "Unknown"


def _build_n_field(contact: Contact) -> str:
    """
    Build the structured N field: Last;First;Middle;Prefix;Suffix

    Semicolons between components are structural delimiters — only escape
    semicolons inside each name part, not the delimiters themselves.
    """
    return ";".join([
        _escape(contact.family_name),
        _escape(contact.given_name),
        _escape(contact.middle_name),
        _escape(contact.prefix),
        _escape(contact.suffix),
    ])


def _format_adr(addr: Address) -> str:
    """
    Build ADR value: PO Box;Extended;Street;City;Region;Postal;Country

    Each component is escaped individually; semicolons between them are
    structural delimiters required by RFC 2426.
    """
    return ";".join([
        _escape(""),  # PO Box
        _escape(""),  # Extended address
        _escape(addr.street),
        _escape(addr.locality),
        _escape(addr.region),
        _escape(addr.postal_code),
        _escape(addr.country),
    ])


def _map_labels(labels: list[str], default_voice: bool = False) -> list[str]:
    """Convert Windows label strings to vCard TYPE values."""
    types: list[str] = []
    for label in labels:
        mapped = LABEL_TO_VCARD.get(label.lower())
        if mapped and mapped not in types:
            types.append(mapped)
    if default_voice and "VOICE" not in types and "CELL" not in types and "FAX" not in types:
        types.append("VOICE")
    return types


def _format_types(types: list[str]) -> str:
    """Format TYPE parameters for a vCard property, e.g. ;TYPE=WORK,VOICE"""
    if not types:
        return ""
    return f";TYPE={','.join(types)}"


def _escape(value: str) -> str:
    """Escape special characters per vCard 3.0 rules."""
    value = value.replace("\\", "\\\\")
    value = value.replace(";", r"\;")
    value = value.replace(",", r"\,")
    value = value.replace("\n", r"\n")
    value = value.replace("\r", "")
    return value


def _clean_base64(data: str) -> str:
    """Remove whitespace/newlines from embedded photo data (breaks many importers)."""
    return "".join(data.split())


def _fold_lines(lines: list[str]) -> str:
    """
    Apply RFC 2426 line folding: lines longer than 75 chars are split
    with CRLF + space continuation.

    PHOTO lines are never folded — Google Contacts rejects folded base64.
    """
    folded: list[str] = []
    for line in lines:
        if line.startswith("PHOTO;") or len(line) <= MAX_LINE_LENGTH:
            folded.append(line)
            continue

        # RFC 2426 limits lines to 75 UTF-8 *bytes* (important for Korean, etc.)
        encoded = line.encode("utf-8")
        pos = 0
        while pos < len(encoded):
            end = min(pos + MAX_LINE_LENGTH, len(encoded))
            chunk = encoded[pos:end].decode("utf-8")
            folded.append(chunk if pos == 0 else " " + chunk)
            pos = end
    return "\r\n".join(folded) + "\r\n"


def safe_filename(name: str) -> str:
    """Turn a display name into a safe filesystem name."""
    # Replace unsafe characters with underscores
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    safe = re.sub(r"\s+", "_", safe.strip())
    safe = re.sub(r"_+", "_", safe)
    return safe[:100] if safe else "Unknown"
