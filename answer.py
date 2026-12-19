
import re
from text_processing import preprocess_text

def generate_answer(relevant_chunks, query):

    # Preprocess the question
    filtered, stemmed, lemmatized = preprocess_text(query)
    query_words = set(lemmatized)

    sentences = []

    for chunk in relevant_chunks:
        # PDF extraction often places bullets directly before sentence text.
        chunk = re.sub(r"\s*[\u2022\u25aa\u25e6]\s*", " ", chunk)
        parts = re.split(r'(?<=[.!?])\s+', chunk)

        for sentence in parts:
            sentence = sentence.strip()
            sentence = re.sub(r"^(?:\d+(?:\.\d+)*[.)]?\s+)+", "", sentence)
            if len(sentence.split()) >= 5:
                sentences.append(sentence)

    scored_sentences = []
    query_terms = {word for word in query_words if len(word) > 2}

    for sentence in sentences:

        filtered, stemmed, lemmatized = preprocess_text(sentence)
        sentence_words = lemmatized
        sentence_word_set = set(sentence_words)

        # Ignore code and table-like fragments; they rarely form useful answers.
        if any(marker in sentence.lower() for marker in ("#include", "printf(", "int main(", "{", "}", "declared in", "lifetime", "memory", "accessed by")):
            continue

        overlap = query_terms.intersection(sentence_word_set)
        score = len(overlap)

        # Prefer explicit definitions over broad matches such as "tokens are classified".
        lower_sentence = sentence.lower()
        if any(phrase in lower_sentence for phrase in (
            " is a ", " is an ", " are a ", " are an ", " are the ",
            " refers to ", " means ", " is called ", " are called ",
            " is known as ", " are known as ", " is defined as ",
        )):
            score += 2
        if "classified into" in lower_sentence or "categories" in lower_sentence:
            score -= 1
        score -= max(0, len(sentence.split()) - 35) / 35

        if score > 0:
            scored_sentences.append((score, sentence))

    scored_sentences.sort(key=lambda x: x[0], reverse=True)

    if not scored_sentences:
        return "No relevant answer found in the retrieved text."

    answer = []

    for score, sentence in scored_sentences[:1]:
        answer.append(sentence)

    return re.sub(r"\s+", " ", " ".join(answer)).strip()
