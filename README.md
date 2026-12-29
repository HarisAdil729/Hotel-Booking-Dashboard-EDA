# StayWise — Advanced Hotel Booking Dashboard

A responsive hotel analytics dashboard built with Flask, Pandas, Matplotlib and Seaborn.

## 1. Project structure

```text
hotel_booking_dashboard_advanced/
├── app.py
├── charts.py
├── filters.py
├── requirements.txt
├── data/
│   └── hotel_bookings.csv   # add your dataset here
├── templates/
│   └── index.html
└── static/
    ├── css/style.css
    └── js/dashboard.js
```

## 2. Dataset setup

The dashboard expects a CSV file in the `data` folder. For the hotel-booking project, use the `hotel_bookings.csv` dataset (the Kaggle Hotel Booking Demand dataset). The CSV is not bundled in this project because it was not included with the files provided for the redesign.

## 3. Run on Windows / VS Code

Open the project folder in VS Code, then run these commands in the terminal:

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal, then activate again. You can also install packages without activation using `venv\Scripts\python.exe -m pip install -r requirements.txt`.

## 4. Features

- Responsive sidebar and dashboard layout
- KPI cards for bookings, rates, cancellations and lead time
- Ten chart types with per-chart field selectors
- Search, category filters, date range, numeric range and multi-select
- Reset filters and refresh dashboard
- Friendly dataset-loading errors instead of a startup traceback

## Troubleshooting

- `No CSV dataset found`: place your CSV inside `data/`.
- `ModuleNotFoundError`: run `python -m pip install -r requirements.txt` using the same Python interpreter that runs `app.py`.
- If port 5000 is busy, close the other Flask process or change the port in the final line of `app.py`.
