"""Build and visualize regression trees for RIM difficulty levels.

This module implements a decision tree regressor using the five
RIM indicators as predictors and the mapped difficulty levels
as the regression target.

Cost-complexity pruning is used to control tree complexity,
with the pruning parameter selected through cross-validation
when the available corpus meets the required conditions.

The module also provides a visualization function that renders
the regression tree, including decision nodes, continuous
predictions, and sample counts.
"""

import os

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use('TkAgg')

from matplotlib import pyplot as plt
from matplotlib.offsetbox import (
    TextArea,
    VPacker,
    AnnotationBbox
)
from sklearn.tree import DecisionTreeRegressor
from sklearn.model_selection import (
    KFold,
    cross_val_score
)
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

from pyrim.resources.paths import resource_path

# --- Build the regression tree for mapped difficulty levels ---

def build_regression_tree(
    data,
    max_depth=4,
    min_samples_split=4,
    min_samples_leaf=2,
    random_state=42,
    min_leaves=None
):
    """Build a regression tree to predict mapped difficulty levels.

    The five RIM indicators are used as predictors, while the
    mapped difficulty levels serve as the regression target.

    Cost-complexity pruning is applied, with the pruning parameter
    selected through internal cross-validation when applicable.

    Args:
        data (list): Analysis results containing ten columns,
            including the five RIM indicators and the mapped
            difficulty level for each musical score.
        max_depth (int): Maximum permitted depth of the tree.
            Defaults to 4.
        min_samples_split (int): Minimum number of samples
            required to split an internal node. Defaults to 4.
        min_samples_leaf (int): Minimum number of samples
            required at a leaf node. Defaults to 2.
        random_state (int): Random seed used for reproducibility.
            Defaults to 42.
            min_leaves (int or None): Requested minimum number of
            terminal nodes, subject to corpus size and tree
            growth constraints. Defaults to None.

    Returns:
        dict: Dictionary containing the fitted regression tree,
            the predictor names, and the selected pruning parameter.

    Raises:
        ValueError: If the corpus is empty, has an invalid structure,
            contains non-finite predictor or target values, or has
            fewer than three musical scores.
    """

    # --- Validate the input corpus ---

    # Reject an empty corpus.
    if not data:
        raise ValueError("The corpus is empty.")

    # Require exactly ten columns in each analysis result.
    if any(len(row) != 10 for row in data):
        raise ValueError("Each result must have 10 columns.")

    # --- Construct the analysis DataFrame ---

    # Preserve the original column names and their order.
    df = pd.DataFrame(data, columns=[
        "filename", "MRU", "Ink_amount", "Fifths",
        "Bits_x_MRU", "Free_energy", "title",
        "PCA_ranking", "zscore", "difficulty_level"
    ])

    # --- Define the regression predictors ---

    # Use the five RIM indicators as independent variables.
    features = [
        "MRU", "Ink_amount", "Fifths",
        "Bits_x_MRU", "Free_energy"
    ]

    # Include the mapped difficulty level in numerical validation.
    numeric_columns = features + ["difficulty_level"]

    # --- Validate numerical values ---

    # Convert predictors and target values to numeric types.
    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column], errors="raise"
        )

    # Reject missing, infinite, or otherwise non-finite values.
    if not np.isfinite(
        df[numeric_columns].to_numpy(dtype=float)
    ).all():
        raise ValueError("Non-finite predictor or difficulty level.")

    # --- Validate corpus size ---

    # Require at least three musical scores for model fitting.
    if len(df) < 3:
        raise ValueError(
            "At least three scores are required."
        )

    # --- Define regression predictors and target ---

    # Use the five RIM indicators as predictor variables.
    X = df[features]

    # Use mapped difficulty levels as the regression target.
    y = df["difficulty_level"]

    # --- Configure the regression tree parameters ---

    # Preserve the tree complexity and reproducibility settings.
    params = dict(
        max_depth=max_depth,
        min_samples_split=min_samples_split,
        min_samples_leaf=min_samples_leaf,
        random_state=random_state
    )

    # --- Generate cost-complexity pruning candidates ---

    # Initialize the tree using the configured model parameters.
    initial_tree = DecisionTreeRegressor(**params)

    # Compute the effective pruning path from the training data.
    path = initial_tree.cost_complexity_pruning_path(X, y)

    # Retrieve the candidate cost-complexity parameters.
    alphas = path.ccp_alphas

    # --- Validate and organize pruning candidates ---

    # Retain finite, non-negative values and include zero explicitly.
    # Remove duplicate values from the candidate set.
    alphas = np.unique(
        np.r_[
            0.0,
            alphas[
                np.isfinite(alphas) & (alphas >= 0)
            ]
        ]
    )

    # --- Limit the number of pruning candidates ---

    # Retain at most 25 candidates to limit computation.
    if len(alphas) > 25:
        selected = np.linspace(
            0, len(alphas) - 1, 25
        ).astype(int)

        alphas = alphas[selected]

    # --- Restrict pruning candidates to the required leaf count ---

    if min_leaves is not None:

        # Determine the maximum attainable number of leaves.
        initial_tree.fit(X, y)
        available_leaves = initial_tree.get_n_leaves()

        # Preserve feasibility under the existing growth constraints.
        required_leaves = min(min_leaves, available_leaves)

        valid_alphas = []

        for alpha in alphas:

            candidate = DecisionTreeRegressor(
                **params,
                ccp_alpha=float(alpha)
            )

            candidate.fit(X, y)

            if candidate.get_n_leaves() >= required_leaves:
                valid_alphas.append(alpha)

        alphas = np.asarray(valid_alphas, dtype=float)

    # --- Select the cost-complexity pruning parameter ---

    # Initialize the pruning parameter to zero.
    chosen_alpha = 0.0

    # Apply cross-validation when the corpus contains at least
    # five scores and multiple pruning candidates are available.
    if len(df) >= 5 and len(alphas) > 1:

        # --- Configure five-fold cross-validation ---

        # Shuffle the corpus reproducibly before splitting it.
        cv = KFold(
            n_splits=5,
            shuffle=True,
            random_state=random_state
        )

        # Initialize the list of cross-validation scores.
        cv_scores = []

        # --- Evaluate pruning candidates ---

        # Fit and evaluate a regression tree for each candidate alpha.
        for alpha in alphas:

            candidate = DecisionTreeRegressor(
                **params,
                ccp_alpha=float(alpha)
            )

            # Calculate the mean negative MSE across the five folds.
            score = cross_val_score(
                candidate,
                X,
                y,
                cv=cv,
                scoring="neg_mean_squared_error"
            ).mean()

            # Store the candidate's mean cross-validation score.
            cv_scores.append(score)

        # Convert the scores into a NumPy array.
        cv_scores = np.asarray(cv_scores)

        # --- Identify the best pruning parameter ---

        # Identify scores approximately equal to the maximum.
        ties = np.flatnonzero(
            np.isclose(
                cv_scores,
                cv_scores.max(),
                rtol=1e-9,
                atol=1e-12
            )
        )

        # Select the first candidate among approximately tied scores.
        chosen_alpha = float(alphas[ties[0]])

    # --- Fit the final regression tree ---

    # Initialize the final tree with the configured parameters
    # and the selected cost-complexity pruning value.
    final_tree = DecisionTreeRegressor(
        **params,
        ccp_alpha=chosen_alpha
    )

    # Fit the final regression tree using the complete corpus.
    final_tree.fit(X, y)

    # --- Return the regression tree results ---

    # Return the fitted model, predictor names, and selected
    # cost-complexity pruning parameter for tree visualization.
    return {
        "tree": final_tree,
        "features": features,
        "cp_alpha": chosen_alpha
    }

