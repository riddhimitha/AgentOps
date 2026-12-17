"""LLM client with real API support and a deterministic mock fallback for demos."""

from typing import Optional

from app.config import settings


class LLMClient:
    def __init__(self) -> None:
        self.provider = settings.llm_provider
        self.api_key = settings.llm_api_key
        self.base_url = settings.llm_base_url
        self.model = settings.llm_model
        self.temperature = settings.llm_temperature
        self._client = None

    @property
    def available(self) -> bool:
        return bool(self.api_key and self.api_key != "sk-your-key-here")

    def _get_client(self):
        if self._client is None:
            import httpx

            self._client = httpx.Client(
                base_url=self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                timeout=30.0,
            )
        return self._client

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        if not self.available:
            return self._mock_complete(system_prompt, user_prompt)

        client = self._get_client()
        payload = {
            "model": self.model,
            "temperature": self.temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        response = client.post("/chat/completions", json=payload)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    def _mock_complete(self, system_prompt: str, user_prompt: str) -> str:
        """Deterministic fallback so the workflow runs without an LLM API key."""
        text = (system_prompt + "\n" + user_prompt).lower()

        if "classify" in text or "category" in text:
            if any(word in text for word in ["vpn", "virtual private network"]):
                return (
                    '{"category": "VPN", "priority": "Medium", '
                    '"reasoning": "User reports inability to connect to the company '
                    'VPN after multiple restarts. This is a network/VPN connectivity '
                    'issue affecting a single employee with no reported outage impact '
                    'on others."}'
                )
            if any(word in text for word in ["laptop", "hardware", "screen", "keyboard"]):
                return (
                    '{"category": "Hardware", "priority": "Medium", '
                    '"reasoning": "Issue appears related to the employee laptop hardware."}'
                )
            if any(word in text for word in ["password", "login", "access", "account"]):
                return (
                    '{"category": "Access", "priority": "High", '
                    '"reasoning": "Authentication or access-related issue requiring prompt attention."}'
                )
            return (
                '{"category": "Network", "priority": "Medium", '
                '"reasoning": "General network connectivity issue requiring investigation."}'
            )

        if "investigate" in text or "cause" in text:
            if "vpn" in text:
                return (
                    "Possible causes identified:\n"
                    "1. VPN client service not running or misconfigured.\n"
                    "2. Expired or revoked VPN credentials/certificate.\n"
                    "3. Firewall or security software blocking VPN ports.\n"
                    "4. DNS resolution failure for the VPN gateway.\n"
                    "5. Expired device posture/compliance check.\n"
                    "Recommended next step: verify VPN service status and client logs."
                )
            return (
                "Possible causes identified:\n"
                "1. Service outage or degradation.\n"
                "2. Misconfiguration on the client device.\n"
                "3. Credential or certificate issue.\n"
                "4. Network firewall or DNS block.\n"
                "Recommended next step: gather logs and verify connectivity."
            )

        if "resolve" in text or "solution" in text or "troubleshoot" in text:
            if "vpn" in text:
                return (
                    "Suggested resolution steps:\n"
                    "1. Restart the VPN client application.\n"
                    "2. Verify VPN credentials are current and not expired.\n"
                    "3. Check that the VPN service is running (services.msc).\n"
                    "4. Temporarily disable third-party firewall/antivirus and retest.\n"
                    "5. Flush DNS cache: ipconfig /flushdns.\n"
                    "6. Reinstall the VPN client profile from the IT portal.\n"
                    "If the issue persists, escalate to the VPN infrastructure team."
                )
            return (
                "Suggested resolution steps:\n"
                "1. Restart the affected application or device.\n"
                "2. Verify credentials and network connectivity.\n"
                "3. Check relevant service status and logs.\n"
                "4. Apply known workaround from the knowledge base.\n"
                "5. Escalate to the appropriate specialist team if unresolved."
            )

        return (
            "I have reviewed the request and the available information. "
            "Please provide additional details so I can complete the investigation."
        )


llm = LLMClient()
