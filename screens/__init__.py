"""Tab panels for MacUtilTUI."""

from screens.system_screen import SystemPanel
from screens.disk_screen import DiskPanel
from screens.network_screen import NetworkPanel
from screens.process_screen import ProcessPanel
from screens.services_screen import ServicesPanel
from screens.update_screen import UpdatePanel
from screens.security_screen import SecurityPanel
from screens.brew_screen import BrewPanel
from screens.splash_screen import SplashScreen

__all__ = [
    "SystemPanel",
    "DiskPanel",
    "NetworkPanel",
    "ProcessPanel",
    "ServicesPanel",
    "UpdatePanel",
    "SecurityPanel",
    "BrewPanel",
    "SplashScreen",
]
