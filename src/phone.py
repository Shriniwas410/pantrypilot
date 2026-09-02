"""Phone helpers — normalize Twilio vs stored numbers; skip fake 555s."""


def normalize_phone(phone: str) -> str:
    if not phone:
        return ""
    digits = "".join(c for c in str(phone) if c.isdigit())
    if len(digits) == 10:
        digits = "1" + digits
    return f"+{digits}" if digits else str(phone).strip()


def phones_match(a: str, b: str) -> bool:
    return bool(a and b) and normalize_phone(a) == normalize_phone(b)


def is_placeholder_phone(phone: str) -> bool:
    digits = "".join(c for c in str(phone) if c.isdigit())
    if digits.startswith("1555"):
        return True
    if len(digits) == 10 and digits.startswith("555"):
        return True
    return False


def trial_safe_body(message: str, limit: int = 160) -> str:
    """Twilio Trial + UCS-2/emoji hits error 30044. Keep one GSM-7 segment."""
    if not message:
        return ""
    out = []
    for ch in message.replace("\r", " ").replace("\n", " "):
        o = ord(ch)
        if 32 <= o <= 126:
            out.append(ch)
        elif ch in "—–−":
            out.append("-")
        elif ch in "‘’´`":
            out.append("'")
        elif ch in "“”":
            out.append('"')
    text = " ".join("".join(out).split())
    if len(text) > limit:
        text = text[: limit - 3].rstrip() + "..."
    return text
