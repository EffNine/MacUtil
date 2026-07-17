#!/usr/bin/env python3
"""Entry point for MacUtilTUI."""

from app import MacUtilApp


def main() -> None:
    app = MacUtilApp()
    app.check_macOS()
    app.run()


if __name__ == "__main__":
    main()
