
from profanity_check import predict_prob


def sanitize_text(content):
    words = content.split(' ')
    profanity_probs = predict_prob(words)

    bad_words_count = False

    cleaned_words = []
    for word, prob in zip(words, profanity_probs):
        if prob > 0.5:
            cleaned_words.append('***')
            bad_words_count += 1
        else:
            cleaned_words.append(word)

    cleaned_content = ' '.join(cleaned_words)

    return cleaned_content, bad_words_count


