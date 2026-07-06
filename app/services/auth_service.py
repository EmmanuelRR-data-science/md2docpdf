from datetime import datetime, timedelta

import httpx
import jwt

from app.core.config import logger, settings
from app.core.exceptions import AuthenticationError


class AuthService:
    """Servicio encargado de la autenticación Google OAuth2 y gestión de JWT."""

    @staticmethod
    async def verify_google_access_token(access_token: str) -> dict:
        """Valida el access token contra la API oficial de información de Google.

        Args:
            access_token: Token de acceso provisto por el login de Google.

        Returns:
            Diccionario conteniendo: email, name y google_id.

        Raises:
            AuthenticationError: Si el token no es válido o expiro.
        """
        logger.info("Validando token de acceso de Google con la API de OAuth...")
        userinfo_url = "https://www.googleapis.com/oauth2/v3/userinfo"

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    userinfo_url,
                    headers={"Authorization": f"Bearer {access_token}"},
                    timeout=10.0
                )

            if response.status_code != 200:
                logger.error(
                    f"Fallo al validar token con Google. "
                    f"HTTP: {response.status_code}. "
                    f"Respuesta: {response.text}"
                )
                raise AuthenticationError(
                    "El token de Google no es válido o ha expirado."
                )

            data = response.json()
            google_id = data.get("sub")
            email = data.get("email")
            name = data.get("name")

            if not google_id or not email:
                logger.error(
                    f"Información incompleta de Google. Data: {data}"
                )
                raise AuthenticationError(
                    "No se pudo recuperar el correo o ID de tu cuenta de Google."
                )

            return {
                "google_id": google_id,
                "email": email,
                "name": name
            }

        except httpx.RequestError as e:
            logger.exception(
                "Error de conexión al comunicarse con las APIs de Google"
            )
            raise AuthenticationError(
                "No se pudo conectar con el servidor de autenticación de Google. "
                "Inténtalo de nuevo más tarde."
            ) from e

    @staticmethod
    def create_session_token(user_id: str, email: str) -> str:
        """Genera un token JWT propio para la sesión activa del usuario.

        Args:
            user_id: ID único de base de datos del usuario.
            email: Correo electrónico del usuario.

        Returns:
            Token de acceso firmado.
        """
        expire = datetime.utcnow() + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
        claims = {
            "sub": user_id,
            "email": email,
            "exp": expire
        }

        token = jwt.encode(
            claims,
            settings.JWT_SECRET,
            algorithm=settings.JWT_ALGORITHM
        )
        return token

    @staticmethod
    def decode_session_token(token: str) -> dict:
        """Decodifica y valida el token JWT de sesión.

        Args:
            token: Token JWT de sesión recibido del cliente.

        Returns:
            Diccionario de claims válidos (sub, email, exp).

        Raises:
            AuthenticationError: Si la firma expiró o no es válida.
        """
        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET,
                algorithms=[settings.JWT_ALGORITHM]
            )
            return payload
        except jwt.ExpiredSignatureError as e:
            logger.warning("Intento de uso de token JWT de sesión expirado.")
            raise AuthenticationError(
                "Tu sesión ha expirado. Por favor, inicia sesión de nuevo."
            ) from e
        except jwt.InvalidTokenError as e:
            logger.warning("Intento de uso de token JWT no válido.")
            raise AuthenticationError(
                "La firma de sesión no es válida. Por favor, inicia sesión de nuevo."
            ) from e
