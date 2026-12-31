# MLForge

MLForge is a browser-based machine-learning workspace for exploring datasets, cleaning data, training and comparing scikit-learn models, and testing saved models. It also includes a Python notebook that runs in the browser and an AI chat assistant powered by Ollama, with optional Gemini support.

The frontend is React and Vite. The API is FastAPI, and MongoDB stores accounts, chat history, and trained model runs. This project is intended for learning and experimentation; see [Limitations](#limitations) before using it with important or sensitive data.

## Features

| Page | Route | Description |
|---|---|---|
| Landing page | `/` | Project introduction and entry point |
| Sign in / sign up | `/login` | Account access |
| Home | `/home` | Links to the workspace tools |
| Data analysis | `/analyze` | Summaries, missing values, duplicates, outliers, statistics, and charts |
| Model comparison | `/compare` | Train selected models and compare their held-out metrics |
| Dataset generator | `/createdata` | Generate and download synthetic regression or classification CSVs |
| Python notebook | `/compiler` | Run Python cells in the browser with Pyodide; export an `.ipynb` notebook |
| Code library | `/textcode` | Browse example code |
| Data cleaning | `/cleandata` | Profile, clean, compare, preview, and download a dataset |
| Prediction playground | `/playground` | Run manual or CSV-batch predictions with saved model runs |
| AI assistant | Panel | Chat about questions, attachments, model results, or notebook context |
| Settings | Panel | Set theme and text size, log out, or delete the account |

Signed-in pages require an account token. Theme, text-size preference, and the token are stored in browser `localStorage`.

### AI assistant

- Uses installed local Ollama models, with optional Gemini support.
- Streams responses from the backend using server-sent events.
- Supports image and `.csv`, `.json`, `.txt`, and `.md` attachments; up to 5 files of 10 MB each.
- Stores chat history per account in MongoDB.
- Can receive a context snapshot from model-comparison results or notebook cells. Notebook context is shortened and obvious secrets are redacted in the frontend.
- Personal Gemini API keys are encrypted using the backend `SECRET_KEY`. The key itself is not returned by the profile API.

Ollama models run on the machine configured by the backend's `OLLAMA_HOST`. The notebook is different: its Python runtime is Pyodide in the browser, downloaded from jsDelivr on first use.

## Technology

- **Frontend:** React 19, Vite 8, Tailwind CSS 4
- **Backend:** Python, FastAPI, Uvicorn, scikit-learn, pandas
- **Storage:** MongoDB; trained model pipelines are stored in GridFS
- **AI:** Ollama, with optional Google Gemini API
- **Notebook:** Pyodide 0.26.4

## Repository layout

```text
.
├── README.md
├── backend/
│   ├── main.py                 # FastAPI app, auth, chat, profile, and AI streaming
│   ├── db.py                   # MongoDB collections and indexes
│   ├── security.py             # Password hashing, JWTs, and API-key encryption
│   ├── requirement.txt         # Python and pytest dependencies
│   ├── tests/                  # Backend regression tests
│   └── ml/
│       ├── MlLogic.py          # Dataset analysis and model training
│       ├── analyzer.py         # Dataset statistics and chart generation
│       ├── clean_router.py     # Data profiling and cleaning
│       ├── model_registry.py   # Estimator definitions and metrics
│       ├── model_store.py      # Per-user model-run and pipeline persistence
│       └── predict_router.py   # Single-row and batch prediction
└── frontend/
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx             # Client-side routes and authentication guard
        ├── api/                # API client and token helpers
        └── components/         # Workspace pages, AI, settings, and shared UI
```

## Prerequisites

- Node.js `20.19+` or `22.12+` (required by the Vite version in the lockfile)
- Python 3.10 or later
- A reachable MongoDB deployment
- Ollama and at least one pulled model for local AI chat; optional if using Gemini instead

The notebook downloads Pyodide from jsDelivr, so its first launch requires internet access.

## Local setup

### 1. Configure the backend

From the repository root, create a Python environment and install the backend requirements:

```bash
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
# .venv\Scripts\Activate.ps1

python -m pip install -r backend/requirement.txt
```

Create a `.env` file in the repository root. The backend loads it from there:

```env
MONGO_USERNAME=your_mongodb_username
MONGO_PASSWORD=your_mongodb_password
MONGO_CLUSTER=your-cluster.example.mongodb.net
DB_NAME=mlforge

SECRET_KEY=replace_with_a_random_secret
ALGORITHM=HS256

# Optional: names of installed Ollama models
model=your-text-model
vision_model=your-vision-model
OLLAMA_HOST=http://localhost:11434
NUM_PREDICT=512

# Optional Gemini support
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash

# Optional comma-separated browser origins; variable name is case-sensitive
frontend_url=http://localhost:5173
```

Generate a secret key with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Set MongoDB Atlas credentials and cluster hostname to values for your own database. `DB_NAME` defaults to `mlforge`; `ALGORITHM` defaults to `HS256`; `OLLAMA_HOST` defaults to `http://localhost:11434`; `GEMINI_MODEL` defaults to `gemini-2.5-flash`; and `NUM_PREDICT` defaults to `512`. `SECRET_KEY` is required. Keep `.env` private and do not commit it.

For local Ollama chat, start Ollama and pull the model or models you name above:

```bash
ollama serve
ollama pull your-text-model
ollama pull your-vision-model
```

Start the API from the repository root:

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Configure and run the frontend

In another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open the local URL printed by Vite (normally `http://localhost:5173`).

**Local API note:** `frontend/src/api/api.js` currently hardcodes the hosted API URL. For local backend development, change its `API_BASE_URL` constant to `http://localhost:8000`. The frontend does not currently read `VITE_API_BASE_URL` from an environment file.

The backend permits localhost frontend origins and the configured production origins. To add another origin, set the case-sensitive `frontend_url` variable to a comma-separated list before starting the API.

### Run backend tests

Install `backend/requirement.txt` into the active Python environment, then run pytest from the repository root:

```bash
python -m pytest -q
```

On Windows PowerShell, if using the project's `backend/venv` environment:

```powershell
.\backend\venv\Scripts\python.exe -m pytest -q
```

To run only the cleaner regression tests:

```powershell
.\backend\venv\Scripts\python.exe -m pytest backend\tests\test_clean_router.py -q
```

### Production build

```bash
cd frontend
npm run build
npm run preview
```

The app uses client-side history routing; configure static hosting to serve `index.html` for the workspace routes as well as `/`.

## API overview

The API is served by FastAPI at port `8000` in local development. Most account-specific routes require `Authorization: Bearer <token>`.

| Method | Path | Authentication | Purpose |
|---|---|---|---|
| `GET` | `/` | No | API status |
| `GET` | `/models` | No | List supported training models and task types |
| `POST` | `/analyze` | Yes | Analyze a CSV, JSON, or XLSX dataset (10 MB maximum) |
| `POST` | `/train` | Yes | Train selected models and save a run |
| `POST` | `/clean/profile` | Yes | Profile a dataset before cleaning |
| `POST` | `/clean/run` | Yes | Clean a dataset and return a CSV and preview |
| `GET` | `/predict/runs` | Yes | List the signed-in user's saved runs |
| `GET` | `/predict/runs/{run_id}` | Yes | Get a run's model and feature metadata |
| `POST` | `/predict/runs/{run_id}/single` | Yes | Predict from one manually entered row |
| `POST` | `/predict/runs/{run_id}/batch` | Yes | Score a CSV using a saved run |
| `POST` | `/auth/signup` | No | Create an account |
| `POST` | `/auth/login` | No | Log in and receive a JWT |
| `GET`, `PUT`, `DELETE` | `/me` | Yes | Read/update profile or delete account |
| `GET` | `/ai/models` | Yes | List available Ollama/Gemini chat models |
| `GET` | `/chats` | Yes | List chat history |
| `PUT`, `DELETE` | `/chats/{chat_id}` | Yes | Save or delete one chat |
| `DELETE` | `/chats` | Yes | Delete all chats |
| `POST` | `/chat` | Yes | Stream an AI response as server-sent events |

The `DELETE /me` operation also removes the account's chat history and saved model runs.

### Training and predictions

`POST /train` expects multipart form data:

- `file`: CSV, JSON array of records, or XLSX dataset
- `target_column`: prediction target
- `task_type`: `classification` or `regression`
- `models`: JSON array of model names from `GET /models`
- `scaling_technique`: `standard`, `minmax`, `robust`, or `none`

The backend uses an 80/20 train/test split (random state 42); classification uses stratification. It also reports up to 5-fold cross-validation on the training split, with mean and standard deviation per metric. A dummy baseline (most-frequent class or mean target) is scored on the held-out test split. Numeric feature values are median-imputed, categorical values are imputed with the most frequent value and one-hot encoded inside each model pipeline, so these fitted transforms are learned from training data only. Scaling applies to models that require it. Classification metrics are Accuracy, weighted Precision, weighted Recall, and weighted F1; regression metrics are RMSE, MAE, and R². Cross-validation may be unavailable when there are too few rows per class or too few training rows.

Supported estimators are Linear Regression, Logistic Regression, Decision Tree, Random Forest, Support Vector Machine, K-Nearest Neighbors, AdaBoost, and Gradient Boosting. Task compatibility is reported by `GET /models`.

Successful fitted pipelines are saved per user in MongoDB GridFS. A user can have up to 10 runs; older runs are pruned. The playground can score one input row or a CSV batch. Batch prediction accepts CSV files up to 5 MB and scores at most the first 5,000 rows.

### Cleaning and analysis

Dataset analysis accepts CSV, JSON, or XLSX. It returns dimensions, column types, missing values, duplicate-row counts, numeric statistics, outlier summaries, and charts.

The cleaning workflow supports trimming/lowercasing text, removing duplicate rows, dropping sparse or constant columns, numeric and categorical missing-value handling, outlier clipping/removal, skew transforms, and categorical encoding. Cleaning uploads are limited to 10 MB. The run response includes before/after profiles, a change log, a preview of the first eight rows, and the cleaned CSV. For a training-safe export, select the target column before cleaning: dataset-wide column selection, imputation, outlier handling, skew transforms, and encoding are skipped or deferred so they do not use held-out rows. Compare Models fits imputation and encoding inside its training splits. Exports made without a selected target can contain full-dataset fitted transforms and are intended for exploration, not unbiased test scoring.

## Troubleshooting

- **API calls still go to the hosted service:** update `API_BASE_URL` in `frontend/src/api/api.js` to your local API address.
- **Backend exits with `SECRET_KEY is not set`:** configure `SECRET_KEY` in the root `.env` file before starting Uvicorn.
- **MongoDB connection or index errors:** verify the MongoDB username, password, cluster hostname, network access rules, and `DB_NAME`.
- **Ollama is unavailable or no models appear:** start the Ollama service, verify `OLLAMA_HOST`, and pull the models configured by `model` and `vision_model`.
- **Gemini is missing from the model picker:** configure `GEMINI_API_KEY` on the backend, or add a personal Gemini key in the AI panel settings.
- **Notebook remains on “Loading Python”:** allow the browser to access jsDelivr and retry the Pyodide download.
- **Nested page refresh returns 404 after deployment:** configure the static host's SPA fallback to serve `index.html`.

## Limitations

- Model comparisons report an 80/20 holdout score and cross-validation on the training split; scores can vary, especially with small or imbalanced datasets.
- The browser stores the authentication token in `localStorage`. Use a trusted browser and avoid shared devices.
- Ollama and Gemini responses can be inaccurate; verify AI explanations against the underlying data and model metrics.
- The notebook executes Python in the browser through Pyodide and depends on CDN access; it is not a backend notebook kernel.
- The backend relies on MongoDB for account data, chat history, and saved model files.

## License

No license file is present in the repository. Contact the project owner before reusing or distributing the code.
