from app.services.chunking_service import chunk_text

text = "A" * 2600

chunks = chunk_text(text)

print("Total chunks:", len(chunks))

for i, chunk in enumerate(chunks):
    print(f"Chunk {i + 1} length:", len(chunk))