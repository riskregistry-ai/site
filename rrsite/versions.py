"""Release identities shared by the generator, tagged build and lookup."""

import re
from dataclasses import dataclass

FIRST = "202701.1"
RELEASE_BASE = r"[0-9]{4}(?:0[1-9]|1[0-2])\.[0-9]"
BETA = r"-beta\.(?:0[1-9]|[1-9][0-9])"
SITE = re.compile(rf"({RELEASE_BASE})\.([1-9][0-9]*)({BETA})?")


def prerelease_url(version):
    if "-beta" not in version:
        return None
    if not re.fullmatch(re.escape(FIRST) + BETA, version):
        raise ValueError(f"Invalid beta distribution {version}")
    return f"https://github.com/riskregistry-ai/registry/releases/tag/v{version}"


@dataclass(frozen=True)
class SiteVersion:
    base: str
    build: int
    suffix: str

    @classmethod
    def parse(cls, value):
        match = SITE.fullmatch(value)
        if not match or (match[3] and match[1] != FIRST):
            raise ValueError(f"Invalid site version {value}")
        return cls(match[1], int(match[2]), match[3] or "")

    @property
    def data(self):
        return self.base + self.suffix

    @property
    def name(self):
        return f"{self.base}.{self.build}{self.suffix}"

    @property
    def order(self):
        # A final release follows all 99 betas, even a beta with a higher build.
        beta = int(self.suffix[-2:]) if self.suffix else 100
        return int(self.base[:6]), int(self.base[-1]), beta, self.build
