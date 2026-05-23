from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
import shutil

app = FastAPI()

# Enable CORS
origins = [
    "http://localhost:5173",
]


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Upload folder
UPLOAD_FOLDER = "uploads/recordings"

# Create folder automatically
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# Upload audio API
@app.post("/upload-audio")
async def upload_audio(file: UploadFile = File(...)):

    file_path = os.path.join(
        UPLOAD_FOLDER,
        file.filename
    )

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(
            file.file,
            buffer
        )

    return {
        "message": "Audio uploaded",
        "filename": file.filename
    }


# Get recordings list
@app.get("/recordings")
def get_recordings():

    files = os.listdir(
        UPLOAD_FOLDER
    )

    audio_files = []

    for file in files:
        audio_files.append({
            "name": file,
            "url": f"http://localhost:8000/recordings/{file}"
        })

    return audio_files


# Delete recording
@app.delete("/recordings/{filename}")
def delete_recording(filename: str):

    file_path = os.path.join(
        UPLOAD_FOLDER,
        filename
    )

    if os.path.exists(file_path):
        os.remove(file_path)

        return {
            "message": "Deleted successfully"
        }

    return {
        "message": "File not found"
    }


# Serve audio files
app.mount(
    "/recordings",
    StaticFiles(directory=UPLOAD_FOLDER),
    name="recordings"
)