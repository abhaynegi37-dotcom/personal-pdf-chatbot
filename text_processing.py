import nltk
from nltk.stem import PorterStemmer, WordNetLemmatizer

nltk.download("wordnet")

def preprocess_text(text):

    # Step 1: Lowercase conversion
    text = text.lower()

    # Step 2: Tokenization
    words = text.split()

    # Step 3: Stop-word removal
    stop_words = ["what","the", "are", "and","is","of"]

    filtered_words = []

    for word in words:
        if word not in stop_words:
            filtered_words.append(word)

    # Step 4: Stemming
    stemmer = PorterStemmer()

    stemmed_words = []

    for word in filtered_words:
        stemmed_words.append(stemmer.stem(word))

    # Step 5: Lemmatization
    lemmatizer = WordNetLemmatizer()

    lemmatized_words = []

    for word in filtered_words:
        lemmatized_words.append(lemmatizer.lemmatize(word))

    return filtered_words, stemmed_words, lemmatized_words