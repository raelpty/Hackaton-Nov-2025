import yaml
import os
import re
import json
from langchain_community.document_loaders import PyPDFLoader, UnstructuredFileLoader
from langchain_core.prompts import PromptTemplate
from langchain_openai import OpenAI
from langchain_core.runnables import RunnableSequence
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
import base64
from pathlib import Path
import fitz  
import io
from PIL import Image

# === Cargar YAML ===
with open("agent_flow.yml", "r") as f:
    flow = yaml.safe_load(f)

steps = {str(s["id"]): s for s in flow["steps"]}

# === Contexto compartido entre pasos ===
context = {}
FileDir="C:\\Users\\crebr\\Documents\\hackathon\\downloads"
def VerifyFiles(context):
    API_KEY = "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"
    llm = ChatAnthropic(model="claude-sonnet-4-5-20250929",anthropic_api_key=API_KEY  )
    content = [{"type": "text", "text": """You are going to receive a series of documents I need to first: identify  what documents  are a legal  valid identification document  and what document are  a consent letter  then,  if you are able 
    to identify both  extract the Identification ID, name,last name, adress and sign of  the identification document compare it  with the name and last name  and sign of the  consent letter to se if are equal and return
    a json document     with the following : id identification document,name identification document, last name identification document, name consent letter, lastname consent letter, a variable called signequal who is goign to have  a value of tru if the 
    signs are equal and false if they do not coincide and another variable named docequal who have a value if the id, name and lastname are equal ot false if are not equal and another variable  named complete whose value is true
    you identified the 2 documents or false if  some of the documents are missing.   Just  send the json output."""}]
   
    for file in context:
        Filesforchat = FileDir + "\\" + file
        
        # Determinar tipo MIME
        ext = Path(Filesforchat).suffix.lower()
        
        # ===== SI ES PDF =====
        if ext == ".pdf":
            print(f"Procesando PDF: {file}")
            
            # Abrir PDF con PyMuPDF
            doc = fitz.open(Filesforchat)
            for page_num in range(len(doc)):
                page = doc[page_num]
                pix = page.get_pixmap(dpi=200)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                
                # Convertir PIL Image a bytes
                img_byte_arr = io.BytesIO()
                img.save(img_byte_arr, format='JPEG', quality=85)
                image_bytes = img_byte_arr.getvalue()
                
                # Convertir a base64
                image_base64 = base64.b64encode(image_bytes).decode("utf-8")
                
                # Agregar en formato correcto para Claude
                content.append({
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": image_base64
                    }
                })
            doc.close()
        else:
            # Leer archivo y convertir a base64
            with open(Filesforchat, "rb") as f:
                image_bytes = f.read()
            
            image_base64 = base64.b64encode(image_bytes).decode("utf-8")
            
            # Determinar tipo MIME
            mime_types = {
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".png": "image/png",
                ".gif": "image/gif",
                ".webp": "image/webp"
            }
            media_type = mime_types.get(ext, "image/jpeg")
            
            # Agregar en formato correcto para Claude
            content.append({
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": media_type,
                    "data": image_base64
                }
            })
    message = HumanMessage(content=content)
    response = llm.invoke([message])
    raw_text = response.content
    clean_text = re.sub(r"```(?:json)?\s*([\s\S]*?)```", r"\1", raw_text).strip()
    result_json = json.loads(clean_text)
    status = "OK" if result_json["complete"] else "FALTA"
    return {"status": status, "data": result_json}
    
def VerifyCIP():
    print("VerifyCIP")
def VerifyAML():
    print("VerifyAML")
def CreditCheck():
    print("CreditCheck")
def FairLendingCheck():
    print("FairLendingCheck")
    
def run_function(name, context):
    """
    Simula ejecuci贸n de una funci贸n del flujo.
    Aqu铆 puedes conectar LangChain, FastAPI o m贸dulos reales.
    """
    context=['credit_bureau_consent_letter.pdf','sampleid.jpg']
    print(f"Ejecutando funcion: {name}")
    # Simulaci贸n de resultados (puedes reemplazar con tu logica real)
    if name in ["VerifyFiles", "VerifyCIP", "VerifyAML", "CreditCheck", "FairLendingCheck"]:
     #   print(name)
        func=globals()[name] 
        result = func(context)
    else:
        result = "FIN"
    return result


def execute_flow(start_id="1"):
    current_id = start_id
    while current_id != "0":
        step = steps[current_id]
        func = step["function"]
        output_var = step["output_var"]
        result = run_function(func, context)
        if isinstance(result, dict):
            status = result.get("status", "FALTA")
            context[output_var] = result.get("data", {})
        else:
            status = result
            context[output_var] = result
        next_id = str(step["next_true"]) if status == "OK" else str(step["next_default"])
        print(f"Resultado de {func}: {status}")
        print(f"Próximo paso: {next_id}\n")
        current_id = next_id

    print("Flujo completado ")
    print("Contexto final:", context)

if __name__ == "__main__":
    execute_flow()