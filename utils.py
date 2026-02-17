from typing import Optional


def format_address(item: dict) -> str:
    """Build a full address string from AffordableHousing listing fields."""
    line1 = item.get("AddressLine1", "")
    line2 = item.get("AddressLine2", "")
    street = f"{line1} #{line2}".strip(" #") if line2 else line1

    city = item.get("City", "")
    state = item.get("State", "")
    zip_code = item.get("Zip", "")

    city_state_zip = ", ".join(
        p for p in [city, f"{state} {zip_code}".strip()] if p
    )
    if street and city_state_zip:
        return f"{street}, {city_state_zip}"
    return street or city_state_zip


def compute_bathrooms(full: Optional[int], half: Optional[int]) -> Optional[float]:
    """Compute total bathroom count from full + half baths."""
    if full is None and half is None:
        return None
    total = (full or 0) + (half or 0) * 0.5
    return total if total > 0 else None


def truncate_description(text: Optional[str], max_length: int = 500) -> str:
    """Truncate description for CSV readability."""
    if not text:
        return ""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."


def safe_int(value) -> Optional[int]:
    """Parse a value to int, returning None for 0 or failure."""
    if value is None:
        return None
    try:
        val = int(value)
        return val if val > 0 else None
    except (ValueError, TypeError):
        return None
