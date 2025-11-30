import os
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter

def build_or_load_vectorstore(material_id, text):
    """Create a FAISS index for a study material or load if it exists."""
    os.makedirs("vectorstores", exist_ok=True)
    path = f"vectorstores/{material_id}"

    if os.path.exists(path):
        print(f"Loading vectorstore from {path}")
        return FAISS.load_local(path, OpenAIEmbeddings(), allow_dangerous_deserialization=True)

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    docs = splitter.create_documents([text])
    embeddings = OpenAIEmbeddings()
    vectorstore = FAISS.from_documents(docs, embeddings)
    vectorstore.save_local(path)
    return vectorstore
