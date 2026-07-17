#!/usr/bin/env python3
"""Entry point for MacUtilTUI."""

from app import MacUtilApp

if __name__ == "__main__":
    app = MacUtilApp()
    app.check_macOS()
    app.run()
