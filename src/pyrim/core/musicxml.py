import os
import re
import random
import math

# --- Helper functions ---

def build_measure_patterns(accents, total_measures):
    """Assign accent patterns to measures, carrying forward the last pattern."""

    # Sort accent indications by their measure index.
    accents_sorted = sorted(accents, key=lambda x: x[0])

    result = []
    current_pattern = None
    next_accent_idx = 0

    for measure_num in range(total_measures):
        # Update the active pattern when a new indication is encountered.
        if (
            next_accent_idx < len(accents_sorted)
            and accents_sorted[next_accent_idx][0] == measure_num
        ):
            current_pattern = accents_sorted[next_accent_idx][1]
            next_accent_idx += 1

        # Reuse the active pattern or assign an empty pattern.
        if current_pattern is not None:
            result.append(current_pattern)
        else:
            result.append([])

    return result

def get_tempo_dict(items):
    """Convert alternating tempo terms and values into a dictionary.

    Each term is converted to lowercase, preserving its associated value.
    """
    return {
        items[i].lower(): items[i + 1]
        for i in range(0, len(items), 2)
    }

def get_sound_tempo(measure):
    """Return the last valid MusicXML sound tempo in a measure.

    Tempo values are expressed in quarter notes per minute (BPM).
    Invalid, non-finite, and non-positive values are ignored.

    Args:
        measure: MusicXML measure element.

    Returns:
        float or None: Last valid tempo value, or None if unavailable.
    """
    sound_tempo = None

    for sound in measure.iter('sound'):
        raw_tempo = sound.get('tempo')

        if raw_tempo is None:
            continue

        try:
            bpm = float(raw_tempo)
        except (TypeError, ValueError):
            continue

        if math.isfinite(bpm) and bpm > 0:
            sound_tempo = bpm

    return sound_tempo

# --- Main MusicXML extraction function ---

