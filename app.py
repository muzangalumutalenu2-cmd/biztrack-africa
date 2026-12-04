from flask import Flask
app = Flask(__name__)

@app.route('/')
def home():
    return "<h1>BizTrack Africa is LIVE! 🎉</h1><p>Your business system is working.</p>"

if __name__ == '__main__':
    app.run()
