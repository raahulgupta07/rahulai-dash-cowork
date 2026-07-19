"""User-owned Trigger — an inbound webhook that spawns an agent completion.

Port of upstream bagofwords PR #562 (Triggers / Automations), adapted to the
hybrid fork. A ``Trigger`` is owned by a user, scoped to an organization, and
optionally bound to a ``Studio`` (the agent it runs as). An external caller
POSTs a JSON payload to the public inbound endpoint with an HMAC signature over
the raw body; on a verified signature we spawn a completion exactly like the
Telegram webhook does (create/append a Report → run the bound agent).

Reuse decisions (no new infra):
  - Secret: Fernet-encrypted at rest via ``settings.dash_config.encryption_key``
    — the SAME helper ExternalPlatform uses. The plaintext secret is the HMAC
    signing key; it is returned to the owner exactly once at create time and is
    never readable again from the API.
  - Everything is gated behind ``flags.TRIGGERS`` at the route layer.
"""
from sqlalchemy import Column, String, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship
from cryptography.fernet import Fernet

from app.models.base import BaseSchema
from app.settings.config import settings


class Trigger(BaseSchema):
    __tablename__ = "triggers"

    organization_id = Column(String(36), ForeignKey("organizations.id"), nullable=False, index=True)
    owner_user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    # The agent to run as. NULL = run against the owner's accessible data sources.
    studio_id = Column(String(36), ForeignKey("studios.id"), nullable=True, index=True)
    # Fernet-encrypted HMAC signing secret (never returned after create).
    secret = Column(Text, nullable=False)
    # 'per_run' = each inbound call creates its own Report; 'append' = reuse target_report_id.
    target_report_mode = Column(String(20), nullable=False, server_default="per_run", default="per_run")
    target_report_id = Column(String(36), ForeignKey("reports.id"), nullable=True)
    enabled = Column(Boolean, nullable=False, server_default="true", default=True)

    # Relationships
    organization = relationship("Organization")
    owner = relationship("User")
    studio = relationship("Studio")

    def set_secret(self, plaintext: str) -> None:
        """Encrypt + store the HMAC signing secret."""
        fernet = Fernet(settings.dash_config.encryption_key)
        self.secret = fernet.encrypt(plaintext.encode()).decode()

    def get_secret(self) -> str:
        """Decrypt the stored HMAC signing secret (server-side verify only)."""
        if not self.secret:
            return ""
        fernet = Fernet(settings.dash_config.encryption_key)
        return fernet.decrypt(self.secret.encode()).decode()

    def __repr__(self):
        return f"<Trigger {self.name}:{self.id}>"
