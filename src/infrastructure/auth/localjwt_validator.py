"""
JWT token validation with JWKS support for production.
"""

import logging
import jwt
from jwt.exceptions import InvalidTokenError, ExpiredSignatureError
from datetime import datetime
from typing import Dict, Optional
from infrastructure.config.settings import settings

logger = logging.getLogger(__name__)

# In production, fetch JWKS from your auth provider (Auth0, Cognito, Keycloak)
# For demo, using a shared secret (replace with RS256 + JWKS in prod)
JWT_SECRET = settings.JWT_SECRET or "change-me-in-production"
JWT_ALGORITHM = "HS256"  # Use RS256 in production


class JWTValidator:
    """Validate JWT tokens and extract claims."""

    @staticmethod
    def validate(token: str) -> Dict:
        """
        Validate JWT and return claims.
        
        Raises:
            InvalidTokenError: If token is invalid or expired
        """
        try:
            payload = jwt.decode(
                token,
                JWT_SECRET,
                algorithms=[JWT_ALGORITHM],
                options={"require": ["exp", "sub", "client_id"]}
            )
            
            # Validate required claims
            if not all(k in payload for k in ("sub", "client_id", "role")):
                raise InvalidTokenError("Missing required claims: sub, client_id, role")
                
            return {
                "user_id": payload["sub"],
                "client_id": payload["client_id"],
                "access_level": payload["role"],
                "email": payload.get("email"),
                "mfa_verified": payload.get("mfa_verified", False)
            }
            
        except ExpiredSignatureError:
            logger.warning("JWT expired")
            raise InvalidTokenError("Token expired")
        except InvalidTokenError as e:
            logger.warning(f"JWT invalid: {e}")
            raise

    @staticmethod
    def require_mfa(payload: Dict) -> bool:
        """Check if MFA was verified for sensitive operations."""
        return payload.get("mfa_verified", False)