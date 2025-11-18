import torch
from sentence_transformers import SentenceTransformer
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM


class Models:
    """Load ML models on demand, reuse across scripts."""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if Models._initialized:
            return
        
        # Detect device
        if torch.backends.mps.is_available():
            self.device = torch.device("mps")
        else:
            self.device = torch.device("cpu")
        
        self._sentence_model = None
        self._summarizer_model = None
        self._summarizer_tokenizer = None
        self._spacy_nlp = None
        
        Models._initialized = True
    
    @property
    def sentence_transformer(self):
        """SentenceTransformer for embeddings."""
        if self._sentence_model is None:
            print("   Loading SentenceTransformer...")
            self._sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
        return self._sentence_model
    
    @property
    def spacy(self):
        """spaCy model for NER."""
        if self._spacy_nlp is None:
            print("   Loading spaCy...")
            import spacy
            self._spacy_nlp = spacy.load("en_core_web_md")
        return self._spacy_nlp
    
    @property
    def summarizer(self):
        """DistilBART for summarization."""
        if self._summarizer_model is None:
            print("   Loading DistilBART...")
            model_name = "sshleifer/distilbart-cnn-12-6"
            self._summarizer_tokenizer = AutoTokenizer.from_pretrained(model_name)
            self._summarizer_model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
            self._summarizer_model = self._summarizer_model.to(self.device)
            self._summarizer_model.eval()
        return self._summarizer_model, self._summarizer_tokenizer
    
    def encode(self, texts):
        """Generate embeddings."""
        return self.sentence_transformer.encode(texts)
    
    def summarize(self, text, max_length=130, min_length=30):
        """Generate summary."""
        if not text:
            return ""
        
        model, tokenizer = self.summarizer
        
        inputs = tokenizer(text, max_length=1024, truncation=True, return_tensors="pt")
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        with torch.no_grad():
            summary_ids = model.generate(
                inputs["input_ids"],
                max_length=max_length,
                min_length=min_length,
                num_beams=4,
                length_penalty=2.0,
                early_stopping=True
            )
        
        return tokenizer.decode(summary_ids[0], skip_special_tokens=True)


# Global instance
models = Models()