def gatherElts(
    els,
    fileName,
    instName,
    rhFig,
    default_speed,
    characters_str,
    tempo_str,
):
    """Extract score metadata, instrument data, tempo, and accent patterns.

    Args:
        els: Root element of the MusicXML score.
        fileName (str): Source filename.
        instName (str): Requested instrument or MusicXML part name.
        rhFig (dict): Dictionary of rhythmic figure durations.
        default_speed (float): Default tempo in quarter-note BPM.
        characters_str (dict): Character-to-tempo definitions.
        tempo_str (dict): Agogic and tempo-modifier definitions.

    Returns:
        tuple: Nine elements containing the score title, staff count,
        attributes, tempo data, divisions, selected part, measure
        indices, instrument name, and accent patterns.
    """
    # Initialize tempo and measure-related data.
    metroList = []
    meas_nums = []
    divisions = rhFig['quarter']
    accentsStr = []

    # Initialize rubato state.
    rubato_active = False
    rubato_value = 0

    # Prepare agogic and tempo-modifier dictionaries.
    agogic_dict = get_tempo_dict(tempo_str['agogic'])
    modifier_dict = get_tempo_dict(tempo_str['modifiers'])

    # --- Extract the score title ---

    # Retrieve the title from the MusicXML work element.
    # Use the source filename when the title is unavailable.
    workTitle = els.find('work/work-title')

    if (
        workTitle is None
        or workTitle.text is None
        or not workTitle.text.strip()
    ):
        title = os.path.splitext(os.path.basename(fileName))[0]
    else:
        title = ''.join(e for e in workTitle.text if e.isalnum())

    # Check title credits, as used in some MuseScore exports.
    # Prefer an explicitly identified title credit when available.
    for credit in els.findall('credit'):
        credit_type = credit.find('credit-type')
        credit_words = credit.find('credit-words')

        if (
            credit_type is not None
            and credit_type.text == 'title'
            and credit_words is not None
            and credit_words.text
        ):
            title = ' '.join(credit_words.text.split())
            break

    # --- Identify the requested MusicXML instrument or part ---

    partId = None
    parts_available = []

    # Retrieve the score-part definitions from the MusicXML part-list.
    parts = els.findall('part-list/score-part')

    for part in parts:
        # Retrieve the part name, if available.
        part_name_elem = part.find('part-name')
        part_name = (
            part_name_elem.text.strip()
            if part_name_elem is not None and part_name_elem.text
            else ''
        )

        # Retrieve the instrument name, if available.
        instrument_name_elem = part.find('score-instrument/instrument-name')
        instrument_name = (
            instrument_name_elem.text.strip()
            if instrument_name_elem is not None and instrument_name_elem.text
            else ''
        )

        # Store the part ID and names for subsequent validation.
        parts_available.append(
            (part.attrib['id'], part_name, instrument_name)
        )

        # Compare the requested instrument with both MusicXML names.
        requested_name = instName.strip().lower()

        if (
            part_name.lower() == requested_name
            or instrument_name.lower() == requested_name
        ):
            partId = part.attrib['id']
            instName = part_name or instrument_name

    # --- Validate the requested instrument or part ---

    # Reject MusicXML scores without score-part definitions.
    if not parts_available:
        raise ValueError(
            f'No score-parts found in MusicXML file: {fileName}'
        )

    # Fall back to the first available part if no name matches.
    if partId is None:
        available_names = [
            part_name or instrument_name
            for _, part_name, instrument_name in parts_available
        ]

        # Inform the user about the instrument substitution.
        print(
            f'----> Warning: The instrument name "{instName}" '
            f'does not exist in the score. '
            f'Available parts are: {available_names}. '
            f'Working on the first instrument.'
        )

        # Select the first part and recover its available name.
        partId = parts_available[0][0]

        instName = (
            parts_available[0][1]
            or parts_available[0][2]
        )

    # --- Select the target MusicXML part ---

    # Locate the part whose ID matches the selected score-part.
    parts = els.findall('part')

    for part in parts:
        if part.attrib['id'] == partId:
            focusPart = part

    # --- Retrieve MusicXML divisions ---

    # Find the first divisions declaration in the selected part.
    # MusicXML divisions specify duration units per quarter note.
    for measure in focusPart.findall('measure'):
        divisions_elem = measure.find('attributes/divisions')

        if divisions_elem is not None and divisions_elem.text:
            divisions = rhFig['quarter'] / float(divisions_elem.text)
            break

    # --- Determine the number of staves in the selected part ---

    # Read the staves declaration from the first measure.
    # Assume one staff when the declaration is absent.
    if (
        focusPart.findall('measure')[0].find('attributes/staves')
        is not None
    ):
        nStaves = int(
            focusPart.findall('measure')[0].find('attributes/staves').text
        )
    else:
        nStaves = 1

    # --- Collect MusicXML attributes and measure indices ---

    attributes = []
    measNum = 0

    # Create zero-based indices for all measures in the selected part.
    meas_nums = list(range(len(focusPart.findall('measure'))))

    # Traverse the selected part to associate attributes with measures.
    for elements in focusPart.iter():

        # Store each attributes element with its current measure index.
        if elements.tag == 'attributes':
            attributes.append([elements, measNum - 1])

        # Advance the measure counter when a new measure is encountered.
        if elements.tag == 'measure':
            measNum += 1

    # --- Initialize tempo tracking ---

    # Store up to three tempo indications for subsequent references.
    tempo1 = None
    tempo2 = None
    tempo3 = None

    tempo_changes = 0

    # Retrieve tempo indications from the first MusicXML part.
    # Independent tempo indications across parts are not yet supported.
    partZero = parts[0]

    # Initialize the metronomic unit and default tempo.
    metroItems = [0.25, default_speed]

    for idx, elements in enumerate(partZero):

        # a. Search character indications in each measure
        #    (converted in thesaurusCharacter.json)

        explicit_tempo_in_measure = False

        words = elements.findall('direction/direction-type/words')

        for i in words:

            if i.text is not None:

                word = i.text.lower().strip()

                # --- Extract accent patterns ---

                # Recognize accent-pattern indications beginning with 'a '.
                if word.startswith('a '):
                    figures = []

                    # Extract rhythmic denominators and optional dots.
                    # Examples: 16, 16., 8., 4..
                    matches = re.findall(r'(\d+)(\.*)', word)

                    for num_str, dots_str in matches:
                        base = int(num_str)
                        num_dots = len(dots_str)

                        # Calculate the duration multiplier for dotted notes.
                        dot_multiplier = (
                            2 - (0.5 ** num_dots)
                            if num_dots > 0
                            else 1.0
                        )

                        duration = (1 / base) * dot_multiplier
                        figures.append(duration)

                    # Associate the accent pattern with its measure index.
                    accentsStr.append([idx, figures])

                # --- Interpret character-based tempo indications ---

                # Retrieve the tempo associated with a recognized term.
                if word in characters_str:
                    new_tempo = [
                        rhFig['quarter'],
                        float(characters_str[word])
                    ]

                    # Update the current metronomic indication.
                    metroItems = new_tempo
                    explicit_tempo_in_measure = True

                    # An explicit tempo indication terminates rubato.
                    rubato_active = False
                    rubato_value = 0

                    # Store the first three tempo changes for later recall.
                    if tempo_changes == 0:
                        tempo1 = new_tempo.copy()
                        tempo_changes += 1
                        explicit_tempo_in_measure = True

                    elif tempo_changes == 1:
                        tempo2 = new_tempo.copy()
                        tempo_changes += 1
                        explicit_tempo_in_measure = True

                    elif tempo_changes == 2:
                        tempo3 = new_tempo.copy()
                        tempo_changes += 1
                        explicit_tempo_in_measure = True

                # --- Identify references to previously stored tempos ---

                # Normalize apostrophes before matching tempo expressions.
                tempo_word = word.replace('’', "'")

                # Check whether the indication refers to the first tempo.
                is_tempo1 = any(
                    keyword.lower() in tempo_word
                    for keyword in tempo_str['tempo1']
                )

                # Check whether the indication refers to the second tempo.
                is_tempo2 = any(
                    keyword.lower() in tempo_word
                    for keyword in tempo_str['tempo2']
                )

                # Check whether the indication refers to the third tempo.
                is_tempo3 = any(
                    keyword.lower() in tempo_word
                    for keyword in tempo_str['tempo3']
                )

                # --- Restore a previously stored tempo ---

                # Prioritize references to the second stored tempo.
                if is_tempo2 and tempo2 is not None:
                    metroItems = tempo2.copy()
                    explicit_tempo_in_measure = True

                    # Restoring a tempo terminates the active rubato.
                    rubato_active = False
                    rubato_value = 0

                # Otherwise, restore the third stored tempo if requested.
                elif is_tempo3 and tempo3 is not None:
                    metroItems = tempo3.copy()
                    explicit_tempo_in_measure = True

                    # Restoring a tempo terminates the active rubato.
                    rubato_active = False
                    rubato_value = 0

                # Otherwise, restore the first stored tempo if requested.
                elif is_tempo1 and tempo1 is not None:
                    metroItems = tempo1.copy()
                    explicit_tempo_in_measure = True

                    # Restoring a tempo terminates the active rubato.
                    rubato_active = False
                    rubato_value = 0

                # --- Identify agogic indications and tempo modifiers ---

                agogic_value = None
                modifier_value = None

                # Find the first matching agogic indication.
                for agogic_word, value in agogic_dict.items():
                    if agogic_word in tempo_word:
                        agogic_value = value

                        # Activate rubato as a special agogic case.
                        if agogic_word == 'rubato':
                            explicit_tempo_in_measure = True
                            rubato_active = True
                            rubato_value = value

                        break

                # Search tempo modifiers, prioritizing longer expressions.
                for modifier_word in sorted(
                    modifier_dict,
                    key=len,
                    reverse=True
                ):
                    if modifier_word in tempo_word:
                        modifier_value = modifier_dict[modifier_word]
                        break

                # --- Apply the agogic tempo modification ---

                # Modify the current tempo when both an agogic indication
                # and its modifier are recognized, excluding rubato.
                if (
                    agogic_value is not None
                    and modifier_value is not None
                    and 'rubato' not in tempo_word
                ):
                    current_speed = metroItems[1]

                    # Calculate the modified tempo.
                    new_speed = current_speed * (
                        1 + modifier_value * agogic_value
                    )

                    # Preserve the metronomic unit and update its tempo.
                    metroItems = [
                        metroItems[0],
                        new_speed
                    ]

                    explicit_tempo_in_measure = True

                    # An explicit tempo modification terminates rubato.
                    rubato_active = False
                    rubato_value = 0

        # b. Search metronome indications in each measure

        metronome = elements.find(
            'direction/direction-type/metronome'
        )

        if metronome is not None:

            beat_units = []
            dot_counts = []
            per_minute = None

            # Extract the metronomic units, dots, and tempo values.
            for i in metronome:
                # Record each rhythmic unit and initialize its dot count.
                if i.tag == 'beat-unit':
                    beat_units.append(i.text)
                    dot_counts.append(0)

                # Associate each dot with the preceding rhythmic unit.
                elif i.tag == 'beat-unit-dot' and dot_counts:
                    dot_counts[-1] += 1

                # Extract the numerical tempo, when available.
                elif i.tag == 'per-minute':
                    try:
                        per_minute = float(i.text)
                    except (TypeError, ValueError):
                        per_minute = None

            # --- Interpret metronome marks and metric equivalences ---

            # Conventional metronome mark with an explicit BPM value.
            # Example: quarter note = 100 BPM.
            if len(beat_units) == 1 and per_minute is not None:
                new_tempo = [
                    rhFig[beat_units[0]],
                    per_minute
                ]

                explicit_tempo_in_measure = True

                # Apply the duration multiplier for dotted beat units.
                new_tempo[0] *= 2 - (0.5 ** dot_counts[0])

                # Update the current metronomic indication.
                metroItems = new_tempo

                # An explicit metronome mark terminates rubato.
                rubato_active = False
                rubato_value = 0

                # Store up to three tempo references for later recall.
                if tempo_changes == 0:
                    tempo1 = new_tempo.copy()
                    tempo_changes += 1

                elif tempo_changes == 1:
                    tempo2 = new_tempo.copy()
                    tempo_changes += 1

                elif tempo_changes == 2:
                    tempo3 = new_tempo.copy()
                    tempo_changes += 1

            # Metric equivalence between two rhythmic units.
            # Example: quarter note = eighth note.
            # The previous tempo is converted without a new BPM value.
            elif len(beat_units) == 2:
                # Calculate both rhythmic durations, including dots.
                first_value = (
                    rhFig[beat_units[0]]
                    * (2 - 0.5 ** dot_counts[0])
                )

                second_value = (
                    rhFig[beat_units[1]]
                    * (2 - 0.5 ** dot_counts[1])
                )

                explicit_tempo_in_measure = True

                # Convert the previous tempo using the first rhythmic unit.
                new_tempo = (
                    metroItems[1]
                    * metroItems[0]
                    / first_value
                )

                # Use the second rhythmic unit as the new metronomic unit.
                metroItems = [
                    second_value,
                    new_tempo
                ]

                # Store up to three tempo references for later recall.
                if tempo_changes == 0:
                    tempo1 = metroItems.copy()
                    tempo_changes += 1

                elif tempo_changes == 1:
                    tempo2 = metroItems.copy()
                    tempo_changes += 1

                elif tempo_changes == 2:
                    tempo3 = metroItems.copy()
                    tempo_changes += 1

        # --- Retrieve tempo from MusicXML sound attributes ---

        # Use <sound tempo> only when no explicit tempo indication
        # has been recognized in the current measure.
        if not explicit_tempo_in_measure:
            sound_tempo = get_sound_tempo(elements)

            if sound_tempo is not None:
                # MusicXML sound tempo is expressed in quarter-note BPM.
                new_tempo = [
                    rhFig['quarter'],
                    sound_tempo
                ]

                # Update the current tempo.
                metroItems = new_tempo

                # A new tempo indication terminates rubato.
                rubato_active = False
                rubato_value = 0

                # Store up to three tempo references for later recall.
                if tempo_changes == 0:
                    tempo1 = new_tempo.copy()
                    tempo_changes += 1

                elif tempo_changes == 1:
                    tempo2 = new_tempo.copy()
                    tempo_changes += 1

                elif tempo_changes == 2:
                    tempo3 = new_tempo.copy()
                    tempo_changes += 1

        # --- Apply tempo variations during rubato ---

        # Introduce a random tempo variation while rubato is active.
        if rubato_active:
            current_speed = metroItems[1]

            # Generate a variation within the configured rubato range.
            random_factor = random.uniform(
                -rubato_value,
                rubato_value
            )

            # Preserve the metronomic unit and modify the current tempo.
            metroItems = [
                metroItems[0],
                current_speed * (1 + random_factor)
            ]

        # Store the metronomic indication for the current measure.
        metroList.append(
            [meas_nums[idx], metroItems]
        )

    # --- Finalize MusicXML extraction ---

    # Propagate accent patterns across the measures of the selected part.
    accents_pattern = build_measure_patterns(
        accentsStr,
        len(meas_nums)
    )

    # Return the nine elements expected by the main PyRIM program.
    return (
        title,
        nStaves,
        attributes,
        metroList,
        divisions,
        focusPart,
        meas_nums,
        instName,
        accents_pattern
    )