import httpx
from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.config import logger, settings
from app.core.db import get_db
from app.core.exceptions import AuthenticationError
from app.core.models import Subscription, User
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["Autenticación"])


@router.get("/google")
async def login_google() -> RedirectResponse:
    """Redirecciona al usuario a la página de autorización de Google."""
    google_auth_url = (
        "https://accounts.google.com/o/oauth2/v2/auth"
        f"?response_type=code"
        f"&client_id={settings.GOOGLE_CLIENT_ID}"
        f"&redirect_uri={settings.GOOGLE_REDIRECT_URI}"
        f"&scope=openid%20email%20profile"
        f"&prompt=select_account"
    )
    logger.info(f"Redireccionando a Google OAuth: {google_auth_url}")
    return RedirectResponse(url=google_auth_url)


@router.get("/callback")
async def google_callback(
    code: str = Query(..., description="Código de autorización de Google"),
    db: AsyncSession = Depends(get_db)
) -> RedirectResponse:
    """Callback de Google OAuth2.

    Intercambia el código por tokens, crea/actualiza al usuario y guarda el
    token JWT de sesión en una cookie HttpOnly.
    """
    logger.info("Procesando callback de Google OAuth...")

    # 1. Intercambiar el código de autorización por un access token
    token_url = "https://oauth2.googleapis.com/token"
    payload = {
        "code": code,
        "client_id": settings.GOOGLE_CLIENT_ID,
        "client_secret": settings.GOOGLE_CLIENT_SECRET,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "grant_type": "authorization_code",
    }

    try:
        async with httpx.AsyncClient() as client:
            token_response = await client.post(token_url, data=payload, timeout=10.0)

        if token_response.status_code != 200:
            logger.error(
                f"Fallo al intercambiar el código. "
                f"HTTP {token_response.status_code}: {token_response.text}"
            )
            raise AuthenticationError(
                "No se pudo completar la autenticación con Google."
            )

        token_data = token_response.json()
        access_token = token_data.get("access_token")

        if not access_token:
            raise AuthenticationError("No se recibió token de acceso de Google.")

        # 2. Obtener y validar el perfil del usuario de Google
        google_profile = await AuthService.verify_google_access_token(access_token)
        email = google_profile["email"]
        name = google_profile["name"]
        google_id = google_profile["google_id"]

        # 3. Buscar o registrar al usuario en la base de datos PostgreSQL
        result = await db.execute(select(User).filter(User.google_id == google_id))
        user = result.scalars().first()

        if not user:
            logger.info(f"Registrando nuevo usuario comercial: {email}")
            user = User(
                email=email,
                name=name,
                google_id=google_id
            )
            db.add(user)
            await db.flush()  # Genera el ID del usuario

            # Crear una suscripción gratuita por defecto
            subscription = Subscription(
                user_id=user.id,
                status="active",
                plan_type="free"
            )
            db.add(subscription)
            await db.commit()
        else:
            # Actualizar nombre si cambió
            if user.name != name or user.email != email:
                user.name = name
                user.email = email
                await db.commit()

        # 4. Generar el token de sesión JWT propio
        session_token = AuthService.create_session_token(user.id, user.email)

        # 5. Redireccionar al home y escribir la Cookie HttpOnly
        response = RedirectResponse(url="/")
        response.set_cookie(
            key="session_token",
            value=session_token,
            httponly=True,
            secure=False,  # Cambiar a True en producción bajo HTTPS
            samesite="lax",
            max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
        logger.info(f"Sesión iniciada con éxito para: {email}")
        return response

    except Exception as e:
        if not isinstance(e, AuthenticationError):
            logger.exception("Error inesperado en flujo de Google callback")
            raise AuthenticationError(
                "Ocurrió un error inesperado al iniciar sesión."
            ) from e
        raise


@router.get("/me")
async def get_current_user_profile(
    request: Request,
    db: AsyncSession = Depends(get_db)
) -> JSONResponse:
    """Retorna los datos del usuario logueado o logged_in=False si es anónimo."""
    token = request.cookies.get("session_token")
    if not token:
        return JSONResponse(content={"logged_in": False})

    try:
        payload = AuthService.decode_session_token(token)
        user_id = payload.get("sub")

        result = await db.execute(
            select(User)
            .filter(User.id == user_id)
        )
        user = result.scalars().first()

        if not user:
            response = JSONResponse(content={"logged_in": False})
            response.delete_cookie("session_token")
            return response

        # Cargar plan del usuario
        sub_result = await db.execute(
            select(Subscription)
            .filter(Subscription.user_id == user.id)
        )
        sub = sub_result.scalars().first()
        plan_type = sub.plan_type if sub else "free"

        return JSONResponse(
            content={
                "logged_in": True,
                "email": user.email,
                "name": user.name,
                "plan_type": plan_type
            }
        )

    except AuthenticationError:
        response = JSONResponse(content={"logged_in": False})
        response.delete_cookie("session_token")
        return response


@router.get("/logout")
async def logout() -> RedirectResponse:
    """Cierra la sesión del usuario borrando la cookie."""
    logger.info("Cerrando sesión de usuario...")
    response = RedirectResponse(url="/")
    response.delete_cookie("session_token")
    return response


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db)
) -> User:
    """Helper/Dependencia para proteger endpoints de conversión."""
    token = request.cookies.get("session_token")
    if not token:
        raise AuthenticationError(
            "Debes iniciar sesión con Google para usar el convertidor."
        )

    payload = AuthService.decode_session_token(token)
    user_id = payload.get("sub")

    result = await db.execute(select(User).filter(User.id == user_id))
    user = result.scalars().first()

    if not user:
        raise AuthenticationError("El usuario de la sesión ya no existe.")

    return user
