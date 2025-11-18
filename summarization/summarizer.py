import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from sentence_transformers import SentenceTransformer


class Summarizer:
    
    def __init__(self):
        """Initialize summarizer with optimization."""
        if torch.backends.mps.is_available():
            self.device = torch.device("mps")
        else:
            self.device = torch.device("cpu")
        
        # Load DistilBART for summarization
        model_name = "sshleifer/distilbart-cnn-12-6"
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
        self.model = self.model.to(self.device)
        self.model.eval()
        
        print(f"   Loaded {model_name}")
        
        self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        print("   All models loaded\n")
    
    def extractive_summary(self, text, num_sentences=3):
        """
        Fast extractive summarization (first N sentences).
        Used for lower-priority stories.
        """
        if not text:
            return ""
        
        # Simple sentence splitting
        sentences = text.replace('! ', '!|').replace('? ', '?|').replace('. ', '.|').split('|')
        sentences = [s.strip() for s in sentences if len(s.strip()) > 20]
        
        # Return first N sentences
        summary_sentences = sentences[:num_sentences]
        return ' '.join(summary_sentences)
    
    def distilbart_summary(self, text, max_length=130, min_length=30):
        """
        DistilBART abstractive summarization with acceleration.
        Used for high-priority stories.
        """
        if not text:
            return ""
        
        # Truncate to model's max input length
        inputs = self.tokenizer(
            text,
            max_length=1024,
            truncation=True,
            return_tensors="pt"
        )
        
        # Move to device
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        # Generate summary
        with torch.no_grad():
            summary_ids = self.model.generate(
                inputs["input_ids"],
                max_length=max_length,
                min_length=min_length,
                num_beams=4,
                length_penalty=2.0,
                early_stopping=True
            )
        
        # Decode
        summary = self.tokenizer.decode(summary_ids[0], skip_special_tokens=True)
        return summary
    
    def batch_summarize(self, texts, batch_size=4, max_length=130, min_length=30):
        """Batch summarization for efficiency."""
        summaries = []
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            
            # Tokenize batch
            inputs = self.tokenizer(
                batch,
                max_length=1024,
                truncation=True,
                padding=True,
                return_tensors="pt"
            )
            
            # Move to device
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # Generate summaries
            with torch.no_grad():
                summary_ids = self.model.generate(
                    inputs["input_ids"],
                    max_length=max_length,
                    min_length=min_length,
                    num_beams=4,
                    length_penalty=2.0,
                    early_stopping=True
                )
            
            # Decode batch
            batch_summaries = [
                self.tokenizer.decode(ids, skip_special_tokens=True)
                for ids in summary_ids
            ]
            summaries.extend(batch_summaries)
        
        return summaries
    
    def summarize_article(self, article, importance_rank):
        """
        Summarize an article based on importance rank.
        
        Tiers:
        - Rank 1-10: DistilBART (highest quality)
        - Rank 11-30: Extractive (3 sentences)
        - Rank 31+: Description or brief extract
        """
        # Get text content
        full_text = article.get('full_text', '')
        description = article.get('description', '')
        text = full_text if full_text and len(full_text) > 200 else description
        
        if not text:
            return "No summary available.", "none"
        
        # Tier 1: Top 10 stories - Use DistilBART (highest quality)
        if importance_rank <= 10:
            summary = self.distilbart_summary(text)
            method = "distilbart"
        
        # Tier 2: Top 11-30 stories - Use extractive (fast, good enough)
        elif importance_rank <= 30:
            summary = self.extractive_summary(text, num_sentences=3)
            method = "extractive"
        
        # Tier 3: Lower priority - Use description or quick extract
        else:
            if description and len(description) > 50:
                summary = description
                method = "description"
            else:
                summary = self.extractive_summary(text, num_sentences=2)
                method = "extractive_brief"
        
        return summary, method