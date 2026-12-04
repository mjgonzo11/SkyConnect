"""Generate one set of fictional local sign-in credentials."""

import argparse
import getpass
import warnings

from skyconnect.config import Settings
from skyconnect.private_api.auth import DEMO_USERS, create_demo_credentials


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt", action="store_true", help="Enter local demo passwords without echoing them.")
    options = parser.parse_args()
    path = Settings.from_environment().credentials_file
    if path.exists():
        raise SystemExit("Demo accounts already exist. Use the passwords from your original setup.")
    try:
        if options.prompt:
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                entered = {user: getpass.getpass(f"Fictional password for {user}: ") for user in DEMO_USERS}
            create_demo_credentials(path, entered)
            print("Local demo accounts created.")
            return
        passwords = create_demo_credentials(path)
    except FileExistsError:
        raise SystemExit("Demo accounts already exist. Use the passwords from your original setup.") from None
    except (getpass.GetPassWarning, EOFError):
        raise SystemExit("Use an interactive console that supports masked input.") from None
    except ValueError as error:
        raise SystemExit(str(error)) from None
    for username, password in passwords.items():
        print(f"{username}: {password}")


if __name__ == "__main__":
    main()
