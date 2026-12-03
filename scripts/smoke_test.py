"""
Smoke test for the Student Enrollment Management System.

A smoke test is a quick check that the freshly started application works.
Usage:  python scripts/smoke_test.py http://127.0.0.1:5000

Before running, set ADMIN_PASSWORD in the same terminal to the admin
account's real password, for example:
    PowerShell:  $env:ADMIN_PASSWORD = "your-admin-password"
    Bash:        export ADMIN_PASSWORD="your-admin-password"
ADMIN_EMAIL can also be set (default: admin@example.com).
There is no default password: if ADMIN_PASSWORD is not set, the test
stops with a clear error instead of failing the admin login checks.
"""
import http.cookiejar
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:5000"
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@example.com")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")
if not ADMIN_PASSWORD:
    print("ERROR: set ADMIN_PASSWORD in this terminal before running the smoke test,")
    print("for example:")
    print('  PowerShell:  $env:ADMIN_PASSWORD = "your-admin-password"')
    print('  Bash:        export ADMIN_PASSWORD="your-admin-password"')
    sys.exit(2)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Do not follow redirects, so we can see the 302 itself."""

    # The argument list is fixed by urllib, so it cannot be made shorter.
    # pylint: disable=too-many-arguments,too-many-positional-arguments
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def make_opener(follow):
    """Return a web client that keeps cookies (and optionally follows redirects)."""
    jar = http.cookiejar.CookieJar()
    handlers = [urllib.request.HTTPCookieProcessor(jar)]
    if not follow:
        handlers.append(NoRedirect())
    return urllib.request.build_opener(*handlers)


def request(opener, path, data=None):
    """Return (status code, body text, Location header)."""
    payload = urllib.parse.urlencode(data).encode() if data is not None else None
    try:
        with opener.open(BASE + path, data=payload, timeout=10) as resp:
            text = resp.read().decode("utf-8", "replace")
            return resp.status, text, resp.headers.get("Location", "")
    except urllib.error.HTTPError as err:
        text = err.read().decode("utf-8", "replace")
        return err.code, text, err.headers.get("Location", "")


def check(results, name, ok, detail=""):
    """Remember the result of one check and print PASS or FAIL."""
    results.append(ok)
    line = ("PASS  " if ok else "FAIL  ") + name
    if detail and not ok:
        line += f"  ({detail})"
    print(line)


def is_redirect_to_login(status, location):
    """True when the answer is a 302 that sends the user to the login page."""
    return status == 302 and "/login" in location


def main():
    """Run all the checks and return 0 when every check passed, otherwise 1."""
    results = []

    # 1. The application starts and the login page opens
    status, text, _ = request(make_opener(True), "/login")
    check(results, "Login page opens (200)",
          status == 200 and "login" in text.lower(), f"status {status}")

    # 2. The signup page opens
    status, text, _ = request(make_opener(True), "/signup")
    check(results, "Signup page opens (200)", status == 200, f"status {status}")

    # 3. Protected pages send a logged-out user to login (Module 1 protects Module 2)
    no_redirect = make_opener(False)
    status, _, location = request(no_redirect, "/dashboard")
    check(results, "Dashboard needs login (302 to /login)",
          is_redirect_to_login(status, location),
          f"status {status}, location {location}")

    status, _, location = request(no_redirect, "/admin/courses")
    check(results, "Admin courses page needs login (302 to /login)",
          is_redirect_to_login(status, location),
          f"status {status}, location {location}")

    # 4. Our own 404 page is shown
    status, text, _ = request(make_opener(True), "/this-page-does-not-exist")
    check(results, "Unknown page shows custom 404",
          status == 404 and "Page not found" in text, f"status {status}")

    # 5. The admin can log in (database works) and open the admin page
    admin = make_opener(True)
    login_data = {"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    status, text, _ = request(admin, "/login", login_data)
    check(results, "Admin can log in (database and session work)",
          status == 200 and "Dashboard" in text, f"status {status}")

    status, text, _ = request(admin, "/admin/courses")
    check(results, "Logged-in admin opens the course list (200)",
          status == 200 and "Courses" in text, f"status {status}")

    print(f"\nSmoke test: {sum(results)} of {len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
