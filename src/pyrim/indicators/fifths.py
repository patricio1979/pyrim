"""Calculate the Fifths indicator from MusicXML key signatures.

This module estimates the accidental load associated with the
prevailing key signature across the measures of a musical score.

Key signatures remain active until explicitly changed.
"""


def histoFifths(attributes, measNums):
    """Calculate the mean absolute key-signature accidental load.

    Args:
        attributes (list): MusicXML attribute elements and their
            corresponding measure indices.
        measNums (list): Sequence identifying the score measures.

    Returns:
        list: A single-element list containing the mean absolute
        number of key-signature accidentals, rounded to three
        decimal places.

    Notes:
        Key signatures persist across measures until changed.
        Measures preceding the first explicit key signature
        are evaluated with a default value of zero.
    """

    # --- Initialize key-signature information ---

    # Assume no key-signature accidentals until explicitly declared.
    current_fifths = 0

    # Initialize one entry per measure.
    # None indicates that no new key signature was declared.
    keys_per_measure = [None] * len(measNums)

    # --- Extract key signatures from MusicXML attributes ---

    # Process the attribute elements in their original order.
    for attr_item in attributes:

        # Retrieve the XML element and its associated measure index.
        xml_elem = attr_item[0]
        measure_idx = attr_item[1]

        # Locate the <fifths> element within the key signature.
        fifths_elem = xml_elem.find('key/fifths')

        # Process explicitly declared key signatures.
        if fifths_elem is not None and fifths_elem.text is not None:

            # Convert the number of fifths to an integer.
            current_fifths = int(fifths_elem.text)

            # Store the declaration in the corresponding measure.
            if 0 <= measure_idx < len(keys_per_measure):
                keys_per_measure[measure_idx] = current_fifths

    # --- Propagate key signatures across measures ---

    # Initialize the prevailing key signature without accidentals.
    current_fifths = 0

    # Process measures sequentially to preserve key-signature changes.
    for i in range(len(keys_per_measure)):

        # Update the prevailing key signature when a new one is declared.
        if keys_per_measure[i] is not None:
            current_fifths = keys_per_measure[i]

        # Store the absolute accidental load for the current measure.
        keys_per_measure[i] = abs(current_fifths)

    # --- Calculate the mean key-signature accidental load ---

    # Return zero when the score contains no measures.
    if len(measNums) == 0:
        return [0.0]

    # Calculate the arithmetic mean across all measures.
    fifths_indicator = (
        sum(keys_per_measure) / len(measNums)
    )

    # Return the indicator rounded to three decimal places.
    return [round(fifths_indicator, 3)]