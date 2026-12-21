from typing import Optional


def detect_file_signature(contents: bytes) -> Optional[str]:
    if not contents:
        return None
    if contents.startswith(b"%PDF-"):
        return "application/pdf"
    if contents.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(contents) >= 3 and contents[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    return None