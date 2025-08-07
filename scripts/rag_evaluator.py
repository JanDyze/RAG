import json
import pandas as pd
from typing import List, Dict, Any, Optional
from ragas import evaluate
from ragas.metrics import (
    faithfulness,
    answer_relevancy,
    context_relevancy,
    context_recall,
    answer_correctness,
    answer_similarity
)
from datasets import Dataset
import numpy as np
from llama_index.core import VectorStoreIndex, Document
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.core.retrievers import VectorIndexRetriever
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore
import chromadb
import logging
from langfuse import Langfuse
import os
from config import config
from scripts.llamaindex_processor import EnhancedIMAIndexProcessor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EnhancedRAGEvaluator:
    def __init__(self):
        self.config = config
        self.processor = EnhancedIMAIndexProcessor()
        
        # Initialize Langfuse if credentials provided
        self.langfuse = None
        if self.config.langfuse_public_key and self.config.langfuse_secret_key:
            self.langfuse = Langfuse(
                public_key=self.config.langfuse_public_key,
                secret_key=self.config.langfuse_secret_key,
                host=self.config.langfuse_host
            )
            logger.info("Langfuse initialized successfully")
    
    def create_hebrew_evaluation_dataset(self) -> Dataset:
        """Create comprehensive Hebrew evaluation dataset for IMA knowledge base"""
        
        evaluation_questions = [
            {
                "question": "מהו שכר הבסיס של רופא מתמחה בשנת 2024?",
                "ground_truth": "שכר הבסיס של רופא מתמחה בשנת 2024 הוא 15,000 ש\"ח לחודש",
                "category": "salary",
                "difficulty": "easy"
            },
            {
                "question": "איך מתבצע תהליך ההתמחות ברפואה?",
                "ground_truth": "תהליך ההתמחות כולל 6 שנים של לימודים ועוד 5-6 שנים של התמחות בפועל",
                "category": "training",
                "difficulty": "medium"
            },
            {
                "question": "מה הם תנאי החופשה השנתית לרופאים?",
                "ground_truth": "רופאים זכאים ל-25 ימי חופשה שנתית בתשלום מלא",
                "category": "benefits",
                "difficulty": "easy"
            },
            {
                "question": "מהו שכר רופא מומחה עם 10 שנות ניסיון?",
                "ground_truth": "רופא מומחה עם 10 שנות ניסיון מרוויח בין 25,000-35,000 ש\"ח לחודש",
                "category": "salary",
                "difficulty": "medium"
            },
            {
                "question": "איך מתבצע תהליך הקבלה להתמחות?",
                "ground_truth": "תהליך הקבלה כולל בחינה ארצית, ראיון אישי והתאמה למחלקה",
                "category": "training",
                "difficulty": "hard"
            }
        ]
        
        # Extract components for dataset
        questions = [q["question"] for q in evaluation_questions]
        ground_truths = [q["ground_truth"] for q in evaluation_questions]
        categories = [q["category"] for q in evaluation_questions]
        difficulties = [q["difficulty"] for q in evaluation_questions]
        
        # Create dataset
        dataset_dict = {
            "question": questions,
            "ground_truth": ground_truths,
            "category": categories,
            "difficulty": difficulties,
            "contexts": [[] for _ in questions],  # Will be filled by retrieval
            "answer": [""] * len(questions)  # Will be filled by RAG system
        }
        
        return Dataset.from_dict(dataset_dict)
    
    def get_rag_answers(self, questions: List[str]) -> List[str]:
        """Get RAG answers for evaluation questions"""
        answers = []
        
        for question in questions:
            try:
                # Get RAG response
                results = self.processor.search(question, n_results=3)
                
                # Combine retrieved contexts
                contexts = [result['text'] for result in results]
                combined_context = " ".join(contexts)
                
                # For now, use the combined context as answer
                # In production, you'd use an LLM to generate answer from context
                answer = combined_context[:500] + "..." if len(combined_context) > 500 else combined_context
                answers.append(answer)
                
            except Exception as e:
                logger.error(f"Error getting RAG answer for question: {e}")
                answers.append("")
        
        return answers
    
    def evaluate_with_ragas(self, dataset: Dataset) -> Dict[str, float]:
        """Evaluate RAG system using RAGAS metrics"""
        
        logger.info("Running RAGAS evaluation...")
        
        # Run RAGAS evaluation with available metrics
        results = evaluate(
            dataset,
            metrics=[
                faithfulness,
                answer_relevancy,
                context_relevancy,
                context_recall,
                answer_correctness,
                answer_similarity
            ]
        )
        
        return results
    
    def evaluate_with_llm_judge(self, questions: List[str], 
                               rag_answers: List[str], 
                               ground_truths: List[str]) -> Dict[str, Any]:
        """Evaluate using LLM as judge (simulated for now)"""
        
        logger.info("Running LLM judge evaluation...")
        
        # Simulate LLM judge scores (in production, use actual LLM API)
        scores = []
        for i, (question, rag_answer, ground_truth) in enumerate(zip(questions, rag_answers, ground_truths)):
            # Simple similarity-based scoring
            similarity = self._calculate_similarity(rag_answer, ground_truth)
            relevance = self._calculate_similarity(rag_answer, question)
            
            score = {
                'question_id': i,
                'similarity_score': similarity,
                'relevance_score': relevance,
                'overall_score': (similarity + relevance) / 2
            }
            scores.append(score)
        
        # Calculate aggregate scores
        avg_similarity = np.mean([s['similarity_score'] for s in scores])
        avg_relevance = np.mean([s['relevance_score'] for s in scores])
        avg_overall = np.mean([s['overall_score'] for s in scores])
        
        return {
            'individual_scores': scores,
            'aggregate_scores': {
                'avg_similarity': avg_similarity,
                'avg_relevance': avg_relevance,
                'avg_overall': avg_overall
            }
        }
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate simple text similarity"""
        if not text1 or not text2:
            return 0.0
        
        # Simple word overlap similarity
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union) if union else 0.0
    
    def log_to_langfuse(self, trace_name: str, evaluation_results: Dict[str, Any]):
        """Log evaluation results to Langfuse"""
        if not self.langfuse:
            logger.warning("Langfuse not configured, skipping logging")
            return
        
        try:
            # Create trace
            trace = self.langfuse.trace(
                name=trace_name,
                metadata={
                    "evaluation_type": "rag_evaluation",
                    "dataset_size": len(evaluation_results.get('questions', [])),
                    "metrics_used": list(evaluation_results.get('ragas_results', {}).keys())
                }
            )
            
            # Log RAGAS results
            if 'ragas_results' in evaluation_results:
                trace.span(
                    name="ragas_evaluation",
                    input=evaluation_results['ragas_results'],
                    metadata={"evaluation_type": "ragas"}
                )
            
            # Log LLM judge results
            if 'llm_judge_results' in evaluation_results:
                trace.span(
                    name="llm_judge_evaluation",
                    input=evaluation_results['llm_judge_results'],
                    metadata={"evaluation_type": "llm_judge"}
                )
            
            # Log overall metrics
            trace.update(
                metadata={
                    "overall_score": evaluation_results.get('overall_score', 0.0),
                    "evaluation_timestamp": pd.Timestamp.now().isoformat()
                }
            )
            
            logger.info(f"Evaluation results logged to Langfuse trace: {trace_name}")
            
        except Exception as e:
            logger.error(f"Error logging to Langfuse: {e}")
    
    def create_evaluation_report(self, evaluation_results: Dict[str, Any]) -> Dict[str, Any]:
        """Create comprehensive evaluation report"""
        
        report = {
            "evaluation_metadata": {
                "timestamp": pd.Timestamp.now().isoformat(),
                "dataset_size": len(evaluation_results.get('questions', [])),
                "evaluation_methods": ["ragas", "llm_judge"],
                "language": "hebrew"
            },
            "ragas_results": evaluation_results.get('ragas_results', {}),
            "llm_judge_results": evaluation_results.get('llm_judge_results', {}),
            "overall_metrics": {
                "avg_ragas_score": np.mean(list(evaluation_results.get('ragas_results', {}).values())),
                "avg_llm_judge_score": evaluation_results.get('llm_judge_results', {}).get('aggregate_scores', {}).get('avg_overall', 0.0)
            },
            "recommendations": self._generate_recommendations(evaluation_results)
        }
        
        return report
    
    def _generate_recommendations(self, results: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on evaluation results"""
        recommendations = []
        
        ragas_results = results.get('ragas_results', {})
        llm_results = results.get('llm_judge_results', {})
        
        # Analyze RAGAS scores
        if ragas_results:
            if ragas_results.get('faithfulness', 0) < 0.7:
                recommendations.append("Improve answer faithfulness by enhancing context retrieval")
            
            if ragas_results.get('context_relevancy', 0) < 0.7:
                recommendations.append("Enhance context relevancy by improving embedding model or chunking strategy")
            
            if ragas_results.get('answer_relevancy', 0) < 0.7:
                recommendations.append("Improve answer generation quality with better LLM prompts")
        
        # Analyze LLM judge scores
        if llm_results:
            avg_score = llm_results.get('aggregate_scores', {}).get('avg_overall', 0)
            if avg_score < 0.6:
                recommendations.append("Overall system performance needs improvement - consider model fine-tuning")
        
        if not recommendations:
            recommendations.append("System performance is satisfactory - continue monitoring")
        
        return recommendations
    
    def save_evaluation_report(self, report: Dict[str, Any]):
        """Save evaluation report to file"""
        with open(self.config.evaluation_report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Evaluation report saved to {self.config.evaluation_report_file}")
    
    def run_comprehensive_evaluation(self) -> Dict[str, Any]:
        """Run comprehensive RAG evaluation"""
        
        logger.info("Starting comprehensive RAG evaluation...")
        
        # Create evaluation dataset
        dataset = self.create_hebrew_evaluation_dataset()
        
        # Get RAG answers
        questions = dataset['question']
        rag_answers = self.get_rag_answers(questions)
        
        # Update dataset with answers
        dataset = dataset.add_column("answer", rag_answers)
        
        # Run RAGAS evaluation
        ragas_results = self.evaluate_with_ragas(dataset)
        
        # Run LLM judge evaluation
        llm_judge_results = self.evaluate_with_llm_judge(questions, rag_answers, dataset['ground_truth'])
        
        # Create comprehensive results
        evaluation_results = {
            'questions': questions,
            'rag_answers': rag_answers,
            'ground_truths': dataset['ground_truth'],
            'ragas_results': ragas_results,
            'llm_judge_results': llm_judge_results,
            'overall_score': (np.mean(list(ragas_results.values())) + 
                            llm_judge_results['aggregate_scores']['avg_overall']) / 2
        }
        
        # Create and save report
        report = self.create_evaluation_report(evaluation_results)
        self.save_evaluation_report(report)
        
        # Log to Langfuse
        self.log_to_langfuse("ima_rag_evaluation", evaluation_results)
        
        return evaluation_results

def main():
    evaluator = EnhancedRAGEvaluator()
    
    print("=== ENHANCED RAG EVALUATION SYSTEM ===")
    
    # Run comprehensive evaluation
    results = evaluator.run_comprehensive_evaluation()
    
    # Print results
    print("\n=== EVALUATION RESULTS ===")
    
    print("\nRAGAS Metrics:")
    for metric, score in results['ragas_results'].items():
        print(f"  {metric}: {score:.4f}")
    
    print("\nLLM Judge Metrics:")
    for metric, score in results['llm_judge_results']['aggregate_scores'].items():
        print(f"  {metric}: {score:.4f}")
    
    print(f"\nOverall Score: {results['overall_score']:.4f}")
    
    print("\nRecommendations:")
    report = evaluator.create_evaluation_report(results)
    for rec in report['recommendations']:
        print(f"  - {rec}")

if __name__ == "__main__":
    main()
