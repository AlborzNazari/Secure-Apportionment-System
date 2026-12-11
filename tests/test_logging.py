"""A log directory the process cannot write must not stop the app from starting."""
import logging
import os

import pytest


def test_logging_falls_back_when_log_dir_is_not_writable(monkeypatch, tmp_path):
    import src.logging_setup as logging_setup

    logs = tmp_path / "logs"
    logs.mkdir()
    logs.chmod(0o500)
    if os.access(logs, os.W_OK):
        pytest.skip("this environment ignores directory write permissions")

    monkeypatch.chdir(tmp_path)
    logger = logging.getLogger("SecureApportionment")
    previous = logger.handlers[:]
    logger.handlers.clear()
    try:
        logging_setup.setup_logging()
        assert any(isinstance(handler, logging.StreamHandler) for handler in logger.handlers)
        assert not any(isinstance(handler, logging.FileHandler) for handler in logger.handlers)
    finally:
        for handler in logger.handlers:
            handler.close()
        logger.handlers[:] = previous
        logs.chmod(0o700)
