import logging

# Bibliothèques qui peuvent journaliser des en-têtes ou des corps de requête (clé API).
_QUIET_LOGGERS = ("anthropic", "httpx", "httpcore", "httpx2", "httpcore2")


def setup_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=level.upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    # Jamais plus verbeux que WARNING, même avec LOG_LEVEL=DEBUG.
    configured = logging.getLevelNamesMapping().get(level.upper(), logging.INFO)
    for name in _QUIET_LOGGERS:
        logging.getLogger(name).setLevel(max(configured, logging.WARNING))
