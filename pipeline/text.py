"""Repair text that was decoded with the wrong character set.

The source file has been through two bad conversions. A name that should read
"Père" arrives as the characters "PÃ¨re", because UTF-8 bytes were once read as
Windows-1252. The original script undid one step; two are needed.
"""


def _windows_bytes(text: str) -> bytes:
    # Windows-1252 leaves five byte values undefined. Latin-1 defines them all,
    # so it covers the characters cp1252 cannot encode.
    out = bytearray()
    for ch in text:
        try:
            out += ch.encode("cp1252")
        except UnicodeEncodeError:
            out += ch.encode("latin-1")
    return bytes(out)


def repair(text) -> str:
    """Return readable text. Text that is already correct comes back unchanged."""
    if not isinstance(text, str):
        return ""
    for to_bytes in (lambda s: s.encode("latin-1"), _windows_bytes):
        try:
            text = to_bytes(text).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass  # not garbled in this way, so leave it alone
    return text
