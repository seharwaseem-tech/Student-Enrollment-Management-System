"""Application settings (secret key and other configuration)."""

import os

# Secret key used to sign session cookies.
# In production, set the SECRET_KEY environment variable instead of
# relying on this development default.
SECRET_KEY = os.environ.get(
    "SECRET_KEY", "dev-secret-key-change-before-final-submission"
)
