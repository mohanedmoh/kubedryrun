"""The way to the internet through a proxy, and the certificates that such a proxy may need. Most learners have neither."""

import os
import re
import ssl
from pathlib import Path

from . import Problem

CERTIFICATES = Path("/certificates.pem")  # ./dryrun puts the file from KUBEDRYRUN_CA there
NAMES = "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY"
HERE = "localhost", "127.0.0.0/8", "::1"  # kind adds its network, the nodes, Pods and Services, but not these


def settings() -> dict[str, str]:
    """The variables for the proxy, in capital and in small letters because programs differ. Empty if there is none."""
    http, https, direct = (os.environ.get(name) or os.environ.get(name.lower(), "") for name in NAMES)
    if not (http or https):
        return {}
    places = [place.strip() for place in direct.split(",") if place.strip()]
    values = http, https, ",".join(dict.fromkeys([*places, *HERE]))
    return {name: value for name, value in zip(NAMES + tuple(map(str.lower, NAMES)), values * 2) if value}


def certificates() -> str:
    """The text of the file with certificates. Empty if there is none."""
    if not CERTIFICATES.is_file():
        return ""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    try:
        context.load_verify_locations(CERTIFICATES)
    except ssl.SSLError:
        raise Problem("The file in KUBEDRYRUN_CA is damaged. At least one certificate in it cannot be read.") from None
    if not context.get_ca_certs():
        raise Problem(
            "The file in KUBEDRYRUN_CA has no certificate of a CA. It must be the one that signs the others, "
            "and not the one of a single website."
        )
    return CERTIFICATES.read_text(errors="replace")


def trusting(recipe: str) -> str:
    """A Dockerfile in which every step trusts the certificates. Nothing of them stays in the image. ./dryrun does the same."""
    step = "RUN --mount=type=secret,id=certificates export SSL_CERT_FILE=/run/secrets/certificates; "
    return re.sub("^RUN ", step, recipe, flags=re.M)


def hide_login(text: str) -> str:
    """The same text, without the name and the password that the address of a proxy may contain."""
    for address in settings().values():
        login, _, place = re.sub(r"^\w+://", "", address).rpartition("@")
        host = re.split("[:/]", place)[0]
        for shown in (login, login.replace("'", "'\"'\"'")) if login else ():  # kind writes commands as a shell needs them
            text = text.replace(f"{shown}@{host}", f"...@{host}")
    return text
