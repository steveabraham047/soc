"""Detection rule registry."""

from app.services.detection.base import AlertCandidate, DetectionRule
from app.services.detection.multiple_failed_logins import MultipleFailedLoginsRule
from app.services.detection.port_scan_simulation import PortScanSimulationRule
from app.services.detection.ssh_brute_force import SSHBruteForceRule
from app.services.detection.suspicious_powershell import SuspiciousPowerShellRule

ALL_RULES: list[DetectionRule] = [
    SSHBruteForceRule(),
    MultipleFailedLoginsRule(),
    PortScanSimulationRule(),
    SuspiciousPowerShellRule(),
]

__all__ = ["ALL_RULES", "AlertCandidate", "DetectionRule"]
