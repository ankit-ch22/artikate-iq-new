import os
from langchain_community.vectorstores.chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from utils.embeddings_utils import get_embedding_model

def load_pdfs_and_create_vectorstore(pdf_folder="topic_pdf", persist_dir="vectorstores/topic_chroma"):
    all_docs = []
    for file in os.listdir(pdf_folder):
        if file.endswith(".pdf"):
            path = os.path.join(pdf_folder, file)
            docs = PyPDFLoader(path).load()
            all_docs.extend(docs)

    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_documents(all_docs)

    embeddings = get_embedding_model()
    vectordb = Chroma.from_documents(documents=chunks, embedding=embeddings, persist_directory=persist_dir)

    vectordb.persist()
    return vectordb