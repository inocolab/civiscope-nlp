import asyncio
import csv
import json
import time
from io import StringIO

import matplotlib.pyplot as plt

import pandas as pd
from sklearn.metrics.pairwise import cosine_distances

from libs.analysis.toxic_message_detector import ToxicMessageDetector
from mistralai import Mistral
from sentence_transformers import SentenceTransformer
from sklearn.cluster import KMeans
from collections import defaultdict
import numpy as np


def qualitative_analysis():

    # === Étape 1 : Jeu de données fictif ===
    with open(
        "forum_csv_article3129_iso-8859-1_2025-02-10.csv", "r", encoding="cp1252"
    ) as f:
        content = f.read()

    string_buffer = StringIO(content)

    dict_reader = csv.DictReader(
        string_buffer, delimiter=",", quotechar='"', skipinitialspace=True
    )

    for row in dict_reader:
        print(row)

    df = pd.read_csv(
        "forum_csv_article3129_iso-8859-1_2025-02-10.csv",
        sep=",",  # séparateur correct
        encoding="cp1252",
    )

    # Colonne 6 = titre (index 5), colonne 7 = texte (index 6)
    titles = df.iloc[:, 5].fillna("").astype(str).tolist()
    texts = df.iloc[:, 6].fillna("").astype(str).tolist()

    # Filtrer les lignes où les deux champs sont vides
    combined_texts = [
        f"{t}. {x}" for t, x in zip(titles, texts) if t.strip() or x.strip()
    ]
    print(f"📄 {len(combined_texts)} commentaires valides chargés.")

    # === Étape 2 : Embedding des commentaires ===

    print("Embedding des commentaires...")
    model = SentenceTransformer("all-MiniLM-L6-v2")
    embeddings = model.encode(combined_texts, show_progress_bar=True)

    # === Étape 3 : Clustering ===

    n_clusters = 50  # petit dataset, peu de clusters
    print(f"Clustering en {n_clusters} groupes...")
    kmeans = KMeans(n_clusters=n_clusters, random_state=42)
    clusters = kmeans.fit_predict(embeddings)

    # === Étape 4 : Regroupement par cluster ===

    clustered_comments = defaultdict(list)
    for idx, cluster_id in enumerate(clusters):
        clustered_comments[cluster_id].append((combined_texts[idx], embeddings[idx]))

    # === Étape 5 : Extraction des commentaires les plus représentatifs ===

    representants = {}

    for cluster_id, cluster_data in clustered_comments.items():
        comment_texts, cluster_embeds = zip(*cluster_data)
        cluster_embeds = np.array(cluster_embeds)
        centroid = cluster_embeds.mean(axis=0)

        distances = np.linalg.norm(cluster_embeds - centroid, axis=1)
        sorted_indices = np.argsort(distances)

        top_comments = [comment_texts[i] for i in sorted_indices[:5]]
        representants[cluster_id] = top_comments

    # === Affichage des résultats ===

    print("\n=== Synthèse des clusters ===")
    for cluster_id, top_comments in representants.items():
        print(f"\n🧩 Cluster {cluster_id} - Extraits représentatifs :")
        for comment in top_comments:
            print(f" - {comment}")


