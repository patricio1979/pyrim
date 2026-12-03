"""Construct the RIM composite index using robust scaling and PCA.

The five RIM indicators are scaled using the median and
interquartile range (IQR) before Principal Component Analysis (PCA).

The first principal component (PC1) is used to obtain composite
scores and rank the analyzed musical scores.

The module returns the PC1 loadings, explained variance ratio,
and ranking results.
"""

import numpy as np
import math
from sklearn.preprocessing import RobustScaler
from sklearn.decomposition import PCA

# --- Construct the RIM composite complexity index ---

def build_complexity_index(res):
    """Calculate PC1 scores and rankings from the five RIM indicators.

    Args:
        res (list): Analysis results containing the five indicators
            in columns 1 through 5, followed by the score title
            in column 6 and the filename in column 0.

    Returns:
        tuple: PC1 loadings, explained variance ratio, and a list
            of ranked scores containing rank, filename, title,
            and PC1 score.
    """

    # --- Extract the five RIM indicators ---

    # Construct the numerical matrix used for robust scaling and PCA.
    data = np.array([
        [row[1], row[2], row[3], row[4], row[5]]
        for row in res
    ], dtype=float)

    # Preserve the original indicator names and their column order.
    feature_names = [
        'MRU',
        'Ink Amount',
        'Fifths',
        'Bits per MRU',
        'Free Energy'
    ]

    # --- Apply robust scaling to the RIM indicators ---

    # Initialize the scaler using the median and interquartile range.
    scaler = RobustScaler()

    # Fit the scaler and transform the five indicator columns.
    data_z = scaler.fit_transform(data)

    # --- Perform Principal Component Analysis (PCA) ---

    # Initialize PCA to retain only the first principal component.
    pca = PCA(n_components=1)

    # Fit PCA to the robustly scaled indicators and extract PC1 scores.
    pc1_scores = pca.fit_transform(data_z).flatten()

    # Retrieve a copy of the first principal component coefficients.
    loadings = pca.components_[0].copy()

    # --- Orient the sign of the first principal component ---

    # Reverse PC1 when the sum of its coefficients is negative.
    if np.sum(loadings) < 0:
        loadings = -loadings
        pc1_scores = -pc1_scores

    # --- Rank musical scores by their PC1 scores ---

    # Extract the titles of the analyzed musical scores.
    titles = [row[6] for row in res]

    # Sort score indices by PC1 in descending order.
    ranking_indices = np.argsort(-pc1_scores)

    # Initialize the list of ranked scores.
    new_ranking = []

    # --- Construct the ranking records ---

    # Assign consecutive ranks to the sorted scores.
    for rank, idx in enumerate(ranking_indices, 1):

        # Preserve the rank, filename, title, and PC1 score.
        r = int(rank)
        filename = str(res[idx][0])
        t = str(titles[idx])
        pc1 = float(pc1_scores[idx])

        # Store the ranking information in its original column order.
        new_ranking.append([
            r,
            filename,
            t,
            pc1
        ])

    # --- Retrieve the explained variance ratio of PC1 ---

    # Check whether the explained variance ratio is undefined (NaN).
    if math.isnan(float(pca.explained_variance_ratio_[0])):
        percent = 0.0
    else:
        # Preserve the explained variance ratio as a float.
        percent = float(pca.explained_variance_ratio_[0])

    # --- Return the composite index results ---

    # Return the PC1 coefficients, explained variance ratio,
    # and ranked musical scores in their original order.
    return loadings.tolist(), percent, new_ranking