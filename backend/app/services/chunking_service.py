
def chunk_text(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 200
) -> list[str]:

    if (
        chunk_size <= 0
        or overlap < 0
        or overlap >= chunk_size
    ):
        raise ValueError("Invalid chunk size or overlap")

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))

        chunks.append(text[start:end])

        if end == len(text):
            break

        start += chunk_size - overlap

    return chunks


def chunk_pages(
    pages: list[dict],
    chunk_size: int = 1000,
    overlap: int = 200
) -> list[dict]:
    """
    Create chunks while preserving the original PDF page number.
    """

    if (
        chunk_size <= 0
        or overlap < 0
        or overlap >= chunk_size
    ):
        raise ValueError("Invalid chunk size or overlap")

    page_chunks = []

    for page in pages:
        page_number = page["page_number"]
        text = page["text"]

        chunks = chunk_text(
            text,
            chunk_size,
            overlap
        )

        for chunk in chunks:
            page_chunks.append({
                "page_number": page_number,
                "text": chunk
            })

    return page_chunks
