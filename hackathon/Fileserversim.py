from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
import shutil
from pathlib import Path
from typing import List

app = FastAPI()

@app.post("/upload-identity")
async def upload_identity(file: List[UploadFile] = File(...)):
    results = []
    
    for Unfile in file:
        print(f"Nombre: {Unfile.filename}")
        print(f"Tipo: {Unfile.content_type}")
        print(f"Tamaño: {Unfile.size}")
        print("---")
        
        results.append({
            "filename": Unfile.filename,
            "size": Unfile.size,
            "type": Unfile.content_type
        })
    
    return {
        "total_files": len(file),
        "files": results
    }