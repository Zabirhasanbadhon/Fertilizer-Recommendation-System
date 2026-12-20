import logging
import sys

from src.config import LOG_PATH, LOGS_DIR


def setup_logging() -> None:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.FileHandler(LOG_PATH, encoding="utf-8"), logging.StreamHandler()],
    )


def main() -> int:
    setup_logging()
    log = logging.getLogger("main")
    try:
        import tkinter  # noqa: F401
    except ImportError:
        print("Tkinter is not available. Reinstall Python from python.org and make "
              "sure 'tcl/tk and IDLE' is ticked in the installer.")
        return 1
    from src.services import AppContext
    from gui.app import App

    log.info("Starting application")
    app = App(AppContext())
    app.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
