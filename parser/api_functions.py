import re
import requests
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry
import logging

# Entfernt den Wert von apikey=... aus beliebigem Text (URLs in
# Fehlermeldungen von requests/urllib3 enthalten die komplette Query).
_APIKEY_RE = re.compile(r'(apikey=)[^&\s\'")]+', re.IGNORECASE)


def redact(text):
    return _APIKEY_RE.sub(r'\1<redacted>', str(text))


# Logging-Filter fuer Handler: bereinigt jede Zeile, auch fremde wie die
# Retry-Warnungen von urllib3 ("... after connection broken by ...:
# /api/...?apikey=..."), die sonst den Key ins Log schreiben.
class RedactApiKeyFilter(logging.Filter):
    def filter(self, record):
        msg = record.getMessage()
        bereinigt = redact(msg)
        if bereinigt != msg:
            record.msg = bereinigt
            record.args = None
        return True


def get_url_content(url):
    try:
        s = requests.Session()
        retries = Retry(total=5, backoff_factor=1, status_forcelist=[ 502, 503, 504, 54 ])
        s.mount('https://', HTTPAdapter(max_retries=retries))
        response = s.get(url)
        return response
    except Exception as e:
        # Kein logging.exception(e): Traceback und Meldung enthalten die URL
        # inkl. API-Key. Nur Typ + bereinigte Meldung loggen, dann wie bisher
        # weiterwerfen (Aufrufer-Verhalten unveraendert).
        logging.error('HTTP-Anfrage fehlgeschlagen (%s): %s', type(e).__name__, redact(e))
        raise
