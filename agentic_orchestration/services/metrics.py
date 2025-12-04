from collections import defaultdict
import time
from typing import Dict, Any
from pydantic import BaseModel

class AgentMetrics(BaseModel):
    request_count: int = 0
    error_count: int = 0
    total_latency: float = 0.0
    total_confidence: float = 0.0
    average_latency: float = 0.0
    average_confidence: float = 0.0

class MetricsService:
    def __init__(self):
        self._metrics: Dict[str, AgentMetrics] = defaultdict(AgentMetrics)
        self._start_times: Dict[str, float] = {}

    def start_request(self, request_id: str):
        self._start_times[request_id] = time.time()

    def record_metric(self, agent_name: str, request_id: str, success: bool, confidence: float = 1.0):
        start_time = self._start_times.pop(request_id, None)
        latency = 0.0
        if start_time:
            latency = time.time() - start_time

        metric = self._metrics[agent_name]
        metric.request_count += 1
        if not success:
            metric.error_count += 1
        
        metric.total_latency += latency
        metric.total_confidence += confidence

        if metric.request_count > 0:
            metric.average_latency = metric.total_latency / metric.request_count
            metric.average_confidence = metric.total_confidence / metric.request_count

    def get_metrics(self) -> Dict[str, Dict[str, Any]]:
        return {
            name: metric.model_dump()
            for name, metric in self._metrics.items()
        }

metrics_service = MetricsService()
