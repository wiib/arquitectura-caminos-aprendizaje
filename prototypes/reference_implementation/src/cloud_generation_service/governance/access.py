"""Reglas compartidas de acceso a recursos gobernados por el docente."""


class AccessDeniedError(Exception):
    """El actor no es propietario ni revisor asignado del recurso."""


def assert_owner_or_reviewer(
    owner_id: str,
    reviewer_ids: list[str],
    user_id: str,
    *,
    resource_label: str = "recurso",
) -> None:
    """Permite el acceso al propietario y a los responsables designados."""
    if user_id != owner_id and user_id not in reviewer_ids:
        raise AccessDeniedError(f"No tiene acceso a este {resource_label}.")
