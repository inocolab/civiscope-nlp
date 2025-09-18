import os

from aws_lambda_powertools import Logger
from sklearn.cluster import KMeans
from sklearn.metrics.pairwise import cosine_distances
from collections import defaultdict
import numpy as np

from mistralai import Mistral

from libs.decorators.time_it_decorator import time_it

logger = Logger(level="INFO")


class CommentClusteringService:
    EMBEDDING_MODEL = "mistral-embed"
    CHUNK_SIZE = 100
    COMMENTS_PER_CLUSTER = 50
    MIN_CLUSTERS = 2
    MAX_CLUSTERS = 50

    def __init__(self, mistral_client: Mistral | None = None):
        if mistral_client is None:
            mistral_client = Mistral(api_key=os.getenv("MISTRAL_API_KEY"))
        self.mistral_client = mistral_client

    @time_it
    def cluster_and_select(self, comment_list: list[str]) -> list[list[str]]:
        if not comment_list:
            return []

        embeddings = self.embed_comments(comment_list)
        n_clusters = self.choose_k(len(comment_list))

        kmeans = KMeans(n_clusters=n_clusters, random_state=42)
        labels = kmeans.fit_predict(embeddings)
        centroids = kmeans.cluster_centers_

        cluster_map = defaultdict(list)
        for i, label in enumerate(labels):
            cluster_map[label].append((np.array(embeddings[i]), comment_list[i]))

        final_clusters = []

        for label, items in cluster_map.items():
            if len(items) <= self.COMMENTS_PER_CLUSTER:
                final_clusters.append([comment for _, comment in items])
                continue

            embeddings_cluster = [e for e, _ in items]
            comments_cluster = [c for _, c in items]
            center = centroids[label]

            distances = cosine_distances(embeddings_cluster, [center]).flatten()
            top_indices = np.argsort(distances)[: self.COMMENTS_PER_CLUSTER]
            top_comments = [comments_cluster[i] for i in top_indices]

            final_clusters.append(top_comments)

        return final_clusters

    def run_analysis(self, datas: list[str], idx: int) -> list[list[float]]:
        response = self.mistral_client.embeddings.create(
            model=self.EMBEDDING_MODEL, inputs=datas
        )
        return [item.embedding for item in response.data]

    def embed_comments(self, comment_list: list[str]) -> list[list[float]]:
        chunks = [
            comment_list[i : i + self.CHUNK_SIZE]
            for i in range(0, len(comment_list), self.CHUNK_SIZE)
        ]
        embeddings = [
            emb
            for idx, comments_chunk in enumerate(chunks)
            for emb in self.run_analysis(comments_chunk, idx)
        ]
        if len(embeddings) != len(comment_list):
            raise ValueError(
                "Le nombre d'embeddings ne correspond pas au nombre de commentaires."
            )
        return embeddings

    def choose_k(self, n_comments: int) -> int:
        """
        Choisit un nombre de clusters K en fonction du nombre total de commentaires.
        """
        if n_comments < self.MIN_CLUSTERS:
            return self.MIN_CLUSTERS
        return max(self.MIN_CLUSTERS, min(self.MAX_CLUSTERS, int(n_comments**0.5)))
