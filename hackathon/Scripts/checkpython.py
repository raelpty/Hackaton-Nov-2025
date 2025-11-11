with open("hackaton.py", "rb") as f:
    raw = f.read()
clean = raw.decode("utf-8", errors="ignore")
with open("hackatonnew.py", "w", encoding="utf-8") as f:
    f.write(clean)
print("Archivo limpiado y guardado como UTF-8.")