def quantitative_analysis():

    df = pd.read_csv(
        "forum_csv_article3129_iso-8859-1_2025-02-10.csv",
        sep=",",  # séparateur correct
        encoding="cp1252",
    )

    # Colonne 6 = titre (index 5), colonne 7 = texte (index 6)
    titles = df.iloc[:, 5].fillna("").astype(str).tolist()
    texts = df.iloc[:, 6].fillna("").astype(str).tolist()

    # Filtrer les lignes où les deux champs sont vides
    combined_texts = [
        f"{t}. {x}" for t, x in zip(titles, texts) if t.strip() or x.strip()
    ]
    print(f"📄 {len(combined_texts)} commentaires valides chargés.")
    model = SentenceTransformer("all-MiniLM-L6-v2")
    embeddings = model.encode(combined_texts, show_progress_bar=True)

    # 3. Clustering
    kmeans = KMeans(n_clusters=2, random_state=42)
    cluster_labels = kmeans.fit_predict(embeddings)

    # 4. Construction du DataFrame
    df = pd.DataFrame({"commentaire": combined_texts, "cluster": cluster_labels})

    # 5. Affiche quelques exemples par cluster pour t'aider à étiqueter
    for cluster_id in sorted(df["cluster"].unique()):
        print(f"\n🧠 Cluster {cluster_id} - Aperçu des commentaires :")
        print(
            df[df["cluster"] == cluster_id]["commentaire"]
            .head(3)
            .to_string(index=False)
        )

    # 6. Remapper les clusters (à toi de choisir en fonction du contenu affiché)
    # 👇 Suppose ici que cluster 0 = favorable, cluster 1 = défavorable (ajuste selon les résultats)
    cluster_to_label = {0: "favorable", 1: "défavorable"}
    df["classe"] = df["cluster"].map(cluster_to_label)

    # 7. Résumé quantitatif
    count_by_class = df["classe"].value_counts()
    percent_by_class = df["classe"].value_counts(normalize=True) * 100

    print("\n📊 Résumé :")
    print(count_by_class)
    print("\n📈 Pourcentages :")
    print(percent_by_class.round(1))


def quantitative_analysis_2():

    mistral_client = Mistral(api_key="X9TucukExAdEy9ecp3uY80HyKo8yUKjW")

    df = pd.read_csv(
        "forum_csv_article3129_iso-8859-1_2025-02-10.csv",
        sep=",",  # séparateur correct
        encoding="cp1252",
    )

    # Colonne 6 = titre (index 5), colonne 7 = texte (index 6)
    titles = df.iloc[:, 5].fillna("").astype(str).tolist()
    texts = df.iloc[:, 6].fillna("").astype(str).tolist()

    # Filtrer les lignes où les deux champs sont vides
    combined_texts = [
        f"{t}. {x}" for t, x in zip(titles, texts) if t.strip() or x.strip()
    ]

    batch_size = 50  # taille du batch (tu peux ajuster selon quota API)
    comment_batches = [
        combined_texts[i : i + batch_size]
        for i in range(0, len(combined_texts), batch_size)
    ]

    # 3. Config API (à adapter à ton provider)

    model = "mistral-small-latest"  # ou autre modèle instruct

    def build_prompt(batch):
        prompt = """Classifie ce commentaire relatif à un article de loi commeClassifie chaque commentaire, attribue une étiquette parmi:
        - favorable: si le commentaire soutient ou approuve l'article de loi.
        - défavorable: s'il exprime un désaccord ou une opposition.
        - non retenu: s’il est hors sujet, vide, insultant ou sans contenu utile.

        Réponds UNIQUEMENT au format suivant (pas d'explications):
        [1] favorable
        [2] défavorable
        [3] non retenu"""
        prompt += "\n\nCommentaires :\n"
        for i, comment in enumerate(batch):
            prompt += f"[{i + 1}] {comment.strip()}\n"
        return prompt

    def classify_comments(batch):
        prompt = build_prompt(batch)
        response = mistral_client.chat.complete(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "Tu es un assistant chargé de classer des commentaires issus d'une consultation publique.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0,
            max_tokens=512,
        )
        reply = response.choices[0].message.content

        # Extraire les réponses
        results = []
        for line in reply.splitlines():
            if line.strip().startswith("["):
                try:
                    idx, label = line.strip().split("]", 1)
                    results.append(label.strip().lower())
                except:
                    results.append("erreur")
        return results

    # 4. Traiter tous les commentaires
    labels = []
    start = time.time()
    for idx, batch in enumerate(comment_batches):
        print(f"Batch {idx + 1}/{len(comment_batches)}")
        batch_labels = classify_comments(batch)
        labels.extend(batch_labels)
        # time.sleep(0.6)

    print(f"{time.time() - start} seconds")

    # 5. Résumé final
    df_labeled = pd.DataFrame(
        {"commentaire": combined_texts[: len(labels)], "classe": labels}
    )
    df_labeled.to_csv("data_output2.csv", index=False)

    print("📊 Résumé quantitatif :")
    summary = df_labeled["classe"].value_counts()
    percent = df_labeled["classe"].value_counts(normalize=True) * 100
    print(summary)
    print("\nPourcentages :")
    print(percent.round(1))


