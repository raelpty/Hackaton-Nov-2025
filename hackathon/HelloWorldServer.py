
from fastapi import FastAPI, Request
import base64
import os
import json
import sys
sys.path.append(r"C:\Users\crebr\Documents\hackathon\Scripts")
from hackatonnew import execute_flow  

from fastapi.responses import JSONResponse

app = FastAPI()

# Carpeta donde se guardan los archivos
UPLOAD_DIR = "C:/Users/crebr/Documents/hackathon/downloads"

@app.post("/api/verify")
async def verify(request: Request):
    try:
        payload = await request.json()
        applicant_id = payload.get("applicant_id", "unknown")
        files = payload.get("files", [])
        if not files:
            return {"status": "error", "message": "No files received"}

        os.makedirs(UPLOAD_DIR, exist_ok=True)
        saved_files = []
        
        for f in files:
            filename = f["filename"]
            content_data = f["content_base64"]

            # 💡 Detecta si Power Automate envía un dict con '$content'
            if isinstance(content_data, dict):
                if "$content" in content_data:
                    content_base64 = content_data["$content"]
                else:
                    raise ValueError("Invalid content structure in file: " + filename)
            elif isinstance(content_data, str):
                content_base64 = content_data
            else:
                raise ValueError(f"Unsupported type for content_base64: {type(content_data)}")

            # Decodificar Base64 y guardar
            file_path = os.path.join(UPLOAD_DIR, filename)
            with open(file_path, "wb") as file_out:
                file_out.write(base64.b64decode(content_base64))
            saved_files.append(filename)

                # Ejecuta tu flujo principal
        result = execute_flow(start_id="1",context=saved_files)
        return {
            "status": "success",
            "applicant_id": applicant_id,
            "files_processed": saved_files,
            "result": result
        }

    except Exception as e:
        print("Error:", e)
        return {"status": "error", "message": str(e)}