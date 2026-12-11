# Architecture

The browser client is a responsive page served by Flask. Leaflet renders interactive OpenStreetMap tiles; `app.js` handles click-to-select, user-triggered area search results, geolocation, and charting. Location, environment, model inference, fictional simulation and history code live in separate backend packages.

```text
Browser (index.html / app.js)
  ├── /api/map/config                  switchable tile provider URL
  ├── /api/location/search             debounced Photon OpenStreetMap suggestions
  ├── /api/location/coordinates        coordinate validation
  ├── /api/environment                 Open-Meteo current weather and elevation
  ├── /api/predict                     fitted sklearn pipeline loaded at startup
  ├── /api/model/metrics, explanation  metrics computed during model training
  ├── /api/simulation                  smooth normalized fictional arc + demo scores
  └── /api/history                     optional local SQLite summaries
```

`backend/ml/generate_dataset.py` generates the artificial labeled dataset with a fixed seed. `backend/ml/train.py` splits before fitting any preprocessing, compares three classifiers on one held-out split, saves the fitted Random Forest preprocessing/classifier pipeline as a single joblib artifact, and saves computed metrics. The classifier is loaded once by `create_app()`; API requests do not retrain it.

Photon provides address and place suggestions as the user types. Queries are debounced in the browser, spaced at least one second apart per process, cached for ten minutes, and sent with a stable identifying User-Agent. Open-Meteo provides current model weather and a separate elevation lookup. Map tiles are loaded only for the viewport in use and display attribution. Provider outages return a useful error; map selection and coordinate entry remain available.

All class names are invented; simulation coordinates are normalized; demo scores are not physical. No model output or chart represents real-world behavior.
