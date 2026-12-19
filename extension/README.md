# Browser extension (Manifest V3)

Send the readable text of the current tab to your running Fake News Detection System API.

## Load it locally

1. Start the API, for example `python app.py` on `http://127.0.0.1:5000`.
2. Open `chrome://extensions` (or `edge://extensions`).
3. Turn on **Developer mode**.
4. Click **Load unpacked** and select this `extension/` folder.
5. Open the extension popup. Set the API URL. Add the API key only if you set `FND_API_KEYS` on your own server.
6. Open a news article and click **Check this page**.

The extension calls `POST /api/predict` with `{"text": "..."}`. It does not send cookies or page HTML, only the visible text. It cannot run on browser internal pages such as `chrome://`.
