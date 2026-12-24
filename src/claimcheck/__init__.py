"""claimcheck: Independent runtime referee for AI agent 'done/fixed' claims."""

from .verifier import CheckResult, VerificationReport, verify_url

__all__ = ["CheckResult", "VerificationReport", "verify_url"]
__version__ = "0.1.0"
