"""Calculate Musical Reading Units (MRUs) from MusicXML notation.

This module provides helper functions for rhythmic accent grouping,
MRU assignment, and the calculation of temporal information used
by the Readability Index for Music (RIM).
"""

import math


# --- Helper functions ---

def round_up(x, multiple):
    """Round a value to the nearest multiple using the existing rule.

    Args:
        x (float): Value to round.
        multiple (float): Rounding interval.

    Returns:
        float: Rounded value.
    """
    return math.floor((x + multiple / 2) / multiple) * multiple

def assign_accent(time_signature_numerator):
    """Assign the predefined accent pattern for a time signature.

    Args:
        time_signature_numerator (int): Numerator of the time signature.

    Returns:
        list: Accent-group durations expressed in numerator units.
        Returns an empty list for unsupported numerators.
    """

    # --- Define accent patterns ---

    accent_durs = []

    match time_signature_numerator:
        case 1:
            accent_durs = [1]
        case 2:
            accent_durs = [2]
        case 3:
            accent_durs = [3]
        case 4:
            accent_durs = [2, 2]
        case 5:
            accent_durs = [3, 2]
        case 6:
            accent_durs = [3, 3]
        case 7:
            accent_durs = [3, 2, 2]
        case 8:
            accent_durs = [3, 3, 2]
        case 9:
            accent_durs = [3, 3, 3]
        case 10:
            accent_durs = [3, 2, 2, 3]  # Zorziko's style
        case 11:
            accent_durs = [2, 2, 2, 2, 3]  # Grateful Dead style
        case 12:
            accent_durs = [3, 3, 3, 3]
        case 13:
            accent_durs = [2, 2, 2, 3, 2, 2]  # Balkan style
        case _:
            print(
                "Time signatures accents are only implemented "
                "until 13 accents."
            )

    return accent_durs

