python -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
export GEMINI_API_KEY="AIzaSyAbJHhteXW87vPs4Og9TR1Tm1h4CkzEZrs"
python google_youtube_data_api_genai_access.py