# Setup guide

**Client and developer documentation is in [README.md](README.md).**

That file includes:

- Step-by-step install from source  
- Running the packaged `WaCap.exe`  
- Configuration, Groq, and troubleshooting  
- Building the executable for distribution  

Quick start (developers):

```cmd
py -3 -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
pip install -e .
copy data\config.example.json data\config.json
python scripts\download_model.py
python -m wacap
```
