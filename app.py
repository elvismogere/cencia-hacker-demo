from flask import Flask, render_template, request, jsonify
import os
import hashlib
import datetime
import google.genai as genai
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

api_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/verify', methods=['POST'])
def verify():
    data = request.json
    site_name = data.get('site_name', 'Naivasha Solar Farm')
    power_output = int(data.get('power_output', 0))
    time_of_day = data.get('time_of_day', '12:00')
    weather = data.get('weather', 'Clear')

    hour = int(time_of_day.split(':')[0])
    
    # Fallback Logic (Ensures demo always works even if Google API is down)
    is_physically_impossible = False
    if (hour < 6 or hour > 18) and power_output > 0:
        is_physically_impossible = True
    if weather == "Heavy Storm" and power_output > 100:
        is_physically_impossible = True

    ai_status = "PENDING"
    ai_explanation = ""

    if client:
        prompt = f"""
        You are Cencia AI, a cleantech telemetry verification system.
        A solar site is reporting {power_output} kW at {time_of_day} during '{weather}' weather.
        
        If the power output is high during the night or a heavy storm, declare it "FRAUD DETECTED" because solar panels cannot generate power then.
        If the power output is realistic for the time and weather, declare it "VERIFIED".
        
        Respond in exactly this format (no markdown):
        STATUS: [VERIFIED or FRAUD DETECTED]
        EXPLANATION: [A 1-sentence technical reason based on solar physics.]
        """
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )
            result = response.text
            if "FRAUD DETECTED" in result.upper():
                ai_status = "FRAUD DETECTED"
            else:
                ai_status = "VERIFIED"
            ai_explanation = result.split("EXPLANATION:")[-1].strip()
        except Exception as e:
            # If AI fails, use the fallback
            if is_physically_impossible:
                ai_status = "FRAUD DETECTED"
                ai_explanation = f"Physics violation: {power_output}kW generation is impossible at {time_of_day} during {weather}."
            else:
                ai_status = "VERIFIED"
                ai_explanation = "Generation matches expected solar irradiance for the given conditions."
    else:
        if is_physically_impossible:
            ai_status = "FRAUD DETECTED"
            ai_explanation = f"Physics violation: {power_output}kW generation is impossible at {time_of_day} during {weather}."
        else:
            ai_status = "VERIFIED"
            ai_explanation = "Generation matches expected solar irradiance."

    payload_string = f"{site_name}{power_output}{time_of_day}{weather}"
    crypto_hash = hashlib.sha256(payload_string.encode()).hexdigest()

    return jsonify({
        "status": ai_status,
        "explanation": ai_explanation,
        "hash": crypto_hash,
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
