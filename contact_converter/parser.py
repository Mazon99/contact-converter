"""Parse Windows .contact files (XML) and Truecaller JSON backups."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from contact_converter.models import Address, Contact, Email, Phone

# Microsoft's official namespace for Windows Contact XML files
CONTACT_NS = "http://schemas.microsoft.com/Contact"
XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"

# Register namespaces so ElementTree can find elements reliably
ET.register_namespace("c", CONTACT_NS)
ET.register_namespace("xsi", XSI_NS)


def parse_contact_bytes(filename: str, raw: bytes) -> Contact:
    """
    Parse contact data from memory (used by the web app for uploaded files).

    Args:
        filename: Original filename (e.g. "Jane.contact") — stored on the Contact.
        raw: File bytes from an upload or drag-and-drop.
    """
    text = _decode_contact_text(raw).strip()

    if text.startswith("{") or text.startswith("["):
        contact = _parse_truecaller_json(text)
    else:
        contact = _parse_windows_xml(text)

    contact.source_file = filename
    return contact


def parse_contact_file(path: Path) -> Contact:
    """
    Read a .contact file and return a normalized Contact object.

    Detects format automatically:
    - XML  → Windows Contacts (Vista/7)
    - JSON → Truecaller mobile backup
    """
    return parse_contact_bytes(path.name, path.read_bytes())


def _parse_windows_xml(text: str) -> Contact:
    """Parse Microsoft's XML-based .contact schema."""
    root = ET.fromstring(text)
    contact = Contact()

    # --- Single-value fields ---
    contact.notes = _find_text(root, "Notes")
    contact.nickname = _first_in_collection(root, "NameCollection", "Name", "NickName")

    # --- Name (first entry in NameCollection) ---
    for name_el in _find_all(root, "NameCollection", "Name"):
        if _is_nil(name_el):
            continue
        contact.given_name = _child_text(name_el, "GivenName")
        contact.family_name = _child_text(name_el, "FamilyName")
        contact.middle_name = _child_text(name_el, "MiddleName")
        contact.prefix = _child_text(name_el, "Prefix")
        contact.suffix = _child_text(name_el, "Suffix")
        contact.formatted_name = _child_text(name_el, "FormattedName")
        break  # use primary name entry

    # --- Phone numbers ---
    for phone_el in _find_all(root, "PhoneNumberCollection", "PhoneNumber"):
        if _is_nil(phone_el):
            continue
        number = _child_text(phone_el, "Number") or _child_text(phone_el, "Alternate")
        if number:
            labels = _get_labels(phone_el)
            contact.phones.append(Phone(number=number, labels=labels))

    # --- Email addresses ---
    for email_el in _find_all(root, "EmailAddressCollection", "EmailAddress"):
        if _is_nil(email_el):
            continue
        address = _child_text(email_el, "Address")
        if address:
            labels = _get_labels(email_el)
            contact.emails.append(Email(address=address, labels=labels))

    # --- Physical addresses ---
    for addr_el in _find_all(root, "PhysicalAddressCollection", "PhysicalAddress"):
        if _is_nil(addr_el):
            continue
        addr = Address(
            street=_child_text(addr_el, "Street"),
            locality=_child_text(addr_el, "Locality"),
            region=_child_text(addr_el, "Region"),
            postal_code=_child_text(addr_el, "PostalCode"),
            country=_child_text(addr_el, "Country"),
            labels=_get_labels(addr_el),
        )
        if any([addr.street, addr.locality, addr.region, addr.postal_code, addr.country]):
            contact.addresses.append(addr)

    # --- URLs ---
    for url_el in _find_all(root, "UrlCollection", "Url"):
        if _is_nil(url_el):
            continue
        value = _child_text(url_el, "Value")
        if value:
            contact.urls.append(value)

    # --- Job / organization (first Position entry) ---
    for pos_el in _find_all(root, "PositionCollection", "Position"):
        if _is_nil(pos_el):
            continue
        contact.organization = _child_text(pos_el, "Company") or _child_text(pos_el, "Organization")
        contact.job_title = _child_text(pos_el, "JobTitle")
        contact.department = _child_text(pos_el, "Department")
        break

    # --- Birthday from DateCollection ---
    for date_el in _find_all(root, "DateCollection", "Date"):
        if _is_nil(date_el):
            continue
        labels = _get_labels(date_el)
        value = _child_text(date_el, "Value")
        if value and any("Birthday" in lbl or "birthday" in lbl.lower() for lbl in labels):
            contact.birthday = _normalize_date(value)
            break

    # --- Photo (first non-nil photo, skip if too large) ---
    for photo_el in _find_all(root, "PhotoCollection", "Photo"):
        if _is_nil(photo_el):
            continue
        value_el = _find_child(photo_el, "Value")
        if value_el is not None and value_el.text:
            mime = value_el.attrib.get(f"{{{CONTACT_NS}}}ContentType", "image/jpeg")
            # Strip namespace prefix from attribute if present
            for key, val in value_el.attrib.items():
                if key.endswith("ContentType"):
                    mime = val
            b64 = value_el.text.strip()
            # Skip oversized photos (>500 KB decoded ≈ 680 KB base64)
            if len(b64) < 700_000:
                contact.photo_base64 = b64
                contact.photo_mime = mime
            break

    return contact