def run_analysis(mistral_client: Mistral, data: list[str], model: str, idx: int):
    print(f"run analysis idx {idx}")
    response = mistral_client.embeddings.create(model=model, inputs=data)
    return [item.embedding for item in response.data]


def cluster_and_select_top_comments(
    comments: list[str],
    mistral_client,
    embedding_model: str = "mistral-embed",
    chunk_size: int = 100,
    comments_per_cluster: int = 50,
    max_clusters: int = 50,
) -> list[list[str]]:
    """
    Clusterise les commentaires et sélectionne les plus proches du centroïde par cluster.

    Args:
        comments (list[str]): Liste des commentaires à regrouper.
        mistral_client: Client pour appeler l’API d’embedding (Mistral).
        embedding_model (str): Nom du modèle de Mistral pour l’embedding.
        chunk_size (int): Nombre de commentaires par appel batch à l’API.
        comments_per_cluster (int): Nombre max de commentaires par cluster à conserver.
        max_clusters (int): Nombre max de clusters (K dans KMeans).

    Returns:
        list[list[str]]: Liste de clusters, chacun contenant jusqu’à `comments_per_cluster` commentaires.
    """

    # 1. Générer les embeddings par batch
    chunks = [comments[i : i + chunk_size] for i in range(0, len(comments), chunk_size)]
    embeddings = [
        emb
        for idx, chunk in enumerate(chunks)
        for emb in run_analysis(mistral_client, chunk, embedding_model, idx)
    ]

    if len(embeddings) != len(comments):
        raise ValueError(
            "Le nombre d'embeddings ne correspond pas au nombre de commentaires."
        )

    # 2. Clustering KMeans
    n_clusters = min(max_clusters, choose_k(len(comments)))
    kmeans = KMeans(n_clusters=n_clusters, random_state=42)
    labels = kmeans.fit_predict(embeddings)
    centroids = kmeans.cluster_centers_

    # 3. Regrouper les commentaires par cluster
    cluster_map = defaultdict(list)
    for i, label in enumerate(labels):
        cluster_map[label].append((np.array(embeddings[i]), comments[i]))

    # 4. Sélection des commentaires les plus proches du centroïde
    final_clusters = []

    for label, items in cluster_map.items():
        if len(items) <= comments_per_cluster:
            final_clusters.append([comment for _, comment in items])
            continue

        embeddings_cluster = [e for e, _ in items]
        comments_cluster = [c for _, c in items]
        center = centroids[label]

        distances = cosine_distances(embeddings_cluster, [center]).flatten()
        top_indices = np.argsort(distances)[:comments_per_cluster]
        top_comments = [comments_cluster[i] for i in top_indices]

        final_clusters.append(top_comments)

    return final_clusters


def summarize_clusters_and_finalize(
    mistral_client: Mistral, clusters: list[list[str]], sentiment: str = "favorable"
) -> str:
    resume = []

    for indx, cluster in enumerate(clusters):
        print(f"cluster: {indx}")
        # chunk analysis
        resume.append(qualitative_analysis_chunk(mistral_client, cluster))

    # analysis
    final_result = qualitative_analysis_chunk(
        mistral_client, resume, sentiment, "mistral-large-latest", "final"
    )
    print(f"Resume {sentiment}: {final_result}")
    return final_result