def assign_mru(rh_meas, time_signatures, durs, tactus, accent_pattern=None):
    """Assign Musical Reading Unit (MRU) indices to rhythmic events.

    The MRU assignment follows the selected tactus level and uses
    measure-specific time signatures, durations, and accent patterns.

    Args:
        rh_meas (list): Rhythmic events organized by staff and voice.
            Each event initially contains [label, duration, measure_idx].
        time_signatures (list): Time signatures represented as
            [numerator, denominator] for each measure.
        durs (list): Measure durations expressed in whole-note units.
        tactus (int): Level of rhythmic organization:
            2 = Measure level.
            1 = Accent level.
            0 = Pulse level.
        accent_pattern (list, optional): Accent-group durations for
            each measure, used when tactus equals 1.

    Returns:
        list: The original rhythmic data with MRU indices appended
        as the fourth element of each event.

    Notes:
        The function modifies rh_meas in place.
        MRU indices are assigned using the existing container
        calculation and grace-note adjustment procedures.
    """

    def get_container_index(measure_idx, pos_in_measure):
        """Identify the MRU container for a position within a measure.

        Args:
            measure_idx (int): Index of the current measure.
            pos_in_measure (float): Rhythmic position within the measure,
                expressed in whole-note units.

        Returns:
            tuple: Container duration and local MRU index within
            the current measure.
        """

        # --- Measure-level tactus ---

        # The entire measure constitutes a single MRU container.
        if tactus == 2:
            return durs[measure_idx], 0

        # --- Accent-level tactus ---

        elif tactus == 1:

            # Use the entire measure when no accent pattern is available.
            if accent_pattern is None or measure_idx >= len(accent_pattern):
                return durs[measure_idx], 0

            pattern = accent_pattern[measure_idx]

            if not pattern:
                return durs[measure_idx], 0

            # Determine the total duration of one accent-pattern cycle.
            cycle_dur = sum(pattern)

            if cycle_dur <= 0:
                return durs[measure_idx], 0

            # Identify the cycle and the position within that cycle.
            cycle_num = int(pos_in_measure / cycle_dur)
            pos_in_cycle = pos_in_measure - cycle_num * cycle_dur

            # Locate the corresponding accent container.
            acc = 0.0

            for i, size in enumerate(pattern):
                acc += size

                if pos_in_cycle < acc:
                    return size, cycle_num * len(pattern) + i

            # Preserve the existing fallback to the final container.
            return pattern[-1], (
                (cycle_num + 1) * len(pattern) - 1
            )

        # --- Pulse-level tactus ---

        else:  # tactus == 0: pulse-level

            # Calculate the pulse duration from the time-signature denominator.
            beat_unit = 1.0 / time_signatures[measure_idx][1]

            # Identify the pulse containing the current rhythmic position.
            index = int(pos_in_measure / beat_unit)

            return beat_unit, index

    # --- Calculate global MRU offsets ---

    # Store the cumulative number of MRU containers preceding each measure.
    # The first measure starts at offset zero.
    mru_offset = [0]
    running_mru = 0

    # --- Accent-level tactus ---

    # Count the accent containers within each measure.
    if tactus == 1:
        for m_idx in range(len(durs)):

            # Process measures with a defined accent pattern.
            if m_idx < len(accent_pattern) and accent_pattern[m_idx]:
                pattern = accent_pattern[m_idx]
                cycle = sum(pattern)

                if cycle > 0:
                    # Calculate the number of accent-pattern cycles.
                    n_cycles = durs[m_idx] / cycle

                    # Count containers, including those in partial cycles.
                    containers_in_measure = 0
                    remaining = durs[m_idx]

                    while remaining > 0:
                        for size in pattern:
                            if remaining <= 0:
                                break

                            if size > 0:
                                containers_in_measure += 1
                                remaining -= size
                            else:
                                break

                    # Update the cumulative MRU count.
                    running_mru += containers_in_measure

            # Store the offset for the following measure.
            mru_offset.append(running_mru)

    # --- Pulse-level tactus ---

    elif tactus == 0:
        for m_idx in range(len(durs)):

            # Determine the pulse duration from the denominator.
            beat_unit = 1.0 / time_signatures[m_idx][1]

            # Count the pulses contained in the current measure.
            containers = (
                math.ceil(durs[m_idx] / beat_unit - 1e-10)
                if durs[m_idx] > 0 else 0
            )

            # Update and store the cumulative MRU count.
            running_mru += containers
            mru_offset.append(running_mru)

    # --- Measure-level tactus ---

    else:  # tactus == 2: measure-level
        for m_idx in range(len(durs)):

            # Each measure contributes one MRU container.
            running_mru += 1
            mru_offset.append(running_mru)

    # --- Assign MRU indices to rhythmic events ---

    # Process each staff and voice independently.
    for staff in rh_meas:
        for voice in staff:

            # Initialize temporal tracking for the current voice.
            global_pulse = 0.0
            current_measure = None
            pos_in_measure = 0.0

            # --- First pass: assign preliminary MRU indices ---

            for element in voice:

                # Retrieve the event identifier, duration, and measure index.
                label, duration, measure_idx = element[:3]

                # Reset the rhythmic position when entering a new measure.
                if measure_idx != current_measure:
                    current_measure = measure_idx
                    pos_in_measure = 0.0

                # Identify the corresponding container and local MRU index.
                container_dur, local_mru = get_container_index(
                    measure_idx, pos_in_measure
                )

                # Convert the local index into a global MRU index.
                if measure_idx < len(mru_offset):
                    mru_index = mru_offset[measure_idx] + local_mru
                else:
                    # Preserve the fallback when no offset is available.
                    mru_index = local_mru

                # Append the MRU index to the current rhythmic event.
                element.append(mru_index)

                # Advance the temporal position only for positive durations.
                if duration > 0:
                    global_pulse += duration
                    pos_in_measure += duration

            # --- Second pass: adjust grace-note MRU indices ---

            for k, element in enumerate(voice):

                # Process zero-duration events.
                if element[1] == 0:
                    measure_idx = element[2]
                    new_mru = None

                    # Search forward for the next positive-duration event
                    # within the same measure.
                    for future in voice[k + 1:]:
                        if future[1] > 0 and future[2] == measure_idx:
                            new_mru = future[3]
                            break

                    # If necessary, search backward within the same measure.
                    if new_mru is None:
                        for prev in reversed(voice[:k]):
                            if prev[1] > 0 and prev[2] == measure_idx:
                                new_mru = prev[3]
                                break

                    # Replace the preliminary index when a match is found.
                    if new_mru is not None:
                        element[3] = new_mru

    return rh_meas

