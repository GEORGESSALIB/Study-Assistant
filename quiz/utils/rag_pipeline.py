from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from .vector_store import build_or_load_vectorstore

def generate_questions(text, material_id, topic=None):
    # Build or load vectorstore
    vectorstore = build_or_load_vectorstore(material_id, text)
    retriever = vectorstore.as_retriever(search_kwargs={"k": 3})

    # Use topic if provided, otherwise default
    query = f"Create quiz questions about {topic}" if topic else "Create quiz questions"
    retrieved_docs = retriever.invoke(query)
    context = "\n\n".join([d.page_content for d in retrieved_docs])

    # LLM setup
    model = ChatOpenAI(model="gpt-4-turbo", temperature=0.3)
    parser = JsonOutputParser()

    prompt = ChatPromptTemplate.from_template("""
    You are a teaching assistant. Generate 10 multiple-choice questions about "{topic}" 
    using the provided context. Each question should have 4 options (A–D)
    and indicate the correct answer. Make the questions and answers in Arabic.

    Context:
    {context}

    Return JSON:
    [
      {{
        "question": "...",
        "options": {{"A": "...", "B": "...", "C": "...", "D": "..." }},
        "answer": "A"
      }},
      ...
    ]
    """)

    chain = prompt | model | parser
    return chain.invoke({"context": context, "topic": topic or "general"})
