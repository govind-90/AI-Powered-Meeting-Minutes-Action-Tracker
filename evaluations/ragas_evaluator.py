"""
Ragas evaluator for the AI Meeting Tracker application.
Evaluates RAG (Retrieval Augmented Generation) performance using Ragas framework.
"""

import asyncio
from typing import Dict, Any, List, Optional
import logging
from datetime import datetime

from ragas import evaluate
from ragas.metrics import (
    faithfulness,
    answer_relevancy,
    context_precision,
    context_recall,
)
from datasets import Dataset
import pandas as pd

from config.settings import get_settings
from services.llm_service import get_llm_service
from services.embedding_service import get_embedding_service


class RagasEvaluator:
    """Evaluates RAG performance using Ragas metrics."""

    def __init__(self):
        """Initialize Ragas evaluator."""
        self.settings = get_settings()
        self.logger = logging.getLogger(__name__)
        self.llm_service = get_llm_service()
        self.embedding_service = get_embedding_service()

        # Available metrics
        self.available_metrics = {
            "faithfulness": faithfulness,
            "answer_relevancy": answer_relevancy,
            "context_precision": context_precision,
            "context_recall": context_recall,
        }

    async def evaluate_meeting_summary(
        self,
        questions: List[str],
        answers: List[str],
        contexts: List[List[str]],
        ground_truths: Optional[List[str]] = None,
        metrics: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Evaluate meeting summary quality using Ragas metrics."""
        try:
            # Use default metrics if none specified
            if not metrics:
                metrics = self.settings.ragas_metrics

            # Validate inputs
            if not (len(questions) == len(answers) == len(contexts)):
                raise ValueError(
                    "Questions, answers, and contexts must have the same length"
                )

            if ground_truths and len(ground_truths) != len(questions):
                raise ValueError("Ground truths must have the same length as questions")

            # Prepare dataset
            dataset_dict = {
                "question": questions,
                "answer": answers,
                "contexts": contexts,
            }

            if ground_truths:
                dataset_dict["ground_truth"] = ground_truths

            dataset = Dataset.from_dict(dataset_dict)

            # Select metrics to evaluate
            selected_metrics = []
            for metric_name in metrics:
                if metric_name in self.available_metrics:
                    selected_metrics.append(self.available_metrics[metric_name])
                else:
                    self.logger.warning(f"Unknown metric: {metric_name}")

            if not selected_metrics:
                raise ValueError("No valid metrics specified")

            # Run evaluation
            self.logger.info(
                f"Starting Ragas evaluation with {len(selected_metrics)} metrics"
            )
            start_time = datetime.utcnow()

            result = evaluate(
                dataset=dataset,
                metrics=selected_metrics,
                llm=self._get_ragas_llm(),
                embeddings=self._get_ragas_embeddings(),
            )

            evaluation_time = (datetime.utcnow() - start_time).total_seconds()

            # Process results
            processed_results = self._process_ragas_results(result, evaluation_time)

            self.logger.info(
                f"Ragas evaluation completed in {evaluation_time:.2f} seconds"
            )
            return processed_results

        except Exception as e:
            self.logger.error(f"Ragas evaluation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }

    async def evaluate_action_extraction(
        self,
        meeting_transcripts: List[str],
        extracted_actions: List[List[Dict[str, Any]]],
        ground_truth_actions: List[List[Dict[str, Any]]],
    ) -> Dict[str, Any]:
        """Evaluate action item extraction quality."""
        try:
            evaluation_results = []

            for transcript, extracted, ground_truth in zip(
                meeting_transcripts, extracted_actions, ground_truth_actions
            ):
                # Convert to Q&A format for Ragas evaluation
                questions = ["What are the action items from this meeting?"]
                answers = [self._format_actions_as_text(extracted)]
                contexts = [[transcript]]
                ground_truths = [self._format_actions_as_text(ground_truth)]

                # Evaluate
                result = await self.evaluate_meeting_summary(
                    questions=questions,
                    answers=answers,
                    contexts=contexts,
                    ground_truths=ground_truths,
                    metrics=["faithfulness", "context_precision", "context_recall"],
                )

                evaluation_results.append(result)

            # Aggregate results
            aggregated_results = self._aggregate_evaluation_results(evaluation_results)

            return {
                "success": True,
                "action_extraction_evaluation": aggregated_results,
                "individual_results": evaluation_results,
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            self.logger.error(f"Action extraction evaluation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }

    async def evaluate_search_relevance(
        self,
        queries: List[str],
        retrieved_contexts: List[List[str]],
        expected_answers: List[str],
    ) -> Dict[str, Any]:
        """Evaluate search and retrieval relevance."""
        try:
            # Create synthetic answers for evaluation
            answers = []
            for i, contexts in enumerate(retrieved_contexts):
                # Use LLM to generate answer from contexts
                answer_response = await self.llm_service.generate_text(
                    prompt=f"Based on the following contexts, answer the question: {queries[i]}\n\nContexts:\n"
                    + "\n".join(contexts),
                    temperature=0.1,
                )

                if answer_response.get("success"):
                    answers.append(answer_response["content"])
                else:
                    answers.append("Unable to generate answer")

            # Evaluate using Ragas
            result = await self.evaluate_meeting_summary(
                questions=queries,
                answers=answers,
                contexts=retrieved_contexts,
                ground_truths=expected_answers,
                metrics=["answer_relevancy", "context_relevancy", "context_precision"],
            )

            return {
                "success": True,
                "search_evaluation": result,
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            self.logger.error(f"Search relevance evaluation failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }

    def _get_ragas_llm(self):
        """Get LLM instance for Ragas."""
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI

            return ChatGoogleGenerativeAI(
                model=self.settings.gemini_model,
                google_api_key=self.settings.google_api_key,
                temperature=0.1,
            )
        except Exception as e:
            self.logger.error(f"Failed to create Ragas LLM: {e}")
            raise

    def _get_ragas_embeddings(self):
        """Get embeddings instance for Ragas."""
        try:
            from langchain_google_genai import GoogleGenerativeAIEmbeddings

            return GoogleGenerativeAIEmbeddings(
                model=self.settings.gemini_embedding_model,
                google_api_key=self.settings.google_api_key,
            )
        except Exception as e:
            self.logger.error(f"Failed to create Ragas embeddings: {e}")
            raise

    def _process_ragas_results(self, result, evaluation_time: float) -> Dict[str, Any]:
        """Process Ragas evaluation results."""
        try:
            # Extract metrics from result
            metrics_dict = {}

            # Convert result to DataFrame for easier processing
            df = (
                result.to_pandas()
                if hasattr(result, "to_pandas")
                else pd.DataFrame(result)
            )

            # Calculate mean scores for each metric
            for column in df.columns:
                if column not in ["question", "answer", "contexts", "ground_truth"]:
                    if pd.api.types.is_numeric_dtype(df[column]):
                        metrics_dict[column] = {
                            "mean": float(df[column].mean()),
                            "std": float(df[column].std()),
                            "min": float(df[column].min()),
                            "max": float(df[column].max()),
                            "count": len(df[column]),
                        }

            # Overall assessment
            overall_score = (
                sum(
                    metrics_dict[metric]["mean"]
                    for metric in metrics_dict
                    if metrics_dict[metric]["mean"] is not None
                )
                / len(metrics_dict)
                if metrics_dict
                else 0
            )

            return {
                "success": True,
                "overall_score": overall_score,
                "metrics": metrics_dict,
                "evaluation_time": evaluation_time,
                "sample_count": len(df),
                "detailed_results": df.to_dict("records"),
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            self.logger.error(f"Failed to process Ragas results: {e}")
            return {"success": False, "error": str(e), "raw_result": str(result)}

    def _format_actions_as_text(self, actions: List[Dict[str, Any]]) -> str:
        """Format action items as text for evaluation."""
        if not actions:
            return "No action items found."

        formatted_actions = []
        for i, action in enumerate(actions, 1):
            action_text = f"{i}. {action.get('description', 'No description')}"

            if action.get("assigned_to"):
                action_text += f" (Assigned to: {action['assigned_to']})"

            if action.get("deadline"):
                action_text += f" (Due: {action['deadline']})"

            if action.get("priority"):
                action_text += f" (Priority: {action['priority']})"

            formatted_actions.append(action_text)

        return "\n".join(formatted_actions)

    def _aggregate_evaluation_results(
        self, results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Aggregate multiple evaluation results."""
        if not results:
            return {"success": False, "error": "No results to aggregate"}

        # Filter successful results
        successful_results = [r for r in results if r.get("success")]

        if not successful_results:
            return {"success": False, "error": "No successful evaluations"}

        # Aggregate metrics
        all_metrics = {}
        for result in successful_results:
            metrics = result.get("metrics", {})
            for metric_name, metric_data in metrics.items():
                if metric_name not in all_metrics:
                    all_metrics[metric_name] = []
                all_metrics[metric_name].append(metric_data["mean"])

        # Calculate aggregate statistics
        aggregated_metrics = {}
        for metric_name, values in all_metrics.items():
            aggregated_metrics[metric_name] = {
                "mean": sum(values) / len(values),
                "min": min(values),
                "max": max(values),
                "count": len(values),
            }

        overall_score = (
            sum(aggregated_metrics[metric]["mean"] for metric in aggregated_metrics)
            / len(aggregated_metrics)
            if aggregated_metrics
            else 0
        )

        return {
            "success": True,
            "overall_score": overall_score,
            "aggregated_metrics": aggregated_metrics,
            "evaluation_count": len(successful_results),
            "success_rate": len(successful_results) / len(results),
        }

    async def batch_evaluate(
        self, evaluation_requests: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Batch evaluate multiple requests."""
        results = []

        for request in evaluation_requests:
            eval_type = request.get("type")
            params = request.get("params", {})

            try:
                if eval_type == "meeting_summary":
                    result = await self.evaluate_meeting_summary(**params)
                elif eval_type == "action_extraction":
                    result = await self.evaluate_action_extraction(**params)
                elif eval_type == "search_relevance":
                    result = await self.evaluate_search_relevance(**params)
                else:
                    result = {
                        "success": False,
                        "error": f"Unknown evaluation type: {eval_type}",
                    }

                results.append(result)

            except Exception as e:
                self.logger.error(
                    f"Batch evaluation failed for request {eval_type}: {e}"
                )
                results.append(
                    {"success": False, "error": str(e), "request_type": eval_type}
                )

        return results

    def get_available_metrics(self) -> List[str]:
        """Get list of available Ragas metrics."""
        return list(self.available_metrics.keys())

    async def health_check(self) -> Dict[str, Any]:
        """Check evaluator health."""
        try:
            # Test with simple evaluation
            test_result = await self.evaluate_meeting_summary(
                questions=["What is the main topic?"],
                answers=["The main topic is testing."],
                contexts=[["This is a test context for evaluation."]],
                metrics=["faithfulness"],
            )

            is_healthy = test_result.get("success", False)

            return {
                "healthy": is_healthy,
                "available_metrics": self.get_available_metrics(),
                "llm_model": self.settings.gemini_model,
                "embedding_model": self.settings.gemini_embedding_model,
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            return {
                "healthy": False,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
            }


# Global Ragas evaluator instance
_ragas_evaluator = None


def get_ragas_evaluator() -> RagasEvaluator:
    """Get the global Ragas evaluator instance."""
    global _ragas_evaluator
    if _ragas_evaluator is None:
        _ragas_evaluator = RagasEvaluator()
    return _ragas_evaluator