async def qualitative_analysis_preprocessor(mistral_client: Mistral):
    # preprocessor
    toxic_detector = ToxicMessageDetector()
    combined_texts = get_comments()
    rejected = []
    non_toxic_texts = []

    for index, text in enumerate(combined_texts):
        # toxic_message_response = toxic_detector(text)
        if index in [400, 500, 501, 539, 985, 7655]:
            rejected.append(text)
        else:
            non_toxic_texts.append(text)

    batch_size = 50
    comment_batches = [
        (i, non_toxic_texts[i : i + batch_size])
        for i in range(0, len(non_toxic_texts), batch_size)
    ]

    # 3. Config API (à adapter à ton provider)
    tasks = [
        classify_comments(mistral_client, batch, start_idx)
        for start_idx, batch in comment_batches
    ]

    start = time.time()
    all_results = await asyncio.gather(*tasks)

    # Trier les résultats dans l'ordre
    all_results.sort(key=lambda x: x[0])  # tri sur start_index
    labels = []
    for _, batch_labels in all_results:
        labels.extend(batch_labels)

    results = {
        "positive": [],
        "negative": [],
        "rejected": rejected,  # ceux filtrés avant analyse
    }

    for comment, label in zip(non_toxic_texts, labels):
        if label == "favorable":
            results["positive"].append(comment)
        elif label == "défavorable":
            results["negative"].append(comment)
        else:
            results["rejected"].append(comment)

    print(f"✅ Classification concurrente terminée en {round(time.time() - start, 2)}")

    print(f"{time.time() - start} seconds")

    # 5. Résumé final
    print(f"Favorable commentaires : {len(results.get('positive', []))}")
    print(f"Defavorable commentaires : {len(results.get('negative', []))}")
    print(f"Non retenus : {len(results.get('rejected', []))}")

    with open("results.json", "r") as file:
        results = json.load(file)
    favorable_cluster = cluster_and_select_top_comments(
        results["favorable"], mistral_client
    )
    defavorable_cluster = cluster_and_select_top_comments(
        results["defavorable"], mistral_client
    )
    # chunk analysis + analysis
    favorable_summary = summarize_clusters_and_finalize(
        mistral_client, favorable_cluster, "favorable"
    )
    defavorable_summary = summarize_clusters_and_finalize(
        mistral_client, defavorable_cluster, "defavorable"
    )


#
# def build_cluster_summary_prompt(comments: list[str], sentiment: str = None) -> str:
#     """
#     Construit un prompt pour résumer un groupe de commentaires similaires (cluster).
#     Optionnellement : sentiment = "favorable" ou "defavorable"
#     """
#     intro = "Voici un ensemble de commentaires exprimant une opinion cohérente"
#     if sentiment in {"favorable", "defavorable"}:
#         intro += f" {sentiment}"
#
#     return (
#         "Tu es un agent du ministère de la Transition écologique, chargé de produire une synthèse officielle "
#         "à partir de contributions citoyennes reçues dans le cadre d’une consultation publique.\n\n"
#         f"{intro}\n\n" + "\n".join(f"- {c}" for c in comments) + "\n\n"
#         "Rédige une synthèse claire, fluide et structurée de ces commentaires. "
#         "Le résumé doit tenir en un seul paragraphe, être rédigé en français, dans un style professionnel et neutre. "
#         "N’emploie pas de puces ni de citations directes. Ne mentionne pas qu’il s’agit d’un résumé."
#     )
#
#
# def build_final_summary_prompt(
#     cluster_summaries: list[str],
#     sentiment: str = "favorable",  # ou "defavorable"
# ) -> str:
#     """
#     Construit un prompt pour résumer un ensemble de résumés de clusters exprimant
#     exclusivement un seul type de sentiment (favorable ou défavorable).
#     """
#
#     intro = {
#         "favorable": (
#             "Les résumés suivants synthétisent les principaux arguments favorables exprimés par les citoyens dans le cadre de la consultation publique."
#         ),
#         "defavorable": (
#             "Les résumés suivants regroupent les principales critiques et objections exprimées par les citoyens défavorables à la proposition."
#         ),
#     }.get(
#         sentiment.lower(),
#         "Les résumés suivants synthétisent un ensemble de contributions exprimées lors de la consultation.",
#     )
#
#     formatted = "\n\n".join(
#         f"Résumé {i + 1} : {summary}" for i, summary in enumerate(cluster_summaries)
#     )
#
#     return (
#         "Tu es un agent du ministère de la Transition écologique. "
#         "Tu rédiges une synthèse finale destinée à un rapport officiel, à partir d’un ensemble de résumés intermédiaires "
#         "regroupant des commentaires citoyens issus d’une consultation publique.\n\n"
#         f"{intro}\n\n"
#         "Voici les résumés à prendre en compte :\n\n"
#         f"{formatted}\n\n"
#         "Rédige un paragraphe unique, clair, structuré et rédigé en français, en adoptant un ton neutre et professionnel. "
#     )


