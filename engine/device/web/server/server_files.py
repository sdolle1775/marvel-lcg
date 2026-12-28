from core import *
import hashlib

from engine.file import Cache
from engine.file.artwork import artwork_folder
from engine.file.thumbnail import load_thumbnail
from engine.lib import ImageLib
from engine.device.web import *

from aiohttp import web
from engine.device.web.server.server_base import GameServerBase

CATEGORY_NAME = "WEB"

class GameServerFiles(GameServerBase):

    def ImageResponse(self, request: web.Request, card_id: str, image_bytes: bytes) -> web.Response:
        headers = dict(self.HeaderCache)
        retry_seconds = Cache.GetImageRetrySeconds(card_id)
        image_state = Cache.GetImageState(card_id)
        headers['X-Card-Image-State'] = image_state
        if image_state == 'pending':
            retry_seconds = 1
        if retry_seconds is not None:
            # A valid placeholder is still a failed download. Let the client
            # replace it automatically, and never cache it as finished artwork.
            headers['X-Card-Image-Retry-After'] = str(retry_seconds)
            headers['Cache-Control'] = 'no-store'
        else:
            # Browsers keep finished artwork but ask whether it changed, so a new
            # revision or a personal override still shows at once.
            headers['Cache-Control'] = 'private, no-cache'
            headers['ETag'] = f'"{hashlib.sha256(image_bytes).hexdigest()}"'
            headers.pop('Pragma', None)
            headers.pop('Expires', None)
            if request.headers.get('If-None-Match', '').removeprefix('W/') == headers['ETag']:
                return web.Response(status=304, headers=headers)
        return web.Response(
            body=image_bytes,
            content_type=ImageLib.GetContentType(image_bytes),
            headers=headers,
        )

    async def handle_marvel(self, request: web.Request) -> web.StreamResponse:
        if request.query_string == '':
            return self.ReadFile('./public/main.html')
        else:
            return self.ReadFile('./public/marvel.html')

    async def handle_players_404(self, request: web.Request) -> web.StreamResponse:
        player = request.match_info.get('player')
        return web.Response(text=f"Please visiting /?p={player}", status=404)

    def handle_sets_image(self, request: web.Request) -> web.StreamResponse:
        file_path = request.path

        image_bytes = Cache.LoadImage(file_path)

        return self.ImageResponse(request, file_path, image_bytes)

    def handle_image_request(self, request: web.Request) -> web.StreamResponse:
        # file_path = request.match_info['path']
        file_path = request.path
        file_path = file_path.split("/")[-1]

        image_bytes = Cache.LoadImage(file_path)
        image_size = len(image_bytes)

        self.device_manager.AddSize("Image", image_size)

        return self.ImageResponse(request, file_path, image_bytes)

    def handle_thumbnail(self, request: web.Request) -> web.StreamResponse:
        card_id = request.match_info['card_id']
        image_bytes = Cache.LoadImage(card_id)
        # Placeholders and artwork still downloading are never stored as thumbnails.
        if Cache.GetImageRetrySeconds(card_id) is None and Cache.GetImageState(card_id) == 'ready':
            image_bytes = load_thumbnail(image_bytes, artwork_folder() / 'thumbnails')
        return self.ImageResponse(request, card_id, image_bytes)

    @override
    def __init__(self) -> None:
        super().__init__()

        self.AddDefaultGet()

        self.AddAwaitGetSecurity('/', self.handle_marvel)
        self.AddAwaitGetSecurity(r'/p={player:\d+}', self.handle_players_404)
        self.AddAwaitGetSecurity('/watch', self.handle_marvel)

        self.AddNonAwaitGetSecurity(r'/sets/{path:.+}', self.handle_sets_image)
        self.AddNonAwaitGetSecurity(r'/thumbnail/{card_id:[^/]+}', self.handle_thumbnail)
        self.AddNonAwaitGetSecurity(r'/{path:.+}', self.handle_image_request)

