# Marathi Corpus Generator

Generates original Marathi answers using NVIDIA NIM (`nvidia/nemotron-3.5-super-vl-120b-a12b`) for `https://marathi-corpus-collection.onrender.com/f/marathi-pilot-2026` and submits them.

## Setup (Local)

```bash
pip install -r requirements.txt
set NVIDIA_API_KEY=your_nvidia_api_key_here
set NIM_MODEL=nvidia/nemotron-3.5-super-vl-120b-a12b
python generate_and_submit.py
```

## Deploy on Render.com (Cron Job)

1. Push this folder to a GitHub repository.
2. On Render.com, click **New +** -> **Cron Job** (or **Background Worker**).
3. Connect your repository and set:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python generate_and_submit.py`
4. Add Environment Variables:
   - `NVIDIA_API_KEY`: Your NVIDIA NIM API key
   - `NIM_MODEL`: `nvidia/nemotron-3.5-super-vl-120b-a12b`
   - `NUM_SUBMISSIONS`: Number of submissions per run (defaults to `25`)
   - `DELAY_SECONDS`: Delay between submissions in seconds (e.g., `5`)
   - `SUBMIT_URL` (optional): Override if your submit endpoint differs from `/api/forms/marathi-pilot-2026/submit`