def count_mru_containers(durs, accent_pattern):
    """Count MRU containers across measures using accent patterns.

    Args:
        durs (list): Measure durations expressed in whole-note units.
        accent_pattern (list): Accent-group durations for each measure.

    Returns:
        int: Total number of MRU containers across all measures.
    """

    # --- Initialize the MRU container counter ---

    total_mru = 0

    # Process each measure independently.
    for i, dur in enumerate(durs):

        # Use one container for positive-duration measures
        # when no accent pattern is available.
        if i >= len(accent_pattern) or not accent_pattern[i]:
            containers = 1 if dur > 0 else 0
            total_mru += containers
            continue

        # Retrieve the accent pattern and initialize local counters.
        pattern = accent_pattern[i]
        cycle = sum(pattern)
        containers = 0
        t = 0.0

        # Skip measures with non-positive durations.
        if dur <= 0:
            continue

        # Repeat the accent pattern until the measure duration is covered.
        while t < dur:
            size = pattern[containers % len(pattern)]

            # Stop when an invalid container duration is encountered.
            if size <= 0:
                break

            # Accumulate the container duration and increment its count.
            t += size
            containers += 1

        # Add the current measure's containers to the global count.
        total_mru += containers

    return total_mru

# --- Main MRU calculation function ---

def mru(durs, focusPart, metro_list, tactus, rhythm_meas, accent_pattern):
    """Calculate MRU information and temporal characteristics of a score.

    Args:
        durs (list): Measure durations expressed in whole-note units.
        focusPart: Selected MusicXML part containing the measures.
        metro_list (list): Metronome indications associated with the score.
        tactus (int): Selected MRU organization level (0, 1, or 2).
        rhythm_meas (list): Rhythmic events organized by staff and voice.
        accent_pattern (list): Accent-group durations for each measure.

    Returns:
        tuple: Total duration, MRU count, average MRU duration,
        time signatures, rhythmic events with MRU indices,
        and accent patterns.
    """

    # --- Initialize metric and temporal data ---

    time_signatures = []
    speeds_per_measure = []

    # --- Extract conventional and additive time signatures ---

    # Preserve the most recently declared time signature.
    time_signature = None
    beat_groups = None

    # Process the measures in their original order.
    for idx, measure in enumerate(focusPart):

        # Retrieve the time-signature element, when present.
        time_elem = measure.find('attributes/time')

        if time_elem is not None:

            # Extract numerator and denominator information.
            beats_elems = time_elem.findall('beats')
            beat_type_elems = time_elem.findall('beat-type')

            # Reject unsupported composite or unmetered signatures.
            if len(beats_elems) != 1 or len(beat_type_elems) != 1:
                raise ValueError(
                    f"Unsupported composite or unmetered "
                    f"time signature in measure {idx + 1}"
                )

            # Parse additive numerator groups separated by '+'.
            beat_groups = [
                int(x.strip())
                for x in beats_elems[0].text.split('+')
            ]

            # Store the total numerator and the denominator.
            time_signature = [
                sum(beat_groups),
                int(beat_type_elems[0].text)
            ]

        # Require a time signature before processing the measure.
        if time_signature is None:
            raise ValueError(
                f"Time signature missing before measure "
                f"{idx + 1}; cannot calculate MRUs"
            )

        # Record the active time signature for the current measure.
        time_signatures.append(time_signature.copy())

        # --- Assign accent patterns when none are predefined ---

        if not accent_pattern[idx]:

            # Use explicit additive groups when available.
            # Otherwise, use the predefined accent pattern.
            accent_pattern[idx] = (
                [beats / time_signature[1] for beats in beat_groups]
                if len(beat_groups) > 1 else
                [
                    beats / time_signature[1]
                    for beats in assign_accent(time_signature[0])
                ]
            )

    # --- Assign MRU indices to rhythmic events ---

    # Associate each rhythmic event with its corresponding MRU container.
    newMru = assign_mru(
        rhythm_meas, time_signatures, durs, tactus, accent_pattern
    )

    # --- Calculate the total number of MRU containers ---

    match tactus:

        # Pulse-level tactus: count the pulses in each measure.
        case 0:
            mru_count = sum(
                math.ceil(durs[i] * time_signatures[i][1] - 1e-10)
                if durs[i] > 0 else 0
                for i in range(len(time_signatures))
            )

        # Accent-level tactus: count the accent-based containers.
        case 1:
            mru_count = count_mru_containers(durs, accent_pattern)

        # Measure-level tactus: each measure contributes one container.
        case 2:
            mru_count = len(time_signatures)

        # Preserve the existing behavior for unsupported tactus values.
        case _:
            print('no definition for such tactus value...')

    # --- Process metronome indications and tempo equivalences ---

    # Initialize temporal values and the previous metronome indication.
    speed = 1000
    metros_old = []
    bpm = [0, 0]

    # Process each metronome indication in its original order.
    for id, i in enumerate(metro_list):

        # Initialize the temporary metronome representation.
        dots = 0
        equals = []
        idx = -1

        # --- Identify metronomic equivalences ---

        # Group rhythmic figures and their associated indications.
        for j in i[1]:
            if isinstance(j, (int, float)):
                idx += 1

            equals.append([idx, j])

        # Construct the groups of metronomic values.
        metros = [
            [] for x in range(equals[len(equals) - 1][0] + 1)
        ]

        for j in equals:
            metros[j[0]].append(j[1])

        # --- Process augmentation dots ---

        # Calculate the duration multiplier for each metronomic figure.
        for j in range(len(metros)):
            dots = metros[j].count('dot')

            dot = (
                (0.5 ** dots)
                * ((1 / (0.5 ** dots)) - 1)
            ) + 1

            metros[j] = metros[j][0] * dot

        # --- Calculate temporal values ---

        # Update the speed only when the metronome indication changes.
        if metros_old != metros:

            # Process equivalences between rhythmic figures.
            # Preserve the existing comparison of the first two values.
            if (metros[0] <= 1.0) and (metros[1] <= 1.0):

                if metros[0] != metros[1]:
                    factor = metros[0] / metros[1]
                    speed = speed / factor
                    bpm[0] = metros[0]
                    bpm[1] = metros[1]

            else:
                # Distinguish rhythmic figures from numerical BPM values
                # using the existing threshold.
                for j in metros:

                    if j <= 8.0:
                        bpm[0] = j

                    if j > 8.0:
                        bpm[1] = j

                # Convert BPM into milliseconds.
                speed = 60000 / bpm[1]

        # Preserve the current indication for the next comparison.
        metros_old = metros

        # Append the rhythmic reference and temporal value.
        metro_list[id].append(
            [bpm[0], speed]
        )

    # --- Calculate temporal duration for each measure ---

    # Initialize the current measure duration.
    current_speed = 0

    # Process each measure using its time signature and metronome indication.
    for i in range(len(focusPart)):

        # Determine the beat unit from the time-signature denominator.
        note_factor = 1 / (time_signatures[i][1])

        # Calculate the relationship between the metric beat unit
        # and the metronomic reference figure.
        speed_factor = note_factor / metro_list[i][2][0]

        # Calculate the number of metric pulses in the measure.
        pulses_per_measure = durs[i] / note_factor

        # Calculate and store the temporal duration of the measure.
        current_speed = (
            speed_factor
            * metro_list[i][2][1]
            * pulses_per_measure
        )

        speeds_per_measure.append(current_speed)

    # --- Calculate total duration and average MRU duration ---

    # Sum the temporal durations of all measures.
    totalDur = sum(speeds_per_measure)

    # Calculate the average temporal duration per MRU container.
    mru_avg = totalDur / mru_count

    # --- Return MRU and temporal information ---

    return (
        totalDur,
        round_up(mru_count, 1),
        mru_avg,
        time_signatures,
        newMru,
        accent_pattern
    )