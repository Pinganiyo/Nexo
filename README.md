How to execute

create venv
python -m venv venv
venv\scripts\activate

install requirements
pip install -r requirements.txt

how to run scripts

python -m scripts.01_download_data
python -m scripts.02_preprocess_data
python -m scripts.03_generate_embeddings
python -m scripts.04_build_index
python -m scripts.05_test_recommender
python -m scripts.06_visualize_embeddings


uvicor run

uvicorn src.api.app:app --reload --port 8080
