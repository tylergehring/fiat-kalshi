import json
import os
import ssl
import urllib.error
import urllib.parse
import urllib.request
import base64
import datetime
from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Tuple, Union

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.exceptions import InvalidSignature


class KalshiApiError(RuntimeError):
	def __init__(
		self,
		message: str,
		*,
		status_code: Optional[int] = None,
		response_body: Optional[Union[str, Dict[str, Any]]] = None,
		url: Optional[str] = None,
	) -> None:
		super().__init__(message)
		self.status_code = status_code
		self.response_body = response_body
		self.url = url


@dataclass
class KalshiAuth:
	email: Optional[str] = None
	password: Optional[str] = None
	token: Optional[str] = None
	key_id: Optional[str] = None
	private_key: Optional[rsa.RSAPrivateKey] = None


class KalshiClient:
	"""Minimal Kalshi REST client.

	This implementation is intentionally conservative: it provides a generic HTTP layer
	plus a few convenience methods for market data. It supports either:
	- a bearer token (recommended if you have one), or
	- an email/password login flow (endpoint/response formats can vary, so this is best-effort).
	"""

	def __init__(
		self,
		*,
		base_url: str,
		auth: Optional[KalshiAuth] = None,
		timeout_seconds: int = 30,
		user_agent: str = "fiat-kalshi/0.1",
	) -> None:
		self.base_url = base_url.rstrip("/")
		self.auth = auth or KalshiAuth()
		self.timeout_seconds = timeout_seconds
		self.user_agent = user_agent

		# stdlib SSL context (uses system CA certs)
		self._ssl_context = ssl.create_default_context()

	@classmethod
	def from_env(cls) -> "KalshiClient":
		base_url = os.getenv("KALSHI_API_BASE_URL", "").strip() or "https://api.elections.kalshi.com/trade-api/v2"
		email = os.getenv("KALSHI_EMAIL")
		password = os.getenv("KALSHI_PASSWORD")
		token = os.getenv("KALSHI_API_TOKEN") or os.getenv("KALSHI_TOKEN")

		key_id = os.getenv("KALSHI_API_KEY_ID")
		private_key_path = os.getenv("KALSHI_API_PRIVATE_KEY_FILE")
		private_key = None
		if private_key_path:
			try:
				with open(private_key_path, "rb") as key_file:
					private_key = serialization.load_pem_private_key(
						key_file.read(),
						password=None,
					)
			except Exception as e:
				# Log or warn? For now just let it fail if the file is bad, or maybe ignore?
				# Better to fail if the user explicitly set the var.
				print(f"Warning: Failed to load private key from {private_key_path}: {e}")

		timeout_seconds = int(os.getenv("KALSHI_TIMEOUT_SECONDS", "30"))
		return cls(
			base_url=base_url,
			auth=KalshiAuth(
				email=email, 
				password=password, 
				token=token,
				key_id=key_id,
				private_key=private_key
			),
			timeout_seconds=timeout_seconds,
		)

	def _build_url(self, path: str, params: Optional[Mapping[str, Any]] = None) -> str:
		if not path:
			raise ValueError("path is required")
		if not path.startswith("/"):
			path = "/" + path

		url = self.base_url + path

		if params:
			# Drop None values to keep querystrings clean
			clean_params: Dict[str, Any] = {k: v for k, v in params.items() if v is not None}
			if clean_params:
				url = url + "?" + urllib.parse.urlencode(clean_params, doseq=True)
		return url

	def _default_headers(self) -> Dict[str, str]:
		headers = {
			"Accept": "application/json",
			"User-Agent": self.user_agent,
		}
		if self.auth.token:
			headers["Authorization"] = f"Bearer {self.auth.token}"
		return headers

	def _sign_pss_text(self, text: str) -> str:
		if not self.auth.private_key:
			raise ValueError("Private key is required for signing")

		message = text.encode('utf-8')
		try:
			signature = self.auth.private_key.sign(
				message,
				padding.PSS(
					mgf=padding.MGF1(hashes.SHA256()),
					salt_length=padding.PSS.DIGEST_LENGTH
				),
				hashes.SHA256()
			)
			return base64.b64encode(signature).decode('utf-8')
		except InvalidSignature as e:
			raise ValueError("RSA sign PSS failed") from e

	def request(
		self,
		method: str,
		path: str,
		*,
		params: Optional[Mapping[str, Any]] = None,
		json_body: Optional[Mapping[str, Any]] = None,
		headers: Optional[Mapping[str, str]] = None,
	) -> Tuple[int, Union[Dict[str, Any], str, None]]:
		"""Make an HTTP request and parse JSON responses when possible.

		Returns: (status_code, parsed_json_or_text_or_none)
		"""
		url = self._build_url(path, params=params)
		merged_headers = self._default_headers()
		if headers:
			merged_headers.update(dict(headers))

		# Add API Key headers if configured
		if self.auth.key_id and self.auth.private_key:
			timestamp = str(int(datetime.datetime.now().timestamp() * 1000))
			
			# Extract path from URL for signing (including base path if any)
			parsed_url = urllib.parse.urlparse(url)
			path_to_sign = parsed_url.path
			
			msg_string = timestamp + method.upper() + path_to_sign
			signature = self._sign_pss_text(msg_string)
			
			merged_headers["KALSHI-ACCESS-KEY"] = self.auth.key_id
			merged_headers["KALSHI-ACCESS-TIMESTAMP"] = timestamp
			merged_headers["KALSHI-ACCESS-SIGNATURE"] = signature

		data: Optional[bytes] = None
		if json_body is not None:
			merged_headers.setdefault("Content-Type", "application/json")
			data = json.dumps(json_body).encode("utf-8")

		req = urllib.request.Request(url=url, data=data, method=method.upper())
		for k, v in merged_headers.items():
			req.add_header(k, v)

		try:
			with urllib.request.urlopen(req, timeout=self.timeout_seconds, context=self._ssl_context) as resp:
				status = getattr(resp, "status", None) or resp.getcode()
				raw = resp.read()
				if not raw:
					return status, None

				text = raw.decode("utf-8", errors="replace")
				try:
					return status, json.loads(text)
				except json.JSONDecodeError:
					return status, text

		except urllib.error.HTTPError as e:
			status = e.code
			body_bytes = e.read() if hasattr(e, "read") else b""
			body_text = body_bytes.decode("utf-8", errors="replace") if body_bytes else ""
			parsed: Union[str, Dict[str, Any]] = body_text
			if body_text:
				try:
					parsed = json.loads(body_text)
				except json.JSONDecodeError:
					parsed = body_text

			raise KalshiApiError(
				f"Kalshi API request failed: {method.upper()} {url} ({status})",
				status_code=status,
				response_body=parsed,
				url=url,
			) from e
		except urllib.error.URLError as e:
			raise KalshiApiError(
				f"Kalshi API request failed: {method.upper()} {url} (network error)",
				url=url,
			) from e

	def login(self, *, endpoint: str = "/login") -> str:
		"""Best-effort login for email/password flows.

		Kalshi authentication has changed over time; if you have a token, prefer
		setting `KALSHI_API_TOKEN` and skipping login.
		"""
		if self.auth.token:
			return self.auth.token
		if not self.auth.email or not self.auth.password:
			raise ValueError("Missing credentials: set KALSHI_EMAIL and KALSHI_PASSWORD (or KALSHI_API_TOKEN).")

		status, payload = self.request(
			"POST",
			endpoint,
			json_body={
				"email": self.auth.email,
				"password": self.auth.password,
			},
			headers={"Accept": "application/json"},
		)

		if status < 200 or status >= 300:
			raise KalshiApiError(f"Login failed with status {status}", status_code=status, response_body=payload)

		token = None
		if isinstance(payload, dict):
			# Try a few common token keys
			for key in ("token", "access_token", "accessToken", "bearer_token", "bearerToken"):
				value = payload.get(key)
				if isinstance(value, str) and value.strip():
					token = value.strip()
					break
			# Sometimes nested
			if token is None:
				data = payload.get("data")
				if isinstance(data, dict):
					for key in ("token", "access_token", "accessToken"):
						value = data.get(key)
						if isinstance(value, str) and value.strip():
							token = value.strip()
							break

		if not token:
			raise KalshiApiError(
				"Login succeeded but no token was found in the response. "
				"Set KALSHI_API_TOKEN if you have one, or update login parsing for the current API format.",
				status_code=status,
				response_body=payload,
			)

		self.auth.token = token
		return token

	# --- Convenience methods (market data) ---
	def get_markets(
		self,
		*,
		limit: int = 100,
		cursor: Optional[str] = None,
		status: Optional[str] = None,
		event_ticker: Optional[str] = None,
		series_ticker: Optional[str] = None,
	) -> Union[Dict[str, Any], str, None]:
		"""Fetch a page of markets.

		NOTE: Exact query parameter names can differ across API versions.
		If you see API errors, inspect the error body and adjust params accordingly.
		"""
		_, payload = self.request(
			"GET",
			"/markets",
			params={
				"limit": limit,
				"cursor": cursor,
				"status": status,
				"event_ticker": event_ticker,
				"series_ticker": series_ticker,
			},
		)
		return payload

	def get_market(self, ticker: str) -> Union[Dict[str, Any], str, None]:
		if not ticker:
			raise ValueError("ticker is required")
		_, payload = self.request("GET", f"/markets/{urllib.parse.quote(ticker)}")
		return payload

	def get_orderbook(self, ticker: str, *, depth: Optional[int] = None) -> Union[Dict[str, Any], str, None]:
		if not ticker:
			raise ValueError("ticker is required")
		_, payload = self.request(
			"GET",
			f"/markets/{urllib.parse.quote(ticker)}/orderbook",
			params={"depth": depth},
		)
		return payload

