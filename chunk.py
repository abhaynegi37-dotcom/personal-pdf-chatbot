import re


def create_chunk(text,chunk_size=100):
    chunks=[]
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    current_sentences = []
    current_word_count = 0

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        sentence_word_count = len(sentence.split())
        if current_sentences and current_word_count + sentence_word_count > chunk_size:
            chunks.append(" ".join(current_sentences))
            current_sentences = []
            current_word_count = 0

        # Keep each sentence whole, even if it exceeds chunk_size.
        current_sentences.append(sentence)
        current_word_count += sentence_word_count

    if current_sentences:
        chunks.append(" ".join(current_sentences))

    return chunks