# --- Generate and save the regression tree visualization ---

def save_regression_tree_image(
    reporte,
    image_path="regression_tree.png",
    language="en"
):
    """Generate and save a graphical representation of the regression tree.

    The visualization displays decision nodes, regression predictions,
    and the number of samples associated with each leaf node.

    Leaf predictions are continuous numerical values, even when the
    regression target consists of mapped difficulty levels.

    Args:
        reporte (dict): Regression tree results generated by
            build_regression_tree(), including the fitted tree
            and predictor names.
        image_path (str): Destination path for the generated image.
            Defaults to "regression_tree.png".
        language (str): Language used for the visualization labels.
            "en" selects English; any other value selects Spanish.
            Defaults to "en".

    Returns:
        str: Destination path of the saved regression tree image.
    """

    # --- Configure visualization language ---

    # Select English labels when the language code is "en".
    if language.lower() == "en":

        title = "Regression Tree for Mapped Difficulty Levels"
        prediction_label = "Prediction"
        samples_label = "samples"

    else:

        # Use Spanish labels for all other language codes.
        title = "Árbol de regresión de niveles de dificultad mapeados"
        prediction_label = "Predicción"
        samples_label = "muestras"

    # --- Retrieve the fitted regression tree ---

    # Extract the trained model from the regression report.
    tree = reporte["tree"]

    # Retrieve the names of the five RIM predictors.
    features = reporte["features"]

    # Access the internal structure of the fitted decision tree.
    tree_structure = tree.tree_

    # Retrieve the total number of nodes in the tree.
    n_nodes = tree_structure.node_count

    # --- Initialize the regression tree figure ---

    # Create the figure and axes with the specified dimensions.
    fig, ax = plt.subplots(
        figsize=(14, 8)
    )

    # Hide the axes to display the tree as a diagram.
    ax.axis("off")

    # --- Calculate the depth of each tree node ---

    # Initialize an integer array to store node depths.
    depths = np.zeros(
        n_nodes,
        dtype=int
    )

    # --- Define the recursive depth calculation ---

    def calculate_depth(
        node,
        depth
    ):

        # Store the depth of the current node.
        depths[node] = depth

        # Retrieve the left and right child indices.
        left = (
            tree_structure.children_left[node]
        )

        right = (
            tree_structure.children_right[node]
        )

        # Recursively process the left child when it exists.
        if left != -1:

            calculate_depth(
                left,
                depth + 1
            )

        # Recursively process the right child when it exists.
        if right != -1:

            calculate_depth(
                right,
                depth + 1
            )

    # --- Compute node depths from the root ---

    # Start at the root node (index 0) with depth 0.
    calculate_depth(
        0,
        0
    )

    # Retrieve the maximum depth for subsequent figure layout.
    max_depth_tree = depths.max()

    # --- Calculate horizontal positions for tree nodes ---

    # Initialize the dictionary of node positions.
    positions = {}

    # Initialize a mutable counter for leaf positions.
    leaf_counter = [0]

    # --- Define the recursive position calculation ---

    def calculate_positions(
        node
    ):

        # Retrieve the left and right child indices.
        left = (
            tree_structure.children_left[node]
        )

        right = (
            tree_structure.children_right[node]
        )

        # --- Position leaf nodes ---

        # Identify a leaf by the absence of both child nodes.
        if (
            left == -1
            and right == -1
        ):

            # Assign the next available horizontal position.
            x = leaf_counter[0]

            # Advance the leaf counter.
            leaf_counter[0] += 1

            # Store and return the leaf position.
            positions[node] = x

            return x

        # --- Position decision nodes ---

        # Calculate the horizontal positions of both child nodes.
        left_x = calculate_positions(
            left
        )

        right_x = calculate_positions(
            right
        )

        # Center the decision node between its children.
        x = (
            left_x + right_x
        ) / 2

        # Store and return the decision node position.
        positions[node] = x

        return x

    # --- Calculate positions from the root node ---

    # Start the recursive traversal at the root (index 0).
    calculate_positions(
        0
    )

    # --- Determine the number of leaves ---

    # Preserve a minimum value of one for subsequent figure layout.
    n_leaves = max(
        leaf_counter[0],
        1
    )

    # --- Configure regression tree colors ---

        # --- Adjust figure width to the number of terminal nodes ---

    # Allocate sufficient horizontal space for each leaf label.
    # Preserve the original minimum figure width and height.

    figure_width = max(
        14.0,
        3.5 * n_leaves
    )

    fig.set_size_inches(
        figure_width,
        8.0
    )

    # Define the colors of the left and right branches.
    left_line_color = "#808080"

    right_line_color = "#B45F5F"

    # Define the background and border colors of decision nodes.
    decision_face_color = "#CFE2F3"

    decision_edge_color = "#1155CC"

    # Define the background and border colors of leaf nodes.
    leaf_face_color = "#D9EAD3"

    leaf_edge_color = "#38761D"

    # --- Draw connections between tree nodes ---

    # Iterate over all nodes in the fitted regression tree.
    for node in range(n_nodes):

        # Retrieve the left and right child indices.
        left = (
            tree_structure.children_left[node]
        )

        right = (
            tree_structure.children_right[node]
        )

        # Retrieve the horizontal and vertical coordinates
        # of the current parent node.
        x_parent = positions[node]

        y_parent = -depths[node]

        # --- Draw the left branch ---

        # Draw the connection when a left child exists.
        if left != -1:

            # Retrieve the coordinates of the left child.
            x_child = positions[left]

            y_child = -depths[left]

            # Connect the parent and left child using the left color.
            ax.plot(
                [x_parent, x_child],
                [y_parent, y_child],
                color=left_line_color,
                linewidth=2
            )

        # --- Draw the right branch ---

        # Draw the connection when a right child exists.
        if right != -1:

            # Retrieve the coordinates of the right child.
            x_child = positions[right]

            y_child = -depths[right]

            # Connect the parent and right child using the right color.
            ax.plot(
                [x_parent, x_child],
                [y_parent, y_child],
                color=right_line_color,
                linewidth=2
            )

    # --- Draw regression tree nodes ---

    # Iterate over all nodes in the fitted regression tree.
    for node in range(n_nodes):

        # Retrieve the horizontal and vertical coordinates.
        x = positions[node]

        y = -depths[node]

        # Retrieve the left and right child indices.
        left = (
            tree_structure.children_left[node]
        )

        right = (
            tree_structure.children_right[node]
        )

        # --- Identify leaf nodes ---

        # A node is a leaf when it has no left or right child.
        is_leaf = (
            left == -1
            and right == -1
        )

        # --- Configure decision node labels ---

        # Process internal nodes that contain a splitting rule.
        if not is_leaf:

            # Retrieve the index of the predictor used for splitting.
            feature_index = (
                tree_structure.feature[node]
            )

            # Retrieve the splitting threshold for the current node.
            threshold = (
                tree_structure.threshold[node]
            )

            # Identify the corresponding RIM indicator.
            feature_name = (
                features[feature_index]
            )

            # Display the predictor name and formatted threshold.
            text = (
                f"{feature_name}\n"
                f"≤ {threshold:.2f}"
            )

            # Configure the decision node's background and border.
            bbox = dict(
                boxstyle="round,pad=0.5",
                facecolor=decision_face_color,
                edgecolor=decision_edge_color,
                linewidth=1.8
            )

        # --- Configure leaf node labels ---

        # Process terminal nodes containing regression predictions.
        else:

            # Retrieve the number of training samples in the leaf.
            samples = (
                tree_structure.n_node_samples[node]
            )

            # Retrieve the continuous prediction for the leaf.
            prediction = (
                tree_structure.value[node][0][0]
            )

            # --- Configure the leaf node background and border ---

            bbox = dict(
                boxstyle="round,pad=0.5",
                facecolor=leaf_face_color,
                edgecolor=leaf_edge_color,
                linewidth=1.8
            )

        # --- Draw the current tree node ---

        if is_leaf:

            # Format the sample count as secondary information.
            samples_text = TextArea(
                f"({samples_label}: {samples})",
                textprops=dict(
                    fontsize=8,
                    fontstyle="italic",
                    horizontalalignment="center"
                )
            )

            # Emphasize the predicted difficulty level.
            prediction_text = TextArea(
                f"{prediction_label} = {prediction:.2f}",
                textprops=dict(
                    fontsize=12,
                    fontweight="bold",
                    horizontalalignment="center"
                )
            )

            # Arrange both labels vertically within the leaf node.
            leaf_content = VPacker(
                children=[samples_text, prediction_text],
                align="center",
                pad=0,
                sep=3
            )

            # Draw the leaf node with independent text formatting.
            leaf_box = AnnotationBbox(
                leaf_content,
                (x, y),
                frameon=True,
                box_alignment=(0.5, 0.5),
                bboxprops=bbox
            )

            ax.add_artist(leaf_box)

        else:

            # Preserve the original decision node representation.
            ax.text(
                x,
                y,
                text,
                ha="center",
                va="center",
                fontsize=10,
                bbox=bbox
            )

    # --- Add the PyRIM logo to the figure ---

    # Resolve the path to the PyRIM logo image.
    logo_path = resource_path("images/pyRIM_logo.png")

    # --- Load the logo image ---

    # Check whether the logo file exists.
    if os.path.exists(
        logo_path
    ):

        # Read the logo image using Matplotlib.
        logo = plt.imread(
            logo_path
        )

        # --- Configure the logo position ---

        # Create a separate axes area for the logo.
        logo_ax = fig.add_axes(
            [
                0.02,
                0.78,
                0.20,
                0.20
            ]
        )

        # Display the logo within its dedicated axes.
        logo_ax.imshow(
            logo
        )

        # Hide the logo axes.
        logo_ax.axis(
            "off"
        )

    else:

        # Report the missing logo without interrupting execution.
        print(
            f"⚠️ Logo not found: {logo_path}"
        )

    # --- Set the regression tree title ---

    # Display the title in the selected language.
    # Preserve the original font size and spacing.
    ax.set_title(
        title,
        fontsize=16,
        pad=20
    )

    # --- Configure the regression tree axis limits ---

    # Set the horizontal limits based on the number of leaves,
    # preserving the margins on both sides of the tree.
    ax.set_xlim(
        -0.8,
        max(
            n_leaves - 1,
            0
        ) + 0.8
    )

    # Set the vertical limits based on the maximum tree depth,
    # preserving the margins above and below the nodes.
    ax.set_ylim(
        -max_depth_tree - 0.7,
        0.7
    )

    # --- Save the regression tree image ---

    # Do not use tight_layout(), as the logo is displayed
    # in a separate Axes that is incompatible with this method.
    # Preserve the existing export settings.

    # Save the figure at 600 DPI with a tight bounding box.
    plt.savefig(
        image_path,
        dpi=600,
        bbox_inches="tight"
    )

    # --- Close the regression tree figure ---

    # Release the Matplotlib figure after saving the image.
    plt.close(
        fig
    )

    # --- Report the saved image ---

    # Display the destination path of the generated image.
    print(
        f"🌳 Regression tree image saved to: "
        f"{image_path}"
    )

    # Return the saved image path.
    return image_path