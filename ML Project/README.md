# ORBITAL — Fictional Classification & Trajectory Simulation

A local educational web application with an interactive OpenStreetMap, address autocomplete, live weather and elevation, a synthetic ML classifier, and fictional normalized simulation. The main workflow is location selection → live weather snapshot → comparison of three fictional class probabilities → comparison of three demo mode scores → selected normalized curve. All classes are invented. Simulation scores and smooth arc-shaped curves are illustrative and are not physical outputs.

## Requirements

- Python 3.10 or newer
- Install packages from `backend/requirements.txt`

## Run locally

From the repository root:

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/Activate.ps1
pip install -r backend/requirements.txt
python -m backend.ml.generate_dataset
python -m backend.ml.train
python -m backend.app
```

Open `http://127.0.0.1:5000`. Dataset generation and model training are deterministic. The model is loaded once by the API process; requests never retrain it. Map tiles, address suggestions, and weather need an internet connection. Click the map, type an address and choose a suggestion, enter coordinates, or use the browser's current-location button. After selecting a location, press **Find area** to load its weather.

Address suggestions use Photon, an OpenStreetMap geocoder (debounced, rate-limited to one request per second, and cached for ten minutes). Current weather and elevation come from Open-Meteo. These public services are best-effort and require internet access. Avoid searching for private or confidential locations. Review Photon [usage terms](https://github.com/komoot/photon#demo-server) and OpenStreetMap's [Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/).

## Project layout

- `index.html`, `styles.css`, `app.js`: responsive browser client and charting.
- `backend/app.py`: Flask app factory and startup model loading.
- `backend/routes/`: validated REST endpoints.
- `backend/services/`: Photon address search and Open-Meteo weather/elevation adapters.
- `backend/ml/`: generated dataset, preprocessing, training/evaluation, inference and feature importance.
- `backend/simulation/`: normalized fictional curves and demo scores.
- `backend/db/`: optional SQLite run history.
- `docs/`: API and architecture notes.

## API

See [docs/api-contract.md](docs/api-contract.md). `GET /api/health` reports whether the saved model is available. If model artifacts are missing, follow the setup steps above; the app returns a useful error instead of inventing model results.

## Data and model

The CSV dataset is generated with a fixed seed and contains synthetic `Ballistic Missile`, `Air Missile`, and `Long-Range Missile` demo labels. These are names for invented classes, not real missile data or performance estimates. Numeric and categorical preprocessing is fitted only on the training split inside a scikit-learn pipeline. The training command compares Logistic Regression, Decision Tree, and Random Forest using held-out metrics, saves the fitted pipeline, and writes evaluation results. These metrics describe only the generated toy dataset and are not evidence about real-world behavior. Feature importance describes artificial data rules, not causation.

Address suggestions return real place names and coordinates from OpenStreetMap. Map clicks return real coordinates. The environment panel displays current model weather and elevation, with units, timestamp, and source status. Terrain is marked unavailable and the atmospheric category remains `Unknown` because no terrain provider or documented category mapping is configured; the overall snapshot is labeled `PARTIAL`.

## History and privacy

Run summaries are stored in `backend/data/history.sqlite3` on this machine. The History panel lets you remove saved records. The app does not upload location inputs or history. To clear history, use the Delete history control or remove the local SQLite file while the app is stopped.

## Configuration

Set `ORBITAL_GEOCODER_URL` to a Photon-compatible API base URL, `ORBITAL_GEOCODER_USER_AGENT` to identify the client, and `ORBITAL_MAP_TILES_URL` to configure map tiles. Keep any provider credentials in environment variables, not source control. The current public endpoints require no API key.
