"""Local administrator provisioning; never expose this command as a public route."""
import argparse
import getpass

from pydantic import ValidationError
from sqlmodel import Session, select

from account.schemas import Group, User, UserCreate
from database.db import engine
from database.init_db import create_db_and_tables
from service.security import get_password_hash


def create_admin(session: Session, profile: UserCreate) -> User:
    """Create or promote a matching account using local operator access."""
    user = session.exec(select(User).where(User.username == profile.username)).first()
    if user is not None and user.email != profile.email:
        raise ValueError("Username already belongs to another email address")
    group = session.get(Group, 2)
    if group is None:
        raise ValueError("Default groups have not been initialized")
    if user is None:
        user = User.model_validate(profile, update={"hashed_password": get_password_hash(profile.password)})
    else:
        user.hashed_password = get_password_hash(profile.password)
    user.validated = True
    user.disabled = False
    if group not in user.groups:
        user.groups.append(group)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def main():
    parser = argparse.ArgumentParser(description="Create or promote a local Vauban administrator")
    for field in ("username", "email", "name", "surname"):
        parser.add_argument(f"--{field}", required=True)
    args = parser.parse_args()
    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Confirm password: "):
        parser.error("Passwords do not match")
    try:
        profile = UserCreate(**vars(args), password=password)
    except ValidationError as error:
        # ValidationError.__str__ includes the rejected input, including passwords.
        details = "; ".join(
            f"{'.'.join(map(str, item['loc']))}: {item['msg']}"
            for item in error.errors(include_input=False, include_url=False)
        )
        parser.error(details)
    create_db_and_tables()
    with Session(engine) as session:
        try:
            user = create_admin(session, profile)
        except ValueError as error:
            parser.error(str(error))
        print(f"Administrator ready: {user.username}")


if __name__ == "__main__":
    main()
