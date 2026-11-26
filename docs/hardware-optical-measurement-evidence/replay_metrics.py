"""Replay the original DEV evaluator after verify.py checks the archive hashes."""

import csv
import gzip
import json
import runpy


class ReplayMetrics:
    def __init__(self, directory):
        self.directory = directory
        manifest = json.loads((directory / "manifest.json").read_bytes())
        files = manifest["files"]
        for name, source in (("queries.csv", "data/eval/queries.csv"),
                             ("historical_metrics.py", "src/search/metrics.py")):
            if files[name]["sha256"] != manifest["runtime_inputs"][source]:
                raise ValueError(f"archived {name} differs from the original runtime input")

        with (directory / "queries.csv").open(encoding="utf-8", newline="") as stream:
            self.rows = [row for row in csv.DictReader(stream) if row["split"] == "dev"]
        if len(self.rows) != manifest["rows"]:
            raise ValueError("unexpected DEV population")
        with gzip.open(directory / "category-evidence.json.gz", "rt", encoding="utf-8") as stream:
            self.categories = json.load(stream)
        if len(self.categories) != manifest["source_catalogue_count"]:
            raise ValueError("catalogue category evidence is incomplete")
        self.before, self.after = {}, {}

    def add(self, query_id, before, after):
        row = self.rows[len(self.before)]
        if (query_id != row["query_id"]
                or before["query"] != row["query"] or after["query"] != row["query"]):
            raise ValueError(f"DEV order or query text differs at {query_id}")
        fields = ("product_key", "relevant", "category_ids", "category_path")
        for rankings, response in ((self.before, before), (self.after, after)):
            rankings[query_id] = {
                "understanding": {"intent": response["understanding"]["intent"]},
                "results": [
                    {k: card[k] for k in fields if k in card}
                    for card in response["results"]
                ],
            }

    def verify(self, recorded_metrics):
        if len(self.before) != len(self.rows):
            raise ValueError("missing DEV observations")
        evaluate = runpy.run_path(str(self.directory / "historical_metrics.py"))["evaluate"]
        for arm, rankings in (("before", self.before), ("after", self.after)):
            observed = evaluate(self.rows, rankings, products=self.categories)["aggregate"]
            if observed != recorded_metrics[arm]:
                raise ValueError(f"{arm} official aggregate differs from the original")
