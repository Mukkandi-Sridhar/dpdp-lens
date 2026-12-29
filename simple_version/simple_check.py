"""DPDP-Lens in one small file: how we check the proof that an AI gives.

This is a short version for explaining the idea. The AI answers below are SAMPLES written by us.
The complete program, which asks a real AI, is in src/dpdp_lens.

Run: python3 simple_version/simple_check.py
"""
import re
from pathlib import Path

# Each question has search words, and words that a proof must contain.
QUESTIONS = {
    "Right to erase data": {"search": ["delete", "erase"], "proof": ["delete", "erase"]},
    "Security": {"search": ["security", "protect"], "proof": ["security", "protect"]},
    "Data Protection Board": {"search": ["board", "complaint"], "proof": ["board"]},
}

# Sample AI answers: (question, quote given as proof). Every one claims "present".
SAMPLE_ANSWERS = [
    ("Right to erase data", "We will delete it within 15 days."),               # true
    ("Right to erase data", "We will delete it within 7 days."),                # number changed
    ("Data Protection Board", "You may complain to the Data Protection Board."),  # invented
    ("Security", "We may share your information with delivery partners."),      # true, but wrong topic
]


def clean(text):
    """Small letters, no punctuation, single spaces, so that copies compare equal."""
    return " ".join(re.sub(r"[^\w\s]", " ", text.lower()).split())


def split_policy(text):
    """Cut the policy into paragraphs. An empty line separates two paragraphs."""
    return [p.strip() for p in text.split("\n\n") if p.strip()]


def search(paragraphs, words):
    """Return the paragraph that contains the most search words."""
    return max(paragraphs, key=lambda p: sum(clean(p).count(w) for w in words))


def check_proof(quote, paragraphs, proof_words):
    """Decide with plain code, not with AI, whether the proof is good."""
    if not any(clean(quote) in clean(p) for p in paragraphs):
        return "UNCLEAR", "the quote is not in the policy"
    if not any(word in clean(quote) for word in proof_words):
        return "UNCLEAR", "the sentence is real, but about another topic"
    return "PRESENT", "the quote is real and fits the question"


def main():
    policy = (Path(__file__).parent / "policy.txt").read_text(encoding="utf-8")
    paragraphs = split_policy(policy)                                        # step 1: split
    for question, quote in SAMPLE_ANSWERS:
        words = QUESTIONS[question]
        best = search(paragraphs, words["search"])                           # step 2: search
        verdict, reason = check_proof(quote, paragraphs, words["proof"])     # step 4: check the proof
        print(f"\nQuestion     : {question}")
        print(f"Search found : {best}")
        print(f"AI's proof   : {quote}   (sample)")                          # step 3: the AI answers
        print(f"Final answer : {verdict}, because {reason}")


if __name__ == "__main__":
    main()
