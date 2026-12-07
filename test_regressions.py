import asyncio
from copy import deepcopy
import unittest
from unittest.mock import AsyncMock, patch

import config
from benchmark import paired_results
from main import process_task


class RoutingTests(unittest.IsolatedAsyncioTestCase):
    async def test_long_prompt_reaches_heavy_model_intact(self):
        prompt = "x" * 2000 + " important ending"
        cloud = AsyncMock()
        cloud.chat.completions.create.return_value.choices = []
        cloud.chat.completions.create.return_value.usage = None
        with patch("main.run_local_triage", new_callable=AsyncMock) as triage:
            result = await process_task(
                {"id": "task", "prompt": prompt}, "routed", None, cloud, asyncio.Semaphore(1)
            )
        triage.assert_not_awaited()
        call = cloud.chat.completions.create.await_args.kwargs
        self.assertEqual(call["messages"], [{"role": "user", "content": prompt}])
        self.assertEqual(call["model"], config.HEAVY_CLOUD_MODEL)
        self.assertEqual(result["cloud_config"]["heavy_model"], config.HEAVY_CLOUD_MODEL)


class BenchmarkTests(unittest.TestCase):
    def test_cloud_comparison_checks_configuration_and_actual_model(self):
        row = {
            "id": "task",
            "prompt_sha256": "prompt",
            "routed_to": "Cloud (Tier 3)",
            "model": "heavy",
            "cloud_config": {
                "endpoint_sha256": "endpoint",
                "cheap_model": "cheap",
                "heavy_model": "heavy",
                "local_model": "local",
                "concurrency": 20,
            },
        }
        routed = [dict(deepcopy(row), mode="routed")]
        baseline = [dict(deepcopy(row), mode="cloud-only")]
        self.assertEqual(paired_results(routed, baseline), "cloud-only")
        baseline[0]["model"] = "cheap"
        with self.assertRaisesRegex(ValueError, "result model"):
            paired_results(routed, baseline)
        baseline[0]["model"] = "heavy"
        baseline[0]["cloud_config"]["concurrency"] = 1
        with self.assertRaisesRegex(ValueError, "identical"):
            paired_results(routed, baseline)


if __name__ == "__main__":
    unittest.main()
