import json
import os
import urllib.request


class CheckboxPRROClient:
    """Клієнт інтеграції з хмарним ПРРО Checkbox (REST API v1)."""

    BASE_URL = "https://api.checkbox.ua/api/v1"

    def __init__(self, license_key=None, pin_code=None):
        self.license_key = license_key or os.environ.get("CHECKBOX_LICENSE_KEY", "")
        self.pin_code = pin_code or os.environ.get("CHECKBOX_CASHIER_PIN", "")
        self.access_token = None

    def _request(self, endpoint, payload=None, method="POST", use_license=False):
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (compatible; AgroPostachCRM/1.0)",
            "X-Client-Name": "AgroPostachCRM",
            "X-Client-Version": "1.0.0",
        }
        if use_license and self.license_key:
            headers["X-License-Key"] = self.license_key
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"

        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(
            f"{self.BASE_URL}{endpoint}",
            data=data,
            headers=headers,
            method=method,
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def sign_in_cashier(self):
        """Авторизація касира за пін-кодом та отримання Bearer JWT токена."""
        res = self._request(
            "/cashier/signinPinCode",
            {"pin_code": self.pin_code},
            method="POST",
            use_license=True,
        )
        self.access_token = res.get("access_token")
        return bool(self.access_token)

    def create_sell_receipt(self, product_name, price_uah, quantity=1, client_email=None):
        """Формує фіскальний чек продажу (сума у копійках згідно зі специфікацією ПРРО)."""
        if not self.access_token:
            self.sign_in_cashier()

        price_kopecks = int(round(float(price_uah) * 100))
        total_kopecks = price_kopecks * int(quantity)

        payload = {
            "goods": [
                {
                    "good": {
                        "code": "AGRO-001",
                        "name": product_name[:120],
                        "price": price_kopecks,
                    },
                    "quantity": int(quantity) * 1000,
                }
            ],
            "payments": [
                {
                    "type": "CASHLESS",
                    "value": total_kopecks,
                }
            ],
        }
        if client_email:
            payload["delivery"] = {"emails": [client_email]}

        return self._request("/receipts/sell", payload=payload, method="POST", use_license=True)
