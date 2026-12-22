"""Things every endpoint needs: a database connection and the logged-in user.

FastAPI runs these before the endpoint. If the token is missing or wrong,
current_user raises AuthenticationError and the API answers 401.
"""

import sqlite3
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.tokens import InvalidTokenError, read_token
from app.db import repository
from app.db.connection import connect
from app.domain.exceptions import AuthenticationError

# auto_error=False: we raise our own error so the reply uses our error format.
bearer = HTTPBearer(auto_error=False)


def get_connection(request: Request):
    """One connection per request, always closed at the end (finally)."""
    connection = connect(request.app.state.settings.database_path, same_thread=False)
    try:
        yield connection
    finally:
        connection.close()


def get_state(request: Request):
    return request.app.state.service


Connection = Annotated[sqlite3.Connection, Depends(get_connection)]
State = Annotated[object, Depends(get_state)]


def current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    connection: Connection,
):
    if credentials is None:
        raise AuthenticationError("Missing token. Log in first")
    try:
        user_id = read_token(
            credentials.credentials, request.app.state.settings.secret_key
        )
    except InvalidTokenError as error:
        raise AuthenticationError("Invalid or expired token") from error
    user = repository.get_user(connection, user_id)
    if user is None:
        raise AuthenticationError("Invalid or expired token")
    return user


# Short names for the endpoints:  def endpoint(user: CurrentUser, connection: Connection)
CurrentUser = Annotated[object, Depends(current_user)]
