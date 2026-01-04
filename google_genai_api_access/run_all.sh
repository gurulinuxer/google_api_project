python -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
export GEMINI_API_KEY="AIzaSyAbJHhteXW87vPs4Og9TR1Tm1h4CkzEZrs"
python google_genai_access_gen_txt.py
python google_genai_access_chatstyle.py
