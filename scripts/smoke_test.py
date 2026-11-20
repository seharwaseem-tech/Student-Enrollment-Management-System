"""
Smoke test for the Student Enrollment Management System.

A smoke test is a quick check that the freshly started application works.
Usage:  python scripts/smoke_test.py http://127.0.0.1:5000

Admin login details can be changed with the environment variables
ADMIN_EMAIL and ADMIN_PASSWORD (defaults: the account made by create_admin.py).
"""
import http.cookiejar
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:5000"
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@example.com")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Do not follow redirects, so we can see the 302 itself."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def make_opener(follow):
    jar = http.cookiejar.CookieJar()
    handlers = [urllib.request.HTTPCookieProcessor(jar)]
    if not follow:
        handlers.append(NoRedirect())
    return urllib.request.build_opener(*handlers)


def request(opener, path, data=None):
    """Return (status code, body text, Location header)."""
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    try:
        with opener.open(BASE + path, data=body, timeout=10) as resp:
            return resp.status, resp.read().decode("utf-8", "replace"), resp.headers.get("Location", "")
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode("utf-8", "replace"), err.headers.get("Location", "")


results = []


def check(name, passed, detail=""):
    results.append(passed)
    print(("PASS  " if passed else "FAIL  ") + name + (f"  ({detail})" if detail and not passed else ""))


# 1. The application starts and the login page opens
status, body, _ = request(make_opener(True), "/login")
check("Login page opens (200)", status == 200 and "login" in body.lower(), f"status {status}")

# 2. The signup page opens
status, body, _ = request(make_opener(True), "/signup")
check("Signup page opens (200)", status == 200, f"status {status}")

# 3. Protected pages send a logged-out user to login (Module 1 protects Module 2)
no_redirect = make_opener(False)
status, _, location = request(no_redirect, "/dashboard")
check("Dashboard needs login (302 to /login)", status == 302 and "/login" in location, f"status {status}, location {location}")

status, _, location = request(no_redirect, "/admin/courses")
check("Admin courses page needs login (302 to /login)", status == 302 and "/login" in location, f"status {status}, location {location}")

# 4. Our own 404 page is shown
status, body, _ = request(make_opener(True), "/this-page-does-not-exist")
check("Unknown page shows custom 404", status == 404 and "Page not found" in body, f"status {status}")

# 5. The admin can log in (database works) and open the admin page
admin = make_opener(True)
status, body, _ = request(admin, "/login", {"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
check("Admin can log in (database and session work)", status == 200 and "Dashboard" in body, f"status {status}")

status, body, _ = request(admin, "/admin/courses")
check("Logged-in admin opens the course list (200)", status == 200 and "Courses" in body, f"status {status}")

passed = sum(results)
print(f"\nSmoke test: {passed} of {len(results)} checks passed")
sys.exit(0 if all(results) else 1)