from sklearn.feature_extraction.text import TfidfVectorizer


def build_tfidf(chunks):

    vectorizer = TfidfVectorizer()

    tfidf_matrix = vectorizer.fit_transform(chunks)

    return vectorizer, tfidf_matrix
from sklearn.metrics.pairwise import cosine_similarity

def search_documents(query, vectorizer, tfidf_matrix, chunks):

    query_vector = vectorizer.transform([query])

    similarity_scores = cosine_similarity(
        query_vector, tfidf_matrix
    )

    ranked_indices = similarity_scores[0].argsort()[::-1]
    relevant_chunks=[]

    for index in ranked_indices[:3]:
        relevant_chunks.append(chunks[index])
    return relevant_chunks
        # print("\nRelevant chunk:")
        # print(chunks[index])
        # print("Similarity:", similarity_scores[0][index])
