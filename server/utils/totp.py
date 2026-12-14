import pyotp


def new_secret():
    return pyotp.random_base32()


def provisioning_uri(secret, email, issuer="POS"):
    """The otpauth:// link a phone authenticator app scans as a QR code."""
    return pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name=issuer)


def verify_code(secret, code):
    """6-digit, 30-second codes. Accepts one step either side for clock drift."""
    return pyotp.TOTP(secret).verify(str(code), valid_window=1)