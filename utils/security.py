import hmac
import hashlib
import json
from urllib.parse import parse_qsl

def validate_init_data(init_data: str, bot_token: str):
    """
    Validates the data received from the Telegram Web App.
    Returns the user data if valid, otherwise None.
    """
    try:
        vals = dict(parse_qsl(init_data))
        if 'hash' not in vals:
            return None

        check_hash = vals.pop('hash')
        data_check_string = "\n".join([f"{k}={v}" for k, v in sorted(vals.items())])

        secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
        h = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()

        if h == check_hash:
            return json.loads(vals.get('user', '{}'))
        return None
    except Exception:
        return None
