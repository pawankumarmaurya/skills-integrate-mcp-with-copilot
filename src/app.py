"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

from fastapi import Depends, FastAPI, HTTPException, Request, Response, Cookie
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, JSONResponse
from pydantic import BaseModel
import json
import os
import uuid
from pathlib import Path

app = FastAPI(
    title="Mergington High School API",
    description="API for viewing and signing up for extracurricular activities",
)

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount(
    "/static",
    StaticFiles(directory=os.path.join(Path(__file__).parent, "static")),
    name="static",
)

TEACHERS_FILE = current_dir / "teachers.json"
sessions = {}


def load_teachers():
    if not TEACHERS_FILE.exists():
        TEACHERS_FILE.write_text(
            json.dumps(
                {
                    "teachers": [
                        {
                            "username": "teacher1",
                            "password": "LetMeIn123",
                        }
                    ]
                },
                indent=2,
            )
        )

    data = json.loads(TEACHERS_FILE.read_text())
    return {teacher["username"]: teacher["password"] for teacher in data.get("teachers", [])}


teachers = load_teachers()


class LoginPayload(BaseModel):
    username: str
    password: str


def require_teacher(session_token: str = Cookie(None)) -> str:
    if not session_token:
        raise HTTPException(status_code=401, detail="Teacher login required")

    teacher = sessions.get(session_token)
    if not teacher:
        raise HTTPException(status_code=401, detail="Teacher login required")

    return teacher


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/session")
def session_status(session_token: str = Cookie(None)):
    if session_token and session_token in sessions:
        return {"logged_in": True, "user": sessions[session_token]}
    return {"logged_in": False}


@app.post("/login")
def login(payload: LoginPayload, response: Response):
    if payload.username not in teachers or teachers[payload.username] != payload.password:
        raise HTTPException(status_code=401, detail="Invalid teacher credentials")

    token = uuid.uuid4().hex
    sessions[token] = payload.username
    response = JSONResponse(
        {"message": "Logged in successfully", "user": payload.username}
    )
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        samesite="strict",
        path="/",
    )
    return response


@app.post("/logout")
def logout(response: Response, session_token: str = Cookie(None)):
    if session_token and session_token in sessions:
        sessions.pop(session_token, None)

    response = JSONResponse({"message": "Logged out successfully"})
    response.delete_cookie("session_token", path="/")
    return response


@app.get("/activities")
def get_activities():
    return activities


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(
    activity_name: str, email: str, teacher: str = Depends(require_teacher)
):
    """Sign up a student for an activity"""
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    activity = activities[activity_name]

    if email in activity["participants"]:
        raise HTTPException(status_code=400, detail="Student is already signed up")

    activity["participants"].append(email)
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(
    activity_name: str, email: str, teacher: str = Depends(require_teacher)
):
    """Unregister a student from an activity"""
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    activity = activities[activity_name]

    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity",
        )

    activity["participants"].remove(email)
    return {"message": f"Unregistered {email} from {activity_name}"}
