from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
import httpx
from typing import Any
import time

app = FastAPI(title="API Gateway", version="2.0.0")

# ==============================
# Service URLs
# ==============================

SERVICES = {
    "student": "http://localhost:8001",
    "course": "http://localhost:8002"
}

# ==============================
# JWT Configuration
# ==============================

SECRET_KEY = "supersecretkey"
ALGORITHM = "HS256"
security = HTTPBearer()


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


# ==============================
# Logging Middleware
# ==============================

@app.middleware("http")
async def log_requests(request: Request, call_next):
    print(f"Incoming Request: {request.method} {request.url}")
    response = await call_next(request)
    print(f"Response Status: {response.status_code}")
    return response


# ==============================
# Global Error Handler
# ==============================

@app.exception_handler(HTTPException)
async def custom_http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "path": str(request.url),
            "method": request.method
        }
    )


# ==============================
# Forward Request Function
# ==============================

async def forward_request(service: str, path: str, method: str, **kwargs) -> Any:

    if service not in SERVICES:
        raise HTTPException(status_code=404, detail="Service not found")

    url = f"{SERVICES[service]}{path}"

    async with httpx.AsyncClient() as client:
        try:
            if method == "GET":
                response = await client.get(url, **kwargs)
            elif method == "POST":
                response = await client.post(url, **kwargs)
            elif method == "PUT":
                response = await client.put(url, **kwargs)
            elif method == "DELETE":
                response = await client.delete(url, **kwargs)
            else:
                raise HTTPException(
                    status_code=405, detail="Method not allowed")

            return JSONResponse(
                content=response.json() if response.text else None,
                status_code=response.status_code
            )

        except httpx.RequestError as e:
            raise HTTPException(
                status_code=503, detail=f"Service unavailable: {str(e)}")


# ==============================
# Login Route (Get Token)
# ==============================

@app.post("/login")
def login():
    payload = {
        "sub": "admin",
        "exp": time.time() + 3600
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return {"access_token": token}


# ==============================
# Root Route
# ==============================

@app.get("/")
def read_root():
    return {
        "message": "API Gateway is running",
        "available_services": list(SERVICES.keys())
    }


# ==============================
# Student Routes (Protected)
# ==============================

@app.get("/gateway/students", dependencies=[Depends(verify_token)])
async def get_all_students():
    return await forward_request("student", "/api/students", "GET")


@app.get("/gateway/students/{student_id}", dependencies=[Depends(verify_token)])
async def get_student(student_id: int):
    return await forward_request("student", f"/api/students/{student_id}", "GET")


@app.post("/gateway/students", dependencies=[Depends(verify_token)])
async def create_student(request: Request):
    body = await request.json()
    return await forward_request("student", "/api/students", "POST", json=body)


@app.put("/gateway/students/{student_id}", dependencies=[Depends(verify_token)])
async def update_student(student_id: int, request: Request):
    body = await request.json()
    return await forward_request("student", f"/api/students/{student_id}", "PUT", json=body)


@app.delete("/gateway/students/{student_id}", dependencies=[Depends(verify_token)])
async def delete_student(student_id: int):
    return await forward_request("student", f"/api/students/{student_id}", "DELETE")


# ==============================
# Course Routes (Protected)
# ==============================

@app.get("/gateway/courses", dependencies=[Depends(verify_token)])
async def get_all_courses():
    return await forward_request("course", "/api/courses", "GET")


@app.get("/gateway/courses/{course_id}", dependencies=[Depends(verify_token)])
async def get_course(course_id: int):
    return await forward_request("course", f"/api/courses/{course_id}", "GET")
