"""Application settings (secret key and other configuration)."""

import os
import secrets

# Secret key used to sign session cookies.
# Set the SECRET_KEY environment variable in production (and on your own
# machine when you want sessions to survive a restart). If it is not set,
# a random key is generated for this run only, so no known default key
# ever exists in the code or in the repository.
SECRET_KEY = os.environ.get("SECRET_KEY")
if not SECRET_KEY:
    SECRET_KEY = secrets.token_hex(32)
    print(
        "WARNING: SECRET_KEY is not set; using a random key for this run only. "
        "Set SECRET_KEY before deployment."
    )
