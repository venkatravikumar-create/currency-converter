Currency Converter

A simple web app that converts currencies using natural language. Type a request like "Convert 100 EUR to INR" and it fetches live exchange rates to calculate the result.
Live App: YOUR_RENDER_URL
(Hosted on Render's free tier, so it may take ~30 seconds to wake up on the first visit.)

How It Works

• Gemini (gemini-3.5-flash-lite) reads your message and extracts the amount and currency codes using function calling.
• Open Exchange Rates API provides the live conversion rate.
• Gradio powers the web interface.

Run Locally

1. Clone the repo and install packages:bash
git clone YOUR_GITHUB_URL
cd YOUR_REPO_NAME
pip install -r requirements.txt
Use code with caution.
2. Add your API key:
Create a .env file in the project folder:env
GEMINI_API_KEY=your_api_key_here
Use code with caution.
3. Run the app:bash
python app.py
Use code with caution.
Open http://127.0.0.1:7860 in your browser.
