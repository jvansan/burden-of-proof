"""Render docs/architecture.png. Run: uv run --with diagrams python docs/architecture.py"""

from diagrams import Cluster, Diagram, Edge
from diagrams.aws.compute import Lambda
from diagrams.aws.database import Dynamodb
from diagrams.aws.management import Cloudwatch
from diagrams.aws.ml import Bedrock
from diagrams.onprem.network import Internet
from diagrams.onprem.client import User
from diagrams.programming.language import Python

attrs = {"pad": "0.4", "fontsize": "13", "splines": "spline"}

with Diagram("Burden of Proof", filename="docs/architecture", outformat="png", show=False, direction="LR",
             graph_attr=attrs):
    user = User("User")
    pubmed = Internet("PubMed\nE-utilities")

    with Cluster("AWS account (us-west-2)"):
        fn = Lambda("Function URL\n+ Lambda")
        cache = Dynamodb("Verdict cache\n(TTL 24 h)")
        logs = Cloudwatch("CloudWatch Logs")
        with Cluster("Strands Graph, in the Lambda process"):
            searcher = Python("Searcher\n(Haiku 4.5)")
            analyst = Python("Analyst\n(Sonnet 4.6)")
            skeptic = Python("Skeptic\n(Sonnet 4.6)")
        bedrock = Bedrock("Amazon Bedrock\n(Claude models)")
        guard = Bedrock("Bedrock Guardrails\n(block advice, mask PII)")

    user >> Edge(label="1  claim + settings") >> fn
    fn >> Edge(label="2  screen input") >> guard
    fn >> Edge(label="3  cache lookup") >> cache
    fn >> Edge(label="4") >> searcher
    searcher >> Edge(label="5  filtered search") >> pubmed
    searcher >> Edge(label="6") >> analyst
    analyst >> Edge(label="7  draft") >> skeptic
    skeptic >> Edge(label="8  reject (0-3 rewrites)", style="dashed", color="firebrick") >> analyst
    [searcher, analyst, skeptic] >> Edge(style="dotted") >> bedrock
    fn >> Edge(style="dotted") >> logs
