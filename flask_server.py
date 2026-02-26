#!/usr/bin/env python3
"""
Flask Server for UptimeRobot - خادم Flask لمراقبة البوت
يعمل على المنفذ 5000 لإبقاء البوت شغال 24/7
"""

from flask import Flask
import threading
import os

app = Flask(__name__)

@app.route('/')
def alive():
    """رد بسيط لـ UptimeRobot"""
    return "I'm alive!"

@app.route('/health')
def health():
    """فحص صحة الخادم"""
    return {"status": "healthy", "message": "Bot is running"}

def run_flask():
    """تشغيل خادم Flask"""
    PORT = int(os.getenv('PORT', 5000))
    app.run(host='0.0.0.0', port=PORT, debug=False, use_reloader=False)

def start_flask_in_background():
    """تشغيل Flask في خيط منفصل"""
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    print("✅ خادم Flask يعمل على المنفذ 5000")

if __name__ == "__main__":
    run_flask()
