# Four Storage Types, One App

Student Submission Tracker (Flask) on Azure App Service using all four Azure Storage services:

| Service | Used for |
|---|---|
| Blob | uploaded files |
| Table | submission metadata + status |
| Queue | "process this file" messages |
| File share | generated reports |

Flow: upload -> Blob -> Table row -> Queue message -> worker -> report in File share -> Table status = processed.

## Run locally
```
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your connection string
python app.py
```

## Deploy
Push to `main`. GitHub Actions lints, tests, and deploys using the secret `AZURE_WEBAPP_PUBLISH_PROFILE`.
App Service settings: `AZURE_STORAGE_CONNECTION_STRING`, `SECRET_KEY`.
Startup command: `gunicorn --bind=0.0.0.0 --workers=1 --timeout 600 app:app`

Author: Saikiran D (1NH24CS181)