def build_cluster_summary_prompt(comments: list[str], sentiment: str = None) -> str:
    """
    Prompt minimaliste et explicite pour résumer un cluster de commentaires exprimant un seul type d'opinion.
    """
    sentiment_clause = (
        f" exprimant une opinion {sentiment}"
        if sentiment in {"favorable", "defavorable"}
        else ""
    )

    disclaimer = (
        "\nCes commentaires partagent une même orientation. "
        "Ne tire aucune conclusion générale, ne parle ni de majorité ni de tendance globale. "
        "Limite-toi à synthétiser les arguments de ce groupe uniquement."
        if sentiment in {"favorable", "defavorable"}
        else ""
    )

    return (
        "Voici des commentaires citoyens"
        + sentiment_clause
        + " :\n"
        + "\n".join(f"- {c}" for c in comments)
        + disclaimer
        + "\n\nRédige un paragraphe synthétique en français, neutre et professionnel. "
        "N’utilise pas de liste, ne reformule pas chaque point séparément, ne dis pas qu’il s’agit d’un résumé."
    )


def build_final_summary_prompt(
    cluster_summaries: list[str],
    sentiment: str = "favorable",  # ou "defavorable"
) -> str:
    """
    Construit un prompt pour résumer un ensemble de résumés de clusters exprimant
    exclusivement un seul type de sentiment (favorable ou défavorable), sans extrapoler à l’ensemble des contributions.
    """

    sentiment_intro = {
        "favorable": (
            "Les arguments favorables à l’article de loi sont présentés dans les résumés suivants. "
            "Tu dois produire un résumé final des avis favorables exprimés par les citoyens."
        ),
        "defavorable": (
            "Les arguments défavorables à l’article de loi sont regroupés dans les résumés suivants. "
            "Tu dois produire un résumé final des avis défavorables exprimés par les citoyens."
        ),
    }.get(
        sentiment,
        "Les résumés suivants synthétisent des contributions exprimées lors de la consultation. "
        "Tu dois en faire une synthèse claire sans interpréter l’opinion globale.",
    )

    clarification = (
        "\nNe conclus pas sur l’ensemble des contributions. "
        "N’évoque pas de majorité ni de consensus. "
        "Reste strictement dans le cadre des avis fournis."
    )

    formatted = "\n\n".join(
        f"Résumé {i + 1} : {summary}" for i, summary in enumerate(cluster_summaries)
    )

    instructions = (
        "\n\nRédige un seul paragraphe synthétique, clair, fluide et neutre en français."
        "N’utilise pas de listes ni de citations. "
        "N’introduis pas ton texte par une formule générique."
        "La synthèse finale ne doit pas dépasser 300 mots."
        f"Commence par 'Les arguments {sentiment} à l'article de loi...'"
    )

    return (
        "Tu es un agent du ministère de la Transition écologique. "
        "Tu rédiges une synthèse finale destinée à un rapport officiel, à partir d’un ensemble de résumés thématiques.\n\n"
        f"{sentiment_intro}{clarification}\n\n"
        "Voici les résumés à prendre en compte :\n\n"
        f"{formatted}{instructions}"
    )


