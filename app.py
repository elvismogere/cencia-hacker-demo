from flask import Flask, render_template, request, jsonify
import os
import hashlib
import datetime
import google.genai as genai
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# Initialize Gemini (Make sure to add GEMINI_API_KEY to Render)
api_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/verify', methods=['POST'])
def verify():
    data = request.json
    site_name = data.get('site_name', 'Unknown Site')
    power_output = data.get('power_output', 0)
    time_of_day = data.get('time_of_day', '12:00')
    weather = data.get('weather', 'Clear')

    # 1. The "Physics Check" (Simulated AI analysis)
    ai_status = "PENDING"
    ai_explanation = ""
    
    if client:
        prompt = f"""
        You are Cencia AI, a cleantech telemetry verification system.
        A solar site named '{site_name}' is reporting {power_output} kW at {time_of_day} during '{weather}' weather.
        
        Analyze this. Solar panels cannot generate power at night or in dense storms.
        If the power output is high during the night or a storm, declare it "FRAUD DETECTED".
        If the power output is realistic for the time and weather, declare it "VERIFIED".
        
        Respond in exactly this format (no markdown):
        STATUS: [VERIFIED or FRAUD DETECTED]
        EXPLANATION: [A 1-sentence technical reason based on solar physics.]
        """
        try:
            response = client.models.generate_content(
                model="gemini-3.8-flash",
                contents=prompt
            )
            result = response.text
            # Parse the AI response
            if "FRAUD DETECTED" in result.upper():
                ai_status = "FRAUD DETECTED"
            else:
                ai_status = "VERIFIED"
            
            ai_explanation = result.split("EXPLANATION:")[-1].strip()
        except Exception as e:
            ai_status = "ERROR"
            ai_explanation = f"AI connection failed: {str(e)}"
    else:
        # Fallback if no API key is set
        if int(time_of_day.split(':')[0]) < 6 or int(time_of_day.split(':')[0]) > 18:
            ai_status = "FRAUD DETECTED"
            ai_explanation = "Physics violation: Solar generation is impossible at night."
        else:
            ai_status = "VERIFIED"
            ai_explanation = "Generation matches expected solar irradiance."

    # 2. Cryptographic Hash (Proving Immutability)
    # In a real app, this hashes the raw telemetry payload
    payload_string = f"{site_name}{power_output}{time_of_day}{weather}"
    crypto_hash = hashlib.sha256(payload_string.encode()).hexdigest()

    return jsonify({
        "site": site_name,
        "power": power_output,
        "time": time_of_day,
        "status": ai_status,
        "explanation": ai_explanation,
        "hash": crypto_hash,
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
