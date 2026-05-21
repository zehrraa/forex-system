from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
import yfinance as yf


app = Flask(__name__, static_folder=".")
CORS(app)


PAIRS = {
    "EURUSD": {"symbol": "EURUSD=X", "label": "EUR/USD"},
    "GBPUSD": {"symbol": "GBPUSD=X", "label": "GBP/USD"},
    "USDJPY": {"symbol": "JPY=X", "label": "USD/JPY"},
    "USDTRY": {"symbol": "TRY=X", "label": "USD/TRY"},
    "EURTRY": {"symbol": "EURTRY=X", "label": "EUR/TRY"},
    "GBPTRY": {"symbol": "GBPTRY=X", "label": "GBP/TRY"},
}


def get_forex_data(pair_code="EURUSD", period="1d", interval="5m"):
    pair_code = pair_code.upper()
    pair = PAIRS.get(pair_code)

    if not pair:
        valid_pairs = ", ".join(PAIRS.keys())
        raise ValueError(f"Desteklenmeyen parite: {pair_code}. Geçerli pariteler: {valid_pairs}")

    frame = yf.download(
        pair["symbol"],
        period=period,
        interval=interval,
        progress=False,
        auto_adjust=False,
        threads=False,
    )

    if frame.empty:
        raise RuntimeError(f"{pair['label']} için veri bulunamadı.")

    if isinstance(frame.columns, yf.utils._pd.MultiIndex):
        frame.columns = frame.columns.get_level_values(0)

    frame = frame.tail(80).reset_index()

    rows = []
    for item in frame.to_dict(orient="records"):
        stamp = item.get("Datetime") or item.get("Date")
        if hasattr(stamp, "to_pydatetime"):
            stamp = stamp.to_pydatetime()
        if isinstance(stamp, datetime):
         turkey_time = stamp.astimezone(ZoneInfo("Europe/Istanbul"))
         stamp = turkey_time.isoformat()

        rows.append(
            {
                "time": stamp,
                "open": _number_or_none(item.get("Open")),
                "high": _number_or_none(item.get("High")),
                "low": _number_or_none(item.get("Low")),
                "close": _number_or_none(item.get("Close")),
                "volume": _number_or_none(item.get("Volume")),
            }
        )

    return {
        "pair": pair_code,
        "label": pair["label"],
        "symbol": pair["symbol"],
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "data": rows,
    }


def _number_or_none(value):
    try:
        if value != value:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


@app.route("/api/forex")
def forex():
    from flask import request

    pair = request.args.get("pair", "EURUSD")
    interval = request.args.get("interval", "5m")

    # intervale göre period ayarla
    if interval == "5m":
        period = "1d"

    elif interval == "15m":
        period = "5d"

    elif interval == "30m":
        period = "1mo"

    elif interval == "1h":
        period = "3mo"

    else:
        period = "1d"

    try:
        return jsonify(get_forex_data(pair, period, interval))
    except Exception as error:
        return jsonify({"error": str(error)}), 400


@app.route("/api/pairs")
def pairs():
    return jsonify(
        [
            {"code": code, "label": item["label"], "symbol": item["symbol"]}
            for code, item in PAIRS.items()
        ]
    )


@app.route("/")
def home():
    return send_from_directory(".", "index.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)