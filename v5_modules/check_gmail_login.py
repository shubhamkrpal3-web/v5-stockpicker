"""Check a Gmail address + app password from this computer (the pair the nightly email uses).

You type both; the password is hidden and is only sent to Gmail's login. Nothing is stored, printed or
emailed: the script logs in and logs out.

    python v5_modules/check_gmail_login.py
"""
import getpass
import smtplib
import ssl

addr = input("Gmail address (the EMAIL_FROM secret): ").strip()
raw = getpass.getpass("App password (typing stays hidden): ")
pw = "".join(raw.split())                        # Google shows it as 'abcd efgh ijkl mnop'; the spaces are not part of it
print(f"Address: {len(addr)} characters, {'looks like' if addr.lower().endswith('@gmail.com') else 'does NOT look like'} "
      "a @gmail.com address")
print(f"App password: {len(raw)} characters as typed, {len(pw)} without spaces"
      + ("" if len(pw) == 16 and pw.isalpha() else "  <- an app password is exactly 16 letters"))
try:
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context(), timeout=30) as s:
        s.login(addr, pw)
    print("\nOK: Gmail accepted this pair. Put exactly this in GitHub: the address in EMAIL_FROM, and the 16 letters "
          "with no spaces in GMAIL_APP_PASSWORD (repository secret, under Settings > Secrets and variables > Actions).")
except smtplib.SMTPServerDisconnected:
    print("\nREFUSED: Gmail closed the connection, which is how it rejects a wrong address/app-password pair. Check the "
          "app password was created on this same Google account (with 2-Step Verification on) and not revoked since.")
except smtplib.SMTPAuthenticationError as e:
    print(f"\nREFUSED: {e.smtp_code} {e.smtp_error.decode(errors='replace')}")
except Exception as e:                                                       # network problems etc.
    print(f"\nCould not test: {type(e).__name__}: {e}")
