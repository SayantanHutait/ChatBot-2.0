This project runs a FastAPI backend (main.py) with a simple frontend (index.html).
It requires Tavily API and Groq API keys stored in a .env file.

Requirements

Python 3.9+

pip (comes with Python)

Virtual environment (recommended)

Dependencies (already listed in requirements.txt or pyproject.toml):

fastapi>=0.116.1
langchain-core>=0.3.75
langchain-groq>=0.3.7
langchain-tavily>=0.2.11
langgraph>=0.6.6
python-dotenv>=1.1.1
streamlit>=1.49.1
uvicorn>=0.35.0

Setup Instructions
1. Clone the repo
git clone <your-repo-url>
cd <your-repo-folder>

2. Create virtual environment
python -m venv venv


Activate it:

Windows (PowerShell)

.\venv\Scripts\activate


Linux / macOS

source venv/bin/activate

3. Install dependencies
pip install -r requirements.txt

4. Create .env file

Inside the project root, create a file named .env and add:

TAVILY_API_KEY=your_tavily_api_key
GROQ_API_KEY=your_groq_api_key

5. Run FastAPI server
uvicorn main:app --reload


The server will start at:
👉 http://127.0.0.1:8000

6. Open frontend

Open index.html in your browser.
(You can also serve it with FastAPI’s StaticFiles if you want.)
