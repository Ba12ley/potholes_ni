from pathlib import Path

import fastapi
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory='templates')

router = fastapi.APIRouter()

GEOJSON_PATH = Path('data/potholes.geojson')


@router.get('/', include_in_schema=False, response_class=HTMLResponse)
async def web_home_page(request: fastapi.Request):
    return templates.TemplateResponse(request, 'web_view.html')


@router.get('/potholes.geojson', include_in_schema=False)
async def potholes_geojson():
    # Written by the updater; serve an empty map until the first export exists
    if not GEOJSON_PATH.exists():
        return JSONResponse({'type': 'FeatureCollection', 'features': []})
    return FileResponse(GEOJSON_PATH, media_type='application/geo+json')
