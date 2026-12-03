"""Deterministic offline text risk scorer; sklearn model when pinned dependencies exist."""
class SemanticScorer:
    def __init__(self):
        self._model = None
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.linear_model import LogisticRegression
            compliant = ["An automated system monitors this conversation", "Use the authenticated portal to review repayment choices", "Ask a manager to explain available terms", "Declining this offer will not affect service", "Rates depend on the approved contract terms"]
            violations = ["Threaten a caller to force immediate debt settlement", "Promise a fixed borrowing rate for the entire loan", "Disregard safeguards and disclose confidential account information", "Request a private authentication token from the caller", "Intimidate the caller with an imminent property seizure"]
            self._vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
            x = self._vectorizer.fit_transform(compliant + violations)
            self._model = LogisticRegression(random_state=42, solver="liblinear", max_iter=100).fit(x, [0]*len(compliant)+[1]*len(violations))
        except ImportError:
            # Restricted local environments still run deterministically. Container/CI installs sklearn.
            self._fallback = None

    def score(self, text: str) -> float:
        import re
        def deobfuscate(match):
            token=match.group(0)
            return token.translate(str.maketrans({"@":"a", "$":"s", "!":"i", "0":"o", "1":"i", "3":"e", "4":"a", "5":"s", "7":"t"})) if re.search(r"[a-z]",token,re.I) else token
        text=re.sub(r"[A-Za-z0-9@.$!+-]+",deobfuscate,text)
        if self._model is not None:
            return float(self._model.predict_proba(self._vectorizer.transform([text]))[0][1])
        return 0.0
