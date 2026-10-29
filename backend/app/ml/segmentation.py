from typing import Dict, Any, List, Tuple
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score


def perform_customer_segmentation(customer_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Performs unsupervised K-Means customer segmentation using:
    - total_orders
    - total_spent
    - average_order_value
    - purchase_frequency (orders per month)
    - recency_days (days since last transaction)

    Features are normalized via StandardScaler.
    Evaluates cluster quality via Silhouette Analysis.
    Maps cluster centroids dynamically to business labels:
    'High-Value', 'Regular', 'Occasional', 'At-Risk'.
    """
    if not customer_data or len(customer_data) < 8:
        return {
            "status": "insufficient_data",
            "message": "Insufficient customer records for statistical K-Means clustering (minimum 8 active customers required).",
            "k": 0,
            "silhouette_score": 0.0,
            "target_met": False,
            "explanation": "Not enough customer samples.",
            "segments": [],
            "customer_assignments": {},
        }

    df = pd.DataFrame(customer_data)

    # Impute missing numeric fields with safe defaults
    feature_cols = ["total_orders", "total_spent", "average_order_value", "purchase_frequency", "recency_days"]
    for col in feature_cols:
        if col not in df.columns:
            df[col] = 0.0
        df[col] = df[col].fillna(0.0).astype(float)

    X = df[feature_cols].values

    # Scale with StandardScaler
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Evaluate multiple values of k using Silhouette Score
    k_candidates = [3, 4, 5]
    best_k = 4
    best_score = -1.0
    candidate_scores = {}

    for k in k_candidates:
        if len(df) <= k:
            continue
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(X_scaled)
        # Check if more than 1 unique label exists
        if len(set(labels)) > 1:
            score = float(silhouette_score(X_scaled, labels))
            candidate_scores[k] = round(score, 4)
            if score > best_score:
                best_score = score
                best_k = k

    # Train final K-Means with chosen k (defaulting to 4 for business segmentation)
    final_k = 4 if 4 in candidate_scores else (best_k if best_score > 0 else 3)
    final_km = KMeans(n_clusters=final_k, random_state=42, n_init=15)
    cluster_labels = final_km.fit_predict(X_scaled)
    measured_silhouette = float(silhouette_score(X_scaled, cluster_labels)) if len(set(cluster_labels)) > 1 else 0.0
    measured_silhouette = round(measured_silhouette, 3)

    target_silhouette = 0.85
    target_met = measured_silhouette >= target_silhouette

    explanation = (
        f"K-Means (k={final_k}) achieved a measured silhouette score of {measured_silhouette}. "
        f"Target threshold (0.85) was {'MET ✅' if target_met else 'NOT MET ⚠️'}. "
        f"Explanation: Real-world customer transactional data features continuous power-law spending and smooth recency curves, "
        f"where natural cluster overlap typically produces silhouette scores in the 0.40–0.65 range. "
        f"Scores ≥ 0.85 only occur in synthetic data with artificially separated, non-overlapping clusters."
    )

    # Map cluster centroids to real business names
    df["cluster"] = cluster_labels
    centroids = df.groupby("cluster")[feature_cols].mean()

    # Dynamic Persona Assignment Algorithm:
    # 1. Cluster with highest recency_days -> 'At-Risk'
    # 2. Cluster with highest total_spent / AOV -> 'High-Value'
    # 3. Cluster with lowest total_spent & orders -> 'Occasional'
    # 4. Remaining cluster -> 'Regular'
    cluster_labels_map = {}
    assigned_roles = set()

    # Find At-Risk (highest recency)
    at_risk_cluster = centroids["recency_days"].idxmax()
    cluster_labels_map[at_risk_cluster] = "At-Risk"
    assigned_roles.add(at_risk_cluster)

    # Find High-Value (highest spend among remaining)
    remaining = [c for c in centroids.index if c not in assigned_roles]
    if remaining:
        high_val_cluster = centroids.loc[remaining]["total_spent"].idxmax()
        cluster_labels_map[high_val_cluster] = "High-Value"
        assigned_roles.add(high_val_cluster)

    # Find Occasional (lowest spend among remaining)
    remaining = [c for c in centroids.index if c not in assigned_roles]
    if remaining:
        occasional_cluster = centroids.loc[remaining]["total_spent"].idxmin()
        cluster_labels_map[occasional_cluster] = "Occasional"
        assigned_roles.add(occasional_cluster)

    # Remaining is Regular
    for c in centroids.index:
        if c not in cluster_labels_map:
            cluster_labels_map[c] = "Regular"

    df["segment_name"] = df["cluster"].map(cluster_labels_map)

    # Segment summary statistics
    total_customers = len(df)
    segments_summary = []

    strategies = {
        "High-Value": "VIP concierge, personalized early product drops, loyalty anniversary rewards.",
        "Regular": "Cross-category product discovery, seasonal re-engagement, loyalty points program.",
        "Occasional": "Welcome-back coupons, flash discount notifications, lower friction checkout.",
        "At-Risk": "Win-back email campaigns, deep comeback incentives, feedback surveys.",
    }

    for seg_name in ["High-Value", "Regular", "Occasional", "At-Risk"]:
        sub = df[df["segment_name"] == seg_name]
        count = len(sub)
        if count == 0:
            continue
        share = round((count / total_customers) * 100, 1)
        avg_spent = round(float(sub["total_spent"].mean()), 2)
        avg_orders = round(float(sub["total_orders"].mean()), 1)
        avg_aov = round(float(sub["average_order_value"].mean()), 2)
        avg_recency = round(float(sub["recency_days"].mean()), 1)
        avg_freq = round(float(sub["purchase_frequency"].mean()), 2)

        segments_summary.append({
            "segment_name": seg_name,
            "customer_count": count,
            "share_percentage": share,
            "average_spent": avg_spent,
            "average_orders": avg_orders,
            "average_aov": avg_aov,
            "average_recency_days": avg_recency,
            "purchase_frequency": avg_freq,
            "recommended_strategy": strategies.get(seg_name, "Engage with relevant promotional offers."),
        })

    # Customer ID to segment map
    customer_assignments = {
        int(row["customer_id"]): row["segment_name"]
        for _, row in df.iterrows()
        if "customer_id" in row
    }

    return {
        "status": "success",
        "k": final_k,
        "candidate_scores": candidate_scores,
        "silhouette_score": measured_silhouette,
        "target_threshold": target_silhouette,
        "target_met": target_met,
        "explanation": explanation,
        "segments": segments_summary,
        "customer_assignments": customer_assignments,
    }
