"""Hotel Booking Analytics Dashboard - Flask backend."""
from threading import Lock
from flask import Flask, jsonify, render_template, request
import charts
from filters import apply_filters, category_columns, clean_data, load_raw, numeric_columns

app = Flask(__name__)
app.json.sort_keys = False

try:
    DF, DATE_COL, CLEANING_LOG = clean_data(load_raw())
    DATA_ERROR = None
except Exception as exc:
    DF, DATE_COL, CLEANING_LOG = None, None, []
    DATA_ERROR = str(exc)

draw_lock = Lock()
DROPDOWNS = ["hotel", "market_segment", "is_canceled_label"]

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/health")
def health():
    return jsonify({"ready": DF is not None, "error": DATA_ERROR})

@app.route("/api/meta")
def meta():
    if DF is None:
        return jsonify({"error": DATA_ERROR or "Dataset could not be loaded."}), 400
    cats, numbers = category_columns(DF), numeric_columns(DF)
    dropdowns = [c for c in DROPDOWNS if c in cats] or cats[:3]
    return jsonify({
        "rows": len(DF),
        "categories": {c: sorted(DF[c].astype(str).unique().tolist()) for c in cats},
        "numbers": {c: [float(DF[c].min()), float(DF[c].max())] for c in numbers},
        "names": {c: charts.pretty(c) for c in DF.columns},
        "dropdowns": dropdowns,
        "date": [str(DF[DATE_COL].min().date()), str(DF[DATE_COL].max().date())] if DATE_COL else None,
        "default_range": "lead_time" if "lead_time" in numbers else (numbers[0] if numbers else None),
        "default_multi": "country" if "country" in cats else (cats[0] if cats else None),
        "charts": [{"id": k, "section": v[0], "options": v[3],
                    "chosen": charts.resolve_options(DF, k, {})} for k, v in charts.CHARTS.items()],
        "cleaning": CLEANING_LOG,
    })

def kpis(df):
    cards = [{"label": "Total bookings", "value": f"{len(df):,}", "hint": "Filtered records", "icon": "▦"}]
    if df.empty:
        return cards
    if "adr" in df:
        cards += [
            {"label": "Average daily rate", "value": f"{df['adr'].mean():,.2f}", "hint": "Average room price", "icon": "＄"},
            {"label": "Highest daily rate", "value": f"{df['adr'].max():,.2f}", "hint": "Highest recorded rate", "icon": "↗"},
        ]
    if "is_canceled" in df:
        cards.append({"label": "Cancellation rate", "value": f"{df['is_canceled'].mean():.1%}", "hint": "Share of cancelled bookings", "icon": "◌"})
    if "lead_time" in df:
        cards.append({"label": "Average lead time", "value": f"{df['lead_time'].mean():.0f} days", "hint": "Booking-to-arrival interval", "icon": "◷"})
    if DATE_COL:
        months = df[DATE_COL].dt.strftime("%b %Y").value_counts()
        if len(months):
            cards.append({"label": "Busiest month", "value": months.index[0], "hint": f"{months.iloc[0]:,} bookings", "icon": "▤"})
    return cards

@app.route("/api/dashboard", methods=["POST"])
def dashboard():
    if DF is None:
        return jsonify({"error": DATA_ERROR or "Dataset could not be loaded."}), 400
    body = request.get_json(silent=True) or {}
    data = apply_filters(DF, DATE_COL, body.get("filters") or {})
    options = body.get("options") or {}
    wanted = [c for c in (body.get("charts") or list(charts.CHARTS)) if c in charts.CHARTS]
    with draw_lock:
        images = {c: charts.render(c, data, DATE_COL, options.get(c, {})) for c in wanted}
    return jsonify({"kpis": kpis(data), "charts": images, "filtered_rows": len(data)})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