def qualitative_analysis_chunk(
    mistral_client: Mistral,
    data: list[str],
    sentiment: str = "favorable",
    model: str = "mistral-small-latest",
    summary_type: str = "cluster",
):
    if not data:
        return "Aucun commentaire fourni."

    prompt = (
        build_cluster_summary_prompt(data, sentiment=sentiment)
        if summary_type == "cluster"
        else build_final_summary_prompt(data, sentiment=sentiment)
    )
    response = mistral_client.chat.complete(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "Tu es un agent du ministère de la transition écologique, "
                    "chargé de produire un rapport synthétique à partir de commentaires citoyens."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.7,
        max_tokens=512,
    )

    return response.choices[0].message.content.strip()


def choose_k(n_comments: int, min_k: int = 2, max_k: int = 50) -> int:
    """
    Choisit un nombre de clusters K en fonction du nombre total de commentaires.
    """
    if n_comments < min_k:
        return min_k
    return max(min_k, min(max_k, int(n_comments**0.5)))


def qualitative_analysis_2():
    # Récup fichier
    comments = get_comments()
    # Parse csv -> Commentaires en liste
    # Utilise l'API de mistral (Embed) pour faire du embedding
    mistral_client = Mistral(api_key="X9TucukExAdEy9ecp3uY80HyKo8yUKjW")
    chunk_size = 50
    model = "mistral-embed"

    start = time.time()
    chunks = [comments[x : x + chunk_size] for x in range(0, len(comments), chunk_size)]
    embeddings_response = [
        item
        for idx, c in enumerate(chunks)
        for item in run_analysis(mistral_client, c, model, idx)
    ]

    # # 4. Clustering KMeans
    # print(f"🔍 Clustering avec KMeans ({30} clusters)")
    # kmeans = KMeans(n_clusters=30, random_state=42)
    # labels = kmeans.fit_predict(embeddings_response)
    #
    # # 5. Création du DataFrame avec les clusters
    # df = pd.DataFrame({"commentaire": comments, "cluster": labels})
    # print(f"{time.time() - start} seconds")

    inertias = []
    k_range = range(5, 40, 5)

    for k in k_range:
        kmeans = KMeans(n_clusters=k, random_state=42)
        kmeans.fit(embeddings_response)
        inertias.append(kmeans.inertia_)

    plt.plot(k_range, inertias, marker="o")
    plt.xlabel("Nombre de clusters (k)")
    plt.ylabel("Inertie")
    plt.title("Méthode du coude")
    plt.show()

    pass


def build_prompt(batch):
    prompt = """Classifie chaque commentaire relatif à un article de loi en attribuant pour chacun une étiquette parmi:
    - favorable: si le commentaire soutient ou approuve l'article de loi.
    - défavorable: s'il exprime un désaccord ou une opposition.

    Réponds UNIQUEMENT au format suivant (pas d'explications):
    [1] favorable
    [2] défavorable"""
    prompt += "\n\nCommentaires :\n"
    for i, comment in enumerate(batch):
        prompt += f"[{i + 1}] {comment.strip()}\n"
    return prompt


semaphore = asyncio.Semaphore(5)


