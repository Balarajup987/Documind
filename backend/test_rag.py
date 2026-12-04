from app.services.rag_service import generate_rag_response

question = "What programming languages and backend technologies are mentioned in this resume?"

result = generate_rag_response(
    question=question,
    document_id="f8ade271-3ae3-4453-9db9-359ccf2bd197"
)

print("\nAnswer:")
print(result["answer"])

print("\nSources:")
for source in result["sources"]:
    print(source)