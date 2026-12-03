"""Calculate empirical notation probabilities across Musical Reading Units.

This module groups notation events by MRU and calculates cumulative
frequency counts and progressive empirical probability distributions.

It also provides helper functions for counting notation occurrences
and calculating empirical probabilities.
"""

from collections import Counter


# --- Helper functions ---

def frequency_count(values):
    """Count the occurrences of each distinct value.

    Args:
        values (list): Sequence of values to count.

    Returns:
        dict: Mapping of each distinct value to its frequency.
    """
    return dict(Counter(values))


def empirical_probabilities(values):
    """Calculate the empirical probability of each distinct value.

    Args:
        values (list): Sequence of observations used to estimate
            the empirical probability distribution.

    Returns:
        dict: Mapping of each distinct value to its empirical
        probability. Returns an empty dictionary when no
        observations are provided.
    """

    # --- Handle empty input ---

    # Return an empty distribution when no observations are available.
    if not values:
        return {}

    # --- Calculate empirical probabilities ---

    # Count occurrences and determine the total number of observations.
    counts = Counter(values)
    total = len(values)

    # Normalize each frequency by the total number of observations.
    return {
        value: count / total
        for value, count in counts.items()
    }

def count_with_vocab(items, vocab_dict):
    """Count item occurrences using a predefined vocabulary.

    Args:
        items (list): Sequence of observations to count.
        vocab_dict (dict): Dictionary defining the reference
            vocabulary and its initial counts.

    Returns:
        dict: Updated frequency counts for the predefined
        vocabulary, excluding items not present in vocab_dict.

    Notes:
        The original vocabulary dictionary is not modified.
        Its initial count values are preserved and incremented
        for each matching observation.
    """

    # --- Initialize vocabulary-based counts ---

    # Copy the reference vocabulary and its initial count values.
    counts = dict(vocab_dict)

    # --- Count matching observations ---

    # Increment counts only for items in the reference vocabulary.
    for item in items:
        if item in counts:
            counts[item] += 1

    return counts

# --- Main probability calculation function ---

def his_to_prob(mru_count, histo, rhythm_meas):
    """Calculate progressive empirical probabilities across MRUs.

    This function associates notation events with their corresponding
    Musical Reading Units and calculates cumulative frequency counts
    and empirical probability distributions.

    Args:
        mru_count (int): Total number of MRU containers.
        histo (list): Notation events organized by staff and voice.
            Each event contains an identifier, a notation value,
            and a measure index.
        rhythm_meas (list): Rhythmic events organized by staff
            and voice, including their assigned MRU indices.

    Returns:
        tuple: Three structures organized by MRU:

            progressive_probs (list):
                Cumulative empirical probability distributions
                up to and including each MRU.

            progressive_counts (list):
                Cumulative frequency counts up to and including
                each MRU.

            mru_counts (list):
                Frequency counts belonging exclusively to
                each individual MRU.
    """

    # --- Assign notation events to MRU containers ---

    # Initialize one container for each MRU.
    mrus = [[] for _ in range(mru_count)]

    # Process notation events by staff.
    for i in range(len(histo)):

        # Skip staves without corresponding rhythmic information.
        if i >= len(rhythm_meas):
            continue

        # Process the voices within the current staff.
        for j in range(len(histo[i])):

            # Skip voices without corresponding rhythmic information.
            if j >= len(rhythm_meas[i]):
                continue

            # Retrieve notation and rhythmic events for the current voice.
            voice_histo = histo[i][j]
            voice_rhythm = rhythm_meas[i][j]

            # --- Match notation events with rhythmic events ---

            for event in voice_histo:

                # Retrieve the notation event identifier and value.
                label = event[0]
                value = event[1]

                # Handle symbols without an associated note.
                if label == 'noNote':

                    # Locate rhythmic events belonging to the same measure.
                    matched = [
                        item for item in voice_rhythm
                        if item[2] == event[2]
                    ]

                else:
                    # Exclude hidden and synthetic rhythmic events.
                    if 'no' in label or 'add' in label:
                        continue

                    # Match notation events using their note identifiers.
                    matched = [
                        item for item in voice_rhythm
                        if item[0] == label
                    ]

                # Skip notation events without a rhythmic match.
                if not matched:
                    continue

                # --- Retrieve the corresponding MRU index ---

                try:
                    mru_idx = int(matched[0][3])

                except (IndexError, ValueError, TypeError):
                    continue

                # Store the notation value in the corresponding MRU.
                if 0 <= mru_idx < mru_count:
                    mrus[mru_idx].append(value)

    # --- Count notation events within each MRU ---

    # Initialize the individual MRU frequency distributions.
    mru_counts = []

    # Count occurrences independently within each MRU container.
    for mru_bin in mrus:
        mru_counts.append(dict(Counter(mru_bin)))

    # --- Calculate progressive counts and empirical probabilities ---

    # Initialize the cumulative frequency and probability distributions.
    progressive_counts = []
    progressive_probs = []

    # Initialize the cumulative counter.
    cumulative_counts = Counter()

    # Process MRU containers in their original order.
    for i in range(mru_count):

        # Add the current MRU frequencies to the accumulated counts.
        cumulative_counts.update(mru_counts[i])

        # Store a copy of the cumulative frequency distribution.
        counts_i = dict(cumulative_counts)

        progressive_counts.append(counts_i)

        # Calculate the total number of accumulated observations.
        total = sum(counts_i.values())

        # --- Calculate the progressive empirical distribution ---

        # Return an empty distribution when no observations exist.
        if total == 0:
            probabilities_i = {}

        else:
            # Normalize accumulated frequencies by their total.
            probabilities_i = {
                value: count / total
                for value, count in counts_i.items()
            }

        # Store the probability distribution for the current MRU.
        progressive_probs.append(probabilities_i)

    # --- Return progressive probability and frequency distributions ---

    # Preserve the original order of the three output structures.
    return (
        progressive_probs,
        progressive_counts,
        mru_counts
    )