async def classify_comments(client, batch, start_index):
    async with semaphore:
        print(f"Start index {start_index}")
        prompt = build_prompt(batch)
        response_stream = await client.chat.stream_async(
            model="mistral-small-latest",
            messages=[
                {
                    "role": "system",
                    "content": "Tu es un assistant chargé de classer des commentaires issus d'une consultation publique.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0,
            max_tokens=512,
        )

        # Extraire les réponses

        collected = ""
        async for chunk in response_stream:
            if chunk.data.choices[0].delta.content:
                collected += chunk.data.choices[0].delta.content

        # Parser les résultats ligne par ligne
        results = []
        for line in collected.strip().splitlines():
            if line.strip().startswith("["):
                try:
                    _, label = line.split("]", 1)
                    results.append(label.strip().lower())
                except:
                    results.append("erreur")

        print(f"✅ Batch {start_index} terminé ({len(results)} résultats)")
        return start_index, results


def get_comments() -> list[str]:
    df = pd.read_csv(
        "forum_csv_article3129_iso-8859-1_2025-02-10.csv",
        sep=",",  # séparateur correct
        encoding="cp1252",
    )
    pd.util.hash_pandas_object(df)

    # Colonne 6 = titre (index 5), colonne 7 = texte (index 6)
    titles = df.iloc[:, 5].fillna("").astype(str).tolist()
    texts = df.iloc[:, 6].fillna("").astype(str).tolist()

    # Filtrer les lignes où les deux champs sont vides
    return [f"{t}. {x}" for t, x in zip(titles, texts) if t.strip() or x.strip()]


async def quantitative_analysis_3(mistral_client: Mistral):

    combined_texts = get_comments()

    batch_size = 50  # taille du batch (tu peux ajuster selon quota API)
    comment_batches = [
        (i, combined_texts[i : i + batch_size])
        for i in range(0, len(combined_texts), batch_size)
    ]

    # 3. Config API (à adapter à ton provider)
    tasks = [
        classify_comments(mistral_client, batch, start_idx)
        for start_idx, batch in comment_batches
    ]

    start = time.time()
    all_results = await asyncio.gather(*tasks)

    # Trier les résultats dans l'ordre
    all_results.sort(key=lambda x: x[0])  # tri sur start_index
    labels = []
    for _, batch_labels in all_results:
        labels.extend(batch_labels)

    print(f"✅ Classification concurrente terminée en {round(time.time() - start, 2)}")

    print(f"{time.time() - start} seconds")

    # 5. Résumé final
    df_labeled = pd.DataFrame(
        {"commentaire": combined_texts[: len(labels)], "classe": labels}
    )
    df_labeled.to_csv("data_output_small_2.csv", index=False, sep=";")

    print("📊 Résumé quantitatif :")
    summary = df_labeled["classe"].value_counts()
    percent = df_labeled["classe"].value_counts(normalize=True) * 100
    print(summary)
    print("\nPourcentages :")
    print(percent.round(1))


def compare_result():
    csv1_path = "data_output3.csv"
    csv2_path = "data_output-small-latest.csv"
    col_name = "classe"  # colonne à comparer

    # === Chargement des fichiers ===
    df1 = pd.read_csv(csv1_path, sep=";")
    df2 = pd.read_csv(csv2_path, sep=";")

    # === Vérification des tailles ===
    if len(df1) != len(df2):
        raise ValueError("⚠️ Les deux fichiers CSV n'ont pas le même nombre de lignes.")

    # === Comparaison des colonnes ===
    differences = df1[col_name] != df2[col_name]
    diff_df = pd.DataFrame(
        {
            "index": df1.index[differences],
            "commentaire": df1.get("commentaire", df1.index)[differences],
            f"{col_name}_csv1": df1[col_name][differences],
            f"{col_name}_csv2": df2[col_name][differences],
        }
    )

    # === Résultat ===
    print(f"🔍 {len(diff_df)} différences trouvées sur la colonne '{col_name}'.")

    # Sauvegarde optionnelle
    diff_df.to_csv("differences.csv", index=False, sep=";")
    print("📁 Fichier des différences : differences.csv")


def handler():
    mistral_client = Mistral(api_key="hy6ergZAesPMKpx1mdcpvrecz0WClslt")
    # asyncio.run(quantitative_analysis_3(mistral_client))
    asyncio.run(qualitative_analysis_preprocessor(mistral_client))


if __name__ == "__main__":
    # compare_result()
    handler()
    # qualitative_analysis_2()