def _parse_truecaller_json(text: str) -> Contact:
    """Parse Truecaller-style JSON .contact backup (simplified mapping)."""
    data = json.loads(text)
    if isinstance(data, list) and data:
        data = data[0]

    contact = Contact()
    contact.given_name = str(data.get("firstName", data.get("givenName", "")))
    contact.family_name = str(data.get("lastName", data.get("familyName", "")))
    contact.formatted_name = str(data.get("name", data.get("displayName", "")))

    for phone in data.get("phones", data.get("phoneNumbers", [])):
        if isinstance(phone, dict):
            number = phone.get("number", phone.get("value", ""))
            label = phone.get("type", phone.get("label", "Mobile"))
        else:
            number = str(phone)
            label = "Mobile"
        if number:
            contact.phones.append(Phone(number=number, labels=[label]))

    for email in data.get("emails", data.get("emailAddresses", [])):
        if isinstance(email, dict):
            address = email.get("address", email.get("value", ""))
        else:
            address = str(email)
        if address:
            contact.emails.append(Email(address=address, labels=["Other"]))

    return contact


def _decode_contact_text(raw: bytes) -> str:
    """
    Decode .contact file bytes to text, preserving non-English characters.

    Windows often saves contacts as UTF-16; others use UTF-8. We detect the
    encoding from BOM bytes or the XML declaration before decoding.
    """
    if raw.startswith(b"\xff\xfe"):
        return raw.decode("utf-16-le")
    if raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16-be")
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig")

    head = raw[:300].decode("ascii", errors="ignore").lower()
    encoding_match = re.search(r'encoding=["\']([^"\']+)["\']', head)
    if encoding_match:
        encoding = encoding_match.group(1)
        try:
            return raw.decode(encoding)
        except (LookupError, UnicodeDecodeError):
            pass

    for codec in ("utf-8", "utf-16-le", "utf-16-be", "cp949"):
        try:
            return raw.decode(codec)
        except UnicodeDecodeError:
            continue

    return raw.decode("utf-8", errors="replace")


# --- XML helper functions ---


def _ns_tag(local_name: str) -> str:
    """Build a namespaced tag string for ElementTree lookups."""
    return f"{{{CONTACT_NS}}}{local_name}"


def _find_child(parent: ET.Element, local_name: str) -> ET.Element | None:
    return parent.find(_ns_tag(local_name))


def _child_text(parent: ET.Element, local_name: str) -> str:
    child = _find_child(parent, local_name)
    return (child.text or "").strip() if child is not None else ""


def _find_text(root: ET.Element, local_name: str) -> str:
    el = root.find(_ns_tag(local_name))
    return (el.text or "").strip() if el is not None else ""


def _find_all(root: ET.Element, collection: str, item: str) -> list[ET.Element]:
    """Find all items inside a named collection (e.g. PhoneNumberCollection → PhoneNumber)."""
    coll = root.find(_ns_tag(collection))
    if coll is None:
        return []
    return list(coll.findall(_ns_tag(item)))


def _first_in_collection(root: ET.Element, collection: str, item: str, field: str) -> str:
    for el in _find_all(root, collection, item):
        if not _is_nil(el):
            return _child_text(el, field)
    return ""


def _is_nil(element: ET.Element) -> bool:
    """Check if an element is marked as nil (empty placeholder)."""
    nil_attr = f"{{{XSI_NS}}}nil"
    return element.attrib.get(nil_attr, "").lower() == "true"


def _get_labels(element: ET.Element) -> list[str]:
    """Extract label strings from a LabelCollection child."""
    labels: list[str] = []
    label_coll = element.find(_ns_tag("LabelCollection"))
    if label_coll is not None:
        for label_el in label_coll.findall(_ns_tag("Label")):
            if label_el.text:
                labels.append(label_el.text.strip())
    return labels


def _normalize_date(value: str) -> str:
    """Convert Windows date strings to YYYY-MM-DD for vCard BDAY."""
    # Common formats: 2009-04-01T14:20:31Z, 2009-04-01, 04/01/2009
    value = value.strip()
    if "T" in value:
        value = value.split("T")[0]
    if len(value) >= 10 and value[4] == "-":
        return value[:10]
    return value
