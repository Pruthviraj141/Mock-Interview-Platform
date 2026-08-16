from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.auth import router as auth_router
from app.api.v1.me import router as me_router, consents_router
from app.api.v1.billing_admin import billing_router, admin_router
from app.api.v1.college import router as college_router
from app.api.v1.voice import router as voice_router
from app.api.v1.resume import router as resume_router
from app.api.v1.companies import router as companies_router
from app.api.v1.evaluation import router as evaluation_router

limiter = Limiter(key_func=get_remote_address)

app = FastAPI(title="AI Placement Arena API")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Structured error handlers
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.status_code, "message": exc.detail}},
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"error": {"code": 422, "message": str(exc.errors())}},
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": {"code": 500, "message": "Internal Server Error"}},
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api_v1 = FastAPI()

api_v1.include_router(auth_router)
api_v1.include_router(me_router)
api_v1.include_router(consents_router)
api_v1.include_router(billing_router)
api_v1.include_router(admin_router)
api_v1.include_router(college_router)
api_v1.include_router(voice_router, prefix="/voice", tags=["voice"])
api_v1.include_router(resume_router)
api_v1.include_router(companies_router, prefix="/companies", tags=["companies"])
api_v1.include_router(evaluation_router)

# Apply rate limiting to auth routes
for route in auth_router.routes:
    app.state.limiter.limit("5/minute")(route.endpoint)

app.mount("/api/v1", api_v1)

@app.get("/")
def read_root():
    return {"status": "ok", "message": "AI Placement Arena API is running"}
