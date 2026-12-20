import base64
import json
import re
from datetime import datetime
from decimal import Decimal
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from flask import current_app

from utils.dates import LOCAL_TZ


class MpesaConfigurationError(RuntimeError):
    pass


class MpesaRequestError(RuntimeError):
    pass


class MpesaClient:
    """Minimal Safaricom Daraja STK-push client; credentials are read from app config."""

    def __init__(
        self,
        consumer_key,
        consumer_secret,
        shortcode,
        passkey,
        callback_url,
        environment="sandbox",
        timeout=10,
    ):
        self.consumer_key = consumer_key
        self.consumer_secret = consumer_secret
        self.shortcode = str(shortcode or "")
        self.passkey = passkey
        self.callback_url = callback_url
        self.environment = environment
        self.timeout = timeout
        if environment not in ("sandbox", "production"):
            raise MpesaConfigurationError("MPESA_ENVIRONMENT must be sandbox or production.")
        if not all((consumer_key, consumer_secret, self.shortcode, passkey, callback_url)):
            raise MpesaConfigurationError("Daraja credentials and callback URL are required.")
        if not callback_url.startswith("https://"):
            raise MpesaConfigurationError("The Daraja callback URL must use HTTPS.")

    @classmethod
    def from_app_config(cls):
        config = current_app.config
        return cls(
            consumer_key=config.get("MPESA_CONSUMER_KEY"),
            consumer_secret=config.get("MPESA_CONSUMER_SECRET"),
            shortcode=config.get("MPESA_SHORTCODE"),
            passkey=config.get("MPESA_PASSKEY"),
            callback_url=config.get("MPESA_CALLBACK_URL"),
            environment=config.get("MPESA_ENVIRONMENT", "sandbox"),
            timeout=config.get("MPESA_TIMEOUT", 10),
        )

    @property
    def base_url(self):
        host = "api.safaricom.co.ke" if self.environment == "production" else "sandbox.safaricom.co.ke"
        return f"https://{host}"

    def initiate_stk_push(self, phone, amount, account_reference, description):
        phone_number = self._normalize_phone(phone)
        amount = Decimal(str(amount))
        if amount <= 0 or amount != amount.to_integral_value():
            raise ValueError("M-Pesa STK amount must be a positive whole number.")
        if not account_reference or len(account_reference) > 12:
            raise ValueError("Account reference must contain 1 to 12 characters.")
        if not description or len(description) > 13:
            raise ValueError("Transaction description must contain 1 to 13 characters.")

        timestamp = datetime.now(LOCAL_TZ).strftime("%Y%m%d%H%M%S")
        password = base64.b64encode(
            f"{self.shortcode}{self.passkey}{timestamp}".encode("utf-8")
        ).decode("ascii")
        payload = {
            "BusinessShortCode": self.shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": int(amount),
            "PartyA": phone_number,
            "PartyB": self.shortcode,
            "PhoneNumber": phone_number,
            "CallBackURL": self.callback_url,
            "AccountReference": account_reference,
            "TransactionDesc": description,
        }
        return self._post_json("/mpesa/stkpush/v1/processrequest", payload)

    def _access_token(self):
        credentials = base64.b64encode(
            f"{self.consumer_key}:{self.consumer_secret}".encode("utf-8")
        ).decode("ascii")
        request = Request(
            f"{self.base_url}/oauth/v1/generate?grant_type=client_credentials",
            headers={"Authorization": f"Basic {credentials}"},
        )
        response = self._open(request)
        token = response.get("access_token")
        if not isinstance(token, str) or not token:
            raise MpesaRequestError("Daraja did not return an access token.")
        return token

    def _post_json(self, path, payload):
        body = json.dumps(payload).encode("utf-8")
        request = Request(
            f"{self.base_url}{path}",
            data=body,
            headers={
                "Authorization": f"Bearer {self._access_token()}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        return self._open(request)

    def _open(self, request):
        try:
            with urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8")
        except HTTPError as error:
            raise MpesaRequestError(f"Daraja request failed with HTTP {error.code}.") from error
        except URLError as error:
            raise MpesaRequestError("Could not reach the Daraja service.") from error

        try:
            result = json.loads(body)
        except json.JSONDecodeError as error:
            raise MpesaRequestError("Daraja returned an invalid response.") from error
        if not isinstance(result, dict):
            raise MpesaRequestError("Daraja returned an unexpected response.")
        return result

    @staticmethod
    def _normalize_phone(phone):
        if not isinstance(phone, str):
            raise ValueError("Phone number must be a string.")
        digits = re.sub(r"[\s()+-]", "", phone or "")
        if digits.startswith("0"):
            digits = "254" + digits[1:]
        elif digits.startswith("7") or digits.startswith("1"):
            digits = "254" + digits
        if not re.fullmatch(r"254[17]\d{8}", digits):
            raise ValueError("Phone number must be a valid Kenyan M-Pesa number.")
        return digits