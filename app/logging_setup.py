"""Naplózás: tokenek és jelszavak maszkolása minden naplósorból."""
import logging
import re

_PATTERNS = [
    (re.compile(r"(?i)bearer\s+[\w\-.~+/=]+"), "Bearer ***"),
    (re.compile(r"(?i)(token|password|jelszo|secret)(['\"]?\s*[:=]\s*['\"]?)[^\s,'\"&}]+"), r"\1\2***"),
]


class RedactFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        for pat, repl in _PATTERNS:
            msg = pat.sub(repl, msg)
        record.msg, record.args = msg, ()
        return True


def setup_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    for handler in logging.getLogger().handlers:
        handler.addFilter(RedactFilter())
