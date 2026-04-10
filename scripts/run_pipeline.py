"""一键运行周报生成流水线。运行：python scripts/run_pipeline.py"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.orchestrator.pipeline import WeeklyReportPipeline

RSS_URLS = [
    "https://www.ruanyifeng.com/blog/atom.xml",
    "https://www.v2ex.com/index.xml",
]

if __name__ == "__main__":
    pipeline = WeeklyReportPipeline(RSS_URLS)
    report_path = pipeline.run()
    print(f"\n周报已生成: {report_path}")
