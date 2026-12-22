
def chunk_text(text, chunk_size=150, overlap=30):

    if chunk_size <= 0:
        raise ValueError("Invalid chunk size")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid overlap")

    words = text.split()

    chunks = []

    step = chunk_size - overlap

    for start in range(0, len(words), step):

        end = start + chunk_size

        chunk = " ".join(words[start:end])

        chunks.append(chunk)

        if end >= len(words):
            break

    return chunks




