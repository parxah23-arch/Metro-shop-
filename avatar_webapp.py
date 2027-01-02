import base64, io, json, logging, urllib.parse, urllib.request
from PIL import Image

APP_VERSION = "20270102"


def avatar_b64(user_id: int, token: str) -> str:
    """Маленькое фото профиля в base64url или '' (токен в ссылку не попадает)."""
    def call(method, **params):
        url = f"https://api.telegram.org/bot{token}/{method}?{urllib.parse.urlencode(params)}"
        with urllib.request.urlopen(url, timeout=10) as r:
            return json.load(r)["result"]
    try:
        photos = call("getUserProfilePhotos", user_id=user_id, limit=1)["photos"]
        if not photos:
            return ""
        path = call("getFile", file_id=photos[0][0]["file_id"])["file_path"]
        with urllib.request.urlopen(f"https://api.telegram.org/file/bot{token}/{path}", timeout=10) as r:
            image = Image.open(io.BytesIO(r.read())).convert("RGB")
        image.thumbnail((80, 80))
        out = io.BytesIO()
        image.save(out, "JPEG", quality=65, optimize=True)
        return base64.urlsafe_b64encode(out.getvalue()).decode().rstrip("=")
    except Exception as error:
        # сам error не печатаем: в нём может оказаться адрес с токеном
        logging.warning("avatar: %s", type(error).__name__)
        return ""


def webapp_url(url: str, user_id: int, token: str) -> str:
    """Добавляет ?v=... против кэша и фото в #ava=... (не уходит на сервер сайта)."""
    parts = urllib.parse.urlsplit(url)
    query = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True) if k not in ("v", "photo")]
    query.append(("v", APP_VERSION))
    photo = avatar_b64(user_id, token)
    return urllib.parse.urlunsplit(parts._replace(
        query=urllib.parse.urlencode(query), fragment=f"ava={photo}" if photo else ""))
