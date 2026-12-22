
from pathlib import Path
from sentence_transformers import SentenceTransformer


BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = BASE_DIR / "models" / "embedding-model"

model = None


def get_embedding_model():

    global model

    if model is None:

        model = SentenceTransformer(
            str(MODEL_PATH),
            device="cpu",
            local_files_only=True
        )

    return model


def generate_embeddings(texts):

    if not texts:
        raise ValueError("No text provided")

    embedding_model = get_embedding_model()

    embeddings = embedding_model.encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=True
    )

    return embeddings.tolist()
