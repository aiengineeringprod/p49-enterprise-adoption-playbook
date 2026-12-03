"""Assessment domains in their fixed presentation order. Each domain lives in its own module."""

from ..model import Domain
from .data import DOMAIN as DATA
from .governance import DOMAIN as GOVERNANCE
from .operations import DOMAIN as OPERATIONS
from .people import DOMAIN as PEOPLE
from .security import DOMAIN as SECURITY

DOMAINS: tuple[Domain, ...] = (GOVERNANCE, SECURITY, DATA, OPERATIONS, PEOPLE)
DOMAIN_BY_KEY: dict[str, Domain] = {domain.key: domain for domain in DOMAINS}
